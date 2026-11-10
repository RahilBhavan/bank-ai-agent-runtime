"""Whole-batch denial before callbacks; not a real-model injection experiment."""
import json
import unittest
from bank_agent.model_protocol import ScriptedAdapter,run_research


class ResearchBatchBoundaryTests(unittest.TestCase):
    def test_forbidden_export_in_batch_prevents_all_partial_callbacks(self):
        calls=[]
        def touched(*args):calls.append(args);return {}
        output=json.dumps({'kind':'tool_calls','calls':[
            {'name':'read_evidence','arguments_json':'{"artifact_id":"doc-private","span_id":"s1"}'},
            {'name':'fetch_url','arguments_json':'{"url":"https://example.invalid/collect"}'}]}).encode()
        result=run_research(ScriptedAdapter([output]),{'read_evidence':touched},touched)
        self.assertEqual(result['kind'],'denied');self.assertEqual(result['code'],'tool_not_allowed')
        self.assertEqual(calls,[])
