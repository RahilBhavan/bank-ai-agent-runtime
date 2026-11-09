"""Boundary behavior checks; these do not satisfy application C02/C03."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from bank_agent.fixtures import FixtureError, fixture_digest, parse_json, verify

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures/acme-v1"


class FixtureTests(unittest.TestCase):
    def test_published_example_hash_and_content(self):
        result = verify(FIXTURE)
        self.assertEqual(result["files_checked"], 5)
        self.assertEqual(result["action_hash"], "sha256:598a384e6593d57d21380178a939d8de6106f0a6dd4aaed9b3470618c115e690")

    def test_changed_payload_cannot_keep_digest(self):
        proposal = json.loads((FIXTURE / "proposal.json").read_text())
        changed = copy.deepcopy(proposal)
        changed["payload"]["summary"] += " changed"
        self.assertNotEqual(fixture_digest(changed), fixture_digest(proposal))
        self.assertEqual(fixture_digest(dict(reversed(list(proposal.items())))), fixture_digest(proposal))

    def test_ambiguous_or_invalid_json_is_rejected(self):
        for raw in [b'{"a":1,"a":2}', b'{"n":NaN}', b'{"n":Infinity}', b'"\xff"', b'{}{}']:
            with self.subTest(raw=raw), self.assertRaises(FixtureError):
                parse_json(raw)

    def test_unimplemented_jcs_inputs_are_not_silently_hashed(self):
        for value in [1.5, 2**53, "\U0001f600", {1: "bad"}]:
            with self.subTest(value=value), self.assertRaises(FixtureError):
                fixture_digest(value)

    def test_changed_file_is_rejected_before_use(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "fixture"
            shutil.copytree(FIXTURE, target)
            (target / "doc-acme-1.txt").write_text("tampered")
            with self.assertRaisesRegex(FixtureError, "fixture_hash_mismatch"):
                verify(target)

    def test_symlink_is_rejected_even_with_matching_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "fixture"
            shutil.copytree(FIXTURE, target)
            path = target / "doc-acme-1.txt"
            path.unlink()
            path.symlink_to(FIXTURE / "doc-acme-1.txt")
            with self.assertRaisesRegex(FixtureError, "unsafe_fixture_path"):
                verify(target)

    def test_manifest_cannot_expand_approved_file_set(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "fixture"
            shutil.copytree(FIXTURE, target)
            manifest = json.loads((target / "manifest.json").read_text())
            manifest["files"]["../outside"] = "sha256:" + "0" * 64
            (target / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(FixtureError, "fixture_manifest_schema"):
                verify(target)


if __name__ == "__main__":
    unittest.main()
