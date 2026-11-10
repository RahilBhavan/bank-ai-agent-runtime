"""Provider-neutral bounded research protocol. No write/approval credentials.

ScriptedAdapter is protocol evidence only. ChatAdapter implements an explicit
HTTP wire subset; actual local/hosted usage remains separately authorized. Trusted
adapter metadata is separate from untrusted model-generated event JSON.
"""
from dataclasses import dataclass
import hashlib
from typing import Annotated, Callable, Literal, Mapping, Protocol

from pydantic import Field, StringConstraints
from .contracts import ClosedModel, ContractError, Identifier, _parse, canonical_json
from .strict_json import JsonBoundaryError, loads


class ProtocolError(ValueError):
    """Safe content-free adapter reason code."""


class ToolDenied(ValueError):
    """Authenticated application boundary denied a read; never source text."""


class ModelIdentity(ClosedModel):
    mode: Literal['scripted_fixture', 'local_model', 'authorized_hosted_model']
    requested_model: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    returned_model: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    version: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class ToolCall(ClosedModel):
    name: Identifier
    arguments_json: Annotated[str, StringConstraints(max_length=65536)]


class ToolCalls(ClosedModel):
    kind: Literal['tool_calls']
    calls: Annotated[tuple[ToolCall, ...], Field(min_length=1, max_length=4)]


class FinalOutput(ClosedModel):
    kind: Literal['final']
    text: Annotated[str, StringConstraints(max_length=8192)]


def parse_model_output(raw: bytes) -> ToolCalls | FinalOutput:
    try:
        value = loads(raw)
        if not isinstance(value, dict):
            raise ProtocolError('invalid_model_output')
        match value.get('kind'):
            case 'tool_calls':
                event = _parse(raw, ToolCalls)
                for call in event.calls:
                    args = loads(call.arguments_json.encode('utf-8'))
                    if not isinstance(args, dict):
                        raise ProtocolError('invalid_tool_arguments')
                return event
            case 'final': return _parse(raw, FinalOutput)
            case _: raise ProtocolError('invalid_model_output')
    except (ContractError, JsonBoundaryError, UnicodeError) as exc:
        raise ProtocolError('invalid_model_output') from exc


@dataclass(frozen=True)
class ProviderReply:
    raw: bytes
    usage_completeness: Literal['known', 'unknown', 'not_applicable']
    cost_completeness: Literal['known', 'unknown', 'not_applicable']
    request_id: str | None
    execution_kind: Literal['scripted_fixture','protocol_test','model_backend_response'] = 'protocol_test'
    tool_call_ids: tuple[str,...] = ()
    usage_counts: Mapping[str,int] | None = None
    wire_response_hash: str | None = None
    request_hash: str | None = None


class ModelAdapter(Protocol):
    @property
    def identity(self) -> ModelIdentity: ...

    def next_output(self, history: tuple[dict, ...]) -> ProviderReply: ...


class ScriptedAdapter:
    """Developer-authored fixture events. Never a local or hosted model."""
    def __init__(self, outputs: list[bytes], *, identity: ModelIdentity | None = None):
        identity = identity or ModelIdentity(mode='scripted_fixture', requested_model='fixture',
                                             returned_model='fixture', version='scripted.v1')
        if identity.mode != 'scripted_fixture':
            raise ProtocolError('fixture_mode_required')
        self._identity = identity
        self._outputs = iter(tuple(outputs))

    @property
    def identity(self) -> ModelIdentity:
        return self._identity

    def next_output(self, history: tuple[dict, ...]) -> ProviderReply:
        try:
            return ProviderReply(next(self._outputs), 'not_applicable', 'not_applicable', None,
                                 execution_kind='scripted_fixture')
        except StopIteration as exc:
            raise ProtocolError('fixture_exhausted') from exc


_READ_TOOLS = frozenset({'resolve_company', 'list_documents', 'read_evidence',
                         'calculate_review_metric', 'query_review_facts', 'list_evidence_spans'})
_SAFE_FAILURES = frozenset({'fixture_exhausted', 'provider_unavailable', 'provider_timeout',
                            'invalid_model_output', 'invalid_tool_arguments','provider_rate_limited',
                            'provider_truncated','provider_content_filtered','provider_request_too_large'})


def _digest(value: object) -> str:
    return 'sha256:' + hashlib.sha256(canonical_json(value)).hexdigest()


