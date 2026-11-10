import copy,json,unittest
from unittest.mock import patch
from bank_agent.contracts import ContractError
from bank_agent.policy_replay import ORDER,replay_policy


def snapshot():
    return {'schema_version':'policy-snapshot.v1','policy_hash':'sha256:'+'a'*64,
        'action_hash':'sha256:'+'b'*64,'supplied_hash':'sha256:'+'b'*64,
        'checks':[{'check':c,'passed':True,'code':'ok'} for c in ORDER],
        'issued_at':'2026-11-02T12:00:00Z','expires_at':'2026-11-02T12:10:00Z','observed_at':'2026-11-02T12:00:00Z'}


class PolicyReplayTests(unittest.TestCase):
    def test_allow_and_expiry_boundaries_are_offline(self):
        with patch('socket.socket',side_effect=AssertionError('network')),patch('psycopg.connect',side_effect=AssertionError('db')):
            for stamp,decision in [('2026-11-02T11:59:59Z','denied'),('2026-11-02T12:00:00Z','allowed'),
                    ('2026-11-02T12:09:59.999999Z','allowed'),('2026-11-02T12:10:00Z','denied')]:
                value=snapshot();value['observed_at']=stamp
                result=replay_policy(json.dumps(value).encode());self.assertEqual(result['decision'],decision)
                self.assertEqual(result['authorization'],'not_granted_by_replay')
    def test_denied_prefix_and_incomplete_or_reordered_snapshot(self):
        value=snapshot();value['checks']=value['checks'][:2];value['checks'][-1].update(passed=False,code='hash_mismatch')
        self.assertEqual(replay_policy(json.dumps(value).encode())['code'],'hash_mismatch')
        for change in [{'checks':snapshot()['checks'][:-1]},{'checks':list(reversed(snapshot()['checks']))},
                       {'supplied_hash':'sha256:'+'0'*64}]:
            with self.assertRaises(ContractError):replay_policy(json.dumps({**snapshot(),**change}).encode())

    def test_offline_cli_and_unknown_field_fail_without_content_echo(self):
        import contextlib,io,tempfile
        from pathlib import Path
        from bank_agent.trace_cli import main
        # Temporary file is tiny and immediately removed; no dependencies/builds.
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'snapshot.json';path.write_text(json.dumps(snapshot()))
            output=io.StringIO()
            with patch('socket.socket',side_effect=AssertionError('network')),patch('psycopg.connect',side_effect=AssertionError('db')):
                with contextlib.redirect_stdout(output):self.assertEqual(main(['policy-replay',str(path)]),0)
            self.assertEqual(json.loads(output.getvalue())['mode'],'policy_replay')
            path.write_text(json.dumps({**snapshot(),'secret':'RESTRICTED_REPLAY_CANARY'}));output=io.StringIO()
            with contextlib.redirect_stdout(output):self.assertEqual(main(['policy-replay',str(path)]),2)
            self.assertNotIn('RESTRICTED_REPLAY_CANARY',output.getvalue())
