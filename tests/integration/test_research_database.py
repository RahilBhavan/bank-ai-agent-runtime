"""Actual non-superuser PostgreSQL sessions; local fixture socket trust is explicit."""
import json
import psycopg
from psycopg.conninfo import conninfo_to_dict
from bank_agent.case_service import CaseService
from bank_agent.model_protocol import ScriptedAdapter
from bank_agent.research_database import research_database_role
from bank_agent.research_process import research_service_process
from bank_agent.research_runtime import research_case
from .support import DatabaseFixture
from .test_research_runtime import event


class ResearchDatabaseTests(DatabaseFixture):
    def role(self):
        return research_database_role(socket_dir=conninfo_to_dict(self.dsn)['host'],schema=self.schema,sandbox=True)

    def test_restricted_service_prepares_but_sql_and_approval_cannot_authorize_cases(self):
        with self.role() as dsn:
            role=conninfo_to_dict(dsn)['user'];service=CaseService(dsn,schema=self.schema)
            with service.connect() as con:
                flags=con.execute('SELECT rolsuper,rolcreaterole,rolcreatedb,rolbypassrls FROM pg_roles WHERE rolname=current_user').fetchone()
                self.assertFalse(any(flags.values()))
            service.begin_proposal(self.worker)
            self.assertTrue(service.list_evidence_spans(self.worker,b'{}')['spans'])
            service.query_review_facts(self.worker,b'{"field":"contract_definition","requested_period":"FY2025"}')
            proposal=service.propose(self.worker,self.request())
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
            self.service.approve(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
            for statement in ["INSERT INTO credit_case DEFAULT VALUES",'INSERT INTO approval DEFAULT VALUES',
                    'INSERT INTO journal_event DEFAULT VALUES','INSERT INTO action DEFAULT VALUES',
                    'UPDATE membership SET active=false','UPDATE resource SET revision=revision',
                    'UPDATE research_run SET cancelled=false','UPDATE tenant_security SET policy_version=policy_version',
                    'UPDATE approval SET consumed_action_id=NULL', 'SET ROLE postgres']:
                with self.subTest(statement=statement), self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    with service.connect() as con:con.execute(statement)
            self.assertEqual(self.service.observe_counts()['cases'],0)
            self.assertEqual(self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])['kind'],'committed')
        with self.service.connect() as con:
            self.assertIsNone(con.execute('SELECT 1 FROM pg_roles WHERE rolname=%s',(role,)).fetchone())

    def test_spawned_http_uses_restricted_login_and_cleanup_on_error(self):
        role=None
        with self.assertRaisesRegex(RuntimeError,'fixture interruption'):
            with self.role() as dsn:
                role=conninfo_to_dict(dsn)['user']
                with research_service_process(dsn=dsn,schema=self.schema,worker=self.worker,
                        token='d'*40,sandbox=True) as port:
                    result=research_case(ScriptedAdapter([event('list_evidence_spans',{}),
                        event('read_evidence',{'artifact_id':'doc-acme-1','span_id':'s1'}),
                        event('propose_case',json.loads(self.request()))]),port,None)
                    self.assertEqual(result['kind'],'proposal_prepared')
                    self.assertEqual(self.service.observe_counts()['cases'],0)
                raise RuntimeError('fixture interruption')
        with self.service.connect() as con:
            self.assertIsNone(con.execute('SELECT 1 FROM pg_roles WHERE rolname=%s',(role,)).fetchone())

    def test_research_role_cannot_restore_revoked_approval(self):
        from bank_agent.case_service import ServiceError
        proposal=self.approved()
        self.service.revoke_approval(self.reviewer,proposal['proposal_id'],proposal['action_hash'])
        with self.role() as dsn:
            service=CaseService(dsn,schema=self.schema)
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                with service.connect() as con:con.execute('UPDATE approval SET revoked=false')
        with self.assertRaisesRegex(ServiceError,'approval_revoked'):
            self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_owned_entry_point_scopes_role_and_service_lifetime_together(self):
        from bank_agent.research_process import owned_research_service
        def roles():
            with self.service.connect() as con:
                return {row['rolname'] for row in con.execute("SELECT rolname FROM pg_roles WHERE rolname LIKE 'research_%'")}
        before=roles()
        with owned_research_service(socket_dir=conninfo_to_dict(self.dsn)['host'],schema=self.schema,
                worker=self.worker,token='o'*40,sandbox=True) as port:
            self.assertEqual(len(roles()-before),1)
            result=research_case(ScriptedAdapter([event('list_evidence_spans',{}),
                event('propose_case',json.loads(self.request()))]),port,None)
            self.assertEqual(result['kind'],'proposal_prepared')
            self.assertFalse(hasattr(port,'_dsn'))
            self.assertFalse(hasattr(port,'approve'))
        self.assertEqual(roles(),before)
        with self.assertRaises(OSError):port.begin_proposal(None)
        self.assertEqual(self.service.observe_counts()['cases'],0)
