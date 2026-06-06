"""Evidence-type parser slices (Wave-1).

Each module here owns the parsing/normalization logic for one evidence type and
self-registers its parser into ``ohm_ai.evidence.registry`` at import time, so the
ingest path discovers it without editing the frozen 02-01 core.

Importing this package imports the slice modules for their registration side effects.
"""

from __future__ import annotations

from ohm_ai.evidence.parsers import assets as assets  # noqa: F401  (registration side effect)

__all__ = ["assets"]
