#!/usr/bin/env python3
"""One-time OFFLINE builder for the de-withdrawn CSF 2.0 allow-list (D-10 / SC4).

This is a *developer-run* script. It lives under ``scripts/`` and is **never imported
by any runtime module** — the runtime tool reads only the committed snapshot
``ohm_ai/standards/data/reference/csf_2_0_allowlist.json`` and never touches the network.

The load-bearing correctness detail of the whole phase (RESEARCH Pitfall 1):

    NIST's machine-readable CSF endpoint returns **185** subcategory elements; **79** are
    *withdrawn* CSF 1.1 phantoms (e.g. ``ID.GV-01``, ``PR.AC-01``, ``PR.IP-*``, ``PR.PT-*``)
    that NIST retains in the same JSON tree for crosswalk continuity. A withdrawn
    subcategory is discriminated by a nested child element whose
    ``elementTypeIdentifier == "withdraw_reason"``. Filtering those out yields exactly
    **106** clean CSF 2.0 subcategories: GV:31, ID:21, PR:22, DE:11, RS:13, RC:8.

A naive "take every subcategory element" allow-list (185) accepts the exact 1.1 phantoms
the allow-list exists to reject — so this script asserts the de-withdrawn count and the
per-function counts and fails loudly otherwise.

Network is used AT MOST ONCE by the developer (``--fetch``); the result is vendored. The
default mode reads a developer-local raw snapshot (``scripts/.csf_elements_raw.json``).

Usage::

    # 1. (once) fetch the raw NIST JSON to a developer-local file (gitignored):
    python scripts/build_csf_allowlist.py --fetch

    # 2. build the committed 106-id allow-list snapshot from the raw JSON:
    python scripts/build_csf_allowlist.py

    # 3. verify the committed snapshot reconciles to 106 + per-function counts:
    python scripts/build_csf_allowlist.py --self-check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# NIST CSF 2.0 machine-readable JSON endpoint (build-time only — NOT a runtime dep).
NIST_CSF_JSON_URL = "https://csrc.nist.gov/extensions/nudp/services/json/csf/elements"

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent

# Developer-local raw NIST snapshot (gitignored — ~2MB; not a committed fixture).
RAW_SNAPSHOT_PATH = _SCRIPT_DIR / ".csf_elements_raw.json"

# Committed outputs.
ALLOWLIST_OUT = (
    _REPO_ROOT / "ohm_ai" / "standards" / "data" / "reference" / "csf_2_0_allowlist.json"
)
SAMPLE_FIXTURE_OUT = (
    _REPO_ROOT / "tests" / "standards" / "fixtures" / "csf_elements_sample.json"
)

# Expected de-withdrawn result (RESEARCH §Pitfall 1 / verified live this session).
EXPECTED_TOTAL = 106
EXPECTED_PER_FUNCTION = {"GV": 31, "ID": 21, "PR": 22, "DE": 11, "RS": 13, "RC": 8}


def extract_csf_2_0_subcategories(doc: dict) -> list[str]:
    """Return the clean (non-withdrawn) CSF 2.0 subcategory ids from the NIST JSON.

    Walks function -> category -> subcategory and EXCLUDES any subcategory that has a
    child element with ``elementTypeIdentifier == "withdraw_reason"`` (the withdrawn CSF
    1.1 phantoms). This is the de-withdrawal filter that makes the allow-list correct.
    """
    funcs = doc["response"]["elements"]  # 6 functions: GV, ID, PR, DE, RS, RC
    clean: list[str] = []
    for f in funcs:
        if f.get("elementTypeIdentifier") != "function":
            continue
        for cat in f.get("elements", []):
            if cat.get("elementTypeIdentifier") != "category":
                continue
            for sub in cat.get("elements", []):
                if sub.get("elementTypeIdentifier") != "subcategory":
                    continue
                withdrawn = any(
                    ch.get("elementTypeIdentifier") == "withdraw_reason"
                    for ch in sub.get("elements", [])
                )
                if not withdrawn:
                    clean.append(sub["elementIdentifier"])
    return clean


def per_function_counts(ids: list[str]) -> dict[str, int]:
    """Count ids per CSF function (the prefix before the first dot)."""
    counts: dict[str, int] = {}
    for i in ids:
        fn = i.split(".", 1)[0]
        counts[fn] = counts.get(fn, 0) + 1
    return counts


def assert_reconciles(ids: list[str]) -> None:
    """Fail loudly unless the id list reconciles to the de-withdrawn 106 (T-02-01/02)."""
    if len(ids) != EXPECTED_TOTAL:
        raise SystemExit(
            f"FAIL: expected {EXPECTED_TOTAL} clean CSF 2.0 ids, got {len(ids)}. "
            "A malformed/changed NIST feed or a missing de-withdrawal filter would cause this."
        )
    counts = per_function_counts(ids)
    if counts != EXPECTED_PER_FUNCTION:
        raise SystemExit(
            f"FAIL: per-function counts {counts} != expected {EXPECTED_PER_FUNCTION}."
        )
    if not any(i.startswith("GV.") for i in ids):
        raise SystemExit("FAIL: GOVERN (GV.*) missing — wrong or withdrawn CSF 1.1 export.")
    # Guard against the exact phantom-acceptance bug this allow-list exists to prevent.
    for phantom in ("ID.GV-01", "PR.AC-01"):
        if phantom in ids:
            raise SystemExit(f"FAIL: withdrawn CSF 1.1 id {phantom} leaked into the allow-list.")


def _load_raw() -> dict:
    if not RAW_SNAPSHOT_PATH.exists():
        raise SystemExit(
            f"Raw NIST snapshot not found at {RAW_SNAPSHOT_PATH}.\n"
            f"Run once with --fetch to download it (build-time network use only)."
        )
    return json.loads(RAW_SNAPSHOT_PATH.read_text(encoding="utf-8"))


def _fetch_raw() -> None:
    """Developer-only: fetch the NIST JSON once to the gitignored raw snapshot."""
    import urllib.request

    print(f"Fetching {NIST_CSF_JSON_URL} ...")
    with urllib.request.urlopen(NIST_CSF_JSON_URL, timeout=120) as resp:  # noqa: S310
        data = resp.read()
    RAW_SNAPSHOT_PATH.write_bytes(data)
    print(f"Saved raw snapshot -> {RAW_SNAPSHOT_PATH} ({len(data)} bytes)")


def _build() -> None:
    """Build the committed 106-id allow-list + a trimmed test fixture from the raw JSON."""
    doc = _load_raw()
    ids = sorted(extract_csf_2_0_subcategories(doc))
    assert_reconciles(ids)

    payload = {
        "_provenance": {
            "source_url": NIST_CSF_JSON_URL,
            "fetch_date": "2026-06",
            "method": (
                "de-withdrawn: walked function->category->subcategory and filtered out any "
                "subcategory carrying a `withdraw_reason` child (the 79 withdrawn CSF 1.1 "
                "phantoms). NIST works are US public-domain."
            ),
            "total": EXPECTED_TOTAL,
            "per_function": EXPECTED_PER_FUNCTION,
            "builder": "scripts/build_csf_allowlist.py",
        },
        "csf_version": "2.0",
        "source": "NIST CSF 2.0 JSON endpoint (de-withdrawn)",
        "ids": ids,
    }
    ALLOWLIST_OUT.parent.mkdir(parents=True, exist_ok=True)
    ALLOWLIST_OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(ids)} ids -> {ALLOWLIST_OUT}")

    _build_sample_fixture(doc)


def _build_sample_fixture(doc: dict) -> None:
    """Write a small representative slice of the NIST JSON for offline test exercise.

    Contains at least one WITHDRAWN subcategory (with a ``withdraw_reason`` child) and one
    clean ``GV.*`` subcategory, so ``test_allowlist_gate`` can exercise the de-withdrawal
    filter without the full 2MB feed or any network.
    """
    funcs = doc["response"]["elements"]

    def _trim_sub(sub: dict) -> dict:
        out = {
            "elementIdentifier": sub["elementIdentifier"],
            "elementTypeIdentifier": "subcategory",
            "text": sub.get("text", ""),
        }
        wr = [
            {"elementTypeIdentifier": "withdraw_reason", "text": ch.get("text", "")}
            for ch in sub.get("elements", [])
            if ch.get("elementTypeIdentifier") == "withdraw_reason"
        ]
        if wr:
            out["elements"] = wr
        return out

    clean_gv: dict | None = None
    withdrawn_any: dict | None = None
    gv_cat_id = ""
    gv_func: dict | None = None

    for f in funcs:
        if f.get("elementTypeIdentifier") != "function":
            continue
        for cat in f.get("elements", []):
            if cat.get("elementTypeIdentifier") != "category":
                continue
            for sub in cat.get("elements", []):
                if sub.get("elementTypeIdentifier") != "subcategory":
                    continue
                is_withdrawn = any(
                    ch.get("elementTypeIdentifier") == "withdraw_reason"
                    for ch in sub.get("elements", [])
                )
                if (
                    not is_withdrawn
                    and clean_gv is None
                    and sub["elementIdentifier"].startswith("GV.")
                ):
                    clean_gv = _trim_sub(sub)
                    gv_cat_id = cat["elementIdentifier"]
                    gv_func = f
                if is_withdrawn and withdrawn_any is None:
                    withdrawn_any = _trim_sub(sub)
            if clean_gv and withdrawn_any:
                break
        if clean_gv and withdrawn_any:
            break

    if not (clean_gv and withdrawn_any and gv_func):
        raise SystemExit("FAIL: could not locate both a clean GV.* and a withdrawn subcategory.")

    # Build a tiny tree: one GOVERN function with one category carrying the clean GV.* sub
    # plus the withdrawn sub, so the filter must drop exactly one.
    sample = {
        "response": {
            "elements": [
                {
                    "elementIdentifier": gv_func["elementIdentifier"],
                    "elementTypeIdentifier": "function",
                    "title": gv_func.get("title", ""),
                    "elements": [
                        {
                            "elementIdentifier": gv_cat_id,
                            "elementTypeIdentifier": "category",
                            "elements": [clean_gv, withdrawn_any],
                        }
                    ],
                }
            ]
        },
        "_note": (
            "Trimmed slice of the NIST CSF JSON for offline tests. Contains one clean GV.* "
            "subcategory and one WITHDRAWN subcategory (with a withdraw_reason child) so the "
            "de-withdrawal filter can be exercised without the full feed or any network."
        ),
        "_clean_id": clean_gv["elementIdentifier"],
        "_withdrawn_id": withdrawn_any["elementIdentifier"],
    }
    SAMPLE_FIXTURE_OUT.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_FIXTURE_OUT.write_text(json.dumps(sample, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote sample fixture -> {SAMPLE_FIXTURE_OUT} "
        f"(clean={sample['_clean_id']}, withdrawn={sample['_withdrawn_id']})"
    )


def _self_check() -> None:
    """Verify the COMMITTED snapshot reconciles to 106 + per-function counts."""
    if not ALLOWLIST_OUT.exists():
        raise SystemExit(f"FAIL: {ALLOWLIST_OUT} does not exist — run the build first.")
    data = json.loads(ALLOWLIST_OUT.read_text(encoding="utf-8"))
    ids = list(data["ids"])
    assert_reconciles(ids)
    counts = per_function_counts(ids)
    print(
        f"self-check OK: {len(ids)} ids, per-function {dict(sorted(counts.items()))}, "
        f"GOVERN present, no planted withdrawn id."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="build_csf_allowlist", description=__doc__)
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="(developer, once) fetch the raw NIST JSON to a gitignored local snapshot.",
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="verify the committed allow-list snapshot reconciles to 106 + per-function counts.",
    )
    args = parser.parse_args(argv)

    if args.fetch:
        _fetch_raw()
        return 0
    if args.self_check:
        _self_check()
        return 0
    _build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
