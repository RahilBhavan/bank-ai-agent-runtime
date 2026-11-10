import unittest
import os
from unittest.mock import patch
from bank_agent.operator import OperatorError
from bank_agent.research_database import research_database_role


class ResearchDatabaseBoundaryTests(unittest.TestCase):
    def test_role_bootstrap_rejects_ambient_database_configuration(self):
        with patch.dict(os.environ,{'PGUSER':'synthetic-canary'}):
            with self.assertRaisesRegex(OperatorError,'ambient_database_configuration_denied'):
                with research_database_role(
                        socket_dir='/home/rahil/scratch/bank-ai-agent-runtime/build-loop/pg-aaaaaaaa/s',
                        schema='test_'+'a'*32,sandbox=True):
                    self.fail('must not connect')

    def test_role_bootstrap_refuses_nonowned_database_before_connecting(self):
        for path,schema,sandbox in [('/var/run/postgresql','test_'+'a'*32,True),
                ('/home/rahil/scratch/bank-ai-agent-runtime/build-loop/pg-aaaaaaaa/s','public',True),
                ('/var/run/postgresql','test_'+'a'*32,False)]:
            with self.subTest(path=path),self.assertRaises(OperatorError):
                with research_database_role(socket_dir=path,schema=schema,sandbox=sandbox):
                    self.fail('must not create a role')
