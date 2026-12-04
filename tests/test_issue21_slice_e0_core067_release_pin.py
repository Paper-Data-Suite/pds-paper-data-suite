"""Suite #21 E0: Core v0.6.7 official-release pin, not runtime admission.

The old #16 v0.6.6 manifest remains historical. No executable entry point
is loaded by these source tests or by the offline Core+owner inspector.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from paper_data_suite.component_inspection import EntryPointObservation
from scripts import issue16_official_wheel_acceptance as legacy
from scripts import issue21_scoreform_offline_preflight as current
from scripts.issue16_official_wheel_acceptance import OfficialWheel, WheelEvidence

CORE_SHA = "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"
CORE_WHEEL = "pds_core-0.6.7-py3-none-any.whl"
EXPECTED_PRODUCERS = (
    ("scoreform", "0.13.0", "scoreform"),
    ("quillan", "0.10.6", "quillan"),
    ("concord", "0.3.4", "pds-concord"),
)


def test_core_release_pin_is_new_and_historical_16_is_unchanged() -> None:
    original = next(row for row in legacy.OFFICIAL_WHEELS if row.component == "core")
    assert original.version == "0.6.6"
    assert original.filename == "pds_core-0.6.6-py3-none-any.whl"
    assert current._CORE_067 == OfficialWheel(
        "core", "pds-core", "0.6.7", "pds-core", CORE_WHEEL, CORE_SHA
    )
    assert current._CORE_067.url == (
        "https://github.com/Paper-Data-Suite/pds-core/"
        "releases/download/v0.6.7/" + CORE_WHEEL
    )
    assert current._CORE_067 is not original
    assert current._BY_OWNER["core"] is current._CORE_067
    assert current._RELEASE_BY_COMPONENT["core"] is current._CORE_067


@pytest.mark.parametrize("owner,version,distribution", EXPECTED_PRODUCERS)
def test_other_pins_remain_original_approved_releases(
    owner: str, version: str, distribution: str
) -> None:
    expected = next(
        spec for spec in legacy.OFFICIAL_WHEELS if spec.component == owner
    )
    actual = current._RELEASE_BY_COMPONENT[owner]
    assert actual == expected
    assert actual.version == version
    assert actual.distribution == distribution


@pytest.mark.parametrize("owner", ("scoreform", "quillan", "concord"))
def test_offline_inspector_reads_new_core_and_exact_owner_only(
    tmp_path: Path, owner: str
) -> None:
    wheel_reads: list[str] = []
    version_reads: list[str] = []
    spec = current._RELEASE_BY_COMPONENT[owner]
    assert spec.entry_point is not None
    assert spec.target is not None

    def wheel_reader(root: Path, selected: OfficialWheel) -> WheelEvidence:
        assert root == tmp_path
        wheel_reads.append(selected.filename)
        return WheelEvidence(
            component=selected.component,
            version=selected.version,
            sha256=selected.digest,
            status="verified_metadata",
        )

    def version_reader(distribution: str) -> str:
        version_reads.append(distribution)
        for selected in (current._CORE_067, spec):
            if selected.distribution == distribution:
                return selected.version
        raise AssertionError("unexpected installed distribution query")

    def entrypoints() -> tuple[EntryPointObservation, ...]:
        return (
            EntryPointObservation(
                group="paper_data_suite.module_operations",
                name=spec.entry_point or "",
                target=spec.target or "",
                distribution=spec.distribution,
                distribution_version=spec.version,
            ),
        )

    result = current.inspect_named_producer_offline_release(
        tmp_path,
        owner_id=owner,
        wheel_inspector=wheel_reader,
        version_lookup=version_reader,
        entrypoint_reader=entrypoints,
    )
    assert result.code == "metadata_consistent_not_admitted"
    assert result.examined == ("core", owner)
    assert wheel_reads == [CORE_WHEEL, spec.filename]
    assert version_reads == ["pds-core", spec.distribution]
    assert not hasattr(result, "validated_profile")


def test_legacy_core_066_is_not_accepted_as_new_release(
    tmp_path: Path,
) -> None:
    def legacy_only(root: Path, spec: OfficialWheel) -> WheelEvidence:
        assert root == tmp_path
        if spec.component == "core":
            return WheelEvidence(
                component="core",
                version="0.6.6",
                sha256=next(
                    row.digest for row in legacy.OFFICIAL_WHEELS
                    if row.component == "core"
                ),
                status="verified_metadata",
            )
        return WheelEvidence(
            component=spec.component,
            version=spec.version,
            sha256=spec.digest,
            status="verified_metadata",
        )

    seen: list[str] = []

    def must_not_read_version(distribution: str) -> str:
        seen.append(distribution)
        raise AssertionError("must not inspect versions after bad wheel")

    result = current.inspect_named_producer_offline_release(
        tmp_path,
        owner_id="scoreform",
        wheel_inspector=legacy_only,
        version_lookup=must_not_read_version,
    )
    assert result.code == "wheel_evidence_unverified"
    assert seen == []
