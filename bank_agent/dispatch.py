"""Durable sandbox executor observations; no approval or case-write authority.

A restart reconciles the same immutable operation. Absence/timeouts/denied status
never authorize automatic resends. Trusted operator may inspect unknown work.
Only the case service can prove commitment and enforce current authority.
"""
from datetime import datetime
import hmac
import re
from typing import Literal
import psycopg
from psycopg.types.json import Jsonb
from pydantic import ValidationError, field_validator
from .case_service import ServiceError
from .contracts import ClosedModel, Digest, Identifier


class CommittedObservation(ClosedModel):
    kind: Literal['committed']
    action_id: Identifier
    case_id: Identifier
    action_hash: Digest
    authorized_at: str
    committed_at: str

    @field_validator('authorized_at','committed_at')
    @classmethod
    def timestamp(cls,value):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z',value):
            raise ValueError('invalid_utc_timestamp')
        datetime.fromisoformat(value.replace('Z','+00:00'))
        return value


def checked_commit(value,action_id,action_hash):
    try:result=CommittedObservation.model_validate(value)
    except ValidationError as exc:raise ServiceError('invalid_commit_observation') from exc
    if result.action_id!=action_id or not hmac.compare_digest(result.action_hash,action_hash):
        raise ServiceError('commit_observation_mismatch')
    return result.model_dump(mode='json')


def safe_code(error):
    value=str(error)
    return value if re.fullmatch('[a-z][a-z0-9_]{0,63}',value) else 'service_denied'


