"""Firewall/ACL evidence parser (EVID-04).

Importing this package self-registers the ``firewall_config`` parser via
``register_parser`` (side effect of importing ``ir``). Detect -> dialect adapter -> ordered
``FirewallRuleIR`` + synthesized implicit-deny for Cisco IOS/ASA and Junos; FortiGate and any
unknown/garbage dialect raise ``UnknownDialectError`` (fail loud, never partial-parse).
"""

from __future__ import annotations

from ohm_ai.evidence.parsers.firewall.detect import detect_vendor
from ohm_ai.evidence.parsers.firewall.ir import build_rules, parse_firewall

__all__ = ["build_rules", "detect_vendor", "parse_firewall"]
