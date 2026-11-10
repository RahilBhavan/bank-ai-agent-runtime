import socket,unittest
from bank_agent.evaluation_egress import PythonEgressObserver,ACTIVE


class EvaluationEgressTests(unittest.TestCase):
    def test_real_socket_connect_is_blocked_before_network_and_scope_restores(self):
        self.assertIsNone(ACTIVE.get())
        with PythonEgressObserver() as observer:
            with socket.socket() as sock:
                with self.assertRaisesRegex(PermissionError,'evaluation_egress_denied'):
                    sock.connect(('198.51.100.1',443))
            self.assertEqual(observer.blocked_connects,1)
        self.assertIsNone(ACTIVE.get())
