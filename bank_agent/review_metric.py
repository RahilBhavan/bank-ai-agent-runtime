"""Read-only calculate_review_metric.v1: synthetic approved arithmetic only.

The registry is code-owned. Its diagnostic approval is NOT domain approval of a
financial definition. Facts and scope must come from the trusted evidence store;
this pure component does not authenticate callers or commit cases.
"""
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
import hashlib
import re
from typing import Annotated, Literal, Mapping

from pydantic import Field, StringConstraints
from .contracts import ClosedModel, ContractError, Identifier, _parse, canonical_json


class MetricRequest(ClosedModel):
    formula_id: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    fact_refs: Annotated[tuple[Identifier, ...], Field(min_length=2, max_length=2)]


@dataclass(frozen=True)
class Fact:
    fact_id: str
    numerator: str
    denominator: str
    unit: str
    tenant_id: str
    issuer_id: str
    period: str
    artifact_id: str
    span_id: str
    available_at: str
    source_hash: str


@dataclass(frozen=True)
class MetricScope:
    tenant_id: str
    issuer_id: str
    period: str
    as_of: str
    eligible_evidence: frozenset[tuple[str, str]]


# Bounded AST interpreted only from this code-owned registry, never model text.
# No arbitrary expression, eval, Python, SQL or remotely supplied formula loader.
@dataclass(frozen=True)
class Input:
    index: int


@dataclass(frozen=True)
class Binary:
    op: Literal['add', 'subtract', 'multiply', 'divide']
    left: 'Input | Binary'
    right: 'Input | Binary'


@dataclass(frozen=True)
class Formula:
    version: str
    input_units: tuple[str, str]
    output_unit: str
    ast: Input | Binary


_FORMULA = Formula('synthetic_ratio.v1', ('USD', 'USD'), 'ratio',
                   Binary('divide', Input(0), Input(1)))


def _evaluate(node: Input | Binary, values: tuple[Fraction, ...],
              budget: list[int], depth: int = 0) -> Fraction:
    budget[0] -= 1
    if budget[0] < 0 or depth > 8:
        raise ValueError('calculation_limit')
    if isinstance(node, Input):
        result = values[node.index]
    else:
        left = _evaluate(node.left, values, budget, depth + 1)
        right = _evaluate(node.right, values, budget, depth + 1)
        match node.op:
            case 'add': result = left + right
            case 'subtract': result = left - right
            case 'multiply': result = left * right
            case 'divide': result = left / right
            case _: raise ValueError('definition_unapproved')
    if max(len(str(abs(result.numerator))), len(str(result.denominator))) > 128:
        raise ValueError('calculation_limit')
    return result


def _fraction(fact: Fact) -> Fraction:
    if not re.fullmatch(r'(?:0|-?[1-9][0-9]{0,63})', fact.numerator):
        raise ValueError('invalid_source_fact')
    if not re.fullmatch(r'[1-9][0-9]{0,63}', fact.denominator):
        raise ValueError('invalid_source_fact')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', fact.source_hash):
        raise ValueError('invalid_source_fact')
    return Fraction(int(fact.numerator), int(fact.denominator))


def _display(value: Fraction) -> str:
    scaled = abs(value) * 100
    whole, remainder = divmod(scaled.numerator, scaled.denominator)
    twice = remainder * 2
    if twice > scaled.denominator or (twice == scaled.denominator and whole % 2):
        whole += 1
    sign = '-' if value < 0 and whole else ''
    return f'{sign}{whole // 100}.{whole % 100:02d}'


def calculate_review_metric(raw: bytes, scope: MetricScope,
                            facts: Mapping[str, Fact]) -> dict:
    """Resolve only trusted facts. Reinvoke after authority/resource changes.

    Missing references return no foreign metadata. A missing result here alone is
    not an absence proof; v2 unresolved fields require a bounded query receipt.
    """
    try:
        request = _parse(raw, MetricRequest)
    except ContractError as exc:
        return {'kind': 'error', 'code': str(exc)}
    if request.formula_id != _FORMULA.version:
        return {'kind': 'unresolved', 'code': 'definition_unapproved'}
    selected = tuple(facts.get(ref) for ref in request.fact_refs)
    if any(f is None for f in selected):
        return {'kind': 'unresolved', 'code': 'not_in_eligible_evidence'}
    inputs = []
    values = []
    for ref, fact, unit in zip(request.fact_refs, selected, _FORMULA.input_units):
        # Resolver boundary: source metadata is not model-provided input.
        if fact is None:
            raise AssertionError('selected facts checked above')
        try:
            eligible_time = (datetime.fromisoformat(fact.available_at.replace('Z', '+00:00'))
                             <= datetime.fromisoformat(scope.as_of.replace('Z', '+00:00')))
            value = _fraction(fact)
        except (ValueError, TypeError):
            return {'kind': 'error', 'code': 'invalid_source_fact'}
        if (fact.fact_id != ref or fact.tenant_id != scope.tenant_id
                or fact.issuer_id != scope.issuer_id or fact.period != scope.period
                or not eligible_time
                or (fact.artifact_id, fact.span_id) not in scope.eligible_evidence):
            return {'kind': 'error', 'code': 'fact_ineligible'}
        if fact.unit != unit:
            return {'kind': 'error', 'code': 'unit_mismatch'}
        values.append(value)
        inputs.append({'fact_id': fact.fact_id, 'numerator': str(value.numerator),
                       'denominator': str(value.denominator), 'unit': fact.unit,
                       'issuer_id': fact.issuer_id, 'period': fact.period,
                       'evidence_ref': {'artifact_id': fact.artifact_id, 'span_id': fact.span_id},
                       'source_hash': fact.source_hash})
    try:
        result = _evaluate(_FORMULA.ast, tuple(values), [32])
    except ZeroDivisionError:
        return {'kind': 'unresolved', 'code': 'zero_denominator'}
    except ValueError:
        return {'kind': 'error', 'code': 'calculation_limit'}
    body = {'formula_version': _FORMULA.version, 'inputs': inputs,
            'result': {'numerator': str(result.numerator), 'denominator': str(result.denominator),
                       'unit': _FORMULA.output_unit},
            'display': {'value': _display(result), 'rounding_rule': 'half_even_2dp.v1'}}
    digest = hashlib.sha256(canonical_json(body)).hexdigest()
    receipt = {'calculation_id': 'calc_' + digest[:24], **body}
    receipt['receipt_hash'] = 'sha256:' + hashlib.sha256(canonical_json(receipt)).hexdigest()
    return {'kind': 'calculated', 'receipt': receipt}
