"""Bounded unambiguous JSON at untrusted byte boundaries."""
import json
import math
from typing import Any


class JsonBoundaryError(ValueError):
    """A content-free reason code, never source content or parser diagnostics."""


def _pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in items:
        if key in result:
            raise JsonBoundaryError("duplicate_json_key")
        result[key] = value
    return result


def _nonfinite(_: str) -> None:
    raise JsonBoundaryError("nonfinite_json_number")


def _float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise JsonBoundaryError("nonfinite_json_number")
    return value


def loads(raw: bytes) -> Any:
    if len(raw) > 65536:
        raise JsonBoundaryError("body_too_large")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                          parse_constant=_nonfinite, parse_float=_float)
    except JsonBoundaryError:
        raise
    except (ValueError, RecursionError) as exc:
        raise JsonBoundaryError("invalid_json") from exc
