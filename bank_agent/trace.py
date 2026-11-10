"""Allowlisted safe trace summaries and capability-free recorded playback.

No raw prompts, sources, credentials, provider IDs or private reasoning are stored
by TraceStore. Playback inputs remain separately restricted caller-owned records.
"""
import hashlib
import uuid
from typing import Literal
from .contracts import ClosedModel, Digest, ContractError, canonical_json, _parse
from .case_service import ServiceError, _utc
from .model_protocol import ScriptedAdapter, run_research, _READ_TOOLS
from .strict_json import loads


class TraceManifest(ClosedModel):
    code_hash: Digest
    prompt_hash: Digest
    tool_schema_hash: Digest
    policy_hash: Digest
    fixture_hash: Digest
    model_config_hash: Digest
    decoding_hash: Digest


KINDS=frozenset({'proposal_prepared','proposal_rejected','denied','provider_failed',
                'limit_exceeded','research_ended_without_proposal'})
CODES=frozenset({'tool_not_allowed','tool_access_denied','provider_timeout','provider_rate_limited',
    'provider_unavailable','invalid_model_output','invalid_tool_output','tool_unavailable',
    'proposal_not_authorized','proposal_service_unavailable','research_access_denied',
    'service_unavailable','proposal_call_conflict','provider_truncated','provider_content_filtered'})
MODES=frozenset({'scripted_fixture','local_model','authorized_hosted_model'})


def safe_summary(result):
    """Project into fixed enums/counts; never recursively copy model/source strings."""
    if not isinstance(result,dict) or not isinstance(result.get('kind'),str) or result['kind'] not in KINDS:
        raise ContractError('invalid_trace_result')
    attempts=result.get('attempts',[])
    if not isinstance(attempts,list) or len(attempts)>8:raise ContractError('invalid_trace_attempts')
    safe=[]
    for attempt in attempts:
        if not isinstance(attempt,dict):raise ContractError('invalid_trace_attempts')
        model=attempt.get('model',{})
        mode=model.get('mode') if isinstance(model,dict) else None
        safe.append({'model_mode':mode if isinstance(mode,str) and mode in MODES else 'unavailable',
            'actual_model_run':mode in ('local_model','authorized_hosted_model') and
                attempt.get('execution_kind')=='model_backend_response' and attempt.get('actual_model_run') is True,
            'usage_completeness':attempt.get('usage_completeness') if attempt.get('usage_completeness') in
                ('known','unknown','not_applicable') else 'unknown'})
    code=result.get('code')
    return {'kind':result['kind'],'code':code if isinstance(code,str) and code in CODES else 'redacted_or_unavailable',
            'attempts':safe,'omitted_content':'redacted','authorization':'not_granted_by_trace'}


class TraceStore:
    def __init__(self,service):self.service=service

    def _scope(self,con,worker):
        self.service._fence(con,worker.tenant_id)
        run=self.service._run(con,worker)
        self.service._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
        if run['cancelled']:raise ServiceError('run_cancelled')
        return run

    def record(self,worker,result,manifest_raw):
        manifest=_parse(manifest_raw,TraceManifest)
        body=canonical_json({'manifest':manifest.model_dump(mode='json'),'summary':safe_summary(result)})
        trace_id='trace_'+uuid.uuid4().hex
        with self.service.connect() as con:
            self._scope(con,worker)
            con.execute('INSERT INTO safe_trace (tenant_id,trace_id,run_id,subject_id,actor_id,body) VALUES (%s,%s,%s,%s,%s,%s)',
                (worker.tenant_id,trace_id,worker.run_id,worker.subject_id,worker.actor_id,body))
        return trace_id

    def export(self,worker,trace_id):
        with self.service.connect() as con:
            self._scope(con,worker)
            row=con.execute('''SELECT body,recorded_at FROM safe_trace WHERE tenant_id=%s AND trace_id=%s
                AND run_id=%s AND subject_id=%s AND actor_id=%s''',
                (worker.tenant_id,trace_id,worker.run_id,worker.subject_id,worker.actor_id)).fetchone()
            if row is None:raise ServiceError('not_found')
        return {'schema_version':'safe-trace.v1','mode':'safe_export','trace_id':trace_id,
                'recorded_at':_utc(row['recorded_at']),**loads(bytes(row['body']))}


def playback(outputs,tool_records,*,prompt,tool_schemas):
    """Recorded private fixture packets only. No live adapters accepted or created.

    Tool records bind name + canonical argument hash to a recorded result; proposal
    preparation is a virtual marker and cannot grant approval or write a case.
    """
    if len(outputs)>8 or len(tool_records)>32:raise ContractError('playback_limit')
    if sum(len(x) for x in outputs)+len(canonical_json(tool_records))>1048576:
        raise ContractError('playback_limit')
    queue=list(tool_records)
    def tool(name,args):
        if not queue:raise ContractError('playback_record_missing')
        record=queue.pop(0)
        digest='sha256:'+hashlib.sha256(canonical_json(args)).hexdigest()
        if set(record)!={'name','arguments_hash','result'} or record['name']!=name or record['arguments_hash']!=digest:
            raise ContractError('playback_record_mismatch')
        return record['result']
    reads={name:(lambda args,name=name:tool(name,args)) for name in tool_schemas if name in _READ_TOOLS}
    result=run_research(ScriptedAdapter(list(outputs)),reads,lambda raw:'playback_proposal',
                        prompt=prompt,tool_schemas=tool_schemas)
    return {'mode':'trace_playback','live_network_calls':0,'live_mutation_calls':0,
            'recorded_tools_remaining':len(queue),'summary':safe_summary(result)}
