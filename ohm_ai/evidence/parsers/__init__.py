"""Wave-1 evidence-type parser slices.

Each module here self-registers its parser with ``ohm_ai.evidence.registry`` at import
time and consumes the frozen ``ohm_ai.evidence.model`` contract. Importing this package
imports every slice so the registry is populated as a side effect.
"""

from __future__ import annotations

from ohm_ai.evidence.parsers import documents as documents  # noqa: F401  (registers "document")
