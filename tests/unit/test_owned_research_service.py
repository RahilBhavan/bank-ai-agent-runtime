"""Privilege setup failure must not start a service with broader credentials."""
from contextlib import contextmanager
import unittest
from unittest.mock import patch
import psycopg
from bank_agent.case_service import Worker
from bank_agent.research_process import owned_research_service


class OwnedResearchServiceTests(unittest.TestCase):
    def test_role_setup_failure_never_starts_service_or_falls_back(self):
        @contextmanager
        def denied(**kwargs):
            raise psycopg.errors.InsufficientPrivilege('fixture role creation denied')
            yield  # contextmanager body, never reached
        with patch('bank_agent.research_database.research_database_role',denied):
            with patch('bank_agent.research_process.research_service_process') as start:
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    with owned_research_service(socket_dir='unused',schema='unused',
                            worker=Worker('t-a','alice','worker-1','run-1'),token='o'*40,sandbox=True):
                        self.fail('must not yield a service')
                start.assert_not_called()
