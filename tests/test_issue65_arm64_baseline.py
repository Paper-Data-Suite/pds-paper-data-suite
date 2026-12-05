from __future__ import annotations

import struct
from pathlib import Path

import pytest

from scripts.issue65_arm64_baseline import (
    MACHINE_ARM64,
    isolated_env,
    pe_machine,
    read_contract,
    validate_production,
    wheel_url,
)


def test_migration_preserves_existing_application_versions() -> None:
    contract = read_contract()
    previous = contract["production"]["distributions"]
    pins = contract["candidate"]["distributions"]
    current = {pin["distribution"]: pin["version"] for pin in pins}
    assert len(current) == len(pins) == 8
    assert previous.keys() == current.keys()
    assert {name for name in previous if previous[name] != current[name]} == {
        "paper-data-suite", "pds-core",
    }
    assert current["pds-vitrine"] == "0.3.0"
    assert {
        pin["distribution"] for pin in pins if pin["role"] == "extension"
    } == {"pds-vitrine", "pds-meridian", "pds-portia"}
    for pin in pins:
        assert len(pin["sha256"]) == 64
        int(pin["sha256"], 16)
        assert wheel_url(pin).endswith("/" + pin["wheel"])


def test_production_inventory_drift_refused() -> None:
    contract = read_contract()
    expected = contract["production"]
    receipt = {
        "architecture": expected["architecture"],
        "python": expected["python"],
        "distributions": list(expected["distributions"].items()),
    }
    validate_production(receipt, contract)
    receipt["architecture"] = "win-arm64"
    with pytest.raises(ValueError, match="composition changed"):
        validate_production(receipt, contract)


def test_native_machine_field(tmp_path: Path) -> None:
    image = bytearray(128)
    image[:2] = b"MZ"
    struct.pack_into("<I", image, 0x3C, 0x40)
    image[0x40:0x44] = b"PE\x00\x00"
    struct.pack_into("<H", image, 0x44, MACHINE_ARM64)
    path = tmp_path / "test.pyd"
    path.write_bytes(image)
    assert pe_machine(path) == MACHINE_ARM64
    struct.pack_into("<H", image, 0x44, 0x8664)
    path.write_bytes(image)
    assert pe_machine(path) != MACHINE_ARM64


def test_invalid_pe_refused(tmp_path: Path) -> None:
    path = tmp_path / "invalid.pyd"
    path.write_bytes(b"not PE")
    with pytest.raises(ValueError, match="not a Windows PE image"):
        pe_machine(path)


def test_child_environment_excludes_parent_workspace_and_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", "production")
    monkeypatch.setenv("PYTHONPATH", "source-checkout")
    monkeypatch.setenv("PIP_INDEX_URL", "https://example.invalid")
    env = isolated_env(tmp_path)
    assert "PDS_WORKSPACE_ROOT" not in env
    assert "PYTHONPATH" not in env
    assert "PIP_INDEX_URL" not in env
    assert env["LOCALAPPDATA"] == str(tmp_path)
    assert env["PIP_ONLY_BINARY"] == ":all:"
    assert env["PIP_NO_INDEX"] == "1"
    assert "PIP_NO_INDEX" not in isolated_env(tmp_path, network=True)
