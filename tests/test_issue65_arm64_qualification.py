from __future__ import annotations

import json
from pathlib import Path

from scripts.issue65_arm64_qualification import (
    CASES,
    SOURCE_PINS,
    bounded_exception_type,
)


def test_release_harness_pins_are_finite_and_cover_owners() -> None:
    pins = json.loads(SOURCE_PINS.read_text(encoding="utf-8"))
    assert len(pins) == 13
    assert len({(pin["repo"], pin["path"]) for pin in pins}) == len(pins)
    assert {pin["repo"] for pin in pins} == {
        "pds-core", "pds-scoreform", "pds-quillan", "pds-concord",
        "pds-meridian", "pds-vitrine", "pds-portia",
    }
    for pin in pins:
        assert pin["path"].startswith("scripts/")
        assert Path(pin["path"]).suffix == ".py"
        assert len(pin["ref"]) == len(pin["blob"]) == 40
        assert int(pin["ref"], 16) and int(pin["blob"], 16)
        assert 0 < pin["size"] < 1024 * 1024


def test_finite_case_set_covers_composition() -> None:
    assert len(CASES) == len({name for name, _ in CASES}) == 11
    assert {owner for _, owner in CASES} == {
        "pds-core", "pds-scoreform", "pds-quillan", "pds-concord",
        "pds-meridian", "pds-vitrine", "pds-portia", "suite",
    }


def test_failure_receipt_does_not_echo_private_messages() -> None:
    assert bounded_exception_type("Traceback:\nValueError: PRIVATE") == (
        "ValueError"
    )
    assert bounded_exception_type("PDS2|PRIVATE: payload") == "unclassified"
