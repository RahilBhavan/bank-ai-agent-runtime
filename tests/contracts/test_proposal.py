import copy
from dataclasses import FrozenInstanceError
import json
from pathlib import Path
import unittest

from pydantic import ValidationError

from bank_agent.contracts import (ActionContext, CasePayload, ContractError,
                                  inspect_envelope, parse_request, prepare_proposal)

ROOT = Path(__file__).resolve().parents[2]
ENVELOPE = json.loads((ROOT / "fixtures/acme-v1/proposal.json").read_text())


def request():
    return {"borrower_id": ENVELOPE["resource_id"], **copy.deepcopy(ENVELOPE["payload"])}


def context():
    return ActionContext.model_validate({k: ENVELOPE[k] for k in ActionContext.model_fields})


def prepare(value):
    return prepare_proposal(json.dumps(value).encode(), context(), frozenset({("doc-acme-1", "s1")}))


class ProposalTests(unittest.TestCase):
    def test_real_fixture_prepares_exact_envelope_and_digest(self):
        result = prepare(request())
        self.assertEqual(json.loads(result.canonical_bytes), ENVELOPE)
        self.assertEqual(result.action_hash, "sha256:598a384e6593d57d21380178a939d8de6106f0a6dd4aaed9b3470618c115e690")

    def test_model_cannot_supply_identity_or_other_unknown_fields(self):
        for key in ["subject_id", "tenant_id", "approval_id", "actor_id", "action", "unknown"]:
            value = request()
            value[key] = "spoofed"
            with self.subTest(key=key), self.assertRaisesRegex(ContractError, "schema_invalid"):
                prepare(value)
        value = request()
        value["findings"][0]["evidence_refs"][0]["scope"] = "admin"
        with self.assertRaisesRegex(ContractError, "schema_invalid"):
            prepare(value)

    def test_missing_invalid_or_coerced_fields_rejected(self):
        variants = []
        value = request(); del value["summary"]; variants.append(value)
        value = request(); value["title"] = 17; variants.append(value)
        value = request(); value["borrower_id"] = "../foreign"; variants.append(value)
        value = request(); value["findings"] = []; variants.append(value)
        value = request(); value["findings"][0]["evidence_refs"] = []; variants.append(value)
        for value in variants:
            with self.subTest(value=value), self.assertRaisesRegex(ContractError, "schema_invalid"):
                prepare(value)

    def test_text_limits_and_control_characters(self):
        for key, content in [("title", "x" * 121), ("summary", "x" * 4001),
                             ("title", "hidden\nline"), ("summary", "\ud800"), ("title", " ")]:
            value = request(); value[key] = content
            with self.subTest(key=key), self.assertRaises(ContractError):
                prepare(value)
        value = request(); value["findings"][0]["text"] = "x" * 1001
        with self.assertRaises(ContractError):
            prepare(value)

    def test_global_evidence_count_is_bounded(self):
        value = request()
        value["findings"] = [{"text": "finding", "evidence_refs": [{"artifact_id": f"doc-{i}", "span_id": "s1"}]} for i in range(11)]
        with self.assertRaisesRegex(ContractError, "schema_invalid"):
            prepare(value)

    def test_destination_and_evidence_scope(self):
        value = request(); value["borrower_id"] = "borrower-foreign"
        with self.assertRaisesRegex(ContractError, "resource_mismatch"):
            prepare(value)
        value = request(); value["findings"][0]["evidence_refs"][0]["artifact_id"] = "doc-secret-b"
        with self.assertRaisesRegex(ContractError, "evidence_denied"):
            prepare(value)

    def test_duplicate_invalid_and_oversized_wire_bodies(self):
        for raw in [b'{"borrower_id":"one","borrower_id":"two"}',
                    b'{"x":NaN}', b'{"x":1e400}', b'"\xff"', b' ' * 65537]:
            with self.subTest(raw=raw[:60]), self.assertRaises(ContractError):
                parse_request(raw)

    def test_snapshot_is_deeply_immutable(self):
        result = prepare(request())
        with self.assertRaises(FrozenInstanceError):
            result.action_hash = "replacement"
        with self.assertRaises(ValidationError):
            result.envelope.payload.title = "replacement"
        with self.assertRaises(ValidationError):
            result.envelope.payload.findings[0].evidence_refs[0].artifact_id = "foreign"
        with self.assertRaises(TypeError):
            result.envelope.payload.findings[0] = result.envelope.payload.findings[0]

    def test_inspected_envelope_rejects_bad_versions_and_unknown_fields(self):
        for key, content in [("proposal_version", 1), ("resource_revision", "0"),
                             ("as_of", "2026-99-01T00:00:00Z"), ("as_of", "2026-11-01"),
                             ("schema_version", "v2"), ("policy_hash", "sha256:bad"), ("evil", "extra")]:
            value = copy.deepcopy(ENVELOPE); value[key] = content
            with self.subTest(key=key), self.assertRaises(ContractError):
                inspect_envelope(json.dumps(value).encode())

    def test_schema_is_derived_and_closed_at_nested_boundaries(self):
        schema = CasePayload.model_json_schema()
        self.assertFalse(schema["additionalProperties"])
        self.assertTrue(all(not d.get("additionalProperties", True) for d in schema["$defs"].values()))


if __name__ == "__main__":
    unittest.main()
