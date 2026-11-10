"""Actual OS child probe of launch environment; no backend/provider usage."""
import os
import subprocess
import sys
import unittest
from unittest.mock import patch
from bank_agent.chat_adapter import HTTPTransport


class ProviderProcessEnvironmentTests(unittest.TestCase):
    def test_child_cannot_inherit_host_credentials_or_python_path(self):
        launch=subprocess.run
        calls=[]
        probe='''import os,sys
assert not any(k in os.environ for k in ('BANK_AGENT_TEST_DSN','AWS_ACCESS_KEY_ID','PYTHONPATH'))
assert sys.flags.isolated == 1
sys.stdout.buffer.write(b'200\\n\\n{}')
'''
        def inspect_launch(argv,**kwargs):
            calls.append(argv)
            # Preserve production launch kwargs; replace only the worker body with
            # a probe, never print credential values or actually contact a backend.
            result=launch([sys.executable,'-I','-c',probe],**kwargs)
            self.assertEqual(result.returncode,0,'child inherited forbidden environment')
            self.assertIn('-I',argv)
            self.assertNotIn('synthetic-provider-token',repr(argv))
            self.assertTrue(kwargs['close_fds'])
            return result
        with patch.dict(os.environ,{'BANK_AGENT_TEST_DSN':'synthetic-dsn-canary',
                'AWS_ACCESS_KEY_ID':'synthetic-key-canary','PYTHONPATH':'/nonexistent/synthetic-path'}):
            with patch('bank_agent.chat_adapter.subprocess.run',side_effect=inspect_launch):
                result=HTTPTransport('http://127.0.0.1:9/fixture',backend_kind='protocol_fixture',
                    token='synthetic-provider-token').post(b'{}')
        self.assertEqual(result.status,200);self.assertEqual(result.body,b'{}')
        self.assertEqual(len(calls),1)
