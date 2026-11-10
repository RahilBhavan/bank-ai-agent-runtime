"""Frozen first-execution predicate observations; never a current approval grant."""
from datetime import datetime
from typing import Literal
from pydantic import field_validator
from .contracts import ClosedModel,Digest,ActionContext,ContractError,canonical_json,_parse
from .case_service import ServiceError,_utc
import hashlib

ORDER=('operation_absent','payload_hash','not_superseded','current_context','approval_present',
       'approval_active','approval_hash','reviewer_authority','reviewer_evidence')
REASONS=frozenset({'ok','already_committed','hash_mismatch','proposal_superseded','scope_denied',
    'access_revoked','access_denied','run_cancelled','resource_changed','policy_changed',
    'evidence_changed','evidence_denied','approval_required','approval_revoked','receipt_changed'})


class Observation(ClosedModel):
    check: str
    passed: bool
    code: str


class PolicySnapshot(ClosedModel):
    schema_version: Literal['policy-snapshot.v1']
    policy_hash: Digest
    action_hash: Digest
    supplied_hash: Digest
    checks: list[Observation]
    issued_at: str | None
    expires_at: str | None
    observed_at: str | None

    @field_validator('issued_at','expires_at','observed_at')
    @classmethod
    def utc(cls,value):return ActionContext.utc_timestamp(value) if value is not None else None


def replay_policy(raw):
    snap=_parse(raw,PolicySnapshot)
    if not 1<=len(snap.checks)<=len(ORDER):raise ContractError('invalid_policy_snapshot')
    decision='allowed';code='ok'
    for i,check in enumerate(snap.checks):
        if check.check!=ORDER[i] or check.code not in REASONS|{'unavailable'}:
            raise ContractError('invalid_policy_snapshot')
        if check.passed:
            if check.code!='ok':raise ContractError('invalid_policy_snapshot')
        else:
            if check.code=='ok' or i!=len(snap.checks)-1:raise ContractError('invalid_policy_snapshot')
            decision='denied';code=check.code
    if decision=='allowed':
        if len(snap.checks)!=len(ORDER) or None in (snap.issued_at,snap.expires_at,snap.observed_at):
            raise ContractError('incomplete_policy_snapshot')
        if snap.action_hash!=snap.supplied_hash:raise ContractError('inconsistent_policy_snapshot')
        issued,expires,now=[datetime.fromisoformat(v.replace('Z','+00:00')) for v in
                           (snap.issued_at,snap.expires_at,snap.observed_at)]
        if expires<=issued:raise ContractError('invalid_policy_snapshot')
        if not issued<=now<expires:decision='denied';code='approval_expired'
    return {'mode':'policy_replay','decision':decision,'code':code,
            'snapshot_hash':'sha256:'+hashlib.sha256(canonical_json(snap.model_dump(mode='json'))).hexdigest(),
            'authorization':'not_granted_by_replay','live_network_calls':0,'live_mutation_calls':0}


def capture_first_execution(service,worker,proposal_id,supplied_hash):
    """Trusted host capture under the same tenant fence, without case mutation.

    It freezes service predicate observations, not an independent policy engine.
    Initial current read/scope checks gate access to snapshot metadata. Errors in
    DB/contract integrity propagate rather than becoming a recorded allow.
    """
    observations=[];issued=expires=now=None
    def require(ok,code):
        if not ok:raise ServiceError(code)
    def observe(name,call):
        try:value=call()
        except ServiceError as exc:
            code=str(exc);observations.append({'check':name,'passed':False,'code':code if code in REASONS else 'unavailable'})
            raise
        observations.append({'check':name,'passed':True,'code':'ok'});return value
    with service.connect() as con:
        security=service._fence(con,worker.tenant_id);run=service._run(con,worker)
        service._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
        row,snap=service._load(con,worker.tenant_id,proposal_id);env=snap.envelope
        require((env.subject_id,env.actor_id,env.run_id)==(worker.subject_id,worker.actor_id,worker.run_id),'scope_denied')
        try:
            observe('operation_absent',lambda:require(not con.execute(
                'SELECT 1 FROM action WHERE tenant_id=%s AND proposal_id=%s',(worker.tenant_id,proposal_id)).fetchone(),'already_committed'))
            observe('payload_hash',lambda:require(supplied_hash==snap.action_hash,'hash_mismatch'))
            observe('not_superseded',lambda:require(not row['superseded'],'proposal_superseded'))
            used=observe('current_context',lambda:service._current(con,security,run,snap))
            approval=con.execute('SELECT * FROM approval WHERE tenant_id=%s AND proposal_id=%s AND version=%s FOR UPDATE',
                (worker.tenant_id,proposal_id,env.proposal_version)).fetchone()
            observe('approval_present',lambda:require(approval is not None,'approval_required'))
            observe('approval_active',lambda:require(not approval['revoked'] and approval['consumed_action_id'] is None,'approval_revoked'))
            observe('approval_hash',lambda:require(approval['action_hash']==snap.action_hash,'hash_mismatch'))
            def reviewer():
                service._permit(con,worker.tenant_id,approval['reviewer_id'],env.resource_id,'case.approve',role='reviewer')
                service._permit(con,worker.tenant_id,approval['reviewer_id'],env.resource_id,'evidence.read')
            observe('reviewer_authority',reviewer)
            _,refs=service._evidence(con,worker.tenant_id,approval['reviewer_id'],env.resource_id,env.as_of)
            observe('reviewer_evidence',lambda:require(used<=refs,'evidence_denied'))
            issued=_utc(approval['issued_at']);expires=_utc(approval['expires_at']);now=_utc(service._authorization_time(con))
        except ServiceError:pass
    value=PolicySnapshot(schema_version='policy-snapshot.v1',policy_hash=security['policy_hash'],
        action_hash=snap.action_hash,supplied_hash=supplied_hash,checks=observations,
        issued_at=issued,expires_at=expires,observed_at=now)
    return value.model_dump(mode='json')
