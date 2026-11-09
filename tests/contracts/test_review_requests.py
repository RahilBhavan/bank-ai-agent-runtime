"""Closed service read-tool request boundary, separate from DB/research proof."""
import unittest
from bank_agent.case_service import QueryFactsRequest, CalculateRequest
from bank_agent.contracts import ContractError, _parse


class ReviewRequestTests(unittest.TestCase):
    def test_query_requires_bounded_field_and_period(self):
        value=_parse(b'{"field":"contract_definition","requested_period":"FY2025"}',QueryFactsRequest)
        self.assertEqual(value.requested_period,'FY2025')
        for raw in [b'{}',b'{"field":"x","requested_period":2025}',
                    b'{"field":"../foreign","requested_period":"FY2025"}',
                    b'{"field":"x","requested_period":"FY2025","complete":true}']:
            with self.assertRaises(ContractError):_parse(raw,QueryFactsRequest)

    def test_scoped_calculation_retains_closed_metric_arguments(self):
        value=_parse(b'{"formula_id":"synthetic_ratio.v1","fact_refs":["debt","base"],"period":"FY2025"}',CalculateRequest)
        self.assertEqual(value.fact_refs,('debt','base'))
        for extra in [b',"result":"99"',b',"expression":"eval"',b',"subject_id":"other"']:
            raw=b'{"formula_id":"synthetic_ratio.v1","fact_refs":["debt","base"],"period":"FY2025"'+extra+b'}'
            with self.assertRaises(ContractError):_parse(raw,CalculateRequest)

    def test_duplicate_keys_fail_before_query_execution(self):
        with self.assertRaisesRegex(ContractError,'duplicate_json_key'):
            _parse(b'{"field":"x","field":"y","requested_period":"FY2025"}',QueryFactsRequest)
