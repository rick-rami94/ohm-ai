"""Evidence-type parser slices (Wave-1).

Each module/subpackage here owns the parsing/normalization logic for one evidence type
and self-registers its parser into ``ohm_ai.evidence.registry`` at import time, so the
ingest path discovers it without editing the frozen 02-01 core.

Importing this package imports every slice for its registration side effect.
"""

from __future__ import annotations

from ohm_ai.evidence.parsers import assets as assets  # noqa: F401  (registers "asset_inventory")
from ohm_ai.evidence.parsers import diagram as diagram  # noqa: F401  (registers "diagram")
from ohm_ai.evidence.parsers import documents as documents  # noqa: F401  (registers "document")
from ohm_ai.evidence.parsers import (
    firewall as firewall,  # noqa: F401  (registers "firewall_config")
)
from ohm_ai.evidence.parsers import vuln as vuln  # noqa: F401  (registers "vuln_scan")

__all__ = ["assets", "diagram", "documents", "firewall", "vuln"]
