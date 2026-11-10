"""Spawned research service with actual PostgreSQL; no model/backend usage."""
import http.client
import json
from bank_agent.model_protocol import ScriptedAdapter
from bank_agent.research_process import research_service_process
from bank_agent.research_runtime import research_case
from .support import DatabaseFixture
from .test_research_runtime import event


class ResearchProcessTests(DatabaseFixture):
    def launch(self):
        return research_service_process(dsn=self.dsn,schema=self.schema,
            worker=self.worker,token='p'*40,sandbox=True)

    def test_spawned_research_prepares_and_current_revocation_denies(self):
        with self.launch() as port:
            adapter=ScriptedAdapter([event('read_evidence',{'artifact_id':'doc-acme-1','span_id':'s1'}),
                event('propose_case',json.loads(self.request()))])
            result=research_case(adapter,port,None)
            self.assertEqual(result['kind'],'proposal_prepared')
            self.assertTrue(all(not a['actual_model_run'] for a in result['attempts']))
            self.assertEqual(self.service.observe_counts()['cases'],0)
            self.service.revoke_subject('t-a','alice')
            self.assertEqual(research_case(ScriptedAdapter([]),port,None)['kind'],'denied')
        with self.assertRaises(OSError):port.begin_proposal(None)

    def test_direct_route_bypass_cannot_execute_even_approved_case(self):
        proposal=self.approved()
        with self.launch() as port:
            for method,path in [('POST','/v1/proposals/'+proposal['proposal_id']+'/execute'),
                    ('POST','/v1/proposals/'+proposal['proposal_id']+'/approve'),
                    ('POST','/v1/runs/cancel'),('GET','/v1/proposals/'+proposal['proposal_id'])]:
                con=http.client.HTTPConnection('127.0.0.1',port._port,timeout=2)
                try:
                    con.request(method,path,body=json.dumps({'action_hash':proposal['action_hash']}),
                        headers={'Authorization':'Bearer '+'p'*40,'Content-Type':'application/json'})
                    response=con.getresponse();self.assertEqual(response.status,404);response.read()
                finally:con.close()
            self.assertEqual(self.service.observe_counts()['cases'],0)
        # Research profile denial does not consume or revoke the separate approval.
        self.assertEqual(self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])['kind'],'committed')

    def test_query_receipt_reaches_adapter_without_claiming_complete_coverage(self):
        observed=[]
        class QueryAdapter(ScriptedAdapter):
            def next_output(self,history):
                if history[-1]['role']=='tool':observed.append(history[-1]['result'])
                return super().next_output(history)
        with self.launch() as port:
            result=research_case(QueryAdapter([
                event('query_review_facts',{'field':'contract_definition','requested_period':'FY2025'}),
                event('propose_case',json.loads(self.request()))]),port,None)
        self.assertEqual(result['kind'],'proposal_prepared')
        self.assertEqual(len(observed),1)
        self.assertEqual(observed[0]['kind'],'query_result')
        self.assertFalse(observed[0]['complete'])
        self.assertEqual(observed[0]['evidence_refs'],[])
        self.assertTrue(observed[0]['scope_ref']['query_receipt_id'].startswith('query_'))
        self.assertEqual(self.service.observe_counts()['cases'],0)
