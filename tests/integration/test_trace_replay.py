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

    def test_c15_policy_snapshot_replay_is_historical_not_current_authorization(self):
        from bank_agent.policy_replay import capture_first_execution,replay_policy
        from bank_agent.contracts import canonical_json
        proposal=self.approved()
        snapshot=capture_first_execution(self.service,self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(replay_policy(canonical_json(snapshot))['decision'],'allowed')
        self.assertEqual(self.service.observe_counts()['cases'],0)
        self.service.revoke_subject('t-a','alice')
        # Replay reads only the old snapshot. Actual execution still denies now.
        self.assertEqual(replay_policy(canonical_json(snapshot))['decision'],'allowed')
        with self.assertRaisesRegex(ServiceError,'access_revoked'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c15_policy_replay_captures_missing_and_revoked_approval(self):
        from bank_agent.policy_replay import capture_first_execution,replay_policy
        from bank_agent.contracts import canonical_json
        proposal=self.proposed()
        value=capture_first_execution(self.service,self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(replay_policy(canonical_json(value))['code'],'approval_required')
        self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        self.service.revoke_approval(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        value=capture_first_execution(self.service,self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(replay_policy(canonical_json(value))['code'],'approval_revoked')

    def test_c15_fresh_cli_export_obeys_owner_scope(self):
        import os,subprocess,sys,uuid
        from pathlib import Path
        from psycopg.conninfo import conninfo_to_dict
        store=TraceStore(self.service)
        manifest=json.dumps({k:'sha256:'+'a'*64 for k in ['code_hash','prompt_hash','tool_schema_hash','policy_hash','fixture_hash','model_config_hash','decoding_hash']}).encode()
        trace=store.record(self.worker,{'kind':'proposal_prepared','attempts':[]},manifest)
        socket=conninfo_to_dict(self.dsn)['host'];path=Path(socket).parent/('trace_'+uuid.uuid4().hex+'.json')
        request={'tenant_id':'t-a','subject_id':'alice','actor_id':'worker-1','run_id':'run-1','trace_id':trace}
        try:
            for subject,code in [('alice',0),('rita',4)]:
                request['subject_id']=subject;path.write_text(json.dumps(request))
                result=subprocess.run([sys.executable,'-m','bank_agent.trace_cli','export',str(path),
                    '--sandbox','--socket-dir',socket,'--schema',self.schema],capture_output=True,check=False)
                self.assertEqual(result.returncode,code,result.stderr.decode())
                self.assertEqual(result.stderr,b'')
                value=json.loads(result.stdout)
                if code==0:self.assertEqual(value['trace_id'],trace)
                else:self.assertEqual(value['code'],'trace_access_denied');self.assertNotIn(trace,result.stdout.decode())
        finally:path.unlink(missing_ok=True)
