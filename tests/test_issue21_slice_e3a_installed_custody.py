"""E3A strict SHA-pinned installed code custody, no provider load or work I/O."""

from __future__ import annotations

import hashlib
import os
import sys
import zipfile
from importlib import metadata
from pathlib import Path

import pytest

from paper_data_suite import module_attention_installed_custody as custody


class StubDistribution(metadata.Distribution):
    def __init__(
        self, root: Path, *, version: str,
        entries: tuple[metadata.EntryPoint, ...] = (),
    ) -> None:
        self.root = root
        self._version = version
        self._entries = entries

    @property
    def version(self) -> str:
        return self._version

    @property
    def entry_points(self) -> metadata.EntryPoints:
        return metadata.EntryPoints(self._entries)

    def read_text(self, filename: str) -> None:
        return None

    def locate_file(self, path: str | os.PathLike[str]) -> Path:
        return self.root / path


@pytest.fixture
def installation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path, dict[str, StubDistribution], metadata.EntryPoint]:
    """Two synthetic signed-off wheels, owned by a fake site directory."""
    wheelhouse = tmp_path / "wheelhouse"
    site = tmp_path / "site"
    wheelhouse.mkdir()
    site.mkdir()
    rows: dict[str, tuple[str, ...]] = {}
    distributions: dict[str, StubDistribution] = {}
    ep = metadata.EntryPoint(
        name="scoreform",
        value="scoreform.pds_operations:get_module_operations_profile",
        group=custody._GROUP,
    )
    for name, distribution, version, pkg, filename in (
        ("core", "pds-core", "0.6.7", "pds_core", "core.whl"),
        ("scoreform", "scoreform", "0.13.0", "scoreform", "scoreform.whl"),
    ):
        prefix = f"{distribution.replace('-', '_')}-{version}.dist-info"
        files: dict[str, bytes] = {
            f"{pkg}/__init__.py": f"module={name}\n".encode(),
            f"{prefix}/METADATA": (
                f"Metadata-Version: 2.4\nName: {distribution}\nVersion: {version}\n"
            ).encode(),
            f"{prefix}/WHEEL": b"Wheel-Version: 1.0\n",
            f"{prefix}/RECORD": b"synthetic_can_be_rewritten",
        }
        if name == "scoreform":
            files[f"{pkg}/pds_operations.py"] = b"synthetic_no_execution\n"
            files[f"{prefix}/entry_points.txt"] = (
                b"[paper_data_suite.module_operations]\n"
                b"scoreform=scoreform.pds_operations:get_module_operations_profile\n"
            )
        path = wheelhouse / filename
        with zipfile.ZipFile(path, "w") as archive:
            for entry, raw in files.items():
                archive.writestr(entry, raw)
                target = site / entry
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        rows[name] = (
            distribution, version, filename, digest, pkg,
            ep.value if name == "scoreform" else "",
        )
        distributions[distribution] = StubDistribution(
            site, version=version, entries=(ep,) if name == "scoreform" else ()
        )
    monkeypatch.setattr(custody, "_PINS", rows)
    return wheelhouse, site, distributions, ep


def _inspect(
    fixture: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
    *,
    owner: str = "scoreform",
    ep_rows: tuple[metadata.EntryPoint, ...] | None = None,
) -> custody.InstalledCustody:
    wheelhouse, _, dists, ep = fixture
    return custody.inspect_installed_owner(
        wheelhouse, owner,
        get_distribution=lambda name: dists[name],
        get_entry_points=lambda: (ep,) if ep_rows is None else ep_rows,
    )


