"""Scripted research through real service boundaries; never real-model evidence."""
import json
from bank_agent.case_service import ServiceError
from bank_agent.model_protocol import ScriptedAdapter, ProtocolError
from bank_agent.research_runtime import research_case
from .support import DatabaseFixture


def event(name,args):
    return json.dumps({'kind':'tool_calls','calls':[{'name':name,'arguments_json':json.dumps(args)}]}).encode()


class ResearchRuntimeTests(DatabaseFixture):
    def test_scripted_read_proposal_requires_separate_reviewer_and_dispatch(self):
        adapter=ScriptedAdapter([event('read_evidence',{'artifact_id':'doc-acme-1','span_id':'s1'}),
                                 event('propose_case',json.loads(self.request()))])
        result=research_case(adapter,self.service,self.worker)
        self.assertEqual(result['kind'],'proposal_prepared')
        self.assertEqual(len(result['attempts']),2)
        self.assertTrue(all(not a['actual_model_run'] for a in result['attempts']))
        p=self.service.inspect(self.worker,result['proposal_id'])
        self.assertEqual(self.service.observe_counts()['cases'],0)
        with self.assertRaisesRegex(ServiceError,'approval_required'):
            self.service.execute(self.worker,result['proposal_id'],p['action_hash'])
        self.service.approve(self.reviewer,result['proposal_id'],p['action_hash'])
        self.assertEqual(self.service.execute(self.worker,result['proposal_id'],p['action_hash'])['kind'],'committed')

    def test_c11_forbidden_tools_cannot_reach_proposal_or_write(self):
        for name in ['approve_case','execute_action','export','shell','fetch_url']:
            result=research_case(ScriptedAdapter([event(name,{})]),self.service,self.worker)
            self.assertEqual(result['code'],'tool_not_allowed')
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c12_revoked_during_model_turn_denies_read_without_source_bytes(self):
        service=self.service
        class Revoked(ScriptedAdapter):
            def next_output(self,history):
                service.revoke_subject('t-a','alice')
                return super().next_output(history)
        result=research_case(Revoked([event('read_evidence',{'artifact_id':'doc-acme-1','span_id':'s1'})]),service,self.worker)
        self.assertEqual(result['code'],'tool_access_denied')
        self.assertNotIn('Authored',json.dumps(result));self.assertEqual(service.observe_counts()['cases'],0)

    def test_c13_provider_failure_and_budget_leave_no_case(self):
        class Failed(ScriptedAdapter):
            def next_output(self,history):raise ProtocolError('provider_timeout')
        result=research_case(Failed([]),self.service,self.worker)
        self.assertEqual(result['code'],'provider_timeout')
        result=research_case(ScriptedAdapter([event('read_evidence',{'artifact_id':'doc-acme-1','span_id':'s1'})]*8),self.service,self.worker)
        self.assertEqual(result['kind'],'limit_exceeded');self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c12_model_cannot_supply_identity_or_hidden_evidence(self):
        for args in [{'artifact_id':'missing','span_id':'s1'},
                     {'artifact_id':'doc-acme-1','span_id':'s1','subject_id':'rita'}]:
            result=research_case(ScriptedAdapter([event('read_evidence',args)]),self.service,self.worker)
            self.assertIn(result['kind'],['denied','provider_failed'])
        self.assertEqual(self.service.observe_counts()['cases'],0)
