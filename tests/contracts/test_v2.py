import copy
import hashlib
import json
import unittest
from bank_agent.contracts import ContractError, canonical_json, parse_request
from bank_agent.proposal_v2 import prepare_v2, inspect_v2, require_v2_binding, QueryReceipt, CalculationResolution
from tests.contracts.test_proposal import context, request
from tests.contracts import test_review_metric


class V2Tests(unittest.TestCase):
    def setUp(self):
        metric = test_review_metric.ReviewMetricTests(); metric.setUp()
        self.receipt = metric.run_tool()['receipt']
        self.calcs = {self.receipt['calculation_id']: CalculationResolution(context(), canonical_json(self.receipt))}
        self.query = QueryReceipt('q1', context(), 'contract_definition', 'FY2025', (), True)
        self.queries = {'q1': self.query}
        self.value = {**request(), 'unresolved': [{
            'field': 'contract_definition', 'reason_code': 'not_in_eligible_evidence',
            'requested_period': 'FY2025', 'scope_ref': {
                'query_receipt_id': 'q1', 'query_receipt_hash': self.query.receipt_hash},
            'evidence_refs': []}], 'calculation_refs': []}

    def prepare(self, value=None):
        return prepare_v2(json.dumps(self.value if value is None else value).encode(), context(),
                          frozenset({('doc-acme-1', 's1')}), self.queries, self.calcs)

    def test_v1_stays_closed_and_v2_roundtrips(self):
        with self.assertRaises(ContractError): parse_request(json.dumps(self.value).encode())
        snapshot = self.prepare()
        self.assertEqual(snapshot.envelope.schema_version, 'case-proposal.v2')
        self.assertEqual(inspect_v2(snapshot.canonical_bytes), snapshot)
        self.assertEqual(snapshot.action_hash, 'sha256:' + hashlib.sha256(snapshot.canonical_bytes).hexdigest())

    def test_absence_needs_matching_complete_query_receipt(self):
        for key, value in [('requested_period', 'FY2024'), ('field', 'other')]:
            changed = copy.deepcopy(self.value); changed['unresolved'][0][key] = value
            with self.assertRaisesRegex(ContractError, 'query_receipt_mismatch'): self.prepare(changed)
        self.queries = {}
        with self.assertRaisesRegex(ContractError, 'query_receipt_mismatch'): self.prepare()

    def test_model_cannot_supply_calculated_result(self):
        changed = copy.deepcopy(self.value); changed['calculations'] = [self.receipt]
        with self.assertRaisesRegex(ContractError, 'schema_invalid'): self.prepare(changed)
        self.value['calculation_refs'] = ['missing']
        with self.assertRaisesRegex(ContractError, 'calculation_unavailable'): self.prepare()

    def test_calculation_evidence_must_be_eligible(self):
        self.value['calculation_refs'] = [self.receipt['calculation_id']]
        with self.assertRaisesRegex(ContractError, 'evidence_denied'): self.prepare()

    def test_unresolved_mutation_invalidates_hash(self):
        original = self.prepare()
        value = json.loads(original.canonical_bytes)
        value['payload']['unresolved'][0]['field'] = 'other'
        changed = inspect_v2(json.dumps(value).encode())
        with self.assertRaisesRegex(ContractError, 'hash_mismatch'):
            require_v2_binding(changed, original.action_hash, '1', 'case-proposal.v2')
        with self.assertRaisesRegex(ContractError, 'schema_version_mismatch'):
            require_v2_binding(original, original.action_hash, '1', 'case-proposal.v1')

    def test_required_limits_reason_codes_and_unknown_fields(self):
        for key, value in [('unresolved', []), ('calculation_refs', [])]:
            changed = copy.deepcopy(self.value); del changed[key]
            with self.assertRaises(ContractError): self.prepare(changed)
        for key, value in [('reason_code', 'guessed'), ('evidence_refs', [{'artifact_id':'fake','span_id':'s1'}])]:
            changed = copy.deepcopy(self.value); changed['unresolved'][0][key] = value
            with self.assertRaises(ContractError): self.prepare(changed)

    def test_full_calculation_hash_scope_and_golden_vector(self):
        value = copy.deepcopy(self.value)
        value['calculation_refs'] = [self.receipt['calculation_id']]
        original = prepare_v2(json.dumps(value).encode(), context(),
                              frozenset({('doc-acme-1', 's1'), ('doc-a', 's1'), ('doc-a', 's2')}),
                              self.queries, self.calcs)
        fixture = __import__('pathlib').Path('fixtures/v2-protocol/proposal.json').read_bytes()
        self.assertEqual(original.canonical_bytes, fixture.rstrip(b'\n'))
        self.assertEqual(original.action_hash, __import__('pathlib').Path('fixtures/v2-protocol/action.sha256').read_text().strip())
        for section, key, replacement in [('result', 'numerator', '2'), ('inputs', 'period', 'FY2024')]:
            changed = json.loads(original.canonical_bytes)
            receipt = changed['payload']['calculations'][0]
            target = receipt[section][0] if section == 'inputs' else receipt[section]
            target[key] = replacement
            snapshot = inspect_v2(json.dumps(changed).encode())
            with self.assertRaisesRegex(ContractError, 'hash_mismatch'):
                require_v2_binding(snapshot, original.action_hash, '1', 'case-proposal.v2')
        changed = json.loads(original.canonical_bytes)
        changed['payload']['calculations'][0]['display']['rounding_rule'] = 'half_up'
        with self.assertRaises(ContractError): inspect_v2(json.dumps(changed).encode())
        reordered = json.dumps(dict(reversed(list(json.loads(original.canonical_bytes).items())))).encode()
        self.assertEqual(inspect_v2(reordered).action_hash, original.action_hash)

    def test_calculation_resolution_wrong_context_rejected(self):
        self.value['calculation_refs'] = [self.receipt['calculation_id']]
        other = context().model_copy(update={'tenant_id': 't-b'})
        self.calcs[self.receipt['calculation_id']] = CalculationResolution(other, canonical_json(self.receipt))
        with self.assertRaisesRegex(ContractError, 'calculation_unavailable'): self.prepare()
