"""Managed artifact retention checks exact bytes and leaves classrooms alone."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from paper_data_suite.attention_artifact_store import (
    ATTENTION_ARTIFACT_OWNERS,
    managed_attention_artifact_directory,
    retain_attention_artifacts,
)
from paper_data_suite.compatibility import load_release_compatibility_manifest


def test_retain_and_repair_exact_artifact(tmp_path: Path) -> None:
    environment = tmp_path / "env"
    environment.mkdir()
    (environment / "pyvenv.cfg").touch()
    source = tmp_path / "source"
    source.mkdir()
    manifest = load_release_compatibility_manifest()
    core = next(row for row in manifest.components if row.component_id == "core")
    payload = b"synthetic authenticated release bytes"
    digest = hashlib.sha256(payload).hexdigest()
    manifest = replace(
        manifest,
        components=(replace(core, release=replace(core.release, sha256=digest)),),
    )
    wheel = source / core.release.wheel
    wheel.write_bytes(payload)
    retain_attention_artifacts(manifest, ("core",), source, environment)
    target = managed_attention_artifact_directory(environment) / wheel.name
    assert target.read_bytes() == payload
    before = target.stat().st_mtime_ns
    retain_attention_artifacts(manifest, ("core",), source, environment)
    assert target.stat().st_mtime_ns == before
    target.write_bytes(b"damaged")
    retain_attention_artifacts(manifest, ("core",), source, environment)
    assert target.read_bytes() == payload
    wheel.write_bytes(b"wrong source")
    with pytest.raises(OSError, match="SHA-256"):
        retain_attention_artifacts(manifest, ("core",), source, environment)
    assert target.read_bytes() == payload
    assert not list(target.parent.glob(".retain-*"))


def test_retention_refuses_non_environment(tmp_path: Path) -> None:
    with pytest.raises(OSError, match="virtual environment"):
        retain_attention_artifacts(
            load_release_compatibility_manifest(), ("core",), tmp_path, tmp_path
        )
    assert not managed_attention_artifact_directory(tmp_path).exists()


def test_issue22_artifact_retention_is_class_owner_only() -> None:
    assert ATTENTION_ARTIFACT_OWNERS == frozenset({
        "core", "scoreform", "quillan", "concord", "meridian", "portia",
    })
