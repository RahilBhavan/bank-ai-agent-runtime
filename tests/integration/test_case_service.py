"""Real PostgreSQL only. Absence of a DSN is pending, never a passing AC."""
import json
import os
from pathlib import Path
import unittest
import uuid

from bank_agent.case_service import CaseService, Worker, Reviewer, ServiceError


@unittest.skipUnless(os.environ.get('BANK_AGENT_TEST_DSN'), 'requires owned real PostgreSQL via gated runner')
class CaseServiceTests(unittest.TestCase):
    def setUp(self):
        import psycopg
        self.dsn = os.environ['BANK_AGENT_TEST_DSN']
        self.schema = 'test_' + uuid.uuid4().hex
        with psycopg.connect(self.dsn, autocommit=True) as con:
            con.execute('CREATE SCHEMA ' + self.schema)
        self.service = CaseService(self.dsn, schema=self.schema)
        self.service.migrate()
        self.service.seed_fixture()
        self.worker = Worker('t-a','alice','worker-1','run-1')
        self.reviewer = Reviewer('t-a','rita')

    def tearDown(self):
        import psycopg
        with psycopg.connect(self.dsn, autocommit=True) as con:
            con.execute('DROP SCHEMA ' + self.schema + ' CASCADE')

    def request(self):
        value = json.loads(Path('fixtures/acme-v1/proposal.json').read_bytes())['payload']
        return json.dumps({'borrower_id':'borrower-acme', **value,
                           'unresolved':[], 'calculation_refs':[]}).encode()

    def proposed(self):
        return self.service.propose(self.worker, self.request())

    def approved(self):
        proposal = self.proposed()
        self.service.approve(self.reviewer, proposal['proposal_id'], proposal['action_hash'])
        return proposal

    def test_c01_deterministic_commit_and_lookup(self):
        proposal = self.approved()
        result = self.service.execute(self.worker, proposal['proposal_id'], proposal['action_hash'])
        self.assertEqual(result['kind'],'committed')
        self.assertEqual(self.service.status(self.worker, proposal['proposal_id']), result)
        self.assertEqual(self.service.observe_counts(), {'cases':1,'actions':1,'consumed':1,'committed_events':1})

    def test_c03_changed_hash_rejected(self):
        proposal = self.approved()
        with self.assertRaisesRegex(ServiceError,'hash_mismatch'):
            self.service.execute(self.worker,proposal['proposal_id'],'sha256:'+'0'*64)
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c04_approval_role_and_worker_scope(self):
        proposal=self.proposed()
        with self.assertRaisesRegex(ServiceError,'access_denied'):
            self.service.approve(Reviewer('t-a','alice'),proposal['proposal_id'],proposal['action_hash'])
        self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        with self.assertRaisesRegex(ServiceError,'scope_denied'):
            self.service.execute(Worker('t-a','alice','other-worker','run-1'),proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c05_expired_at_final_database_check(self):
        proposal=self.approved()
        with self.service.connect() as con:
            con.execute("UPDATE approval SET expires_at=clock_timestamp() WHERE tenant_id='t-a'")
        with self.assertRaisesRegex(ServiceError,'approval_expired'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c06_revocation_before_execution(self):
        proposal=self.approved()
        self.service.revoke_subject('t-a','alice')
        with self.assertRaisesRegex(ServiceError,'access_denied'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c07_resource_revision_change(self):
        proposal=self.approved()
        self.service.revise_resource('t-a','borrower-acme','8')
        with self.assertRaisesRegex(ServiceError,'resource_changed'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c08_same_operation_retry_returns_prior_commit(self):
        proposal=self.approved()
        first=self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        second=self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(first,second)
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c12_foreign_tenant_no_status_content(self):
        proposal=self.approved()
        with self.assertRaisesRegex(ServiceError,'not_found'):
            self.service.status(Worker('t-b','bob','worker-b','run-b'),proposal['proposal_id'])

    def test_c14_cancel_before_commit(self):
        proposal=self.approved()
        self.service.cancel(self.worker)
        with self.assertRaisesRegex(ServiceError,'run_cancelled'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_http_research_approval_execute_and_auth_boundaries(self):
        import hashlib
        import threading
        import urllib.request
        import urllib.error
        from bank_agent.service_auth import SyntheticTokenVerifier
        from bank_agent.service_api import create_server
        worker_token='w'*40;reviewer_token='r'*40
        verifier=SyntheticTokenVerifier({hashlib.sha256(worker_token.encode()).hexdigest():self.worker,
            hashlib.sha256(reviewer_token.encode()).hexdigest():self.reviewer},sandbox=True)
        server=create_server(self.service,verifier)
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.05});thread.start()
        def request(method,path,token,body=None,**headers):
            raw=body if isinstance(body,bytes) else (json.dumps(body).encode() if body is not None else None)
            req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+path,data=raw,method=method,
                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json',**headers})
            try:
                with urllib.request.urlopen(req,timeout=5) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as exc:return exc.code,json.load(exc)
        try:
            code,proposal=request('POST','/v1/proposals',worker_token,self.request())
            self.assertEqual(code,200)
            path='/v1/proposals/'+proposal['proposal_id']
            code,inspected=request('GET',path,reviewer_token)
            self.assertEqual(code,200);self.assertEqual(inspected['action_hash'],proposal['action_hash'])
            body={'action_hash':proposal['action_hash']}
            code,denied=request('POST',path+'/approve',worker_token,body,**{'X-Role':'reviewer'})
            self.assertEqual(code,403);self.assertEqual(denied['code'],'credential_scope_denied')
            self.assertEqual(request('POST',path+'/approve',reviewer_token,body)[0],200)
            code,result=request('POST',path+'/execute',worker_token,body)
            self.assertEqual(code,200);self.assertEqual(result['kind'],'committed')
            self.assertEqual(request('GET',path+'/status',worker_token)[1],result)
            self.assertEqual(self.service.observe_counts()['cases'],1)
        finally:
            server.shutdown();server.server_close();thread.join(2)
        self.assertFalse(thread.is_alive())

    def test_c08_twenty_concurrent_deliveries_commit_once(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        proposal=self.approved();barrier=threading.Barrier(20)
        def deliver(_):
            barrier.wait(timeout=10)
            return self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        with ThreadPoolExecutor(max_workers=20) as pool: results=list(pool.map(deliver,range(20)))
        self.assertEqual(len({r['case_id'] for r in results}),1)
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})

    def test_c06_both_real_fence_orderings(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        import time
        proposal=self.approved()
        # Revocation owns the real row lock first; observer confirms worker waits.
        with self.service.connect() as authority:
            authority.execute("SELECT * FROM tenant_security WHERE tenant_id='t-a' FOR UPDATE")
            authority.execute("UPDATE membership SET active=false WHERE tenant_id='t-a' AND subject_id='alice'")
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(self.service.execute,self.worker,proposal['proposal_id'],proposal['action_hash'])
                blocked=False
                for _ in range(100):
                    import psycopg
                    with psycopg.connect(self.dsn) as observer:
                        blocked=observer.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name=%s AND wait_event_type='Lock')",('bank_agent:'+self.schema,)).fetchone()[0]
                    if blocked:break
                    time.sleep(0.01)
                self.assertTrue(blocked,'must observe the real database lock wait')
                authority.commit()
                with self.assertRaisesRegex(ServiceError,'access_denied'):future.result(timeout=10)
        self.assertEqual(self.service.observe_counts()['cases'],0)
        with self.service.connect() as con:
            con.execute("SELECT * FROM tenant_security WHERE tenant_id='t-a' FOR UPDATE")
            con.execute("UPDATE membership SET active=true WHERE tenant_id='t-a' AND subject_id='alice'")
        entered=threading.Event();release=threading.Event()
        self.service.test_hooks['execute_after_fence']=lambda: (entered.set(),release.wait(10))
        with ThreadPoolExecutor(max_workers=2) as pool:
            write=pool.submit(self.service.execute,self.worker,proposal['proposal_id'],proposal['action_hash'])
            self.assertTrue(entered.wait(5))
            revoke=pool.submit(self.service.revoke_subject,'t-a','alice')
            release.set()
            self.assertEqual(write.result(timeout=10)['kind'],'committed')
            revoke.result(timeout=10)
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c09_rollback_before_commit_and_c10_lost_reply(self):
        proposal=self.approved()
        def fail():raise ConnectionResetError('injected_test_transport_fault')
        self.service.test_hooks['execute_before_write']=fail
        with self.assertRaises(ConnectionResetError):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts(),{'cases':0,'actions':0,'consumed':0,'committed_events':0})
        self.service.test_hooks.clear()
        self.service.test_hooks['execute_after_commit']=fail
        with self.assertRaises(ConnectionResetError):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.service.test_hooks.clear()
        observed=self.service.status(self.worker,proposal['proposal_id'])
        self.assertEqual(observed['kind'],'committed')
        self.assertEqual(self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash']),observed)
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})

    def test_c08_changed_hash_on_committed_key_is_conflict(self):
        proposal=self.approved()
        self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        with self.assertRaisesRegex(ServiceError,'idempotency_conflict'):
            self.service.execute(self.worker,proposal['proposal_id'],'sha256:'+'0'*64)
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c14_cancel_after_commit_preserves_prior_case(self):
        proposal=self.approved()
        prior=self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.service.cancel(self.worker)
        self.assertEqual(self.service.status(self.worker,proposal['proposal_id']),prior)
        self.assertEqual(self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash']),prior)
        self.assertEqual(self.service.observe_counts()['cases'],1)
