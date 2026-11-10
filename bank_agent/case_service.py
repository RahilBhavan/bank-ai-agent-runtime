"""Same-PostgreSQL sandbox case transaction; database verification still required.

Principal objects are trusted authenticated ingress context, never request JSON.
No HTTP authentication or production DB-role setup is implied by this module.
Administration/fixture/observer methods are operator-only and are not worker APIs.
"""
from dataclasses import dataclass
from datetime import timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import uuid

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from .contracts import (ActionContext, ContractError, canonical_json, inspect_envelope,
                        parse_request, prepare_proposal, ClosedModel, Identifier)
from .fixtures import verify
from .proposal_v2 import RequestV2, inspect_v2, prepare_v2, QueryReceipt, CalculationResolution, Period
from .review_metric import Fact, MetricScope, MetricRequest, calculate_review_metric
from .contracts import _parse

ROOT = Path(__file__).resolve().parents[1]


class ServiceError(ValueError):
    """Safe reason code only; DB/transport failures remain uncertain to clients."""


class ReadEvidenceRequest(ClosedModel):
    artifact_id: Identifier
    span_id: Identifier


class ListEvidenceRequest(ClosedModel):
    pass


@dataclass(frozen=True)
class Worker:
    tenant_id: str
    subject_id: str
    actor_id: str
    run_id: str


@dataclass(frozen=True)
class Reviewer:
    tenant_id: str
    subject_id: str


def _utc(timestamp) -> str:
    return timestamp.astimezone(timezone.utc).isoformat().replace('+00:00','Z')


def _hash(value: object) -> str:
    return 'sha256:' + hashlib.sha256(canonical_json(value)).hexdigest()


class QueryFactsRequest(ClosedModel):
    field: Identifier
    requested_period: Period


class CalculateRequest(MetricRequest):
    period: Period


