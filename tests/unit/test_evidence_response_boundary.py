import hashlib,json,unittest
import traceback
from tests.unit.test_research_http_faults import server


class EvidenceResponseBoundaryTests(unittest.TestCase):
    def test_read_response_hash_scope_and_closed_shape(self):
        body='Synthetic source'
        value={'kind':'evidence_span','trust':'untrusted_source','artifact_id':'doc-a','span_id':'s1',
               'revision':'1','available_at':'2026-11-01T00:00:00Z','body':body,
               'bytes_hash':'sha256:'+hashlib.sha256(body.encode()).hexdigest()}
        raw=b'{"artifact_id":"doc-a","span_id":"s1"}'
        with server(body=json.dumps(value).encode()) as (port,_):
            self.assertEqual(port.read_evidence(None,raw)['body'],body)
        for change in [{'bytes_hash':'sha256:'+'0'*64},{'artifact_id':'doc-other'},
                       {'span_id':'s2'},{'role':'system'},{'trust':'trusted_authority'}]:
            with self.subTest(fields=list(change)):
                with server(body=json.dumps({**value,**change}).encode()) as (port,_):
                    with self.assertRaises(OSError):port.read_evidence(None,raw)
        with server(body=json.dumps({**value,'extra':'RESTRICTED_RESPONSE_CANARY'}).encode()) as (port,_):
            try:port.read_evidence(None,raw)
            except OSError as exc:
                self.assertNotIn('RESTRICTED_RESPONSE_CANARY',''.join(traceback.format_exception(exc)))
            else:self.fail('must reject extra fields')
