"""Passive credit-evidence.import.v1 -> locally scoped v2 draft.

No fetches, filesystem writes, upstream commands, approval or case execution.
Allowed hashes/issuer/ACL revision are service-resolved inputs, not statements in
an imported package. This does not authenticate a human or prove claim semantics.
"""
from dataclasses import dataclass
from datetime import datetime
import hashlib
from typing import Annotated, Literal
from pydantic import Field, StringConstraints, field_validator

from .contracts import (ActionContext, ClosedModel, ContractError, Digest, EvidenceRef,
                        Finding, Identifier, Version, _parse, canonical_json)
from .proposal_v2 import Period, SnapshotV2, prepare_v2


class Origin(ClosedModel):
    project: Identifier
    version: Version


class ImportSpan(ClosedModel):
    span_id: Identifier
    start_byte: Annotated[int, Field(ge=0, le=65536)]
    end_byte: Annotated[int, Field(ge=0, le=65536)]


class ImportArtifact(ClosedModel):
    source_id: Identifier
    source_uri: Annotated[str, StringConstraints(pattern=r'^https://[^\s]+$', max_length=2048)]
    content_utf8: Annotated[str, StringConstraints(min_length=1, max_length=16000)]
    bytes_hash: Digest
    available_at: str
    period: Period
    spans: Annotated[tuple[ImportSpan, ...], Field(min_length=1, max_length=10)]

    @field_validator('available_at')
    @classmethod
    def timestamp(cls, value: str) -> str:
        return ActionContext.utc_timestamp(value)


class ImportClaim(Finding):
    period: Period


class ImportPackage(ClosedModel):
    schema_version: Literal['credit-evidence.import.v1']
    origin: Origin
    issuer_id: Identifier
    as_of: str
    artifacts: Annotated[tuple[ImportArtifact, ...], Field(min_length=1, max_length=10)]
    claims: Annotated[tuple[ImportClaim, ...], Field(min_length=1, max_length=20)]
    manifest_hash: Digest

    @field_validator('as_of')
    @classmethod
    def timestamp(cls, value: str) -> str:
        return ActionContext.utc_timestamp(value)


@dataclass(frozen=True)
class LocalSpan:
    span_id: str
    start_byte: int
    end_byte: int


@dataclass(frozen=True)
class LocalArtifact:
    artifact_id: str
    tenant_id: str
    resource_id: str
    allowed_subjects: tuple[str, ...]
    acl_revision: str
    source_uri: str
    bytes_hash: str
    content: bytes
    available_at: str
    period: str
    spans: tuple[LocalSpan, ...]


@dataclass(frozen=True)
class ImportedEvidence:
    context: ActionContext
    package_hash: str
    origin: Origin
    issuer_id: str
    artifacts: tuple[LocalArtifact, ...]
    findings: tuple[Finding, ...]
    manifest_bytes: bytes

    @property
    def eligible_evidence(self) -> frozenset[tuple[str, str]]:
        return frozenset((a.artifact_id, s.span_id) for a in self.artifacts for s in a.spans)


def _digest(value: object) -> str:
    return 'sha256:' + hashlib.sha256(canonical_json(value)).hexdigest()


