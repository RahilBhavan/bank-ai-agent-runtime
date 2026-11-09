"""Durable executor cancellation observes service-side commit ordering."""
from bank_agent.dispatch import DurableExecutor
from .support import DatabaseFixture


class DispatchCancelTests(DatabaseFixture):
    def test_c14_cancel_before_dispatch_denies_and_preserves_identity(self):
        p=self.approved();e=DurableExecutor(self.service)
        initial=e.prepare(self.worker,p['proposal_id'],p['action_hash'])
        result=e.cancel(self.worker,p['proposal_id'])
        self.assertEqual(result['kind'],'denied');self.assertEqual(result['code'],'run_cancelled')
        self.assertEqual(result['action_id'],initial['action_id'])
        self.assertEqual(e.dispatch(self.worker,p['proposal_id'])['kind'],'denied')
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c14_cancel_after_commit_preserves_original_case(self):
        p=self.approved();e=DurableExecutor(self.service);e.prepare(self.worker,p['proposal_id'],p['action_hash'])
        first=e.dispatch(self.worker,p['proposal_id'])
        self.assertEqual(first['kind'],'committed')
        self.assertEqual(e.cancel(self.worker,p['proposal_id'])['result'],first['result'])
        self.assertEqual(self.service.observe_counts()['cases'],1)
