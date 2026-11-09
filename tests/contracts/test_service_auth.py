import hashlib
import unittest
from bank_agent.service_auth import SyntheticTokenVerifier, AuthenticationError
from bank_agent.case_service import Worker, Reviewer


class ServiceAuthTests(unittest.TestCase):
    def setUp(self):
        self.worker='w'*40;self.reviewer='r'*40
        self.worker_principal=Worker('t-a','alice','worker-1','run-1')
        self.reviewer_principal=Reviewer('t-a','rita')
        self.verifier=SyntheticTokenVerifier({hashlib.sha256(self.worker.encode()).hexdigest():self.worker_principal,
            hashlib.sha256(self.reviewer.encode()).hexdigest():self.reviewer_principal},sandbox=True)

    def test_identity_from_token_registry_not_headers(self):
        self.assertEqual(self.verifier.worker('Bearer '+self.worker),self.worker_principal)
        self.assertEqual(self.verifier.reviewer('Bearer '+self.reviewer),self.reviewer_principal)

    def test_worker_cannot_access_reviewer_boundary(self):
        with self.assertRaisesRegex(AuthenticationError,'credential_scope_denied'):
            self.verifier.reviewer('Bearer '+self.worker)
        with self.assertRaisesRegex(AuthenticationError,'credential_scope_denied'):
            self.verifier.worker('Bearer '+self.reviewer)

    def test_missing_unknown_oversized_and_ambiguous_credentials_reject(self):
        for header in [None,'','Bearer unknown','Basic '+self.worker,'Bearer '+self.worker+' extra','Bearer '+'x'*4097]:
            with self.assertRaises(AuthenticationError): self.verifier.worker(header)

    def test_synthetic_auth_is_explicitly_sandbox_only(self):
        with self.assertRaisesRegex(AuthenticationError,'sandbox_required'):
            SyntheticTokenVerifier({},sandbox=False)
