"""Fail-loud exception types for the evidence pipeline.

The phase-wide discipline (EVID-04 and the Anti-Patterns in 02-RESEARCH) is: never
partial-parse and never silently skip. When a parser cannot confidently handle an input,
it raises one of these — a dropped or guessed record is a silent coverage hole in a
signed assessment, so we surface instead.
"""

from __future__ import annotations


class UnknownDialectError(Exception):
    """Raised when no firewall/ACL adapter confidently claims a config (EVID-04).

    The vendor-detect step raises this rather than partial-parsing an unsupported dialect
    (e.g. FortiGate, which ciscoconfparse2 cannot parse). Never partial-parse.
    """


class UnknownSchemaError(Exception):
    """Raised when a tabular/scan export has an unrecognized column/field schema (EVID-05).

    Better to fail loud on an unknown vuln-export schema than to guess column meanings
    and corrupt downstream findings.
    """


class TopologyNotConfirmedError(Exception):
    """Raised when zones/conduits analysis is attempted on an unconfirmed TopologyDraft (EVID-08).

    OCR yields labels only; the assessor owns the graph. Analysis is blocked until the
    assessor sets the topology status to ``confirmed``.
    """


class UnknownEvidenceTypeError(Exception):
    """Raised when the ingest registry has no parser registered for an evidence_type.

    The registry dispatch fails loud on an unknown type rather than silently skipping the
    file (Anti-Patterns: never log-and-continue around a missing parser).
    """