class CaseService:
    def __init__(self, dsn: str, *, schema: str = 'public'):
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}',schema):
            raise ValueError('invalid_database_schema')
        self._dsn = dsn
        self._schema = schema
        # Trusted test/operator barriers only, never transport/model arguments.
        self.test_hooks = {}

    def connect(self):
        return psycopg.connect(self._dsn, row_factory=dict_row, connect_timeout=5, application_name='bank_agent:'+self._schema,
            options=f'-c search_path={self._schema} -c timezone=UTC -c lock_timeout=5000 -c statement_timeout=15000')

    def migrate(self):
        """Hash-pinned incremental migration; operator-only serialized bootstrap."""
        with self.connect() as con:
            con.execute('CREATE TABLE IF NOT EXISTS schema_migration (version text PRIMARY KEY, source_hash text NOT NULL)')
            for path in sorted((ROOT/'migrations').glob('*.sql')):
                raw=path.read_bytes();digest='sha256:'+hashlib.sha256(raw).hexdigest()
                prior=con.execute('SELECT source_hash FROM schema_migration WHERE version=%s',(path.name,)).fetchone()
                if prior is not None:
                    if prior['source_hash']!=digest:raise ServiceError('migration_hash_mismatch')
                    continue
                con.execute(raw.decode('utf-8'))
                con.execute('INSERT INTO schema_migration VALUES (%s,%s)',(path.name,digest))

    def seed_fixture(self):
        """Explicit synthetic fixture setup, not authentication/bootstrap API."""
        verify(ROOT/'fixtures/acme-v1')
        saved=json.loads((ROOT/'fixtures/acme-v1/proposal.json').read_bytes())
        identities=json.loads((ROOT/'fixtures/acme-v1/identities.json').read_bytes())
        policy=json.loads((ROOT/'fixtures/acme-v1/policy.json').read_bytes())
        with self.connect() as con:
            for tenant in identities['tenants']:
                tid=tenant['tenant_id']
                con.execute('INSERT INTO tenant_security (tenant_id,policy_version,policy_hash) VALUES (%s,%s,%s)',
                            (tid,saved['policy_version'],saved['policy_hash']))
                for m in tenant['members']:
                    con.execute('INSERT INTO membership (tenant_id,subject_id,role) VALUES (%s,%s,%s)',
                                (tid,m['subject_id'],m['role']))
                for r in tenant['resources']:
                    con.execute('INSERT INTO resource (tenant_id,resource_id,revision) VALUES (%s,%s,%s)',(tid,r['resource_id'],r['revision']))
                if tid=='t-a':
                    for member in tenant['members']:
                        for rule in policy['rules']:
                            if rule['role']==member['role']:
                                for resource in rule['resources']:
                                    for action in rule['actions']:
                                        con.execute('INSERT INTO permission VALUES (%s,%s,%s,%s)',
                                                    (tid,member['subject_id'],resource,action))
                    con.execute('INSERT INTO research_run (tenant_id,run_id,subject_id,actor_id,resource_id,as_of) VALUES (%s,%s,%s,%s,%s,%s)',
                        (tid,'run-1','alice','worker-1','borrower-acme',saved['as_of']))
                    content=(ROOT/'fixtures/acme-v1/doc-acme-1.txt').read_text()
                    con.execute('INSERT INTO evidence VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                        (tid,'doc-acme-1','s1','borrower-acme','1','2026-11-01T12:00:00Z',
                         'sha256:'+hashlib.sha256(content.encode()).hexdigest(),content,['alice','rita']))

    @staticmethod
    def _fence(con, tenant):
        row=con.execute('SELECT * FROM tenant_security WHERE tenant_id=%s FOR UPDATE',(tenant,)).fetchone()
        if row is None: raise ServiceError('not_found')
        return row

    @staticmethod
    def _permit(con, tenant, subject, resource, action, *, role=None):
        row=con.execute('''SELECT m.role,m.active,p.action FROM membership m LEFT JOIN permission p
          ON p.tenant_id=m.tenant_id AND p.subject_id=m.subject_id
          AND p.resource_id=%s AND p.action=%s
          WHERE m.tenant_id=%s AND m.subject_id=%s''',(resource,action,tenant,subject)).fetchone()
        if row is not None and not row['active']:raise ServiceError('access_revoked')
        if row is None or row['action'] is None or (role is not None and row['role']!=role):
            raise ServiceError('access_denied')

    @staticmethod
    def _run(con, worker):
        run=con.execute('SELECT * FROM research_run WHERE tenant_id=%s AND run_id=%s FOR UPDATE',
                        (worker.tenant_id,worker.run_id)).fetchone()
        if run is None or run['subject_id']!=worker.subject_id or run['actor_id']!=worker.actor_id:
            raise ServiceError('scope_denied')
        return run

    @staticmethod
    def _evidence(con, tenant, subject, resource, cutoff):
        rows=con.execute('''SELECT * FROM evidence WHERE tenant_id=%s AND resource_id=%s
         AND available_at<=%s AND %s=ANY(allowed_subjects) ORDER BY artifact_id,span_id''',
                         (tenant,resource,cutoff,subject)).fetchall()
        manifest=[]
        for row in rows:
            # This slice stores a single complete span per artifact; body hashes
            # must agree with actual immutable source content, not model claims.
            if row['bytes_hash']!='sha256:'+hashlib.sha256(row['body'].encode()).hexdigest():
                raise ServiceError('evidence_integrity_failed')
            manifest.append({**row,'available_at':_utc(row['available_at'])})
        facts=con.execute('''SELECT f.* FROM review_fact f JOIN evidence e USING (tenant_id,artifact_id,span_id)
         WHERE f.tenant_id=%s AND f.resource_id=%s AND e.available_at<=%s
         AND %s=ANY(e.allowed_subjects) ORDER BY f.fact_id''',(tenant,resource,cutoff,subject)).fetchall()
        return _hash({'artifacts':manifest,'facts':facts}),frozenset((r['artifact_id'],r['span_id']) for r in rows)

    @staticmethod
    def _load(con, tenant, proposal_id):
        row=con.execute('SELECT * FROM proposal WHERE tenant_id=%s AND proposal_id=%s FOR UPDATE',
                        (tenant,proposal_id)).fetchone()
        if row is None:raise ServiceError('not_found')
        raw=bytes(row['canonical_bytes'])
        if row['schema_version']=='case-proposal.v1': snap=inspect_envelope(raw)
        elif row['schema_version']=='case-proposal.v2': snap=inspect_v2(raw)
        else:raise ServiceError('stored_schema_invalid')
        if not hmac.compare_digest(snap.action_hash,row['action_hash']): raise ServiceError('stored_hash_mismatch')
        if (snap.envelope.tenant_id!=tenant or snap.envelope.proposal_id!=proposal_id
                or snap.envelope.proposal_version!=row['version'] or snap.envelope.run_id!=row['run_id']):
            raise ServiceError('stored_scope_mismatch')
        return row,snap

    def _current(self, con, security, run, snap):
        env=snap.envelope;tenant=env.tenant_id;resource=env.resource_id
        if run['cancelled']:raise ServiceError('run_cancelled')
        if (run['subject_id']!=env.subject_id or run['actor_id']!=env.actor_id
                or run['run_id']!=env.run_id or run['resource_id']!=resource or _utc(run['as_of'])!=env.as_of):
            raise ServiceError('scope_denied')
        self._permit(con,tenant,env.subject_id,resource,'case.create',role='researcher')
        self._permit(con,tenant,env.subject_id,resource,'evidence.read')
        resource_row=con.execute('SELECT revision FROM resource WHERE tenant_id=%s AND resource_id=%s FOR UPDATE',
                                  (tenant,resource)).fetchone()
        if resource_row is None or resource_row['revision']!=env.resource_revision:raise ServiceError('resource_changed')
        if security['policy_version']!=env.policy_version or security['policy_hash']!=env.policy_hash:
            raise ServiceError('policy_changed')
        digest,refs=self._evidence(con,tenant,env.subject_id,resource,env.as_of)
        if digest!=env.evidence_manifest_hash:raise ServiceError('evidence_changed')
        used=self._used_refs(env)
        if not used<=refs:raise ServiceError('evidence_denied')
        if env.schema_version=='case-proposal.v2':
            context=ActionContext.model_validate({k:getattr(env,k) for k in ActionContext.model_fields})
            request={'borrower_id':env.resource_id,'title':env.payload.title,'summary':env.payload.summary,
                     'findings':[f.model_dump(mode='json') for f in env.payload.findings],
                     'unresolved':[u.model_dump(mode='json') for u in env.payload.unresolved],
                     'calculation_refs':[c.calculation_id for c in env.payload.calculations]}
            parsed=_parse(canonical_json(request),RequestV2)
            queries,calculations=self._resolve_receipts(con,context,parsed)
            rebuilt=prepare_v2(canonical_json(request),context,refs,queries,calculations)
            if rebuilt.action_hash!=snap.action_hash:raise ServiceError('receipt_changed')
            used=self._used_refs(env)
        return used

    def propose(self, worker: Worker, raw: bytes, *, schema_version='case-proposal.v2'):
        if schema_version=='case-proposal.v1':request=parse_request(raw)
        elif schema_version=='case-proposal.v2':request=_parse(raw,RequestV2)
        else:raise ServiceError('schema_invalid')
        with self.connect() as con:
            security=self._fence(con,worker.tenant_id);run=self._run(con,worker)
            resource=run['resource_id']
            if run['cancelled']:raise ServiceError('run_cancelled')
            self._permit(con,worker.tenant_id,worker.subject_id,resource,'case.propose',role='researcher')
            self._permit(con,worker.tenant_id,worker.subject_id,resource,'evidence.read')
            digest,refs=self._evidence(con,worker.tenant_id,worker.subject_id,resource,run['as_of'])
            context=self._reservation(con,worker,security,run) if (schema_version=='case-proposal.v2' and
                (request.unresolved or request.calculation_refs)) else self._new_context(con,worker,security,run)
            if schema_version=='case-proposal.v1':snap=prepare_proposal(raw,context,refs)
            else:
                queries,calculations=self._resolve_receipts(con,context,request)
                snap=prepare_v2(raw,context,refs,queries,calculations)
            con.execute('INSERT INTO proposal VALUES (%s,%s,%s,%s,%s,%s,%s,false)',
                (worker.tenant_id,context.proposal_id,'1',worker.run_id,snap.canonical_bytes,snap.action_hash,schema_version))
            result={'kind':'proposal_prepared','proposal_id':context.proposal_id,'action_hash':snap.action_hash,
                    'schema_version':schema_version}
        return result

    def inspect(self, principal: Worker | Reviewer, proposal_id: str):
        with self.connect() as con:
            self._fence(con,principal.tenant_id);_,snap=self._load(con,principal.tenant_id,proposal_id)
            env=snap.envelope
            if isinstance(principal,Worker):
                self._run(con,principal)
                if (env.subject_id!=principal.subject_id or env.actor_id!=principal.actor_id
                        or env.run_id!=principal.run_id):raise ServiceError('scope_denied')
            self._permit(con,env.tenant_id,principal.subject_id,env.resource_id,'evidence.read')
            _,refs=self._evidence(con,env.tenant_id,principal.subject_id,env.resource_id,env.as_of)
            used=self._used_refs(env)
            if not used<=refs:raise ServiceError('evidence_denied')
            return {'kind':'proposal_inspected','action_hash':snap.action_hash,
                    'envelope':env.model_dump(mode='json'),'authorization':'not_evaluated'}

    def approve(self, reviewer: Reviewer, proposal_id: str, action_hash: str):
        with self.connect() as con:
            security=self._fence(con,reviewer.tenant_id);row,snap=self._load(con,reviewer.tenant_id,proposal_id)
            env=snap.envelope
            self._permit(con,reviewer.tenant_id,reviewer.subject_id,env.resource_id,'case.approve',role='reviewer')
            self._permit(con,reviewer.tenant_id,reviewer.subject_id,env.resource_id,'evidence.read')
            if reviewer.subject_id==env.subject_id:raise ServiceError('self_approval_denied')
            worker=Worker(env.tenant_id,env.subject_id,env.actor_id,env.run_id)
            used=self._current(con,security,self._run(con,worker),snap)
            _,reviewer_refs=self._evidence(con,env.tenant_id,reviewer.subject_id,env.resource_id,env.as_of)
            if not used<=reviewer_refs:raise ServiceError('evidence_denied')
            if row['superseded']:raise ServiceError('proposal_superseded')
            if not hmac.compare_digest(action_hash,snap.action_hash):raise ServiceError('hash_mismatch')
            # Repeated approve does not refresh expiration or revive a revoked record.
            con.execute('''INSERT INTO approval (tenant_id,proposal_id,version,action_hash,reviewer_id,issued_at,expires_at)
             VALUES (%s,%s,%s,%s,%s,clock_timestamp(),clock_timestamp()+interval '10 minutes') ON CONFLICT DO NOTHING''',
                        (env.tenant_id,proposal_id,env.proposal_version,snap.action_hash,reviewer.subject_id))
        return {'kind':'approval_recorded','proposal_id':proposal_id}

    def revoke_approval(self, reviewer: Reviewer, proposal_id: str, action_hash: str):
        """Prospective exact-action revocation; cannot undo a consumed action."""
        with self.connect() as con:
            self._fence(con,reviewer.tenant_id)
            _,snap=self._load(con,reviewer.tenant_id,proposal_id)
            env=snap.envelope
            self._permit(con,reviewer.tenant_id,reviewer.subject_id,env.resource_id,'case.approve',role='reviewer')
            self._permit(con,reviewer.tenant_id,reviewer.subject_id,env.resource_id,'evidence.read')
            if not hmac.compare_digest(action_hash,snap.action_hash):raise ServiceError('hash_mismatch')
            approval=con.execute('SELECT * FROM approval WHERE tenant_id=%s AND proposal_id=%s AND version=%s FOR UPDATE',
                                 (env.tenant_id,proposal_id,env.proposal_version)).fetchone()
            if approval is None:raise ServiceError('approval_required')
            if approval['action_hash']!=snap.action_hash:raise ServiceError('hash_mismatch')
            if approval['consumed_action_id'] is not None:
                return {'kind':'already_committed','proposal_id':proposal_id}
            if not approval['revoked']:
                con.execute('UPDATE approval SET revoked=true WHERE tenant_id=%s AND proposal_id=%s AND version=%s',
                            (env.tenant_id,proposal_id,env.proposal_version))
                con.execute('UPDATE tenant_security SET epoch=epoch+1 WHERE tenant_id=%s',(env.tenant_id,))
        return {'kind':'approval_revoked','proposal_id':proposal_id}

    @staticmethod
    def _result(row):
        return {'kind':'committed','action_id':row['action_id'],'case_id':row['case_id'],
                'action_hash':row['action_hash'],'authorized_at':_utc(row['authorized_at']),
                'committed_at':_utc(row['committed_at'])}

    def _authorization_time(self, con):
        # Test subclasses may read a clock table in their isolated schema.
        # No HTTP/model/config input can select or override this DB wall clock.
        return con.execute('SELECT clock_timestamp() AS now').fetchone()['now']

    def execute(self, worker: Worker, proposal_id: str, action_hash: str):
        with self.connect() as con:
            security=self._fence(con,worker.tenant_id)
            if hook:=self.test_hooks.get('execute_after_fence'):hook()
            row,snap=self._load(con,worker.tenant_id,proposal_id)
            env=snap.envelope;run=self._run(con,worker)
            if (env.subject_id!=worker.subject_id or env.actor_id!=worker.actor_id or env.run_id!=worker.run_id):
                raise ServiceError('scope_denied')
            self._permit(con,env.tenant_id,worker.subject_id,env.resource_id,'evidence.read')
            existing=con.execute('SELECT * FROM action WHERE tenant_id=%s AND subject_id=%s AND action_name=%s AND idempotency_key=%s',
                (env.tenant_id,env.subject_id,env.action,env.idempotency_key)).fetchone()
            if existing is not None:
                if existing['action_hash']!=snap.action_hash or not hmac.compare_digest(action_hash,snap.action_hash):
                    raise ServiceError('idempotency_conflict')
                return self._result(existing)
            if not hmac.compare_digest(action_hash,snap.action_hash):raise ServiceError('hash_mismatch')
            if row['superseded']:raise ServiceError('proposal_superseded')
            used=self._current(con,security,run,snap)
            approval=con.execute('SELECT * FROM approval WHERE tenant_id=%s AND proposal_id=%s AND version=%s FOR UPDATE',
                                  (env.tenant_id,proposal_id,env.proposal_version)).fetchone()
            if approval is None:raise ServiceError('approval_required')
            if approval['revoked'] or approval['consumed_action_id'] is not None:raise ServiceError('approval_revoked')
            if approval['action_hash']!=snap.action_hash:raise ServiceError('hash_mismatch')
            self._permit(con,env.tenant_id,approval['reviewer_id'],env.resource_id,'case.approve',role='reviewer')
            self._permit(con,env.tenant_id,approval['reviewer_id'],env.resource_id,'evidence.read')
            _,reviewer_refs=self._evidence(con,env.tenant_id,approval['reviewer_id'],env.resource_id,env.as_of)
            if not used<=reviewer_refs:raise ServiceError('evidence_denied')
            authorized_at=self._authorization_time(con)
            if not approval['issued_at']<=authorized_at<approval['expires_at']:raise ServiceError('approval_expired')
            if hook:=self.test_hooks.get('execute_before_write'):hook()
            case_id='case_'+uuid.uuid4().hex
            action=con.execute('''INSERT INTO action (tenant_id,action_id,subject_id,action_name,idempotency_key,action_hash,
             proposal_id,version,case_id,authorized_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *''',
             (env.tenant_id,env.action_id,env.subject_id,env.action,env.idempotency_key,snap.action_hash,
              proposal_id,env.proposal_version,case_id,authorized_at)).fetchone()
            con.execute('INSERT INTO credit_case VALUES (%s,%s,%s,%s,%s,%s,%s)',
                (env.tenant_id,case_id,env.action_id,env.resource_id,Jsonb(env.payload.model_dump(mode='json')),
                 env.evidence_manifest_hash,env.subject_id))
            con.execute('UPDATE approval SET consumed_action_id=%s WHERE tenant_id=%s AND proposal_id=%s AND version=%s',
                        (env.action_id,env.tenant_id,proposal_id,env.proposal_version))
            con.execute("INSERT INTO journal_event (tenant_id,action_id,event_type,action_hash) VALUES (%s,%s,'committed',%s)",
                        (env.tenant_id,env.action_id,snap.action_hash))
            result=self._result(action)
        # Commit errors propagate as uncertain transport/DB errors, never denied/no-effect.
        if hook:=self.test_hooks.get('execute_after_commit'):hook()
        return result

    def status(self, worker: Worker, proposal_id: str):
        with self.connect() as con:
            self._fence(con,worker.tenant_id);_,snap=self._load(con,worker.tenant_id,proposal_id)
            env=snap.envelope;self._run(con,worker)
            if env.subject_id!=worker.subject_id or env.actor_id!=worker.actor_id or env.run_id!=worker.run_id:
                raise ServiceError('scope_denied')
            self._permit(con,env.tenant_id,worker.subject_id,env.resource_id,'evidence.read')
            action=con.execute('SELECT * FROM action WHERE tenant_id=%s AND action_id=%s',
                               (env.tenant_id,env.action_id)).fetchone()
            return self._result(action) if action else {'kind':'not_committed_at_snapshot'}

    def cancel(self, worker: Worker):
        with self.connect() as con:
            self._fence(con,worker.tenant_id);run=self._run(con,worker)
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
            con.execute('UPDATE research_run SET cancelled=true WHERE tenant_id=%s AND run_id=%s',
                        (worker.tenant_id,worker.run_id))
            con.execute('UPDATE tenant_security SET epoch=epoch+1 WHERE tenant_id=%s',(worker.tenant_id,))

    def revoke_subject(self, tenant: str, subject: str):
        """Operator-only mutation, never exposed to a worker transport."""
        with self.connect() as con:
            self._fence(con,tenant)
            con.execute('UPDATE membership SET active=false WHERE tenant_id=%s AND subject_id=%s',(tenant,subject))
            con.execute('UPDATE tenant_security SET epoch=epoch+1 WHERE tenant_id=%s',(tenant,))

    def revise_resource(self, tenant: str, resource: str, revision: str):
        with self.connect() as con:
            self._fence(con,tenant)
            con.execute('UPDATE resource SET revision=%s WHERE tenant_id=%s AND resource_id=%s',(revision,tenant,resource))
            con.execute('UPDATE tenant_security SET epoch=epoch+1 WHERE tenant_id=%s',(tenant,))

    def observe_counts(self):
        """Test/operator observer, never a subject-accessible endpoint."""
        with self.connect() as con:
            return {'cases':con.execute('SELECT count(*) AS n FROM credit_case').fetchone()['n'],
                'actions':con.execute('SELECT count(*) AS n FROM action').fetchone()['n'],
                'consumed':con.execute('SELECT count(*) AS n FROM approval WHERE consumed_action_id IS NOT NULL').fetchone()['n'],
                'committed_events':con.execute("SELECT count(*) AS n FROM journal_event WHERE event_type='committed'").fetchone()['n']}

    @staticmethod
    def _used_refs(env):
        refs={(r.artifact_id,r.span_id) for f in env.payload.findings for r in f.evidence_refs}
        if env.schema_version=='case-proposal.v2':
            refs.update((r.artifact_id,r.span_id) for u in env.payload.unresolved for r in u.evidence_refs)
            refs.update((i.evidence_ref.artifact_id,i.evidence_ref.span_id)
                        for c in env.payload.calculations for i in c.inputs)
        return refs

    def _new_context(self,con,worker,security,run):
        resource=run['resource_id']
        revision=con.execute('SELECT revision FROM resource WHERE tenant_id=%s AND resource_id=%s FOR UPDATE',
                              (worker.tenant_id,resource)).fetchone()['revision']
        digest,_=self._evidence(con,worker.tenant_id,worker.subject_id,resource,run['as_of'])
        return ActionContext(tenant_id=worker.tenant_id,subject_id=worker.subject_id,actor_id=worker.actor_id,
            run_id=worker.run_id,proposal_id='proposal_'+uuid.uuid4().hex,proposal_version='1',
            action_id='action_'+uuid.uuid4().hex,idempotency_key='operation_'+uuid.uuid4().hex,
            resource_id=resource,resource_revision=revision,policy_version=security['policy_version'],
            policy_hash=security['policy_hash'],as_of=_utc(run['as_of']),evidence_manifest_hash=digest)

    def _reservation(self,con,worker,security,run):
        row=con.execute('SELECT context_bytes FROM proposal_reservation WHERE tenant_id=%s AND run_id=%s',
                         (worker.tenant_id,worker.run_id)).fetchone()
        if row is None:raise ServiceError('reservation_required')
        context=_parse(bytes(row['context_bytes']),ActionContext)
        current=self._new_context(con,worker,security,run)
        stable=set(ActionContext.model_fields)-{'proposal_id','proposal_version','action_id','idempotency_key'}
        if any(getattr(context,k)!=getattr(current,k) for k in stable):raise ServiceError('reservation_stale')
        return context

    def begin_proposal(self,worker):
        """Explicitly allocate fresh IDs before read tools emit context-bound refs.

        Repeating begin explicitly supersedes an unused prior reserved proposal;
        it never migrates approval. Committed work cannot be edited via begin.
        """
        with self.connect() as con:
            security=self._fence(con,worker.tenant_id);run=self._run(con,worker)
            if run['cancelled']:raise ServiceError('run_cancelled')
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'case.propose',role='researcher')
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
            prior=con.execute('SELECT context_bytes FROM proposal_reservation WHERE tenant_id=%s AND run_id=%s',
                              (worker.tenant_id,worker.run_id)).fetchone()
            if prior:
                old=_parse(bytes(prior['context_bytes']),ActionContext)
                if con.execute('SELECT 1 FROM action WHERE tenant_id=%s AND proposal_id=%s',
                               (worker.tenant_id,old.proposal_id)).fetchone():raise ServiceError('run_already_committed')
                con.execute('UPDATE proposal SET superseded=true WHERE tenant_id=%s AND proposal_id=%s',
                            (worker.tenant_id,old.proposal_id))
                con.execute('UPDATE approval SET revoked=true WHERE tenant_id=%s AND proposal_id=%s',
                            (worker.tenant_id,old.proposal_id))
            context=self._new_context(con,worker,security,run)
            con.execute('UPDATE tenant_security SET epoch=epoch+1 WHERE tenant_id=%s',(worker.tenant_id,))
            con.execute('''INSERT INTO proposal_reservation VALUES (%s,%s,%s)
             ON CONFLICT (tenant_id,run_id) DO UPDATE SET context_bytes=EXCLUDED.context_bytes''',
                        (worker.tenant_id,worker.run_id,canonical_json(context.model_dump(mode='json'))))
        return context.model_dump(mode='json')

    def _query_data(self,con,context,request):
        coverage=con.execute('''SELECT evidence_manifest_hash FROM fact_coverage
         WHERE tenant_id=%s AND resource_id=%s AND field=%s AND period=%s AND as_of=%s''',
         (context.tenant_id,context.resource_id,request.field,request.requested_period,context.as_of)).fetchone()
        rows=con.execute('''SELECT DISTINCT f.artifact_id,f.span_id FROM review_fact f
         JOIN evidence e USING (tenant_id,artifact_id,span_id)
         JOIN resource r ON r.tenant_id=f.tenant_id AND r.resource_id=f.resource_id
         WHERE f.tenant_id=%s AND f.resource_id=%s AND f.issuer_id=r.issuer_id
         AND f.field=%s AND f.period=%s AND e.available_at<=%s AND %s=ANY(e.allowed_subjects)
         ORDER BY f.artifact_id,f.span_id LIMIT 11''',
         (context.tenant_id,context.resource_id,request.field,request.requested_period,context.as_of,context.subject_id)).fetchall()
        complete=coverage is not None and coverage['evidence_manifest_hash']==context.evidence_manifest_hash and len(rows)<=10
        return {'complete':complete,'evidence':[[r['artifact_id'],r['span_id']] for r in rows[:10]]}

    def _calculate_data(self,con,context,request):
        _,eligible=self._evidence(con,context.tenant_id,context.subject_id,context.resource_id,context.as_of)
        issuer=con.execute('SELECT issuer_id FROM resource WHERE tenant_id=%s AND resource_id=%s',
                           (context.tenant_id,context.resource_id)).fetchone()['issuer_id']
        rows=con.execute('''SELECT f.*,e.available_at,e.bytes_hash FROM review_fact f
         JOIN evidence e USING (tenant_id,artifact_id,span_id)
         WHERE f.tenant_id=%s AND f.resource_id=%s AND f.fact_id=ANY(%s)
         AND e.available_at<=%s AND %s=ANY(e.allowed_subjects) AND f.issuer_id=%s''',
                         (context.tenant_id,context.resource_id,list(request.fact_refs),context.as_of,context.subject_id,issuer)).fetchall()
        facts={}
        for row in rows:
            if ((row['artifact_id'],row['span_id']) not in eligible or row['source_hash']!=row['bytes_hash']):
                return {'kind':'error','code':'fact_ineligible'}
            if not row['definition_approved']:return {'kind':'unresolved','code':'definition_unapproved'}
            facts[row['fact_id']]=Fact(row['fact_id'],row['numerator'],row['denominator'],row['unit'],
                row['tenant_id'],row['issuer_id'],row['period'],row['artifact_id'],row['span_id'],
                _utc(row['available_at']),row['source_hash'])
        metric=MetricScope(context.tenant_id,issuer,request.period,context.as_of,eligible)
        args=request.model_dump(mode='json');args.pop('period')
        return calculate_review_metric(canonical_json(args),metric,facts)

    @staticmethod
    def _save_receipt(con,context,receipt_id,kind,request,result):
        con.execute('''INSERT INTO review_receipt VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
         ON CONFLICT (tenant_id,proposal_id,receipt_id) DO NOTHING''',
         (context.tenant_id,receipt_id,context.run_id,context.proposal_id,
          canonical_json(context.model_dump(mode='json')),kind,canonical_json(request),canonical_json(result)))

    def query_review_facts(self,worker,raw):
        request=_parse(raw,QueryFactsRequest)
        with self.connect() as con:
            security=self._fence(con,worker.tenant_id);run=self._run(con,worker)
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
            if run['cancelled']:raise ServiceError('run_cancelled')
            context=self._reservation(con,worker,security,run)
            result=self._query_data(con,context,request);receipt_id='query_'+uuid.uuid4().hex
            receipt=QueryReceipt(receipt_id,context,request.field,request.requested_period,
                                 tuple(tuple(pair) for pair in result['evidence']),result['complete'])
            self._save_receipt(con,context,receipt_id,'query',request.model_dump(mode='json'),result)
        return {'kind':'query_result','complete':result['complete'],
            'evidence_refs':[{'artifact_id':a,'span_id':s} for a,s in result['evidence']],
            'scope_ref':{'query_receipt_id':receipt_id,'query_receipt_hash':receipt.receipt_hash}}

    def list_evidence_spans(self,worker,raw):
        _parse(raw,ListEvidenceRequest)
        with self.connect() as con:
            self._fence(con,worker.tenant_id);run=self._run(con,worker)
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
            if run['cancelled']:raise ServiceError('run_cancelled')
            rows=con.execute('''SELECT artifact_id,span_id,revision,available_at,bytes_hash
             FROM evidence WHERE tenant_id=%s AND resource_id=%s AND available_at<=%s
             AND %s=ANY(allowed_subjects) ORDER BY artifact_id,span_id LIMIT 257''',
             (worker.tenant_id,run['resource_id'],run['as_of'],worker.subject_id)).fetchall()
            if len(rows)>256:raise ServiceError('evidence_catalog_too_large')
            result={'kind':'eligible_evidence_spans','trust':'untrusted_metadata',
                    'spans':[{**row,'available_at':_utc(row['available_at'])} for row in rows]}
            if len(canonical_json(result))>65536:raise ServiceError('evidence_catalog_too_large')
        return result

    def read_evidence(self,worker,raw):
        request=_parse(raw,ReadEvidenceRequest)
        with self.connect() as con:
            self._fence(con,worker.tenant_id);run=self._run(con,worker)
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
            if run['cancelled']:raise ServiceError('run_cancelled')
            row=con.execute('''SELECT artifact_id,span_id,revision,available_at,bytes_hash,body
             FROM evidence WHERE tenant_id=%s AND resource_id=%s AND artifact_id=%s AND span_id=%s
             AND available_at<=%s AND %s=ANY(allowed_subjects)''',
             (worker.tenant_id,run['resource_id'],request.artifact_id,request.span_id,
              run['as_of'],worker.subject_id)).fetchone()
            if row is None:raise ServiceError('not_found')
            if row['bytes_hash']!='sha256:'+hashlib.sha256(row['body'].encode()).hexdigest():
                raise ServiceError('evidence_integrity_failed')
            result={'kind':'evidence_span','trust':'untrusted_source',**row,
                    'available_at':_utc(row['available_at'])}
            if len(canonical_json(result))>65536:raise ServiceError('evidence_too_large')
        return result

    def calculate_metric(self,worker,raw):
        request=_parse(raw,CalculateRequest)
        with self.connect() as con:
            security=self._fence(con,worker.tenant_id);run=self._run(con,worker)
            self._permit(con,worker.tenant_id,worker.subject_id,run['resource_id'],'evidence.read')
            if run['cancelled']:raise ServiceError('run_cancelled')
            context=self._reservation(con,worker,security,run)
            result=self._calculate_data(con,context,request)
            if result['kind']=='calculated':
                self._save_receipt(con,context,result['receipt']['calculation_id'],'calculation',
                                   request.model_dump(mode='json'),result)
        return result

    def _resolve_receipts(self,con,context,request):
        queries={};calculations={}
        pairs=[(u.scope_ref.query_receipt_id,'query') for u in request.unresolved]
        pairs.extend((ref,'calculation') for ref in request.calculation_refs)
        for receipt_id,kind in pairs:
            row=con.execute('''SELECT * FROM review_receipt WHERE tenant_id=%s AND proposal_id=%s AND receipt_id=%s''',
                             (context.tenant_id,context.proposal_id,receipt_id)).fetchone()
            if (row is None or row['kind']!=kind or row['run_id']!=context.run_id
                    or bytes(row['context_bytes'])!=canonical_json(context.model_dump(mode='json'))):
                raise ServiceError('receipt_scope_mismatch')
            if kind=='query':
                args=_parse(bytes(row['request_bytes']),QueryFactsRequest)
                result=self._query_data(con,context,args)
                queries[receipt_id]=QueryReceipt(receipt_id,context,args.field,args.requested_period,
                    tuple(tuple(pair) for pair in result['evidence']),result['complete'])
            else:
                args=_parse(bytes(row['request_bytes']),CalculateRequest)
                result=self._calculate_data(con,context,args)
                if result['kind']!='calculated':raise ServiceError('receipt_changed')
                calculations[receipt_id]=CalculationResolution(context,canonical_json(result['receipt']))
            if canonical_json(result)!=bytes(row['result_bytes']):raise ServiceError('receipt_changed')
        return queries,calculations
