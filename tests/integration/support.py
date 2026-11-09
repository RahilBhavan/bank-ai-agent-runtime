"""Owned real-PostgreSQL fixture; contains no passing fallback or tests."""
import json
import os
from pathlib import Path
import unittest
import uuid

from bank_agent.case_service import CaseService, Worker, Reviewer


@unittest.skipUnless(os.environ.get('BANK_AGENT_TEST_DSN'), 'requires owned real PostgreSQL via gated runner')
class DatabaseFixture(unittest.TestCase):
    def setUp(self):
        import psycopg
        self.dsn = os.environ['BANK_AGENT_TEST_DSN']
        self.schema = 'test_' + uuid.uuid4().hex
        with psycopg.connect(self.dsn, autocommit=True) as con:
            con.execute('CREATE SCHEMA ' + self.schema)
        self.service = CaseService(self.dsn, schema=self.schema)
        self.service.migrate()
        self.service.seed_fixture()
        self.worker = Worker('t-a','alice','worker-1','run-1')
        self.reviewer = Reviewer('t-a','rita')

    def tearDown(self):
        import psycopg
        with psycopg.connect(self.dsn, autocommit=True) as con:
            con.execute('DROP SCHEMA ' + self.schema + ' CASCADE')

    def request(self):
        value = json.loads(Path('fixtures/acme-v1/proposal.json').read_bytes())['payload']
        return json.dumps({'borrower_id':'borrower-acme', **value,
                           'unresolved':[], 'calculation_refs':[]}).encode()

    def proposed(self):
        return self.service.propose(self.worker, self.request())

    def approved(self):
        proposal = self.proposed()
        self.service.approve(self.reviewer, proposal['proposal_id'], proposal['action_hash'])
        return proposal