def import_evidence(raw: bytes, context: ActionContext, *, expected_issuer: str,
                    allowed_source_hashes: frozenset[str], acl_revision: str) -> ImportedEvidence:
    package = _parse(raw, ImportPackage)
    # Validate local ACL version at the trusted config/storage boundary as well.
    if not acl_revision.isascii() or not acl_revision.isdigit() or not (1 <= len(acl_revision) <= 9) or acl_revision.startswith('0'):
        raise ContractError('acl_revision_invalid')
    manifest = package.model_dump(mode='json'); supplied_hash = manifest.pop('manifest_hash')
    if _digest(manifest) != supplied_hash:
        raise ContractError('import_manifest_mismatch')
    if package.issuer_id != expected_issuer:
        raise ContractError('issuer_mismatch')
    if package.as_of != context.as_of:
        raise ContractError('import_cutoff_mismatch')
    refs = {}; artifacts = []; metadata = []; seen_sources = set()
    for source in package.artifacts:
        if source.source_id in seen_sources:
            raise ContractError('duplicate_source_id')
        seen_sources.add(source.source_id)
        content = source.content_utf8.encode('utf-8')
        if 'sha256:' + hashlib.sha256(content).hexdigest() != source.bytes_hash:
            raise ContractError('source_hash_mismatch')
        if source.bytes_hash not in allowed_source_hashes:
            raise ContractError('source_denied')
        if datetime.fromisoformat(source.available_at.replace('Z','+00:00')) > datetime.fromisoformat(context.as_of.replace('Z','+00:00')):
            raise ContractError('evidence_after_cutoff')
        artifact_id = 'imp_' + _digest([context.tenant_id, context.resource_id, supplied_hash, source.source_id])[7:39]
        spans = []
        for span in source.spans:
            key = (source.source_id, span.span_id)
            if key in refs:
                raise ContractError('duplicate_span_id')
            if not (span.start_byte < span.end_byte <= len(content)):
                raise ContractError('span_invalid')
            try:
                content[:span.start_byte].decode('utf-8')
                content[span.start_byte:span.end_byte].decode('utf-8')
            except UnicodeError as exc:
                raise ContractError('span_invalid') from exc
            local_span_id = 'span_' + _digest([artifact_id, span.span_id])[7:39]
            refs[key] = (EvidenceRef(artifact_id=artifact_id, span_id=local_span_id), source.period)
            spans.append(LocalSpan(local_span_id, span.start_byte, span.end_byte))
        artifact = LocalArtifact(artifact_id, context.tenant_id, context.resource_id,
            (context.subject_id,), acl_revision, source.source_uri, source.bytes_hash, content,
            source.available_at, source.period, tuple(spans))
        artifacts.append(artifact)
        metadata.append({'artifact_id':artifact_id, 'source_id':source.source_id,
            'source_uri':source.source_uri, 'bytes_hash':source.bytes_hash,
            'available_at':source.available_at, 'period':source.period,
            'spans':[{'span_id':s.span_id,'start_byte':s.start_byte,'end_byte':s.end_byte} for s in spans]})
    if len(refs) > 10:
        raise ContractError('too_many_evidence_spans')
    findings = []
    for claim in package.claims:
        resolved = []
        for ref in claim.evidence_refs:
            match = refs.get((ref.artifact_id, ref.span_id))
            if match is None:
                raise ContractError('import_reference_invalid')
            local_ref, period = match
            if period != claim.period:
                raise ContractError('period_mismatch')
            resolved.append(local_ref)
        findings.append(Finding(text=claim.text, evidence_refs=tuple(resolved)))
    local_manifest = {'schema_version':'local-import-manifest.v1','package_hash':supplied_hash,
        'origin':package.origin.model_dump(mode='json'),'issuer_id':package.issuer_id,
        'tenant_id':context.tenant_id,'resource_id':context.resource_id,
        'allowed_subjects':[context.subject_id],'acl_revision':acl_revision,'as_of':context.as_of,
        'artifacts':metadata}
    manifest_bytes = canonical_json(local_manifest)
    local_context = ActionContext.model_validate({**context.model_dump(),
        'evidence_manifest_hash':'sha256:' + hashlib.sha256(manifest_bytes).hexdigest()})
    return ImportedEvidence(local_context, supplied_hash, package.origin, package.issuer_id,
                            tuple(artifacts), tuple(findings), manifest_bytes)


def prepare_imported(imported: ImportedEvidence, *, title: str, summary: str) -> SnapshotV2:
    """Prepare a new local proposal using a caller-allocated NEW action context.

    No prior upstream/local approval is migrated. The future service must allocate
    immutable proposal/action IDs, persist sources and recheck current ACL/revision
    under its fence before approval/commit. This pure adapter cannot enforce ID
    freshness against a database that is not connected here.
    """
    request = {'borrower_id':imported.context.resource_id,'title':title,'summary':summary,
        'findings':[f.model_dump(mode='json') for f in imported.findings],
        'unresolved':[],'calculation_refs':[]}
    return prepare_v2(canonical_json(request), imported.context, imported.eligible_evidence, {}, {})


def main() -> int:
    """Local fixture driver: prepares only; never writes or approves a case."""
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--context', type=Path, required=True)
    parser.add_argument('--issuer', required=True)
    parser.add_argument('--allow-source', action='append', required=True)
    parser.add_argument('--acl-revision', required=True)
    args = parser.parse_args()
    try:
        with args.package.open('rb') as stream: raw = stream.read(65537)
        with args.context.open('rb') as stream: context_raw = stream.read(65537)
        context = _parse(context_raw, ActionContext)
        imported = import_evidence(raw, context, expected_issuer=args.issuer,
            allowed_source_hashes=frozenset(args.allow_source), acl_revision=args.acl_revision)
        snapshot = prepare_imported(imported, title='Imported evidence review',
                                    summary='Passive fixture import; source claims require review.')
    except (ContractError, OSError) as exc:
        print(json.dumps({'kind':'invalid','code':str(exc) if isinstance(exc,ContractError) else 'io_error'}))
        return 2
    print(json.dumps({'kind':'proposal_prepared','schema_version':snapshot.envelope.schema_version,
        'action_hash':snapshot.action_hash,'import_manifest_hash':imported.context.evidence_manifest_hash,
        'artifacts':len(imported.artifacts),'findings':len(imported.findings),
        'authorization':'not_evaluated','case_committed':False,'model_run':False}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
