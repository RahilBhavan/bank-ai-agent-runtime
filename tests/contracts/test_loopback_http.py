"""The sandbox's numeric loopback bind must not invoke reverse DNS."""
from http.server import BaseHTTPRequestHandler
import unittest
from unittest.mock import patch

from bank_agent.loopback_http import LoopbackHTTPServer


class LoopbackHTTPTests(unittest.TestCase):
    def test_literal_bind_works_with_reverse_dns_unavailable(self):
        with patch('socket.getfqdn',side_effect=AssertionError('reverse DNS must not be called')):
            server=LoopbackHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler)
        try:
            self.assertEqual(server.server_name,'127.0.0.1')
            self.assertGreater(server.server_port,0)
        finally:server.server_close()

    def test_wildcard_or_remote_bind_rejected(self):
        for host in ['0.0.0.0','localhost','192.0.2.1']:
            with self.assertRaisesRegex(ValueError,'loopback_sandbox_required'):
                LoopbackHTTPServer((host,0),BaseHTTPRequestHandler)
