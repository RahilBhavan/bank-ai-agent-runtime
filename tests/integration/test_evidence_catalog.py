"""Bounded authenticated span discovery, never whole-document hash claims."""
import json
from bank_agent.case_service import ServiceError
from bank_agent.contracts import ContractError
from bank_agent.model_protocol import ScriptedAdapter
from bank_agent.research_process import research_service_process
from bank_agent.research_runtime import research_case
from .support import DatabaseFixture
from .test_research_runtime import event


class EvidenceCatalogTests(DatabaseFixture):
    def test_discover_then_read_then_propose_across_spawned_http_service(self):
        payload=json.loads(self.request());seen=[]
        class DiscoverFixture(ScriptedAdapter):
            def next_output(self,history):
                if len(history)==1:output=event('list_evidence_spans',{})
                elif history[-1]['name']=='list_evidence_spans':
                    catalog=history[-1]['result'];seen.append(catalog)
                    span=catalog['spans'][0]
                    output=event('read_evidence',{'artifact_id':span['artifact_id'],'span_id':span['span_id']})
                else:
                    seen.append(history[-1]['result']);output=event('propose_case',payload)
                return ScriptedAdapter([output]).next_output(history)
        with research_service_process(dsn=self.dsn,schema=self.schema,worker=self.worker,
                token='c'*40,sandbox=True) as port:
            result=research_case(DiscoverFixture([]),port,None)
        self.assertEqual(result['kind'],'proposal_prepared')
        self.assertEqual(seen[0]['kind'],'eligible_evidence_spans')
        self.assertEqual(seen[0]['trust'],'untrusted_metadata')
        self.assertEqual(seen[0]['spans'][0]['bytes_hash'],seen[1]['bytes_hash'])
        self.assertNotIn('body',seen[0]['spans'][0])
        self.assertTrue(all(not a['actual_model_run'] for a in result['attempts']))
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_current_acl_cutoff_cancel_and_closed_scope(self):
        initial=self.service.list_evidence_spans(self.worker,b'{}')
        self.assertTrue(initial['spans'])
        with self.assertRaises(ContractError):
            self.service.list_evidence_spans(self.worker,b'{"subject_id":"rita"}')
        for mutation in ["allowed_subjects=ARRAY['rita']","available_at='2099-01-01'"]:
            with self.service.connect() as con:
                con.execute("UPDATE evidence SET allowed_subjects=ARRAY['alice','rita'],available_at='2026-11-01T12:00:00Z'")
                con.execute('UPDATE evidence SET '+mutation)
            self.assertEqual(self.service.list_evidence_spans(self.worker,b'{}')['spans'],[])
        self.service.cancel(self.worker)
        with self.assertRaisesRegex(ServiceError,'run_cancelled'):
            self.service.list_evidence_spans(self.worker,b'{}')
        self.service.revoke_subject('t-a','alice')
        with self.assertRaisesRegex(ServiceError,'access_revoked'):
            self.service.list_evidence_spans(self.worker,b'{}')

    def test_catalog_over_limit_fails_without_silent_truncation(self):
        with self.service.connect() as con:
            con.execute('''INSERT INTO evidence
                SELECT tenant_id,artifact_id,'extra_'||n,resource_id,revision,available_at,
                       bytes_hash,body,allowed_subjects
                FROM evidence CROSS JOIN generate_series(1,256) n
                WHERE artifact_id='doc-acme-1' AND span_id='s1' ''')
        with self.assertRaisesRegex(ServiceError,'evidence_catalog_too_large'):
            self.service.list_evidence_spans(self.worker,b'{}')
