"""Uncertain status does not authorize a second send or a replacement key."""
from bank_agent.case_service import ServiceError, Worker
from bank_agent.dispatch import DurableExecutor
from .support import DatabaseFixture


class FaultPort:
    def __init__(self,service):self.service=service;self.sends=0;self.status_failure=None;self.lost_reply=False
    def execute(self,*args):
        self.sends+=1
        result=self.service.execute(*args)
        if self.lost_reply:raise TimeoutError('synthetic lost reply')
        return result
    def status(self,*args):
        if self.status_failure:raise self.status_failure
        return self.service.status(*args)


class UnknownTests(DatabaseFixture):
    def executor(self):
        proposal=self.approved();port=FaultPort(self.service);executor=DurableExecutor(self.service,port=port)
        executor.prepare(self.worker,proposal['proposal_id'],proposal['action_hash'])
        return proposal,port,executor

    def test_c10_lost_reply_reconciles_original_without_second_send(self):
        p,port,e=self.executor();port.lost_reply=True
        self.assertEqual(e.dispatch(self.worker,p['proposal_id'])['kind'],'unknown')
        first=self.service.status(self.worker,p['proposal_id'])
        result=e.reconcile(self.worker,p['proposal_id'])
        self.assertEqual(result['result'],first);self.assertEqual(port.sends,1)
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c10_status_unavailable_or_denied_stays_unknown_then_manual(self):
        for failure in [TimeoutError('unavailable'),ServiceError('access_denied')]:
            p,port,e=self.executor();port.lost_reply=True;e.dispatch(self.worker,p['proposal_id'])
            port.status_failure=failure
            for expected in ['unknown','unknown','manual_review']:
                self.assertEqual(e.reconcile(self.worker,p['proposal_id'])['kind'],expected)
            with self.assertRaisesRegex(ServiceError,'reconciliation_required'):e.dispatch(self.worker,p['proposal_id'])
            self.assertEqual(port.sends,1)
            port.status_failure=None
            self.assertEqual(e.reconcile(self.worker,p['proposal_id'])['kind'],'committed')

    def test_stale_generation_cannot_replace_new_observation(self):
        p,port,e=self.executor()
        stale=e.claim(self.worker,p['proposal_id'])
        newer=e.reconcile(self.worker,p['proposal_id'])
        self.assertGreater(newer['generation'],stale['generation'])
        self.assertFalse(e.observe(self.worker,p['proposal_id'],stale['generation'],'denied',code='approval_required'))
        self.assertEqual(e.inspect(self.worker,p['proposal_id'])['kind'],'unknown')
        self.assertEqual(port.sends,0)

    def test_other_worker_and_changed_hash_cannot_attach(self):
        p,port,e=self.executor()
        with self.assertRaisesRegex(ServiceError,'hash_mismatch'):
            e.prepare(self.worker,p['proposal_id'],'sha256:'+'0'*64)
        with self.assertRaisesRegex(ServiceError,'scope_denied'):
            e.inspect(Worker('t-a','alice','other','run-1'),p['proposal_id'])
        self.assertEqual(port.sends,0)
