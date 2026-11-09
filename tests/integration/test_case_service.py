"""Real PostgreSQL only. Absence of a DSN is pending, never a passing AC."""
import json
import os
from pathlib import Path
import unittest
import uuid

from bank_agent.case_service import CaseService, Worker, Reviewer, ServiceError
from bank_agent.contracts import ContractError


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

    def seed_review_facts(self):
        import hashlib
        body='Authored diagnostic: debt 1 USD; base 3 USD, FY2025.'
        with self.service.connect() as con:
            con.execute("SELECT * FROM tenant_security WHERE tenant_id='t-a' FOR UPDATE")
            con.execute("UPDATE resource SET issuer_id='issuer-acme' WHERE tenant_id='t-a'")
            con.execute('INSERT INTO evidence VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                ('t-a','doc-metric','s1','borrower-acme','1','2026-01-01T00:00:00Z',
                 'sha256:'+hashlib.sha256(body.encode()).hexdigest(),body,['alice','rita']))
            for name,number,field in [('debt','1','debt_amount'),('base','3','base_amount')]:
                con.execute('INSERT INTO review_fact VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true)',
                    ('t-a',name,'borrower-acme','issuer-acme','FY2025',field,number,'1','USD','doc-metric','s1',
                     'sha256:'+hashlib.sha256(body.encode()).hexdigest()))

    def receipt_request(self, *, with_query=True):
        self.seed_review_facts()
        reserved=self.service.begin_proposal(self.worker)
        if with_query:
            # Complete bounded index coverage is explicit fixture/operator evidence,
            # not inferred from an empty SELECT or model statement.
            with self.service.connect() as con:
                con.execute('INSERT INTO fact_coverage VALUES (%s,%s,%s,%s,%s,%s)',
                   ('t-a','borrower-acme','contract_definition','FY2025',reserved['as_of'],reserved['evidence_manifest_hash']))
        query=self.service.query_review_facts(self.worker,b'{"field":"contract_definition","requested_period":"FY2025"}')
        metric=self.service.calculate_metric(self.worker,b'{"formula_id":"synthetic_ratio.v1","fact_refs":["debt","base"],"period":"FY2025"}')
        self.assertEqual(metric['kind'],'calculated')
        value=json.loads(self.request())
        value['unresolved']=[{'field':'contract_definition','reason_code':'not_in_eligible_evidence',
            'requested_period':'FY2025','scope_ref':query['scope_ref'],'evidence_refs':[]}]
        value['calculation_refs']=[metric['receipt']['calculation_id']]
        return json.dumps(value).encode()

    def test_v2_query_and_calculation_receipts_commit(self):
        raw=self.receipt_request();proposal=self.service.propose(self.worker,raw)
        inspected=self.service.inspect(self.reviewer,proposal['proposal_id'])
        receipt=inspected['envelope']['payload']['calculations'][0]
        self.assertEqual(receipt['result'],{'numerator':'1','denominator':'3','unit':'ratio'})
        self.assertEqual(receipt['display']['value'],'0.33')
        self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])['kind'],'committed')
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_v2_missing_index_coverage_cannot_claim_absence(self):
        raw=self.receipt_request(with_query=False)
        with self.assertRaisesRegex(ContractError,'query_receipt_mismatch'):
            self.service.propose(self.worker,raw)
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_v2_changed_fact_invalidates_approval(self):
        proposal=self.service.propose(self.worker,self.receipt_request())
        self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        with self.service.connect() as con:
            con.execute("SELECT * FROM tenant_security WHERE tenant_id='t-a' FOR UPDATE")
            con.execute("UPDATE review_fact SET numerator='2' WHERE tenant_id='t-a' AND fact_id='debt'")
        with self.assertRaisesRegex(ServiceError,'evidence_changed'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_migrations_are_idempotent(self):
        proposal=self.approved()
        committed=self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.service.migrate()
        self.assertEqual(self.service.status(self.worker,proposal['proposal_id']),committed)
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_v2_cached_calculation_result_is_reexecuted(self):
        raw=self.receipt_request()
        with self.service.connect() as con:
            row=con.execute("SELECT receipt_id,result_bytes FROM review_receipt WHERE kind='calculation'").fetchone()
            forged=json.loads(bytes(row['result_bytes']));forged['receipt']['result']['numerator']='99'
            con.execute('UPDATE review_receipt SET result_bytes=%s WHERE receipt_id=%s',
                        (json.dumps(forged).encode(),row['receipt_id']))
        with self.assertRaisesRegex(ServiceError,'receipt_changed'):self.service.propose(self.worker,raw)
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_v2_calculation_rejects_unapproved_definition_and_wrong_period(self):
        self.seed_review_facts();self.service.begin_proposal(self.worker)
        wrong=self.service.calculate_metric(self.worker,b'{"formula_id":"synthetic_ratio.v1","fact_refs":["debt","base"],"period":"FY2024"}')
        self.assertEqual(wrong,{'kind':'error','code':'fact_ineligible'})
        with self.service.connect() as con:
            con.execute("SELECT * FROM tenant_security WHERE tenant_id='t-a' FOR UPDATE")
            con.execute("UPDATE review_fact SET definition_approved=false WHERE fact_id='debt'")
        self.service.begin_proposal(self.worker)
        unapproved=self.service.calculate_metric(self.worker,b'{"formula_id":"synthetic_ratio.v1","fact_refs":["debt","base"],"period":"FY2025"}')
        self.assertEqual(unapproved,{'kind':'unresolved','code':'definition_unapproved'})

    def test_http_query_and_calculation_routes(self):
        import hashlib,threading,urllib.request
        from bank_agent.service_api import create_server
        from bank_agent.service_auth import SyntheticTokenVerifier
        self.seed_review_facts();token='q'*40
        server=create_server(self.service,SyntheticTokenVerifier({hashlib.sha256(token.encode()).hexdigest():self.worker},sandbox=True))
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.05});thread.start()
        def post(route,data):
            req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/v1/research/'+route,
                data=json.dumps(data).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=5) as response:return json.load(response)
        try:
            self.assertEqual(post('begin',{})['resource_id'],'borrower-acme')
            query=post('query',{'field':'contract_definition','requested_period':'FY2025'})
            self.assertFalse(query['complete'])
            metric=post('calculate',{'formula_id':'synthetic_ratio.v1','fact_refs':['debt','base'],'period':'FY2025'})
            self.assertEqual(metric['receipt']['result']['numerator'],'1')
        finally:
            server.shutdown();server.server_close();thread.join(2)
        self.assertFalse(thread.is_alive())

    def test_v2_new_reservation_supersedes_old_approval_and_refs(self):
        raw=self.receipt_request();proposal=self.service.propose(self.worker,raw)
        self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        new=self.service.begin_proposal(self.worker)
        self.assertNotEqual(new['proposal_id'],proposal['proposal_id'])
        with self.assertRaisesRegex(ServiceError,'proposal_superseded'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        with self.assertRaisesRegex(ServiceError,'receipt_scope_mismatch'):
            self.service.propose(self.worker,raw)
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_future_fact_existence_is_indistinguishable_from_missing(self):
        self.seed_review_facts()
        with self.service.connect() as con:
            con.execute("SELECT * FROM tenant_security WHERE tenant_id='t-a' FOR UPDATE")
            con.execute("UPDATE evidence SET available_at='2027-01-01T00:00:00Z' WHERE artifact_id='doc-metric'")
        self.service.begin_proposal(self.worker)
        hidden=self.service.calculate_metric(self.worker,b'{"formula_id":"synthetic_ratio.v1","fact_refs":["debt","base"],"period":"FY2025"}')
        missing=self.service.calculate_metric(self.worker,b'{"formula_id":"synthetic_ratio.v1","fact_refs":["missing1","missing2"],"period":"FY2025"}')
        self.assertEqual(hidden,missing)
        self.assertEqual(hidden,{'kind':'unresolved','code':'not_in_eligible_evidence'})

    def test_fact_cannot_reference_another_resource_source(self):
        import psycopg
        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            with self.service.connect() as con:
                con.execute("INSERT INTO resource VALUES ('t-a','borrower-other','1','issuer-other')")
                con.execute("INSERT INTO evidence VALUES ('t-a','other-doc','s1','borrower-other','1',clock_timestamp(),'sha256:placeholder','foreign source',ARRAY['alice'])")
                con.execute("INSERT INTO review_fact VALUES ('t-a','bad-fact','borrower-acme','issuer-acme','FY2025','debt_amount','1','1','USD','other-doc','s1','sha256:placeholder',true)")

    def test_c04_revoke_approval_requires_current_reviewer_and_exact_hash(self):
        proposal=self.approved()
        with self.assertRaisesRegex(ServiceError,'access_denied'):
            self.service.revoke_approval(Reviewer('t-a','alice'),proposal['proposal_id'],proposal['action_hash'])
        with self.assertRaisesRegex(ServiceError,'hash_mismatch'):
            self.service.revoke_approval(self.reviewer,proposal['proposal_id'],'sha256:'+'0'*64)
        self.service.revoke_approval(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        # Neither repeating revoke nor approve can revive this exact approval.
        self.service.revoke_approval(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        with self.assertRaisesRegex(ServiceError,'approval_revoked'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c04_revoke_after_commit_preserves_consumed_result(self):
        proposal=self.approved()
        result=self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.revoke_approval(self.reviewer,proposal['proposal_id'],proposal['action_hash'])['kind'],
                         'already_committed')
        self.assertEqual(self.service.status(self.worker,proposal['proposal_id']),result)
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})

    def test_c07_current_permission_matrix(self):
        proposal=self.approved()
        for subject,action in [('alice','case.create'),('alice','evidence.read'),
                               ('rita','case.approve'),('rita','evidence.read')]:
            with self.subTest(subject=subject,action=action):
                with self.service.connect() as con:
                    self.service._fence(con,'t-a')
                    con.execute('DELETE FROM permission WHERE tenant_id=%s AND subject_id=%s AND action=%s',
                                ('t-a',subject,action))
                with self.assertRaisesRegex(ServiceError,'access_denied'):
                    self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
                self.assertEqual(self.service.observe_counts()['cases'],0)
                with self.service.connect() as con:
                    self.service._fence(con,'t-a')
                    con.execute('INSERT INTO permission VALUES (%s,%s,%s,%s)',('t-a',subject,'borrower-acme',action))
        self.assertEqual(self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])['kind'],'committed')

    def test_c07_policy_hash_change_invalidates_old_approval(self):
        proposal=self.approved()
        with self.service.connect() as con:
            self.service._fence(con,'t-a')
            con.execute("UPDATE tenant_security SET policy_hash=%s,epoch=epoch+1 WHERE tenant_id='t-a'",('sha256:'+'0'*64,))
        with self.assertRaisesRegex(ServiceError,'policy_changed'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c07_reviewer_membership_rechecked(self):
        proposal=self.approved()
        self.service.revoke_subject('t-a','rita')
        with self.assertRaisesRegex(ServiceError,'access_denied'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c07_evidence_acl_change_blocks_inspection_and_execution(self):
        proposal=self.approved()
        with self.service.connect() as con:
            self.service._fence(con,'t-a')
            con.execute("UPDATE evidence SET allowed_subjects=ARRAY['alice'] WHERE tenant_id='t-a'")
        with self.assertRaisesRegex(ServiceError,'evidence_denied'):
            self.service.inspect(self.reviewer,proposal['proposal_id'])
        with self.assertRaisesRegex(ServiceError,'evidence_changed'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c12_other_owned_run_cannot_use_proposal(self):
        proposal=self.approved()
        with self.service.connect() as con:
            self.service._fence(con,'t-a')
            con.execute("INSERT INTO research_run SELECT tenant_id,'run-2',subject_id,actor_id,resource_id,as_of,false FROM research_run WHERE tenant_id='t-a' AND run_id='run-1'")
        other=Worker('t-a','alice','worker-1','run-2')
        for operation in [lambda:self.service.inspect(other,proposal['proposal_id']),
                          lambda:self.service.status(other,proposal['proposal_id']),
                          lambda:self.service.execute(other,proposal['proposal_id'],proposal['action_hash'])]:
            with self.assertRaisesRegex(ServiceError,'scope_denied'):operation()
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_http_approval_revocation_is_not_a_worker_tool(self):
        import hashlib,threading,urllib.request,urllib.error
        from bank_agent.service_api import create_server
        from bank_agent.service_auth import SyntheticTokenVerifier
        proposal=self.approved();worker_token='w'*40;reviewer_token='r'*40
        server=create_server(self.service,SyntheticTokenVerifier({
            hashlib.sha256(worker_token.encode()).hexdigest():self.worker,
            hashlib.sha256(reviewer_token.encode()).hexdigest():self.reviewer},sandbox=True))
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.05});thread.start()
        def revoke(token):
            req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/v1/proposals/'+proposal['proposal_id']+'/revoke',
                data=json.dumps({'action_hash':proposal['action_hash']}).encode(),
                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=5) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as exc:return exc.code,json.load(exc)
        try:
            self.assertEqual(revoke(worker_token),(403,{'kind':'denied','code':'credential_scope_denied'}))
            code,result=revoke(reviewer_token)
            self.assertEqual(code,200);self.assertEqual(result['kind'],'approval_revoked')
        finally:
            server.shutdown();server.server_close();thread.join(2)
        with self.assertRaisesRegex(ServiceError,'approval_revoked'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)
