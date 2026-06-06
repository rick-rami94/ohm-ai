"""Evidence pipeline: deterministic ingestion + normalization into the common EvidenceItem model.

This package holds the frozen contract every later evidence-type slice (EVID-02..08)
plugs into via the parser registry. Wave-1 slices import from this package and MUST NOT
modify model.py / registry.py / store.py / ingest.py / review.py / isolation.py / errors.py.
"""
