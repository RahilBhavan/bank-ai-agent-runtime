"""RFC 8785 section 3.2 examples plus authored approval-binding regressions."""
import copy
import json
from pathlib import Path
import unittest

from bank_agent.contracts import (ContractError, canonical_json, inspect_envelope,
                                  require_approval_binding)

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "fixtures/acme-v1/proposal.json").read_bytes()


class CanonicalizationTests(unittest.TestCase):
    def test_rfc_number_serialization_sample(self):
        sample = {"numbers": [333333333.33333329, 1e30, 4.50, 2e-3, 1e-27]}
        self.assertEqual(canonical_json(sample), b'{"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27]}')

    def test_rfc_property_sorting_is_utf16(self):
        sample = {"\u20ac": 0, "\r": 1, "\ufb33": 2, "1": 3, "\U0001f600": 4, "\u0080": 5, "\u00f6": 6}
        result = json.loads(canonical_json(sample))
        self.assertEqual(list(result), ["\r", "1", "\u0080", "\u00f6", "\u20ac", "\U0001f600", "\ufb33"])

    def test_strings_escapes_and_negative_zero(self):
        self.assertEqual(canonical_json({"b": -0.0, "a": "\n\u000f\\\""}), b'{"a":"\\n\\u000f\\\\\\\"","b":0}')
        self.assertNotEqual(canonical_json("\u00e9"), canonical_json("e\u0301"))

    def test_unsupported_numbers_and_surrogates_fail_closed(self):
        for value in [float("nan"), float("inf"), float("-inf"), 2**53, "\ud800", {1: "bad"}]:
            with self.subTest(value=repr(value)), self.assertRaises(ContractError):
                canonical_json(value)

    def test_key_order_does_not_change_approved_action(self):
        first = inspect_envelope(RAW)
        shuffled = json.dumps(dict(reversed(list(json.loads(RAW).items())))).encode()
        second = inspect_envelope(shuffled)
        self.assertEqual(first.canonical_bytes, second.canonical_bytes)
        require_approval_binding(second, first.action_hash, first.envelope.proposal_version)

    def test_every_scope_field_and_payload_are_bound(self):
        original = inspect_envelope(RAW)
        changes = {"tenant_id": "t-b", "subject_id": "bob", "actor_id": "worker-2", "run_id": "run-2",
                   "proposal_id": "proposal-2", "proposal_version": "2", "action_id": "action-2",
                   "idempotency_key": "operation-2", "resource_id": "borrower-beta", "resource_revision": "8",
                   "policy_version": "policy-2", "policy_hash": "sha256:" + "0" * 64,
                   "as_of": "2026-11-03T00:00:00Z", "evidence_manifest_hash": "sha256:" + "1" * 64}
        payload = copy.deepcopy(original.envelope.payload.model_dump(mode="json"))
        payload["summary"] += " Changed."
        changes["payload"] = payload
        for key, value in changes.items():
            changed = json.loads(RAW); changed[key] = value
            proposal = inspect_envelope(json.dumps(changed).encode())
            with self.subTest(key=key):
                self.assertNotEqual(original.action_hash, proposal.action_hash)
                with self.assertRaises(ContractError):
                    require_approval_binding(proposal, original.action_hash, original.envelope.proposal_version)


if __name__ == "__main__":
    unittest.main()
