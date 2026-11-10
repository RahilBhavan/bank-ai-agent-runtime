"""Child target scrub before constructing the service; startup itself stays trusted."""
import os
import unittest
from unittest.mock import Mock,patch
from bank_agent.research_process import _serve
from bank_agent.case_service import Worker


class ResearchChildEnvironmentTests(unittest.TestCase):
    def test_service_construction_cannot_inherit_parent_database_environment(self):
        observed=[]
        connection=Mock();server=Mock();server.server_port=12345
        def construct(*args,**kwargs):
            observed.append(bool(os.environ))
            return object()
        with patch.dict(os.environ,{'BANK_AGENT_TEST_DSN':'synthetic-admin-canary',
                'PGSERVICE':'synthetic-service-canary'},clear=True):
            with patch('bank_agent.research_process.CaseService',side_effect=construct):
                with patch('bank_agent.research_process.create_server',return_value=server):
                    _serve(connection,'explicit-restricted-fixture-dsn','synthetic',
                           Worker('t-a','alice','worker-1','run-1'),'d'*64)
        self.assertEqual(observed,[False],'ambient environment reached service constructor')
        connection.send.assert_called_once_with(('ready',12345))
        server.server_close.assert_called_once()