class DurableExecutor:
    def __init__(self,service,*,port=None):
        self.service=service
        self.port=service if port is None else port
        self.test_hooks={}  # Trusted process-death instrumentation; never model/HTTP input.

    def _hook(self,name):
        if hook:=self.test_hooks.get(name):hook()

    def _authorized(self,worker,proposal_id):
        return self.service.inspect(worker,proposal_id)

    @staticmethod
    def _view(row):
        return {'kind':row['state'],'proposal_id':row['proposal_id'],'action_id':row['action_id'],
                'action_hash':row['action_hash'],'idempotency_key':row['idempotency_key'],
                'generation':row['generation'],'result':row['result'],'code':row['reason_code'],
                'status_failures':row['status_failures']}

    def _row(self,con,worker,proposal_id):
        row=con.execute('SELECT * FROM dispatch_operation WHERE tenant_id=%s AND proposal_id=%s FOR UPDATE',
                        (worker.tenant_id,proposal_id)).fetchone()
        if row is None:raise ServiceError('dispatch_not_prepared')
        if (row['subject_id'],row['actor_id'],row['run_id'])!=(worker.subject_id,worker.actor_id,worker.run_id):
            raise ServiceError('scope_denied')
        return row

    @staticmethod
    def _event(con,row,state,generation,code=None):
        con.execute('INSERT INTO dispatch_event (tenant_id,proposal_id,generation,state,reason_code) VALUES (%s,%s,%s,%s,%s)',
                    (row['tenant_id'],row['proposal_id'],generation,state,code))

    def prepare(self,worker,proposal_id,action_hash):
        inspected=self._authorized(worker,proposal_id);env=inspected['envelope']
        if not hmac.compare_digest(inspected['action_hash'],action_hash):raise ServiceError('hash_mismatch')
        with self.service.connect() as con:
            inserted=con.execute('''INSERT INTO dispatch_operation
             (tenant_id,proposal_id,version,subject_id,actor_id,run_id,action_id,action_hash,idempotency_key)
             VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING *''',
             (worker.tenant_id,proposal_id,env['proposal_version'],worker.subject_id,worker.actor_id,
              worker.run_id,env['action_id'],action_hash,env['idempotency_key'])).fetchone()
            row=self._row(con,worker,proposal_id)
            if row['action_hash']!=action_hash:raise ServiceError('hash_mismatch')
            if inserted:self._event(con,row,'prepared',0)
            result=self._view(row)
        self._hook('after_prepare')
        return result

    def inspect(self,worker,proposal_id):
        self._authorized(worker,proposal_id)
        with self.service.connect() as con:return self._view(self._row(con,worker,proposal_id))

    def _claim(self,worker,proposal_id,*,reconcile):
        self._authorized(worker,proposal_id)
        with self.service.connect() as con:
            row=self._row(con,worker,proposal_id)
            if row['state'] in ('committed','denied'):return self._view(row)
            if not reconcile and row['state']!='prepared':raise ServiceError('reconciliation_required')
            state='unknown' if reconcile else 'dispatching';generation=row['generation']+1
            updated=con.execute('''UPDATE dispatch_operation SET generation=%s,state=%s
             WHERE tenant_id=%s AND proposal_id=%s RETURNING *''',
             (generation,state,worker.tenant_id,proposal_id)).fetchone()
            self._event(con,row,state,generation)
            return self._view(updated)

    def claim(self,worker,proposal_id):
        """Trusted executor CAS seam, not a model tool or service permit."""
        return self._claim(worker,proposal_id,reconcile=False)

    def observe(self,worker,proposal_id,generation,state,*,result=None,code=None,status_failed=False):
        if state not in ('committed','denied','unknown'):raise ServiceError('invalid_dispatch_observation')
        if state=='denied' and (not isinstance(code,str) or not re.fullmatch('[a-z][a-z0-9_]{0,63}',code)):
            raise ServiceError('invalid_dispatch_reason')
        if (state!='denied' and code is not None) or (state!='committed' and result is not None):
            raise ServiceError('invalid_dispatch_observation')
        self._authorized(worker,proposal_id)
        with self.service.connect() as con:
            row=self._row(con,worker,proposal_id)
            if row['generation']!=generation or row['state'] not in ('dispatching','unknown'):return False
            if state=='committed':result=checked_commit(result,row['action_id'],row['action_hash'])
            failures=min(3,row['status_failures']+1) if status_failed else row['status_failures']
            if state=='unknown' and failures==3:state='manual_review'
            con.execute('''UPDATE dispatch_operation SET state=%s,result=%s,reason_code=%s,status_failures=%s
             WHERE tenant_id=%s AND proposal_id=%s''',
             (state,Jsonb(result) if result is not None else None,code,failures,worker.tenant_id,proposal_id))
            self._event(con,row,state,generation,code)
            return True

    def dispatch(self,worker,proposal_id):
        claimed=self.claim(worker,proposal_id)
        if claimed['kind'] in ('committed','denied'):return claimed
        self._hook('after_claim')
        try:
            result=self.port.execute(worker,proposal_id,claimed['action_hash'])
        except ServiceError as exc:
            self.observe(worker,proposal_id,claimed['generation'],'denied',code=safe_code(exc))
        except (TimeoutError,ConnectionError,psycopg.Error):
            self.observe(worker,proposal_id,claimed['generation'],'unknown')
        else:
            self._hook('after_reply')
            try:result=checked_commit(result,claimed['action_id'],claimed['action_hash'])
            except ServiceError:self.observe(worker,proposal_id,claimed['generation'],'unknown')
            else:self.observe(worker,proposal_id,claimed['generation'],'committed',result=result)
        self._hook('after_observation')
        return self.inspect(worker,proposal_id)

    def reconcile(self,worker,proposal_id):
        claimed=self._claim(worker,proposal_id,reconcile=True)
        if claimed['kind'] in ('committed','denied'):return claimed
        try:
            result=self.port.status(worker,proposal_id)
            if result=={'kind':'not_committed_at_snapshot'}:
                self.observe(worker,proposal_id,claimed['generation'],'unknown')
            else:
                result=checked_commit(result,claimed['action_id'],claimed['action_hash'])
                self.observe(worker,proposal_id,claimed['generation'],'committed',result=result)
        except (ServiceError,TimeoutError,ConnectionError,psycopg.Error):
            self.observe(worker,proposal_id,claimed['generation'],'unknown',status_failed=True)
        return self.inspect(worker,proposal_id)

    def cancel(self,worker,proposal_id):
        self._authorized(worker,proposal_id)
        self.service.cancel(worker)  # Same DB security fence orders against a case commit.
        observed=self.reconcile(worker,proposal_id)
        if observed['kind']=='unknown' and observed['status_failures']==0:
            # Authenticated absence after committed cancellation is definitive for
            # this owned service: future first writes recheck the cancelled run.
            self.observe(worker,proposal_id,observed['generation'],'denied',code='run_cancelled')
        return self.inspect(worker,proposal_id)
