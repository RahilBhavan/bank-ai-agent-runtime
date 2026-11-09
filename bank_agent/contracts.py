"""Immutable case proposals; shape/content binding only, never authorization."""
import argparse
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import hmac
import json
from pathlib import Path
from typing import Annotated, Literal, TypeVar
import unicodedata

from pydantic import (BaseModel, ConfigDict, Field, StringConstraints,
                      ValidationError, field_validator, model_validator)
import rfc8785

from .strict_json import JsonBoundaryError, loads

Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")]
Version = Annotated[str, StringConstraints(pattern=r"^[1-9][0-9]{0,8}$")]
Digest = Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]


class ContractError(ValueError):
    """Safe reason code at the contract boundary; no raw validation output."""


class ClosedModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class EvidenceRef(ClosedModel):
    artifact_id: Identifier
    span_id: Identifier


class Finding(ClosedModel):
    text: Annotated[str, StringConstraints(min_length=1, max_length=1000)]
    evidence_refs: Annotated[tuple[EvidenceRef, ...], Field(min_length=1, max_length=10)]

    @field_validator("text")
    @classmethod
    def display_text(cls, value: str) -> str:
        return _display_text(value)


def _display_text(value: str) -> str:
    if not value.strip() or any(unicodedata.category(c) in {"Cc", "Cs"} for c in value):
        raise ValueError("invalid_display_text")
    return value  # Never trim, normalize Unicode or rewrite saved content.


class CasePayload(ClosedModel):
    title: Annotated[str, StringConstraints(min_length=1, max_length=120)]
    summary: Annotated[str, StringConstraints(min_length=1, max_length=4000)]
    findings: Annotated[tuple[Finding, ...], Field(min_length=1, max_length=20)]

    @field_validator("title", "summary")
    @classmethod
    def display_text(cls, value: str) -> str:
        return _display_text(value)

    @model_validator(mode="after")
    def bounded_evidence(self):
        references = {(r.artifact_id, r.span_id) for f in self.findings for r in f.evidence_refs}
        if len(references) > 10:
            raise ValueError("too_many_evidence_spans")
        return self


class CaseRequest(CasePayload):
    """The only model-visible proposal arguments. No trusted identity fields."""
    borrower_id: Identifier


class ActionContext(ClosedModel):
    """Server-resolved scope; constructing this does not authenticate a caller."""
    tenant_id: Identifier
    subject_id: Identifier
    actor_id: Identifier
    run_id: Identifier
    proposal_id: Identifier
    proposal_version: Version
    action_id: Identifier
    idempotency_key: Identifier
    resource_id: Identifier
    resource_revision: Version
    policy_version: Identifier
    policy_hash: Digest
    as_of: str
    evidence_manifest_hash: Digest

    @field_validator("as_of")
    @classmethod
    def utc_timestamp(cls, value: str) -> str:
        # Deliberately preserve exact input bytes; do not normalize after hash.
        import re
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value):
            raise ValueError("invalid_utc_timestamp")
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return value


class ActionEnvelope(ActionContext):
    schema_version: Literal["case-proposal.v1"]
    canonicalization: Literal["RFC8785"]
    action: Literal["case.create"]
    payload: CasePayload


Model = TypeVar("Model", bound=ClosedModel)


def _parse(raw: bytes, model: type[Model]) -> Model:
    try:
        loads(raw)  # Detect duplicate keys/nonfinite values before model parsing.
        return model.model_validate_json(raw)
    except JsonBoundaryError as exc:
        raise ContractError(str(exc)) from exc
    except ValidationError as exc:
        raise ContractError("schema_invalid") from exc


def parse_request(raw: bytes) -> CaseRequest:
    return _parse(raw, CaseRequest)


def canonical_json(value: object) -> bytes:
    try:
        return rfc8785.dumps(value)
    except (rfc8785.CanonicalizationError, UnicodeError, TypeError, RecursionError) as exc:
        raise ContractError("canonicalization_invalid") from exc


@dataclass(frozen=True)
class ProposalSnapshot:
    envelope: ActionEnvelope
    canonical_bytes: bytes = field(init=False)
    action_hash: str = field(init=False)

    def __post_init__(self):
        raw = canonical_json(self.envelope.model_dump(mode="json"))
        if len(raw) > 65536:
            raise ContractError("body_too_large")
        object.__setattr__(self, "canonical_bytes", raw)
        object.__setattr__(self, "action_hash", "sha256:" + hashlib.sha256(raw).hexdigest())


def inspect_envelope(raw: bytes) -> ProposalSnapshot:
    """Validate a stored/inspected envelope; this API never grants write rights."""
    return ProposalSnapshot(_parse(raw, ActionEnvelope))


def prepare_proposal(raw: bytes, context: ActionContext,
                     eligible_evidence: frozenset[tuple[str, str]]) -> ProposalSnapshot:
    request = parse_request(raw)
    if request.borrower_id != context.resource_id:
        raise ContractError("resource_mismatch")
    refs = {(r.artifact_id, r.span_id) for f in request.findings for r in f.evidence_refs}
    if not refs <= eligible_evidence:
        raise ContractError("evidence_denied")
    payload = CasePayload(title=request.title, summary=request.summary, findings=request.findings)
    envelope = ActionEnvelope(**context.model_dump(), schema_version="case-proposal.v1",
                              canonicalization="RFC8785", action="case.create", payload=payload)
    return ProposalSnapshot(envelope)


def require_approval_binding(proposal: ProposalSnapshot, approved_hash: str,
                             approved_version: str) -> None:
    """A necessary content check, insufficient for execution authorization.

    S1-service must also verify authenticated subject/actor, approval record,
    expiry, current policy/access, revocations and transactional consumption.
    """
    if approved_version != proposal.envelope.proposal_version:
        raise ContractError("proposal_version_mismatch")
    if not hmac.compare_digest(approved_hash, proposal.action_hash):
        raise ContractError("hash_mismatch")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("envelope", type=Path)
    args = parser.parse_args()
    try:
        # Bounded read prevents untrusted files allocating an arbitrary body.
        with args.envelope.open("rb") as stream:
            proposal = inspect_envelope(stream.read(65537))
    except (ContractError, OSError) as exc:
        print(json.dumps({"kind": "invalid", "code": str(exc) if isinstance(exc, ContractError) else "io_error"}))
        return 2
    print(json.dumps({"kind": "proposal_inspected", "action_hash": proposal.action_hash,
                      "schema_version": proposal.envelope.schema_version,
                      "authorization": "not_evaluated"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
