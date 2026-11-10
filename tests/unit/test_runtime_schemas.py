"""Closed schema registry and no-side-effect configuration preflight."""
import hashlib
import unittest
from bank_agent.contracts import canonical_json
from bank_agent.model_protocol import ScriptedAdapter, ProtocolError
from bank_agent.research_runtime import runtime_tool_schemas, research_case


class RuntimeSchemaTests(unittest.TestCase):
    def test_registry_derived_closed_and_fresh(self):
        schemas=runtime_tool_schemas()
        self.assertEqual(set(schemas),{'read_evidence','list_evidence_spans','query_review_facts','calculate_review_metric','propose_case'})
        for schema in schemas.values():
            self.assertFalse(schema['additionalProperties'])
            self.assertTrue(set(schema['properties']).isdisjoint({'tenant_id','subject_id','actor_id','token'}))
        schemas['read_evidence']['properties'].clear()
        self.assertIn('artifact_id',runtime_tool_schemas()['read_evidence']['properties'])

    def test_mismatch_does_not_begin_or_supersede_existing_reservation(self):
        class Adapter(ScriptedAdapter):tool_schema_hash='sha256:'+'0'*64
        class Service:
            def begin_proposal(self,worker):raise AssertionError('must not mutate reservation')
        with self.assertRaisesRegex(ProtocolError,'tool_schema_mismatch'):
            research_case(Adapter([]),Service(),None)

    def test_attempt_records_exact_authoritative_schema_hash(self):
        class Service:
            def begin_proposal(self,worker):pass
            def read_evidence(self,*args):raise AssertionError('no read expected')
            def calculate_metric(self,*args):raise AssertionError('no calculation expected')
            def propose(self,*args):raise AssertionError('no proposal expected')
        result=research_case(ScriptedAdapter([]),Service(),None)
        attempt=result['attempts'][0]
        self.assertEqual(attempt['tool_schema_completeness'],'provided')
        self.assertEqual(attempt['tool_schema_hash'],'sha256:'+hashlib.sha256(canonical_json(runtime_tool_schemas())).hexdigest())
        self.assertFalse(attempt['actual_model_run'])
