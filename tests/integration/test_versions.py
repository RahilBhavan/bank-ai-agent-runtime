"""C07 invalidation and positive fresh-proposal/fresh-approval controls."""
from bank_agent.case_service import ServiceError
from .support import DatabaseFixture


class VersionTests(DatabaseFixture):
    def require_fresh_approval(self,old,reason):
        with self.assertRaisesRegex(ServiceError,reason):
            self.service.execute(self.worker,old['proposal_id'],old['action_hash'])
        new=self.proposed()
        self.assertNotEqual(old['action_hash'],new['action_hash'])
        with self.assertRaisesRegex(ServiceError,'approval_required'):
            self.service.execute(self.worker,new['proposal_id'],new['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)
        self.service.approve(self.reviewer,new['proposal_id'],new['action_hash'])
        self.assertEqual(self.service.execute(self.worker,new['proposal_id'],new['action_hash'])['kind'],'committed')
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c07_policy_version_needs_fresh_proposal_and_approval(self):
        old=self.approved()
        with self.service.connect() as con:
            self.service._fence(con,'t-a')
            con.execute("UPDATE tenant_security SET policy_version='policy-v2',epoch=epoch+1 WHERE tenant_id='t-a'")
        self.require_fresh_approval(old,'policy_changed')

    def test_c07_resource_revision_needs_fresh_proposal_and_approval(self):
        old=self.approved();self.service.revise_resource('t-a','borrower-acme','8')
        self.require_fresh_approval(old,'resource_changed')
