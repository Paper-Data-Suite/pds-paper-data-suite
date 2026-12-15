"""Suite #21 Slice B0: read-only, explicit selection-scope preflight.

This module does NOT acquire a provider profile, attest a release, or invoke
attention. It must not be imported by normal teacher-home startup. A valid
Core request is necessary but *not* proof of teacher authorization or a
qualified installed producer. Core #249 is published in v0.6.7; installed
owner-profile custody and callback approval remain separate Suite gates.
"""

from __future__ import annotations

import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pds_core.class_metadata import load_class_metadata_for_class
from pds_core.classes import class_folder
from pds_core.module_operations import (
    ModuleOperationsRequest,
    validate_module_operations_request,
)
from pds_core.routes import classes_dir
from pds_core.school_years import get_active_school_year, school_year_state_path
from pds_core.workspace import inspect_workspace_root, resolve_workspace_root

from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS

# Windows Cloud Files tags identify sync placeholders, not name surrogates.
# MS-FSCC 2.1.2.1: IO_REPARSE_TAG_CLOUD through IO_REPARSE_TAG_CLOUD_F.
# Normal teacher workspaces can be synced; the separate synthetic Lab guard
# still refuses every reparse point. Do not admit unknown or redirect tags.
_CLOUD_REPARSE_TAGS = frozenset(0x9000001A + (n << 12) for n in range(16))

ScopeCode = Literal[
    "scope_validated",
    "invalid_selection",
    "workspace_unavailable",
    "workspace_mismatch",
    "school_year_mismatch",
    "class_unavailable",
    "class_year_mismatch",
    "class_year_unverified",
]


@dataclass(frozen=True, slots=True)
class AttentionScopePreflight:
    """One bounded selection observation; *never* executable authority.

    The Core request carries a private workspace and class identifier, so it
    is excluded from repr. This type is not an installed release attestation,
    a callable profile, a capability result, or authorization to access files.
    """

    code: ScopeCode
    requested_owners: tuple[str, ...] = ()
    request: ModuleOperationsRequest | None = field(default=None, repr=False)

    @property
    def scope_validated(self) -> bool:
        return self.code == "scope_validated" and self.request is not None


def _refused(
    code: ScopeCode, owners: tuple[str, ...] = ()
) -> AttentionScopePreflight:
    return AttentionScopePreflight(code=code, requested_owners=owners)


def _approved_owners(value: object) -> tuple[str, ...] | None:
    """Require an explicit, nonempty subset of supported class owners."""
    if not isinstance(value, tuple) or type(value) is not tuple:
        return None
    if not 1 <= len(value) <= len(CLASS_ATTENTION_OWNERS):
        return None
    if any(
        type(owner) is not str or owner not in CLASS_ATTENTION_OWNERS
        for owner in value
    ):
        return None
    if len(set(value)) != len(value):
        return None
    return tuple(owner for owner in CLASS_ATTENTION_OWNERS if owner in value)


def _plain_path(path: Path, *, directory: bool) -> bool:
    """Reject redirects and non-regular paths before using Core readers."""
    try:
        info = path.lstat()
        kind = stat.S_ISDIR if directory else stat.S_ISREG
        if not kind(info.st_mode):
            return False
        if (
            getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ) and getattr(info, "st_reparse_tag", None) not in _CLOUD_REPARSE_TAGS:
            return False
        return path.resolve(strict=True) == path
    except (OSError, RuntimeError, ValueError):
        return False


def selection_paths_available(root: Path) -> bool:
    """Shared no-redirect boundary for active-year and class discovery."""
    try:
        year_path = school_year_state_path(root)
        if not (
            _plain_path(root, directory=True)
            and _plain_path(classes_dir(root), directory=True)
            and _plain_path(year_path.parent, directory=True)
        ):
            return False
        try:
            year_path.lstat()
        except FileNotFoundError:
            # A missing state file is handled as no active year by Core.
            return True
        return _plain_path(year_path, directory=False)
    except (OSError, RuntimeError, ValueError):
        return False


