"""Owned loopback fault server: no provider, database or remote requests."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler
import threading
import time
import unittest
from bank_agent.loopback_http import LoopbackHTTPServer
from bank_agent.research_http import ResearchHTTPPort
from bank_agent.case_service import ServiceError


@contextmanager
def server(status=200,body=b'{}',*,declared=None,delay=False,headers=None):
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.0'
        def log_message(self,*args):pass
        def do_POST(self):
            calls.append(self.path)
            self.rfile.read(int(self.headers['Content-Length']))
            self.send_response(status)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body) if declared is None else declared))
            for k,v in (headers or {}).items():self.send_header(k,v)
            self.end_headers()
            try:
                if delay:
                    for byte in body:
                        self.wfile.write(bytes([byte]));self.wfile.flush();time.sleep(0.04)
                else:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
    http=LoopbackHTTPServer(('127.0.0.1',0),Handler);http.daemon_threads=True
    thread=threading.Thread(target=http.serve_forever,kwargs={'poll_interval':0.01});thread.start()
    try:yield ResearchHTTPPort(host='127.0.0.1',port=http.server_port,token='z'*40,sandbox=True,timeout=0.15),calls
    finally:http.shutdown();http.server_close();thread.join(2)


class ResearchHTTPFaultTests(unittest.TestCase):
    def test_truncated_declared_body_rejected_even_when_json_is_complete(self):
        with server(body=b'{}',declared=50) as (port,calls):
            with self.assertRaises(OSError):port.begin_proposal(None)
            self.assertEqual(len(calls),1)

    def test_redirect_does_not_follow_or_retry(self):
        with server(302,headers={'Location':'http://127.0.0.1:1/secret'}) as (port,calls):
            with self.assertRaises(OSError):port.begin_proposal(None)
            self.assertEqual(calls,['/v1/research/begin'])

    def test_large_duplicate_and_nonobject_json_rejected(self):
        for body in [b' '*65537,b'{"a":1,"a":2}',b'[]']:
            with server(body=body) as (port,calls):
                with self.assertRaises(OSError):
                    port.read_evidence(None,b'{"artifact_id":"doc-a","span_id":"s1"}')
                self.assertEqual(len(calls),1)

    def test_total_body_deadline_not_reset_by_trickle(self):
        with server(body=b'{"abcdef":123456789}',delay=True) as (port,calls):
            started=time.monotonic()
            with self.assertRaises(OSError):port.begin_proposal(None)
            self.assertLess(time.monotonic()-started,0.6)
            self.assertEqual(len(calls),1)

    def test_denial_redacts_server_content(self):
        for status in [400,401,403,404]:
            with server(status,body=b'{"secret":"must-not-echo"}') as (port,calls):
                with self.assertRaises(ServiceError) as caught:port.begin_proposal(None)
                self.assertNotIn('must-not-echo',str(caught.exception));self.assertEqual(len(calls),1)
