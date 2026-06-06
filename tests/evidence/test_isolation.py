"""Tests for engagement isolation + sha256-addressed, traversal-safe blob storage (EVID-01)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from ohm_ai.evidence.isolation import (
    BlobTooLargeError,
    engagement_db_path,
    engagement_dir,
    store_blob,
)


def test_engagement_dirs_are_distinct(tmp_engagement_root: Path):
    a = engagement_dir(tmp_engagement_root, "eng-A")
    b = engagement_dir(tmp_engagement_root, "eng-B")
    assert a != b
    assert a.is_dir() and b.is_dir()
    # raw/ subdir created for blobs
    assert (a / "raw").is_dir()


def test_engagement_db_path_under_engagement(tmp_engagement_root: Path):
    db = engagement_db_path(tmp_engagement_root, "eng-A")
    assert db.parent == engagement_dir(tmp_engagement_root, "eng-A")
    assert db.name == "evidence.sqlite"


def test_store_blob_is_content_addressed(tmp_engagement_root: Path):
    data = b"firewall config bytes"
    ref = store_blob("eng-A", tmp_engagement_root, data, declared_name="acl.txt")
    expected_sha = hashlib.sha256(data).hexdigest()
    assert ref.source_file_id == f"sha256:{expected_sha}"
    stored = tmp_engagement_root / "eng-A" / "raw" / expected_sha
    assert stored.is_file()
    assert stored.read_bytes() == data


def test_same_bytes_same_path_different_bytes_different_path(tmp_engagement_root: Path):
    ref1 = store_blob("eng-A", tmp_engagement_root, b"AAAA", declared_name="x")
    ref1b = store_blob("eng-A", tmp_engagement_root, b"AAAA", declared_name="y")
    ref2 = store_blob("eng-A", tmp_engagement_root, b"BBBB", declared_name="z")
    assert ref1.source_file_id == ref1b.source_file_id  # same bytes -> same id
    assert ref1.source_file_id != ref2.source_file_id  # different bytes -> different id


def test_store_blob_path_traversal_is_neutralized(tmp_engagement_root: Path):
    """A '../../etc/passwd' declared_name must NOT escape the engagement raw/ dir."""
    ref = store_blob(
        "eng-A", tmp_engagement_root, b"payload", declared_name="../../etc/passwd"
    )
    raw_dir = (engagement_dir(tmp_engagement_root, "eng-A") / "raw").resolve()
    stored = ref.path.resolve()
    # stored path stays strictly inside the engagement raw/ dir
    assert raw_dir == stored.parent
    assert str(stored).startswith(str(raw_dir))
    # nothing was written outside the sandbox
    assert not (tmp_engagement_root.parent / "etc" / "passwd").exists()


def test_store_blob_records_declared_name_as_metadata_only(tmp_engagement_root: Path):
    ref = store_blob("eng-A", tmp_engagement_root, b"data", declared_name="weird name.csv")
    # declared name preserved as metadata, but never used as the on-disk filename
    assert ref.declared_name == "weird name.csv"
    assert ref.path.name == hashlib.sha256(b"data").hexdigest()


def test_store_blob_rejects_oversized(tmp_engagement_root: Path):
    big = b"x" * 32
    with pytest.raises(BlobTooLargeError):
        store_blob("eng-A", tmp_engagement_root, big, declared_name="big.bin", max_bytes=16)