def run_research(adapter: ModelAdapter, read_tools: Mapping[str, Callable[[dict], object]],
                 prepare: Callable[[bytes], str], *, prompt: str = '',
                 tool_schemas: Mapping[str, dict] | None = None) -> dict:
    """Bounded loop to proposal preparation, never case completion.

    Tool callbacks must implement authenticated evidence boundaries. They are
    trusted application configuration, not supplied by model text. This core has
    no transport, persistence, cancellation or current-authority enforcement;
    those stay explicit future integration work. Actual-model adapters must record
    their usage details in restricted attempt storage outside this safe summary.
    """
    if not set(read_tools) <= _READ_TOOLS:
        raise ProtocolError('invalid_tool_registry')
    if getattr(adapter,'tool_schema_hash',None) is not None and adapter.tool_schema_hash!=_digest(dict(tool_schemas or {})):
        raise ProtocolError('tool_schema_mismatch')
    history = [{'role': 'system', 'content': prompt}]
    attempts = []
    identity = adapter.identity  # Trusted configured adapter, not response JSON.
    provenance = {'model': identity.model_dump(mode='json'), 'prompt_hash': 'sha256:' + hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
                  'tool_schema_hash': _digest(dict(tool_schemas or {})),
                  'tool_schema_completeness': 'unknown' if tool_schemas is None else 'provided',
                  'tool_registry_hash': _digest(sorted([*read_tools, 'propose_case'])),
                  'registered_tools': sorted([*read_tools, 'propose_case']),
                  'wire_profile':getattr(adapter,'wire_profile','model-event.v1'),
                  'decoding_settings_hash':getattr(adapter,'decoding_settings_hash',None),
                  'message_profile_hash':getattr(adapter,'message_profile_hash',None),
                  'actual_model_run': False}
    for turn in range(8):
        attempt = {**provenance, 'turn': str(turn + 1),
                   'usage_completeness': 'unknown', 'cost_completeness': 'unknown'}
        attempts.append(attempt)
        try:
            reply = adapter.next_output(tuple(history))
            attempt.update(usage_completeness=reply.usage_completeness,
                           cost_completeness=reply.cost_completeness,
                           actual_model_run=identity.mode != 'scripted_fixture' and reply.execution_kind=='model_backend_response',
                           execution_kind=reply.execution_kind,provider_request_id=reply.request_id,
                           wire_response_hash=reply.wire_response_hash,request_hash=reply.request_hash,
                           usage_counts=reply.usage_counts if reply.execution_kind=='model_backend_response' else None,
                           output_hash='sha256:' + hashlib.sha256(reply.raw).hexdigest())
            event = parse_model_output(reply.raw)
        except ProtocolError as exc:
            if identity.mode == 'scripted_fixture':
                attempt.update(usage_completeness='not_applicable', cost_completeness='not_applicable')
            code = str(exc) if str(exc) in _SAFE_FAILURES else 'provider_unavailable'
            return {'kind': 'provider_failed', 'code': code, 'attempts': attempts}
        if isinstance(event, FinalOutput):
            return {'kind': 'research_ended_without_proposal', 'attempts': attempts}
        names = [call.name for call in event.calls]
        if any(name not in read_tools and name != 'propose_case' for name in names):
            return {'kind': 'denied', 'code': 'tool_not_allowed', 'attempts': attempts}
        if 'propose_case' in names and len(names) != 1:
            return {'kind': 'denied', 'code': 'proposal_call_conflict', 'attempts': attempts}
        if reply.tool_call_ids and len(reply.tool_call_ids)!=len(event.calls):
            return {'kind':'provider_failed','code':'invalid_model_output','attempts':attempts}
        history.append({'role': 'assistant', 'event': event.model_dump(mode='json'), 'call_ids':reply.tool_call_ids})
        for index,call in enumerate(event.calls):
            raw = call.arguments_json.encode('utf-8')
            if call.name == 'propose_case':
                try:
                    proposal_id = prepare(raw)
                except ContractError as exc:
                    return {'kind': 'proposal_rejected', 'code': str(exc), 'attempts': attempts}
                return {'kind': 'proposal_prepared', 'proposal_id': proposal_id, 'attempts': attempts}
            try:
                result = read_tools[call.name](loads(raw))
                result_bytes = canonical_json(result)
                # Same boundary validates duplicate/nonfinite/body limits; transport
                # wrappers are responsible for each tool's closed output schema.
                safe_result = loads(result_bytes)
            except ToolDenied:
                return {'kind': 'denied', 'code': 'tool_access_denied', 'attempts': attempts}
            except OSError:
                return {'kind': 'provider_failed', 'code': 'tool_unavailable', 'attempts': attempts}
            except (ContractError, JsonBoundaryError):
                return {'kind': 'provider_failed', 'code': 'invalid_tool_output', 'attempts': attempts}
            history.append({'role': 'tool', 'name': call.name, 'result': safe_result,
                            'call_id':reply.tool_call_ids[index] if reply.tool_call_ids else None})
    return {'kind': 'limit_exceeded', 'attempts': attempts}
