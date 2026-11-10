import json,traceback,unittest
from tests.unit.test_research_http_faults import server


class QueryResponseBoundaryTests(unittest.TestCase):
    def test_query_result_is_closed_typed_and_failure_does_not_echo_content(self):
        value={'kind':'query_result','complete':False,'evidence_refs':[],
               'scope_ref':{'query_receipt_id':'query_1','query_receipt_hash':'sha256:'+'a'*64}}
        raw=b'{"field":"contract_definition","requested_period":"FY2025"}'
        with server(body=json.dumps(value).encode()) as (port,_):
            self.assertFalse(port.query_review_facts(None,raw)['complete'])
        for change in [{'complete':'false'},{'kind':'approval_recorded'},
                       {'scope_ref':{'query_receipt_id':'query_1','query_receipt_hash':'bad'}},
                       {'evidence_refs':[{'artifact_id':'doc-a','span_id':'s1','subject_id':'rita'}]},
                       {'extra':'RESTRICTED_QUERY_CANARY'}]:
            with self.subTest(fields=list(change)):
                with server(body=json.dumps({**value,**change}).encode()) as (port,_):
                    try:port.query_review_facts(None,raw)
                    except OSError as exc:
                        self.assertNotIn('RESTRICTED_QUERY_CANARY',''.join(traceback.format_exception(exc)))
                    else:self.fail('invalid query result accepted')
