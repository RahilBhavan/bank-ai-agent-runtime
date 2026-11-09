"""Load a frozen, integrity-checked synthetic fixture set; never grant authority."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


class FixtureError(ValueError):
    """Invalid fixture boundary input, safe to report without source content."""


def _pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in items:
        if key in result:
            raise FixtureError("duplicate_json_key")
        result[key] = value
    return result


def parse_json(raw: bytes) -> Any:
    """Reject ambiguous JSON before using its values for provenance."""
    if len(raw) > 65536:
        raise FixtureError("fixture_too_large")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                          parse_constant=lambda _: _reject_constant(),
                          parse_float=_finite_float)
    except FixtureError:
        raise
    except (ValueError, RecursionError) as exc:
        raise FixtureError("invalid_fixture_json") from exc


def _finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise FixtureError("nonfinite_json_number")
    return value


def _reject_constant() -> None:
    raise FixtureError("nonfinite_json_number")


def byte_digest(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def fixture_digest(value: Any) -> str:
    """Digest only the ASCII/safe-integer fixture subset, NOT a general JCS API.

    S1-contracts must implement/validate RFC 8785 for all supported inputs.
    This subset matches the published planning example without silent rounding.
    """
    def check(item: Any) -> None:
        if item is None or isinstance(item, bool):
            return
        if isinstance(item, str):
            if not item.isascii():
                raise FixtureError("outside_frozen_fixture_subset")
        elif isinstance(item, int):
            if abs(item) > 2**53 - 1:
                raise FixtureError("outside_frozen_fixture_subset")
        elif isinstance(item, list):
            for part in item:
                check(part)
        elif isinstance(item, dict):
            for key, part in item.items():
                if not isinstance(key, str):
                    raise FixtureError("outside_frozen_fixture_subset")
                check(key)
                check(part)
        else:
            raise FixtureError("outside_frozen_fixture_subset")
    check(value)
    return byte_digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                  separators=(",", ":")).encode("utf-8"))


def _file(root: Path, name: str) -> bytes:
    relative = Path(name)
    if not name or relative.is_absolute() or ".." in relative.parts:
        raise FixtureError("unsafe_fixture_path")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise FixtureError("unsafe_fixture_path")
    if not current.is_file():
        raise FixtureError("missing_fixture_file")
    if current.stat().st_size > 65536:
        raise FixtureError("fixture_too_large")
    return current.read_bytes()


def verify(root: Path) -> dict[str, Any]:
    """Verify file bytes and cross-artifact bindings, returning no source text.

    A manifest stored next to data is a freeze/provenance mechanism, not a
    signature. Trust the Git-pinned manifest, not an attacker-provided manifest.
    """
    manifest = parse_json(_file(root, "manifest.json"))
    required = {"schema_version", "fixture_id", "provenance", "files",
                "expected_action_hash"}
    if not isinstance(manifest, dict) or set(manifest) != required:
        raise FixtureError("fixture_manifest_schema")
    if manifest["schema_version"] != "fixture-set.v1":
        raise FixtureError("fixture_manifest_schema")
    expected_files = {"proposal.json", "policy.json", "evidence.json",
                      "identities.json", "doc-acme-1.txt"}
    if not isinstance(manifest["files"], dict) or set(manifest["files"]) != expected_files:
        raise FixtureError("fixture_manifest_schema")
    blobs = {}
    for name, expected in manifest["files"].items():
        raw = _file(root, name)
        if byte_digest(raw) != expected:
            raise FixtureError("fixture_hash_mismatch")
        blobs[name] = raw
    proposal = parse_json(blobs["proposal.json"])
    policy = parse_json(blobs["policy.json"])
    evidence = parse_json(blobs["evidence.json"])
    parse_json(blobs["identities.json"])
    try:
        if proposal["policy_hash"] != fixture_digest(policy):
            raise FixtureError("policy_binding_mismatch")
        if proposal["evidence_manifest_hash"] != fixture_digest(evidence):
            raise FixtureError("evidence_binding_mismatch")
        artifact = evidence["artifacts"][0]
        raw = blobs["doc-acme-1.txt"]
        if artifact["bytes_hash"] != byte_digest(raw) or artifact["normalized_hash"] != byte_digest(raw):
            raise FixtureError("artifact_binding_mismatch")
        if artifact["spans"] != [{"span_id": "s1", "start_byte": 0, "end_byte": len(raw)}]:
            raise FixtureError("span_binding_mismatch")
        if fixture_digest(proposal) != manifest["expected_action_hash"]:
            raise FixtureError("action_binding_mismatch")
    except (KeyError, TypeError, IndexError) as exc:
        raise FixtureError("fixture_content_schema") from exc
    return {"kind": "verified", "fixture_id": manifest["fixture_id"],
            "manifest_hash": byte_digest(_file(root, "manifest.json")),
            "files_checked": len(blobs), "action_hash": fixture_digest(proposal),
            "validation_scope": "frozen fixture integrity, not general proposal validation or authorization"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.root)
    except (FixtureError, OSError) as exc:
        code = str(exc) if isinstance(exc, FixtureError) else "fixture_io_error"
        print(json.dumps({"kind": "invalid", "code": code}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
