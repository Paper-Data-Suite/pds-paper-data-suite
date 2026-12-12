"""Managed, installer-owned storage of exact Attention Needed release wheels."""

from __future__ import annotations

import shutil
import stat
import sys
import tempfile
from pathlib import Path
from typing import Final

from paper_data_suite.artifact_verification import sha256_file
from paper_data_suite.compatibility import ReleaseCompatibilityManifest

from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS

ATTENTION_ARTIFACT_OWNERS: Final = frozenset(("core", *CLASS_ATTENTION_OWNERS))
_DIRECTORY: Final = ".pds-attention-artifacts"


def managed_attention_artifact_directory(
    environment: Path | None = None,
) -> Path:
    """Use the active installation, never a classroom or Downloads folder."""
    root = Path(sys.prefix) if environment is None else environment
    return root.resolve() / _DIRECTORY


def _is_link(path: Path) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return path.is_symlink() or bool(
        getattr(info, "st_file_attributes", 0)
        & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def retain_attention_artifacts(
    manifest: ReleaseCompatibilityManifest,
    component_ids: tuple[str, ...],
    artifact_directory: Path,
    environment: Path,
) -> None:
    """Retain already authenticated artifacts, rechecking their pinned bytes.

    The bootstrap calls this only after verifying the installed composition.
    No provider code, network access or classroom data is involved.
    """
    root = environment.resolve(strict=True)
    if not root.is_dir() or not (root / "pyvenv.cfg").is_file():
        raise OSError("Attention artifact target is not a virtual environment")
    target = managed_attention_artifact_directory(root)
    if _is_link(target) or (target.exists() and not target.is_dir()):
        raise OSError("Unsafe managed Attention artifact directory")

    source_root = artifact_directory.resolve(strict=True)
    selected = set(component_ids) & ATTENTION_ARTIFACT_OWNERS
    sources: list[tuple[Path, Path, str]] = []
    for component in manifest.components:
        if component.component_id not in selected:
            continue
        release = component.release
        source = source_root / release.wheel
        destination = target / release.wheel
        if (
            _is_link(source)
            or not source.is_file()
            or sha256_file(source) != release.sha256
        ):
            raise OSError("Attention artifact source failed SHA-256 verification")
        if _is_link(destination) or (
            destination.exists() and not destination.is_file()
        ):
            raise OSError("Unsafe managed Attention artifact destination")
        sources.append((source, destination, release.sha256))

    if not sources:
        return
    target.mkdir(exist_ok=True)
    for source, destination, digest in sources:
        if destination.is_file() and sha256_file(destination) == digest:
            continue
        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=target, prefix=".retain-", suffix=".tmp", delete=False
            ) as handle:
                temporary = Path(handle.name)
            shutil.copyfile(source, temporary)
            if sha256_file(temporary) != digest:
                raise OSError("Attention artifact changed during retention")
            temporary.replace(destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
