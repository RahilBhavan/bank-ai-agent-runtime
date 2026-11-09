"""Numeric loopback HTTP server; avoids reverse-DNS work at server startup."""
from http.server import ThreadingHTTPServer
from socketserver import TCPServer


class LoopbackHTTPServer(ThreadingHTTPServer):
    def server_bind(self):
        if self.server_address[0]!='127.0.0.1':raise ValueError('loopback_sandbox_required')
        TCPServer.server_bind(self)
        self.server_name='127.0.0.1'
        self.server_port=self.server_address[1]
