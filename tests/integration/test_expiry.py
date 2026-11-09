"""C05 uses a DB-resident test clock; default service always reads DB wall time."""
from datetime import timedelta

from bank_agent.case_service import CaseService, ServiceError
from .support import DatabaseFixture


class ControlledDatabaseClock(CaseService):
    def _authorization_time(self, con):
        return con.execute('SELECT instant FROM test_authorization_clock').fetchone()['instant']


class ExpiryTests(DatabaseFixture):
    def setUp(self):
        super().setUp()
        self.service=ControlledDatabaseClock(self.dsn,schema=self.schema)
        self.proposal=self.approved()
        with self.service.connect() as con:
            self.deadline=con.execute("SELECT clock_timestamp()+interval '1 hour' AS instant").fetchone()['instant']
            con.execute('CREATE TABLE test_authorization_clock (instant timestamptz NOT NULL)')
            con.execute('INSERT INTO test_authorization_clock VALUES (%s)',(self.deadline,))
            con.execute('UPDATE approval SET issued_at=%s,expires_at=%s',
                        (self.deadline-timedelta(minutes=10),self.deadline))

    def clock(self, instant):
        with self.service.connect() as con:
            con.execute('UPDATE test_authorization_clock SET instant=%s',(instant,))

    def execute(self):
        return self.service.execute(self.worker,self.proposal['proposal_id'],self.proposal['action_hash'])

    def assert_expired(self):
        with self.assertRaisesRegex(ServiceError,'approval_expired'):self.execute()
        self.assertEqual(self.service.observe_counts(),{'cases':0,'actions':0,'consumed':0,'committed_events':0})

    def test_c05_one_ms_before_expiry_commits(self):
        self.clock(self.deadline-timedelta(milliseconds=1))
        result=self.execute()
        self.assertEqual(result['kind'],'committed')
        self.assertEqual(result['authorized_at'],(self.deadline-timedelta(milliseconds=1)).isoformat().replace('+00:00','Z'))
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c05_exact_expiry_denies(self):
        self.assert_expired()

    def test_c05_one_ms_after_expiry_denies(self):
        self.clock(self.deadline+timedelta(milliseconds=1));self.assert_expired()

    def test_c05_issued_at_is_inclusive(self):
        self.clock(self.deadline-timedelta(minutes=10))
        self.assertEqual(self.execute()['kind'],'committed')

    def test_c05_before_issued_at_denies(self):
        self.clock(self.deadline-timedelta(minutes=10,milliseconds=1));self.assert_expired()

    def test_c05_reapprove_does_not_refresh_expiry(self):
        self.service.approve(self.reviewer,self.proposal['proposal_id'],self.proposal['action_hash'])
        self.assert_expired()

    def test_default_service_uses_actual_database_wall_time(self):
        service=CaseService(self.dsn,schema=self.schema)
        proposal=service.propose(self.worker,self.request())
        service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        with service.connect() as con:
            before=con.execute('SELECT clock_timestamp() AS instant').fetchone()['instant']
        result=service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        with service.connect() as con:
            after=con.execute('SELECT clock_timestamp() AS instant').fetchone()['instant']
            stored=con.execute('SELECT authorized_at FROM action').fetchone()['authorized_at']
        self.assertLessEqual(before,stored);self.assertLessEqual(stored,after)
        self.assertEqual(result['authorized_at'],stored.isoformat().replace('+00:00','Z'))
