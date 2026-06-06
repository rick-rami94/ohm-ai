"""Per-engagement isolation + sha256-addressed blob storage (EVID-01).

Layout (02-RESEARCH Pattern 5)::

    engagements/
    └── <engagement_id>/                # opaque id (uuid or slug)
        ├── raw/                        # original uploaded blobs (sha256-addressed)
        ├── evidence.sqlite             # SQLModel store, all rows carry engagement_id
        └── manifest.json               # engagement metadata (created by later slices)

Security posture (02-RESEARCH Security Domain V5/V12; threat T-02-01/T-02-03):
- Blobs are content-addressed by sha256: the on-disk filename is the digest, NEVER the
  client-supplied filename. This neutralizes path-traversal / zip-slip — an attacker
  filename like ``../../etc/passwd`` can never become a filesystem path component.
- The declared filename is carried as metadata only.
- A configurable size cap (default ~200MB) bounds resource exhaustion before the blob is
  written.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_BLOB_BYTES = 200 * 1024 * 1024  # ~200MB resource-exhaustion guard


class BlobTooLargeError(Exception):
    """Raised when a blob exceeds the configured size cap (DoS guard, threat T-02-03)."""


@dataclass(frozen=True)
class SourceFileRef:
    """A handle to a stored raw blob. ``source_file_id`` is the FK used in SourceSpan."""

    source_file_id: str  # "sha256:<hexdigest>"
    path: Path  # on-disk path under engagements/<eid>/raw/<sha256>
    declared_name: str  # original client filename — metadata only, never a path component
    size_bytes: int


def engagement_dir(root: Path, engagement_id: str) -> Path:
    """Return (creating) the per-engagement directory and its ``raw/`` subdir.

    The engagement_id is treated as a single opaque path segment; any directory
    separators in it are stripped so it can never traverse out of ``root``.
    """
    safe_id = _safe_segment(engagement_id)
    eng = (root / safe_id).resolve()
    root_resolved = root.resolve()
    if root_resolved != eng and root_resolved not in eng.parents:
        raise ValueError(f"engagement_id escapes root: {engagement_id!r}")
    (eng / "raw").mkdir(parents=True, exist_ok=True)
    return eng


def engagement_db_path(root: Path, engagement_id: str) -> Path:
    """Return the per-engagement SQLite path: engagements/<eid>/evidence.sqlite."""
    return engagement_dir(root, engagement_id) / "evidence.sqlite"


def store_blob(
    engagement_id: str,
    root: Path,
    data: bytes,
    declared_name: str,
    max_bytes: int = DEFAULT_MAX_BLOB_BYTES,
) -> SourceFileRef:
    """Persist ``data`` as a content-addressed blob under the engagement's ``raw/`` dir.

    The on-disk filename is the sha256 hex digest of the content — the ``declared_name`` is
    NEVER used as a path component, so traversal/zip-slip is structurally impossible.
    Same bytes -> same path (idempotent); different bytes -> different path.
    """
    if len(data) > max_bytes:
        raise BlobTooLargeError(
            f"blob is {len(data)} bytes, exceeds cap of {max_bytes} bytes"
        )
    raw_dir = engagement_dir(root, engagement_id) / "raw"
    digest = hashlib.sha256(data).hexdigest()
    target = raw_dir / digest  # filename IS the digest — declared_name ignored as a path
    if not target.exists():
        # write atomically: tmp then rename, so a partial write never looks complete
        tmp = target.with_name(digest + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(target)
    return SourceFileRef(
        source_file_id=f"sha256:{digest}",
        path=target,
        declared_name=declared_name,
        size_bytes=len(data),
    )


def _safe_segment(value: str) -> str:
    """Reduce a value to a single safe path segment (strip separators + parent refs)."""
    # take only the final component and drop any traversal tokens
    name = Path(value).name
    if name in ("", ".", ".."):
        raise ValueError(f"invalid path segment: {value!r}")
    return name