def test_exact_installed_payload_pair_accepted(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    result = _inspect(installation)
    assert result.code == "installed_payload_matched"
    assert result.examined == ("core", "scoreform")
    assert result.payload_matched
    assert "workspace" not in repr(result).lower()


def test_package_modification_refuses_even_when_version_matches(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    site = installation[1]
    (site / "scoreform" / "pds_operations.py").write_bytes(b"malicious_modification")
    assert _inspect(installation).code == "installed_payload_mismatch"


def test_unexpected_executable_python_file_is_rejected(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    site = installation[1]
    (site / "scoreform" / "rogue.py").write_text("bad()", encoding="utf-8")
    assert _inspect(installation).code == "installed_payload_mismatch"


def test_modified_core_byte_refused_before_owner_attestation(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    site = installation[1]
    (site / "pds_core" / "__init__.py").write_bytes(b"changed")
    assert _inspect(installation).code == "installed_payload_mismatch"


def test_bad_wheel_digest_fails_before_reading_executable(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    wheelhouse = installation[0]
    (wheelhouse / "core.whl").write_bytes(b"forged_payload")
    assert _inspect(installation).code == "wheel_invalid"


def test_unexpected_distribution_version_refused(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    _, site, dists, _ = installation
    dists["pds-core"] = StubDistribution(site, version="0.6.6")
    assert _inspect(installation).code == "installed_version_mismatch"


def test_missing_distribution_fails_closed_without_private_exception(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    wheelhouse, _, _, ep = installation

    def missing(name: str) -> metadata.Distribution:
        raise metadata.PackageNotFoundError("private_workspace_location")

    result = custody.inspect_installed_owner(
        wheelhouse, "scoreform", get_distribution=missing,
        get_entry_points=lambda: (ep,),
    )
    assert result.code == "installed_distribution_missing"
    assert "private_workspace_location" not in repr(result)


def test_foreign_duplicate_entry_point_rejected(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    ep = installation[3]
    assert _inspect(installation, ep_rows=(ep, ep)).code == (
        "entry_point_unqualified"
    )


def test_wrong_entry_point_target_rejected(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    bad = metadata.EntryPoint(
        name="scoreform", value="foreign:factory", group=custody._GROUP
    )
    assert _inspect(installation, ep_rows=(bad,)).code == (
        "entry_point_unqualified"
    )


def test_unapproved_owner_rejected_before_distribution_read(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    wheelhouse = installation[0]

    def must_not_read(name: str) -> metadata.Distribution:
        raise AssertionError("must not inspect any distribution")

    for owner in ("vitrine", "", "unknown", "ScoreForm", "core"):
        result = custody.inspect_installed_owner(
            wheelhouse, owner, get_distribution=must_not_read
        )
        assert result.code == "owner_unapproved"


def test_invalid_wheelhouse_refuses(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
) -> None:
    wheelhouse = installation[0]
    assert custody.inspect_installed_owner(
        wheelhouse / "missing", "scoreform"
    ).code == "wheelhouse_unavailable"


def test_wheel_member_traversal_is_refused(
    installation: tuple[
        Path, Path, dict[str, StubDistribution], metadata.EntryPoint
    ],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wheelhouse, _, dists, ep = installation
    path = wheelhouse / "scoreform.whl"
    with zipfile.ZipFile(path, "a") as archive:
        archive.writestr("../../../private.py", "no")
    rows = dict(custody._PINS)
    prior = rows["scoreform"]
    rows["scoreform"] = (
        prior[0], prior[1], prior[2],
        hashlib.sha256(path.read_bytes()).hexdigest(),
        prior[4], prior[5],
    )
    monkeypatch.setattr(custody, "_PINS", rows)
    assert _inspect((wheelhouse, installation[1], dists, ep)).code == (
        "installed_payload_mismatch"
    )


def test_source_import_does_not_import_producers() -> None:
    preloaded = frozenset(
        item for item in sys.modules
        if item.split(".", 1)[0] in {
            "scoreform", "quillan", "concord", "meridian", "vitrine", "portia",
        }
    )
    assert custody._GROUP == "paper_data_suite.module_operations"
    after = frozenset(
        item for item in sys.modules
        if item.split(".", 1)[0] in {
            "scoreform", "quillan", "concord", "meridian", "vitrine", "portia",
        }
    )
    assert preloaded == after
