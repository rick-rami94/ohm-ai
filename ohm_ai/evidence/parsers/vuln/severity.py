"""The SINGLE shared severity-normalization table for ALL FOUR vuln vendors (EVID-05).

Every adapter (nessus / tenable_ot / claroty / dragos) normalizes its raw severity through
``normalize_severity`` — there is exactly ONE severity table in this package, by design, so
the canonical scale (info/low/medium/high/critical) is consistent across vendors and cannot
drift per-tool.

Fail-loud discipline (Anti-Patterns / EVID-05): an unrecognized severity value raises
``UnknownSchemaError`` rather than silently bucketing it — a mis-bucketed severity in a
signed assessment is a coverage/accuracy hole.
"""

from __future__ import annotations

from ohm_ai.evidence.errors import UnknownSchemaError

# Canonical scale (ascending).
CANONICAL: tuple[str, ...] = ("info", "low", "medium", "high", "critical")

# The one source of truth. Keys are lower-cased/stripped raw values; values are canonical.
# Covers Nessus numeric severity 0-4 (as both int->str and bare digit strings) plus the
# common string labels emitted by Nessus/Tenable.ot/Claroty/Dragos exports.
_SEVERITY_TABLE: dict[str, str] = {
    # Nessus numeric severity (0=info .. 4=critical)
    "0": "info",
    "1": "low",
    "2": "medium",
    "3": "high",
    "4": "critical",
    # string labels (already lower-cased before lookup)
    "info": "info",
    "informational": "info",
    "information": "info",
    "none": "info",
    "low": "low",
    "minor": "low",
    "medium": "medium",
    "moderate": "medium",
    "warning": "medium",
    "high": "high",
    "important": "high",
    "critical": "critical",
    "severe": "critical",
}


def normalize_severity(value: object) -> str:
    """Map a raw vendor severity (int or string) to the canonical scale.

    info/low/medium/high/critical. Raises ``UnknownSchemaError`` on an unrecognized value
    (fail loud — never silently bucket an unknown severity).
    """
    if value is None:
        raise UnknownSchemaError("severity is missing (None); refusing to guess a bucket")
    key = str(value).strip().lower()
    try:
        return _SEVERITY_TABLE[key]
    except KeyError as exc:
        raise UnknownSchemaError(
            f"unrecognized severity {value!r}; not in the shared severity table. "
            f"Refusing to guess a severity bucket."
        ) from exc
