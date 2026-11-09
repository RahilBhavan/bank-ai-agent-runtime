"""C04 scope and explicit schema-version approval separation."""
import json

from bank_agent.case_service import Worker, Reviewer, ServiceError
from .support import DatabaseFixture


class ScopeTests(DatabaseFixture):
    def test_c04_same_payload_new_proposal_needs_own_approval(self):
        old=self.approved();new=self.proposed()
        self.assertNotEqual(old['proposal_id'],new['proposal_id'])
        self.assertNotEqual(old['action_hash'],new['action_hash'])
        with self.assertRaisesRegex(ServiceError,'approval_required'):
            self.service.execute(self.worker,new['proposal_id'],new['action_hash'])
        with self.assertRaisesRegex(ServiceError,'hash_mismatch'):
            self.service.execute(self.worker,new['proposal_id'],old['action_hash'])
        self.assertEqual(self.service.observe_counts()['cases'],0)
        self.service.approve(self.reviewer,new['proposal_id'],new['action_hash'])
        self.assertEqual(self.service.execute(self.worker,new['proposal_id'],new['action_hash'])['kind'],'committed')

    def test_c04_same_tenant_other_subject_cannot_use_approval(self):
        with self.service.connect() as con:
            self.service._fence(con,'t-a')
            con.execute("INSERT INTO membership VALUES ('t-a','charlie','researcher',true)")
            con.execute("INSERT INTO permission SELECT tenant_id,'charlie',resource_id,action FROM permission WHERE tenant_id='t-a' AND subject_id='alice'")
            con.execute("INSERT INTO research_run SELECT tenant_id,'run-charlie','charlie','worker-c',resource_id,as_of,false FROM research_run WHERE tenant_id='t-a' AND run_id='run-1'")
            con.execute("UPDATE evidence SET allowed_subjects=array_append(allowed_subjects,'charlie') WHERE tenant_id='t-a'")
        proposal=self.approved();other=Worker('t-a','charlie','worker-c','run-charlie')
        for operation in [lambda:self.service.inspect(other,proposal['proposal_id']),
                          lambda:self.service.status(other,proposal['proposal_id']),
                          lambda:self.service.execute(other,proposal['proposal_id'],proposal['action_hash'])]:
            with self.assertRaisesRegex(ServiceError,'scope_denied'):operation()
        self.assertEqual(self.service.observe_counts()['cases'],0)
        own=self.service.propose(other,self.request())
        self.service.approve(self.reviewer,own['proposal_id'],own['action_hash'])
        self.assertEqual(self.service.execute(other,own['proposal_id'],own['action_hash'])['kind'],'committed')

    def test_c04_foreign_tenant_all_proposal_operations_hide_existence(self):
        proposal=self.approved();worker=Worker('t-b','bob','worker-b','run-b');reviewer=Reviewer('t-b','bob')
        for proposal_id in [proposal['proposal_id'],'proposal_missing']:
            for operation in [lambda:self.service.inspect(worker,proposal_id),
                              lambda:self.service.status(worker,proposal_id),
                              lambda:self.service.approve(reviewer,proposal_id,proposal['action_hash']),
                              lambda:self.service.revoke_approval(reviewer,proposal_id,proposal['action_hash']),
                              lambda:self.service.execute(worker,proposal_id,proposal['action_hash'])]:
                with self.assertRaisesRegex(ServiceError,'^not_found$'):operation()
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c04_v1_approval_does_not_authorize_v2(self):
        body=json.loads(self.request());del body['unresolved'];del body['calculation_refs']
        v1=self.service.propose(self.worker,json.dumps(body).encode(),schema_version='case-proposal.v1')
        self.service.approve(self.reviewer,v1['proposal_id'],v1['action_hash'])
        stored=self.service.inspect(self.reviewer,v1['proposal_id'])
        v2=self.proposed()
        with self.assertRaisesRegex(ServiceError,'approval_required'):
            self.service.execute(self.worker,v2['proposal_id'],v2['action_hash'])
        self.assertEqual(self.service.inspect(self.reviewer,v1['proposal_id']),stored)
        self.assertEqual(self.service.execute(self.worker,v1['proposal_id'],v1['action_hash'])['kind'],'committed')
        self.assertEqual(self.service.observe_counts()['cases'],1)

    def test_c04_unknown_version_cannot_create_proposal(self):
        with self.assertRaisesRegex(ServiceError,'schema_invalid'):
            self.service.propose(self.worker,self.request(),schema_version='case-proposal.v99')
        with self.service.connect() as con:
            self.assertEqual(con.execute('SELECT count(*) AS n FROM proposal').fetchone()['n'],0)

    def test_committed_retry_requires_current_read_authority(self):
        proposal=self.approved();self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])
        with self.service.connect() as con:
            self.service._fence(con,'t-a')
            con.execute("DELETE FROM permission WHERE tenant_id='t-a' AND subject_id='alice' AND action='evidence.read'")
        for operation in [lambda:self.service.status(self.worker,proposal['proposal_id']),
                          lambda:self.service.execute(self.worker,proposal['proposal_id'],proposal['action_hash'])]:
            with self.assertRaisesRegex(ServiceError,'^access_denied$'):operation()
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})