def class_year_membership(
    root: Path, class_id: str, year: str,
) -> Literal["matches", "different_year", "unverified"]:
    """Use only validated Core metadata; do not infer membership from folders."""
    try:
        folder = class_folder(root, class_id)
        if (
            not _plain_path(classes_dir(root), directory=True)
            or not _plain_path(folder.class_dir, directory=True)
            or not _plain_path(folder.metadata_path, directory=False)
        ):
            return "unverified"
        metadata = load_class_metadata_for_class(root, class_id)
        return "matches" if metadata.school_year == year else "different_year"
    except Exception:
        return "unverified"


def prepare_selected_attention_scope(
    *,
    workspace_root: Path | None,
    active_school_year: str | None,
    class_id: str | None,
    requested_owners: tuple[str, ...],
) -> AttentionScopePreflight:
    """Read-only, fail-closed inspection of an explicitly supplied Core context.

    An explicit root must match the CURRENT Core selection; no cached/default
    value is substituted for the caller's root. A selected year must match the
    workspace's open year and a selected class must have validated metadata
    proving membership in that year, without a redirect.

    This is strictly a prerequisite for later, separately authorized,
    publisher-qualified provider acquisition. It never executes one.
    """
    owners = _approved_owners(requested_owners)
    if owners is None:
        return _refused("invalid_selection")
    if not isinstance(workspace_root, Path):
        return _refused("invalid_selection", owners)
    if (
        not workspace_root.is_absolute()
        or workspace_root == Path(workspace_root.anchor)
        or ".." in workspace_root.parts
        or type(active_school_year) is not str
        or active_school_year == ""
        or (
            class_id is not None
            and (type(class_id) is not str or not class_id)
        )
    ):
        return _refused("invalid_selection", owners)

    try:
        request = ModuleOperationsRequest(
            workspace_root=workspace_root,
            active_school_year=active_school_year,
            class_id=class_id,
        )
        validate_module_operations_request(request)
    except Exception:
        return _refused("invalid_selection", owners)

    try:
        # Do not permit a missing root or a symlink/junction to redirect a
        # selected workspace to an unreviewed location.
        if workspace_root.resolve(strict=True) != workspace_root:
            return _refused("workspace_unavailable", owners)
        observed = inspect_workspace_root(workspace_root)
        if (
            observed.source != "explicit"
            or observed.root != workspace_root
            or observed.exists is not True
            or observed.is_dir is not True
        ):
            return _refused("workspace_unavailable", owners)
        # This reads Core's selected root only to compare it; it is NEVER an
        # evaluation root fallback.
        if resolve_workspace_root() != workspace_root:
            return _refused("workspace_mismatch", owners)
    except Exception:
        return _refused("workspace_unavailable", owners)

    # Core's public year and class readers must not traverse a symlinked
    # container into another teacher/workspace. These checks are preflight,
    # not a claim of race-free filesystem isolation during later callbacks.
    if not selection_paths_available(workspace_root):
        return _refused("workspace_unavailable", owners)

    try:
        if get_active_school_year(workspace_root) != active_school_year:
            return _refused("school_year_mismatch", owners)
    except Exception:
        return _refused("school_year_mismatch", owners)

    if class_id is not None:
        try:
            folder = class_folder(workspace_root, class_id)
            # Directories may not point at a different class or external store.
            if not _plain_path(folder.class_dir, directory=True):
                return _refused("class_unavailable", owners)
        except Exception:
            return _refused("class_unavailable", owners)
        membership = class_year_membership(workspace_root, class_id, active_school_year)
        if membership == "different_year":
            return _refused("class_year_mismatch", owners)
        if membership != "matches":
            return _refused("class_year_unverified", owners)

    return AttentionScopePreflight(
        code="scope_validated",
        requested_owners=owners,
        request=request,
    )


__all__ = [
    "AttentionScopePreflight",
    "ScopeCode",
    "prepare_selected_attention_scope",
]
