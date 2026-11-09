"""Closed v2 proposal preparation. No authentication or commit authority here."""
from dataclasses import dataclass, field
import hashlib
import hmac
from typing import Annotated, Literal, Mapping
from pydantic import Field, StringConstraints
from .contracts import (ActionContext, CasePayload, ClosedModel, ContractError,
                        Digest, EvidenceRef, Identifier, _parse, canonical_json)

Integer = Annotated[str, StringConstraints(pattern=r'^(?:0|-?[1-9][0-9]{0,127})$')]
PositiveInteger = Annotated[str, StringConstraints(pattern=r'^[1-9][0-9]{0,127}$')]
Period = Annotated[str, StringConstraints(pattern=r'^[A-Za-z0-9_-]{1,32}$')]


class QueryRef(ClosedModel):
    query_receipt_id: Identifier
    query_receipt_hash: Digest


class Unresolved(ClosedModel):
    field: Identifier
    reason_code: Literal['not_in_eligible_evidence', 'definition_unapproved', 'conflicting_sources']
    requested_period: Period
    scope_ref: QueryRef
    evidence_refs: Annotated[tuple[EvidenceRef, ...], Field(max_length=10)]


class CalculationInput(ClosedModel):
    fact_id: Identifier
    numerator: Integer
    denominator: PositiveInteger
    unit: Identifier
    issuer_id: Identifier
    period: Period
    evidence_ref: EvidenceRef
    source_hash: Digest


class Result(ClosedModel):
    numerator: Integer
    denominator: PositiveInteger
    unit: Identifier


class Display(ClosedModel):
    value: Annotated[str, StringConstraints(pattern=r'^-?(?:0|[1-9][0-9]{0,129})\.[0-9]{2}$')]
    rounding_rule: Literal['half_even_2dp.v1']


class CalculationReceipt(ClosedModel):
    calculation_id: Identifier
    formula_version: Literal['synthetic_ratio.v1']
    inputs: Annotated[tuple[CalculationInput, ...], Field(min_length=2, max_length=2)]
    result: Result
    display: Display
    receipt_hash: Digest


class RequestV2(CasePayload):
    borrower_id: Identifier
    unresolved: Annotated[tuple[Unresolved, ...], Field(max_length=20)]
    calculation_refs: Annotated[tuple[Identifier, ...], Field(max_length=10)]


class PayloadV2(CasePayload):
    unresolved: Annotated[tuple[Unresolved, ...], Field(max_length=20)]
    calculations: Annotated[tuple[CalculationReceipt, ...], Field(max_length=10)]


class EnvelopeV2(ActionContext):
    schema_version: Literal['case-proposal.v2']
    canonicalization: Literal['RFC8785-rfc8785py-0.1.4']
    action: Literal['case.create']
    payload: PayloadV2


@dataclass(frozen=True)
class SnapshotV2:
    envelope: EnvelopeV2
    canonical_bytes: bytes = field(init=False)
    action_hash: str = field(init=False)

    def __post_init__(self):
        raw = canonical_json(self.envelope.model_dump(mode='json'))
        if len(raw) > 65536:
            raise ContractError('body_too_large')
        object.__setattr__(self, 'canonical_bytes', raw)
        object.__setattr__(self, 'action_hash', 'sha256:' + hashlib.sha256(raw).hexdigest())


@dataclass(frozen=True)
class QueryReceipt:
    """Trusted store input, NOT a model assertion that a search was complete.

    Complete means enumeration of this bounded field/period in this evidence
    manifest at this cutoff, never proof of absence across the public world.
    """
    query_receipt_id: str
    context: ActionContext
    field: str
    period: str
    evidence: tuple[tuple[str, str], ...]
    complete: bool

    @property
    def receipt_hash(self) -> str:
        raw = canonical_json({'schema_version': 'bounded-query-receipt.v1',
                              'query_receipt_id': self.query_receipt_id,
                              'context': self.context.model_dump(mode='json'),
                              'field': self.field, 'period': self.period,
                              'evidence': self.evidence, 'complete': self.complete})
        return 'sha256:' + hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class CalculationResolution:
    """Service-owned fresh calculation result bound to this exact scope.

    The future service must reexecute against current facts, not trust a client
    receipt or infer authenticity from its public hash.
    """
    context: ActionContext
    receipt_bytes: bytes


def inspect_v2(raw: bytes) -> SnapshotV2:
    """Shape/hash inspection only. Not a trusted calculation or absence oracle."""
    return SnapshotV2(_parse(raw, EnvelopeV2))


def prepare_v2(raw: bytes, context: ActionContext,
               eligible_evidence: frozenset[tuple[str, str]],
               queries: Mapping[str, QueryReceipt],
               calculations: Mapping[str, CalculationResolution]) -> SnapshotV2:
    """Service-resolved receipts required; caller must authenticate and resolve
    current source/authority snapshots before invoking, again at commit.
    """
    request = _parse(raw, RequestV2)
    if request.borrower_id != context.resource_id:
        raise ContractError('resource_mismatch')
    references = {(r.artifact_id, r.span_id) for f in request.findings for r in f.evidence_refs}
    for item in request.unresolved:
        query = queries.get(item.scope_ref.query_receipt_id)
        if (query is None or not query.complete or query.context != context
                or query.query_receipt_id != item.scope_ref.query_receipt_id
                or query.receipt_hash != item.scope_ref.query_receipt_hash
                or query.field != item.field or query.period != item.requested_period):
            raise ContractError('query_receipt_mismatch')
        refs = {(r.artifact_id, r.span_id) for r in item.evidence_refs}
        if item.reason_code == 'not_in_eligible_evidence':
            if refs or query.evidence:
                raise ContractError('absence_not_established')
        elif not refs or not refs <= set(query.evidence):
            raise ContractError('query_receipt_mismatch')
        references.update(refs)
    resolved = []
    if len(set(request.calculation_refs)) != len(request.calculation_refs):
        raise ContractError('duplicate_calculation')
    for ref in request.calculation_refs:
        receipt = calculations.get(ref)
        if receipt is None or receipt.context != context:
            raise ContractError('calculation_unavailable')
        parsed = _parse(receipt.receipt_bytes, CalculationReceipt)
        body = parsed.model_dump(mode='json'); digest = body.pop('receipt_hash')
        if (parsed.calculation_id != ref
                or digest != 'sha256:' + hashlib.sha256(canonical_json(body)).hexdigest()):
            raise ContractError('calculation_receipt_mismatch')
        references.update((i.evidence_ref.artifact_id, i.evidence_ref.span_id) for i in parsed.inputs)
        resolved.append(parsed)
    if len(references) > 10:
        raise ContractError('too_many_evidence_spans')
    if not references <= eligible_evidence:
        raise ContractError('evidence_denied')
    payload = PayloadV2(title=request.title, summary=request.summary, findings=request.findings,
                        unresolved=request.unresolved, calculations=tuple(resolved))
    return SnapshotV2(EnvelopeV2(**context.model_dump(), schema_version='case-proposal.v2',
                                 canonicalization='RFC8785-rfc8785py-0.1.4',
                                 action='case.create', payload=payload))


def require_v2_binding(snapshot: SnapshotV2, approved_hash: str,
                       approved_version: str, approved_schema: str) -> None:
    if approved_schema != snapshot.envelope.schema_version:
        raise ContractError('schema_version_mismatch')
    if approved_version != snapshot.envelope.proposal_version:
        raise ContractError('proposal_version_mismatch')
    if not hmac.compare_digest(approved_hash, snapshot.action_hash):
        raise ContractError('hash_mismatch')
