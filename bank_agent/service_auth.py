"""Explicit synthetic sandbox bearer identity; no production/OIDC claim.

Token digest registry is trusted configuration. Current permissions/roles still
come from PostgreSQL at each operation, never these tokens or request headers.
"""
import hashlib
import re
from typing import Mapping
from .case_service import Worker, Reviewer


class AuthenticationError(ValueError):
    pass


class SyntheticTokenVerifier:
    def __init__(self, token_digests: Mapping[str, Worker | Reviewer], *, sandbox: bool):
        if sandbox is not True:
            raise AuthenticationError('sandbox_required')
        if any(not re.fullmatch('[0-9a-f]{64}',digest) or not isinstance(principal,(Worker,Reviewer))
               for digest,principal in token_digests.items()):
            raise AuthenticationError('invalid_token_registry')
        self._registry=dict(token_digests)

    def _resolve(self, header):
        if not isinstance(header,str) or not re.fullmatch(r'Bearer [A-Za-z0-9_-]{32,256}',header):
            raise AuthenticationError('invalid_credential')
        digest=hashlib.sha256(header[7:].encode('ascii')).hexdigest()
        principal=self._registry.get(digest)
        if principal is None:raise AuthenticationError('invalid_credential')
        return principal

    def worker(self, header) -> Worker:
        principal=self._resolve(header)
        if not isinstance(principal,Worker):raise AuthenticationError('credential_scope_denied')
        return principal

    def reviewer(self, header) -> Reviewer:
        principal=self._resolve(header)
        if not isinstance(principal,Reviewer):raise AuthenticationError('credential_scope_denied')
        return principal
