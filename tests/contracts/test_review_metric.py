"""Developer-authored protocol oracles; no bank semantic validation."""
import json
import unittest
from dataclasses import replace
from bank_agent.review_metric import Fact, MetricScope, calculate_review_metric


class ReviewMetricTests(unittest.TestCase):
    def setUp(self):
        self.scope = MetricScope('t-a', 'issuer-a', 'FY2025', '2026-01-01T00:00:00Z',
                                 frozenset({('doc-a', 's1'), ('doc-a', 's2')}))
        self.facts = {
            'debt': Fact('debt', '1', '10', 'USD', 't-a', 'issuer-a', 'FY2025',
                         'doc-a', 's1', '2025-12-01T00:00:00Z', 'sha256:' + '1' * 64),
            'base': Fact('base', '3', '10', 'USD', 't-a', 'issuer-a', 'FY2025',
                         'doc-a', 's2', '2025-12-01T00:00:00Z', 'sha256:' + '2' * 64),
        }

    def run_tool(self, **changes):
        args = dict(formula_id='synthetic_ratio.v1', fact_refs=['debt', 'base'])
        args.update(changes)
        return calculate_review_metric(json.dumps(args).encode(), self.scope, self.facts)

    def test_exact_rational_and_receipt_stability(self):
        result = self.run_tool()
        self.assertEqual(result['kind'], 'calculated')
        receipt = result['receipt']
        self.assertEqual(receipt['result'], {'numerator': '1', 'denominator': '3', 'unit': 'ratio'})
        self.assertEqual(receipt['display'], {'value': '0.33', 'rounding_rule': 'half_even_2dp.v1'})
        self.assertEqual(result, self.run_tool())
        self.assertNotEqual(receipt['receipt_hash'], self.run_tool(fact_refs=['base', 'debt'])['receipt']['receipt_hash'])

    def test_no_answer_or_expression_from_model(self):
        for extra in ({'result': '7'}, {'expression': '__import__("os")'}, {'tenant_id': 't-b'}):
            self.assertEqual(self.run_tool(**extra), {'kind': 'error', 'code': 'schema_invalid'})
        self.assertEqual(self.run_tool(formula_id='covenant.v1'),
                         {'kind': 'unresolved', 'code': 'definition_unapproved'})

    def test_scope_cutoff_and_acl_rejection(self):
        for change in ({'tenant_id': 't-b'}, {'issuer_id': 'issuer-b'}, {'period': 'FY2024'},
                       {'available_at': '2027-01-01T00:00:00Z'}, {'span_id': 'secret'}):
            self.facts['debt'] = replace(self.facts['debt'], **change)
            self.assertEqual(self.run_tool(), {'kind': 'error', 'code': 'fact_ineligible'})
            self.setUp()

    def test_missing_units_and_zero_denominator(self):
        self.assertEqual(self.run_tool(fact_refs=['missing', 'base']),
                         {'kind': 'unresolved', 'code': 'not_in_eligible_evidence'})
        self.facts['debt'] = replace(self.facts['debt'], unit='EUR')
        self.assertEqual(self.run_tool(), {'kind': 'error', 'code': 'unit_mismatch'})
        self.setUp()
        self.facts['base'] = replace(self.facts['base'], numerator='0')
        self.assertEqual(self.run_tool(), {'kind': 'unresolved', 'code': 'zero_denominator'})

    def test_half_even_rounding_without_float(self):
        for numerator, expected in [('1', '0.12'), ('3', '0.38'), ('-1', '-0.12')]:
            self.facts['debt'] = replace(self.facts['debt'], numerator=numerator, denominator='8')
            self.facts['base'] = replace(self.facts['base'], numerator='1', denominator='1')
            self.assertEqual(self.run_tool()['receipt']['display']['value'], expected)

    def test_boundary_limits_and_duplicate_keys(self):
        for raw in (b'{"formula_id":"synthetic_ratio.v1","formula_id":"bad","fact_refs":[]}',
                    b'{"formula_id":"synthetic_ratio.v1","fact_refs":[1,2]}',
                    b'{}', b'[]', b'x' * 65537):
            self.assertEqual(calculate_review_metric(raw, self.scope, self.facts)['kind'], 'error')
        self.facts['debt'] = replace(self.facts['debt'], numerator='1' * 65)
        self.assertEqual(self.run_tool(), {'kind': 'error', 'code': 'invalid_source_fact'})
