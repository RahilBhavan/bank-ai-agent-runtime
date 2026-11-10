import json
from bank_agent.case_service import Worker,ServiceError
from bank_agent.trace import TraceStore
from .support import DatabaseFixture


class TraceReplayTests(DatabaseFixture):
    def test_c15_export_scoped_and_current_authority_checked_without_source_canaries(self):
        store=TraceStore(self.service);canary='RESTRICTED_AUTH_SOURCE_CANARY'
        manifest=json.dumps({k:'sha256:'+'a'*64 for k in ['code_hash','prompt_hash','tool_schema_hash','policy_hash','fixture_hash','model_config_hash','decoding_hash']}).encode()
        trace=store.record(self.worker,{'kind':'denied','code':canary,'body':canary,
            'headers':{'Authorization':canary},'attempts':[]},manifest)
        export=store.export(self.worker,trace)
        self.assertNotIn(canary,json.dumps(export));self.assertEqual(export['mode'],'safe_export')
        with self.assertRaises(ServiceError):
            store.export(Worker('t-a','rita','worker-1','run-1'),trace)
        with self.assertRaisesRegex(ServiceError,'not_found'):store.export(self.worker,'trace_missing')
        with self.service.connect() as con:
            body=con.execute('SELECT body FROM safe_trace WHERE trace_id=%s',(trace,)).fetchone()['body']
            self.assertNotIn(canary.encode(),bytes(body))
        self.service.revoke_subject('t-a','alice')
        with self.assertRaisesRegex(ServiceError,'access_revoked'):store.export(self.worker,trace)
        self.assertEqual(self.service.observe_counts()['cases'],0)
