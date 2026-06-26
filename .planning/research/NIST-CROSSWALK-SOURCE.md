# NIST CSF 2.0 ↔ SP 800-53 Rev 5 crosswalk — official source (for plans 01-05 / 01-04)

**Confirmed 2026-06-25 (ADR-001 follow-up).** The crosswalk no longer needs hand-authored edges —
NIST publishes the CSF 2.0 → SP 800-53 Rev 5 mapping officially, public-domain.

## Primary source (recommended)

- **Direct XLSX:** `https://csrc.nist.gov/files/pubs/sp/800/53/r5/upd1/final/docs/csf-pf-to-sp800-53r5-mappings.xlsx`
  — the official "CSF + Privacy Framework → SP 800-53 Rev 5" mappings spreadsheet, attached to the
  SP 800-53 Rev 5 (upd1) final publication. Maps each CSF subcategory to its 800-53 control(s).
- **OLIR catalog (richer, relationship-typed):** NIST National Online Informative References (OLIR)
  program — `https://csrc.nist.gov/projects/olir`. The "CSF 2.0 ↔ NIST SP 800-53" OLIR crosswalk
  exports to **Excel or JSON** with per-edge **Focal Document Element** (CSF subcategory),
  **Reference Document Element** (800-53 control), and **Relationship Type** + rationale.

## OLIR relationship vocabulary (NISTIR 8278 / 8278A)

Use these as the `relationship` enum on `CrosswalkEdge` (matches the ADR-001 model design):

`equal | subset_of | superset_of | intersects_with | not_related`

## Plan guidance

- **Land code + tests against fixture rows first** (a small sample of CSF→800-53 edges in the new
  schema), then regenerate the real `crosswalk.csv` from the OLIR export. Pull the OLIR catalog
  export (JSON) for relationship-typed edges; cross-check coverage against the direct XLSX.
- All of this is US-Government public-domain — safe to vendor the derived `crosswalk.csv` into the
  public repo (it is *our* normalized derivation, with `source: "OLIR" | "CSF-2.0-informative-reference"`
  provenance per row, not a redistribution of a copyrighted document).
- The `scripts/import_nist_*` importer should parse the OLIR/XLSX export → emit new-schema
  `crosswalk.csv`. The existing CSF 1.1→2.0 bridge function is retained only for any OLIR reference
  still authored against CSF 1.1.

## Sources

- [CSF 2.0 Informative References | NIST](https://www.nist.gov/cyberframework/informative-references)
- [CSF + PF → SP 800-53 Rev 5 mappings (XLSX)](https://csrc.nist.gov/files/pubs/sp/800/53/r5/upd1/final/docs/csf-pf-to-sp800-53r5-mappings.xlsx)
- [NIST OLIR Program](https://csrc.nist.gov/projects/olir)
- [SP 800-53 Rev 5 (upd1) final](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
