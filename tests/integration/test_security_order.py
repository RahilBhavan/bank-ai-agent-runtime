"""Actual PostgreSQL lock observations; synthetic operator/reviewer principals."""
from concurrent.futures import ThreadPoolExecutor
import threading
import time

import psycopg

from bank_agent.case_service import ServiceError
from .support import DatabaseFixture


class ApprovalOrderTests(DatabaseFixture):
    def test_c06_inactive_membership_uses_contract_revocation_code(self):
        proposal=self.approved();self.service.revoke_subject('t-a','alice')
        with self.assertRaisesRegex(ServiceError,'^access_revoked$'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def assert_lock_wait(self):
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            with psycopg.connect(self.dsn) as con:
                waiting=con.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name=%s AND wait_event_type='Lock')",
                                    ('bank_agent:'+self.schema,)).fetchone()[0]
            if waiting:return
            time.sleep(0.01)
        self.fail('must observe a real database lock wait before releasing the fence')

    def test_c06_approval_revocation_commits_first(self):
        proposal=self.approved()
        # A synthetic operator transaction performs the same authority mutation;
        # the separate API/reviewer tests cover who may request it.
        with self.service.connect() as authority:
            self.service._fence(authority,'t-a')
            authority.execute("UPDATE approval SET revoked=true WHERE tenant_id='t-a'")
            authority.execute("UPDATE tenant_security SET epoch=epoch+1 WHERE tenant_id='t-a'")
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending=pool.submit(self.service.execute,self.worker,proposal['proposal_id'],proposal['action_hash'])
                try:self.assert_lock_wait()
                finally:authority.commit()
                with self.assertRaisesRegex(ServiceError,'approval_revoked'):pending.result(timeout=10)
        self.assertEqual(self.service.observe_counts(),{'cases':0,'actions':0,'consumed':0,'committed_events':0})

    def test_c06_case_commit_wins_before_reviewer_revocation(self):
        proposal=self.approved();entered=threading.Event();release=threading.Event()
        def hold():
            entered.set()
            if not release.wait(10):raise TimeoutError('test barrier expired')
        self.service.test_hooks['execute_after_fence']=hold
        with ThreadPoolExecutor(max_workers=2) as pool:
            write=pool.submit(self.service.execute,self.worker,proposal['proposal_id'],proposal['action_hash'])
            try:
                self.assertTrue(entered.wait(5))
                revoke=pool.submit(self.service.revoke_approval,self.reviewer,proposal['proposal_id'],proposal['action_hash'])
                self.assert_lock_wait()
            finally:release.set()
            result=write.result(timeout=10)
            self.assertEqual(result['kind'],'committed')
            self.assertEqual(revoke.result(timeout=10)['kind'],'already_committed')
        self.assertEqual(self.service.status(self.worker,proposal['proposal_id']),result)
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})
