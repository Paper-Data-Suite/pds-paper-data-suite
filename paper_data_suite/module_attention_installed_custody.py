"""Suite #21 E3A: exact installed release payload custody, no provider import.

A matching distribution version or declared entry point is NOT sufficient.
Compare every canonical wheel payload member against the currently installed
distribution's bytes, check for foreign executable package files, and inspect
the selected operation entry-point metadata without calling factories.

This is an observed in-process payload match at the time of inspection, NOT
an OS sandbox, code signing, a race-free future execution guarantee or consent.
"""

from __future__ import annotations

import hashlib
import os
import stat
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import Final, Literal

from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS

_GROUP: Final = "paper_data_suite.module_operations"
_MAX_MEMBERS: Final = 4096
_MAX_WHEEL_BYTES: Final = 48 * 1024 * 1024
_MAX_MEMBER_BYTES: Final = 48 * 1024 * 1024
_MAX_PACKAGE_FILES: Final = 8192
_EXECUTABLE_SUFFIXES: Final = (".py", ".pyw", ".pyd", ".so", ".dll", ".pth")
_PINS: Final = {
    "core": (
        "pds-core", "0.6.7", "pds_core-0.6.7-py3-none-any.whl",
        "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd",
        "pds_core", None,
    ),
    "scoreform": (
        "scoreform", "0.13.0", "scoreform-0.13.0-py3-none-any.whl",
        "4a4d158fda6e899f1835f3312ca8291622e2b1c7da219b349adf5e88b9b7c9b7",
        "scoreform", "scoreform.pds_operations:get_module_operations_profile",
    ),
    "quillan": (
        "quillan", "0.10.6", "quillan-0.10.6-py3-none-any.whl",
        "7dbe975c969e60cfda9a8489154450f95c4dc58a8d75afcfad92e7a3c026afbb",
        "quillan", "quillan.pds_operations:get_module_operations_profile",
    ),
    "concord": (
        "pds-concord", "0.3.4", "pds_concord-0.3.4-py3-none-any.whl",
        "35fbebf4338420c83047f0cb4a09d06b22bb493abf4d67e6082e59ae4fc35b23",
        "concord", "concord.pds_operations:get_module_operations_profile",
    ),
    "meridian": (
        "pds-meridian", "0.4.3", "pds_meridian-0.4.3-py3-none-any.whl",
        "4ce73b90202e626f7772b77bdad7a63c1ba1b27709d51d2bebb41b0aaf9f2fed",
        "meridian", "meridian.pds_operations:get_module_operations_profile",
    ),
    "portia": (
        "pds-portia", "0.2.0", "pds_portia-0.2.0-py3-none-any.whl",
        "7ae545e62740b4411736fc55e572a86384ed8714f1f65346d65e36a7943f3550",
        "portia", "portia.pds_operations:get_module_operations_profile",
    ),
}

CustodyCode = Literal[
    "owner_unapproved", "wheelhouse_unavailable", "wheel_invalid",
    "installed_distribution_missing", "installed_version_mismatch",
    "installed_payload_mismatch", "entry_point_unqualified",
    "installed_payload_matched",
]


@dataclass(frozen=True, slots=True)
class InstalledCustody:
    """Only fixed non-sensitive result codes and public owner IDs."""

    code: CustodyCode
    examined: tuple[str, ...] = ()

    @property
    def payload_matched(self) -> bool:
        return self.code == "installed_payload_matched"


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _link_like(path: Path) -> bool:
    junction = getattr(path, "is_junction", None)
    return path.is_symlink() or bool(junction is not None and junction())


def _safe_wheelhouse(path: Path) -> bool:
    try:
        return (
            type(path) is Path or isinstance(path, Path)
        ) and (
            path.is_absolute()
            and path != Path(path.anchor)
            and path.is_dir()
            and not _link_like(path)
            and path.resolve(strict=True) == path
        )
    except (OSError, ValueError, RuntimeError):
        return False


def _member_path(name: str) -> bool:
    if not name or len(name) > 512 or "\\" in name:
        return False
    path = Path(name)
    return (
        not path.is_absolute()
        and not name.startswith("/")
        and len(path.parts) >= 2
        and all(part not in {"", ".", ".."} for part in path.parts)
        and not any(":" in part for part in path.parts)
        and path.as_posix() == name
        and ".data" not in path.parts[0]
    )


