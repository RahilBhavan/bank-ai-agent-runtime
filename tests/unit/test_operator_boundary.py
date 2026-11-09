"""Operator input/config boundaries; no database or approval evidence."""
import json
from pathlib import Path
import unittest
from bank_agent.operator import parse_command, owned_connection, OperatorError


class OperatorBoundaryTests(unittest.TestCase):
    def body(self,operation='prepare'):
        value={'schema_version':'dispatch-operator.v1','operation':operation,
               'context':{'tenant_id':'t-a','subject_id':'alice','actor_id':'worker-1','run_id':'run-1'},
               'proposal_id':'proposal_1'}
        if operation=='prepare':value['action_hash']='sha256:'+'a'*64
        return json.dumps(value).encode()

    def test_valid_prepare_and_reconcile_do_not_supply_approval(self):
        prepare=parse_command(self.body());reconcile=parse_command(self.body('reconcile'))
        self.assertEqual(prepare.operation,'prepare');self.assertEqual(reconcile.context.subject_id,'alice')
        self.assertFalse(hasattr(reconcile,'action_hash'))
        for operation in ['approve','revoke','shell']:
            with self.assertRaises(OperatorError):parse_command(self.body(operation))

    def test_closed_versioned_input_and_duplicate_keys(self):
        for raw in [b'{"operation":"prepare","operation":"dispatch"}',
                    self.body().replace(b'dispatch-operator.v1',b'dispatch-operator.v2'),
                    self.body().replace(b'"proposal_id"',b'"approval"'),
                    self.body()+b' ',b'x'*65537]:
            # Trailing JSON whitespace is allowed; test its valid positive control separately.
            if raw==self.body()+b' ':self.assertEqual(parse_command(raw).operation,'prepare');continue
            with self.assertRaises(OperatorError):parse_command(raw)

    def test_connection_scope_is_explicit_and_never_ambient(self):
        path=Path.home()/'scratch/bank-ai-agent-runtime/build-loop/pg-aaaaaaaa/s'
        dsn=owned_connection(str(path),'test_'+'a'*32,sandbox=True,environ={})
        self.assertIn('host=',dsn);self.assertIn('user=postgres',dsn)
        for socket_dir,schema,sandbox,env in [(str(path),'public',True,{}),('/tmp/s','test_'+'a'*32,True,{}),
                (str(path),'test_'+'a'*32,False,{}),(str(path),'test_'+'a'*32,True,{'PGHOSTADDR':'203.0.113.1'}),
                (str(path),'test_'+'a'*32,True,{'PGSERVICE':'production'})]:
            with self.assertRaises(OperatorError):owned_connection(socket_dir,schema,sandbox=sandbox,environ=env)

    def test_cli_rejects_ambient_credentials_without_echoing(self):
        import os
        import subprocess
        import sys
        env={k:v for k,v in os.environ.items() if not k.startswith('PG')}
        env['PGPASSWORD']='synthetic_private_operator_canary'
        path=Path.home()/'scratch/bank-ai-agent-runtime/build-loop/pg-aaaaaaaa/s'
        result=subprocess.run([sys.executable,'-m','bank_agent.operator','--sandbox','--socket-dir',str(path),
            '--schema','test_'+'a'*32,'request_must_not_be_opened.json'],capture_output=True,text=True,env=env,timeout=5)
        self.assertEqual(result.returncode,2)
        self.assertEqual(json.loads(result.stdout),{'kind':'invalid','code':'ambient_database_configuration_denied'})
        self.assertEqual(result.stderr,'')
        self.assertNotIn(env['PGPASSWORD'],result.stdout+result.stderr)

    def test_post_input_io_failure_is_unknown_not_invalid_input(self):
        import contextlib
        import io
        import os
        import tempfile
        from unittest.mock import patch
        from bank_agent.operator import main
        scratch=Path.home()/'scratch/bank-ai-agent-runtime/build-loop'
        with tempfile.TemporaryDirectory(prefix='operator-boundary-',dir=scratch) as directory:
            request=Path(directory)/'request.json';request.write_bytes(self.body())
            output=io.StringIO()
            with patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith('PG')},clear=True), \
                    patch('bank_agent.operator.DurableExecutor.prepare',side_effect=OSError('synthetic_private_transport_canary')), \
                    contextlib.redirect_stdout(output):
                code=main(['--sandbox','--socket-dir',str(scratch/'pg-aaaaaaaa/s'),
                           '--schema','test_'+'a'*32,str(request)])
        self.assertEqual(code,3)
        self.assertEqual(json.loads(output.getvalue()),{'kind':'unknown','code':'outcome_unknown'})
        self.assertNotIn('synthetic_private_transport_canary',output.getvalue())
