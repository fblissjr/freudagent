"""The one JSON encoder for the store, ingest, CLI and providers.

Stdlib ``json`` only: orjson was dropped (see CHANGELOG 0.44.0) after
unpatched vulnerabilities in it were disclosed with no fixed release.

``dumps`` reproduces the bytes orjson wrote, because some of them are
stored and compared later (``ingest._question_definition`` is checked
against the registered definition on every ingest):

- compact separators, or orjson's two-space indent when ``indent=True``;
- UTF-8 text as-is, no ``\\uXXXX`` escapes;
- datetime, date and time as ISO 8601 (``isoformat()``), UUID as its
  string, Enum as its value -- the types orjson encoded natively;
- non-finite floats (NaN, Infinity) as ``null``.

Decoding needs no wrapper: call ``json.loads`` (it takes str or bytes).
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime, time
from enum import Enum
from typing import Any
from uuid import UUID

_COMPACT = (",", ":")


def _default(obj: Any) -> Any:
    if isinstance(obj, (datetime, date, time)):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    if isinstance(obj, Enum):
        return obj.value
    raise TypeError(f"Type is not JSON serializable: {type(obj).__name__}")


def _finite(obj: Any) -> Any:
    """Copy of ``obj`` with every non-finite float replaced by None."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _finite(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_finite(v) for v in obj]
    return obj


def _encode(obj: Any, indent: bool, sort_keys: bool) -> str:
    return json.dumps(
        obj,
        indent=2 if indent else None,
        separators=None if indent else _COMPACT,
        sort_keys=sort_keys,
        ensure_ascii=False,
        allow_nan=False,
        default=_default,
    )


def dumps(obj: Any, *, indent: bool = False, sort_keys: bool = False) -> str:
    """Encode ``obj`` as JSON text. Raises TypeError for a value JSON cannot
    represent."""
    try:
        return _encode(obj, indent, sort_keys)
    except ValueError as exc:
        if "ircular" in str(exc):  # a cycle, not a NaN: walking it would recurse forever
            raise
        return _encode(_finite(obj), indent, sort_keys)


def dumpb(obj: Any, *, indent: bool = False, sort_keys: bool = False) -> bytes:
    """``dumps`` encoded as UTF-8, for byte sinks."""
    return dumps(obj, indent=indent, sort_keys=sort_keys).encode("utf-8")
