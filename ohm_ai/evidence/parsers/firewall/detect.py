"""Signature-based firewall vendor detection (EVID-04 — fail-loud first step).

The single most important discipline here: detect the vendor BEFORE choosing a parser.
Pointing one parser at every config silently mis-parses dialects it does not understand
(02-RESEARCH Pitfall 1: ciscoconfparse2 cannot parse FortiGate ``set``/``config`` syntax).
When no signature confidently claims a config, we raise ``UnknownDialectError`` rather than
guess — a guessed parse is a silent coverage hole in a signed assessment.

Detection reads only the head of the file (bounds work on pathologically large configs,
threat T-02-03-03) and is conservative: when in doubt, raise.
"""

from __future__ import annotations

from ohm_ai.evidence.errors import UnknownDialectError

# Only the first chunk is inspected — detection must be cheap and bounded.
_HEAD_CHARS = 4000


def detect_vendor(text: str) -> str:
    """Return a vendor/dialect key for ``text``, or raise ``UnknownDialectError``.

    Returns one of: ``"fortigate"`` (detected but unsupported in v1 — caller fails loud),
    ``"junos-brace"``, ``"cisco-asa"``, ``"cisco-ios"``. Raises ``UnknownDialectError`` when
    no signature claims the config (never partial-parse an unknown dialect).
    """
    head = text[:_HEAD_CHARS]

    # FortiGate signature FIRST: its `config firewall policy` / `set ...` / `next` / `end`
    # key-value syntax is NOT parseable by ciscoconfparse2 — detected so the caller can
    # fail loud rather than letting a Cisco parser silently mangle it (Pitfall 1).
    if "config firewall policy" in head or "\nset " in head or head.startswith("set "):
        # Disambiguate Junos `set`-style (single-line set commands without a config block)
        # from FortiGate (config ... edit ... next ... end blocks).
        if "config firewall" in head or "\nnext\n" in head or head.rstrip().endswith("end"):
            return "fortigate"

    # Junos brace-delimited security policy (ciscoconfparse2 syntax='junos').
    if "{" in head and ("security-zone" in head or "from-zone" in head or "policies" in head):
        return "junos-brace"

    # Cisco IOS: `ip access-list` named-ACL blocks. Checked BEFORE the generic ASA
    # `access-list` signature because `access-list` is a substring of `ip access-list`.
    if "ip access-list" in head:
        return "cisco-ios"

    # Cisco ASA: standalone `access-list ... extended` ACEs and/or `object network` blocks.
    if "access-list" in head and "extended" in head:
        return "cisco-asa"
    if "object network" in head:
        return "cisco-asa"

    raise UnknownDialectError(
        "Could not confidently detect firewall vendor — refusing to partial-parse."
    )
