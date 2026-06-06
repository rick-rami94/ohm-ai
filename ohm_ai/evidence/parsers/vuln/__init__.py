"""EVID-05 vuln-scan parser package — self-registers ``vuln_scan`` on import.

Importing this package registers the ``parse_vuln`` dispatcher into the 02-01 registry
(``register_parser("vuln_scan", parse_vuln)``). Four vendor adapters live here:

- ``nessus``  — fully-proven Nessus v2 ``.nessus`` XML path (defusedxml, XXE-safe).
- ``tenable_ot`` / ``claroty`` / ``dragos`` — best-effort adapters built from documented
  export schemas, each carrying a ``SCHEMA_UNVERIFIED`` caveat (schema unverified against a
  real export — harden when a real/sanitized sample arrives).

Severity normalizes through a single shared table (``severity.normalize_severity``) used by
all four vendors. Unknown schemas fail loud via ``UnknownSchemaError`` — never column
guessing, never a silent empty return.
"""

from __future__ import annotations

# Importing dispatch triggers register_parser("vuln_scan", parse_vuln) at import time.
from ohm_ai.evidence.parsers.vuln import dispatch as dispatch  # noqa: F401