def _payload_matches(
    wheel: Path,
    distribution: metadata.Distribution,
    *,
    package: str,
) -> bool:
    try:
        base = Path(str(distribution.locate_file("")))
        if (
            not base.is_dir()
            or _link_like(base)
            or base.resolve(strict=True) != base
        ):
            return False
        expected_source: set[str] = set()
        with zipfile.ZipFile(wheel) as archive:
            members = archive.infolist()
            names = [item.filename for item in members]
            if (
                len(members) > _MAX_MEMBERS
                or len(names) != len(set(names))
                or len(names) != len({name.casefold() for name in names})
            ):
                return False
            for info in members:
                name = info.filename
                if name.endswith("/"):
                    continue
                if (
                    not _member_path(name)
                    or info.file_size > _MAX_MEMBER_BYTES
                    or stat.S_ISLNK(info.external_attr >> 16)
                ):
                    return False
                if name.endswith(".dist-info/RECORD"):
                    continue
                target = Path(str(distribution.locate_file(name)))
                if not target.is_file() or _link_like(target):
                    return False
                if os.path.commonpath([str(base), str(target)]) != str(base):
                    return False
                if target.resolve(strict=True) != target:
                    return False
                local_digest = _hash(target)
                digest = hashlib.sha256()
                with archive.open(info) as handle:
                    for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                        digest.update(chunk)
                if local_digest != digest.hexdigest():
                    return False
                if name.startswith(package + "/"):
                    expected_source.add(name)
        package_root = base / package
        if not package_root.is_dir() or _link_like(package_root):
            return False
        count = 0
        for item in package_root.rglob("*"):
            count += 1
            if count > _MAX_PACKAGE_FILES or _link_like(item):
                return False
            if item.is_file():
                relative = item.relative_to(base).as_posix()
                if (
                    item.suffix.lower() in _EXECUTABLE_SUFFIXES
                    and relative not in expected_source
                ):
                    return False
            elif not item.is_dir():
                return False
        return bool(expected_source)
    except (
        OSError, ValueError, RuntimeError, zipfile.BadZipFile, KeyError,
        TypeError,
    ):
        return False


def _selected_entry_point_matches(
    distribution: metadata.Distribution, owner: str, target: str,
    all_operations: Iterable[metadata.EntryPoint],
) -> bool:
    """Selected owner may have exactly one matching globally advertised EP."""
    try:
        owned = [
            ep for ep in distribution.entry_points
            if ep.group == _GROUP and ep.name == owner
        ]
        other = [
            ep for ep in all_operations
            if ep.group == _GROUP and ep.name == owner
        ]
        return (
            len(owned) == 1
            and len(other) == 1
            and owned[0].value == target
            and other[0].value == target
        )
    except (OSError, RuntimeError, TypeError, ValueError):
        return False


def inspect_installed_owner(
    wheelhouse: Path,
    owner: str,
    *,
    get_distribution: Callable[[str], metadata.Distribution] = (
        metadata.distribution
    ),
    get_entry_points: Callable[[], Iterable[metadata.EntryPoint]] = (
        lambda: metadata.entry_points(group=_GROUP)
    ),
) -> InstalledCustody:
    """Nonexecuting Core+one-owner installed bytes, metadata and EP check."""
    if type(owner) is not str or owner not in CLASS_ATTENTION_OWNERS:
        return InstalledCustody("owner_unapproved")
    examined = ("core", owner)
    if not _safe_wheelhouse(wheelhouse):
        return InstalledCustody("wheelhouse_unavailable", examined)

    observed: dict[str, metadata.Distribution] = {}
    for name in examined:
        distribution_name, version, filename, digest, package, _ = _PINS[name]
        wheel = wheelhouse / filename
        try:
            if (
                not wheel.is_file()
                or _link_like(wheel)
                or wheel.stat().st_size > _MAX_WHEEL_BYTES
                or _hash(wheel) != digest
            ):
                return InstalledCustody("wheel_invalid", examined)
        except (OSError, ValueError, RuntimeError):
            return InstalledCustody("wheel_invalid", examined)
        try:
            installed = get_distribution(distribution_name)
        except metadata.PackageNotFoundError:
            return InstalledCustody("installed_distribution_missing", examined)
        except Exception:
            return InstalledCustody("installed_payload_mismatch", examined)
        if installed.version != version:
            return InstalledCustody("installed_version_mismatch", examined)
        if not _payload_matches(wheel, installed, package=package):
            return InstalledCustody("installed_payload_mismatch", examined)
        observed[name] = installed

    expected_target = _PINS[owner][5]
    if expected_target is None:
        return InstalledCustody("entry_point_unqualified", examined)
    try:
        ops = tuple(get_entry_points())
        if len(ops) > _MAX_MEMBERS or not _selected_entry_point_matches(
            observed[owner], owner, expected_target, ops
        ):
            return InstalledCustody("entry_point_unqualified", examined)
    except Exception:
        return InstalledCustody("entry_point_unqualified", examined)
    return InstalledCustody("installed_payload_matched", examined)
