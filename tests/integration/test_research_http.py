"""Actual HTTP boundary and real PostgreSQL; fixture adapter only."""
import hashlib
import json
import threading
from bank_agent.case_service import ServiceError
from bank_agent.model_protocol import ScriptedAdapter
from bank_agent.research_runtime import research_case
from bank_agent.research_http import ResearchHTTPPort
from bank_agent.service_api import create_server
from bank_agent.service_auth import SyntheticTokenVerifier
from .test_research_runtime import event
from .support import DatabaseFixture


class ResearchHTTPTests(DatabaseFixture):
    def setUp(self):
        super().setUp();self.token='h'*40
        self.server=create_server(self.service,SyntheticTokenVerifier({hashlib.sha256(self.token.encode()).hexdigest():self.worker},sandbox=True))
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.05});self.thread.start()
        self.port=ResearchHTTPPort(host='127.0.0.1',port=self.server.server_port,token=self.token,sandbox=True)

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(5);super().tearDown()

    def test_http_scripted_research_prepares_but_cannot_commit(self):
        adapter=ScriptedAdapter([event('read_evidence',{'artifact_id':'doc-acme-1','span_id':'s1'}),event('propose_case',json.loads(self.request()))])
        result=research_case(adapter,self.port,None)
        self.assertEqual(result['kind'],'proposal_prepared')
        self.assertNotIn(self.token,json.dumps(result))
        self.assertTrue(all(not x['actual_model_run'] for x in result['attempts']))
        self.assertEqual(self.service.observe_counts()['cases'],0)
        proposal=self.service.inspect(self.worker,result['proposal_id'])
        with self.assertRaisesRegex(ServiceError,'approval_required'):
            self.service.execute(self.worker,result['proposal_id'],proposal['action_hash'])
        self.assertFalse(hasattr(self.port,'execute'));self.assertFalse(hasattr(self.port,'approve'))

    def test_invalid_token_and_current_revocation_deny(self):
        port=ResearchHTTPPort(host='127.0.0.1',port=self.server.server_port,token='x'*40,sandbox=True)
        self.assertEqual(research_case(ScriptedAdapter([]),port,None)['kind'],'denied')
        self.service.revoke_subject('t-a','alice')
        self.assertEqual(research_case(ScriptedAdapter([]),self.port,None)['kind'],'denied')

    def test_no_caller_identity_or_remote_host(self):
        with self.assertRaisesRegex(ValueError,'server_bound'):self.port.begin_proposal(self.worker)
        for host in ['localhost','example.invalid','0.0.0.0']:
            with self.assertRaisesRegex(ValueError,'invalid_research_http_configuration'):
                ResearchHTTPPort(host=host,port=self.server.server_port,token=self.token,sandbox=True)
