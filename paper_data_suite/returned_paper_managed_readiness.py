"""Current managed Windows paper readiness; no consent or handler execution."""

from __future__ import annotations

import shutil
import sys
import sysconfig
from importlib import metadata
from pathlib import Path

from paper_data_suite.applications import ApplicationLaunchStatus
from paper_data_suite.evergreen_local_application_inventory import (
    collect_local_launch_inventory,
)
from paper_data_suite.returned_paper_action_time_readiness import (
    _pip_check_current_interpreter,
)
from paper_data_suite.returned_paper_installed_wheels import (
    OFFICIAL_WHEELS,
    OfficialWheel,
    qualify_installed_profiles,
)
from paper_data_suite.returned_paper_payload_audit import (
    _audit_one,
    audit_installed_paper_payloads,
)
from paper_data_suite.returned_paper_runtime_probe import _native_versions_and_symbols

# This candidate is release-gated by the installed mixed PDF and Home
# consent rehearsals on each declared runtime. Legacy #19 stays independent.
MANAGED_RUNTIMES = frozenset({
    ("win-amd64", (3, 11)),
    ("win-amd64", (3, 13)),
    ("win-arm64", (3, 13)),
})
MANAGED_PAPER_WHEELS = (
    OfficialWheel(
        "pds-core", "0.6.7", "pds_core-0.6.7-py3-none-any.whl",
        "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd",
    ),
    *OFFICIAL_WHEELS[1:],
)
CONCORD_WHEEL = OfficialWheel(
    "pds-concord", "0.3.4", "pds_concord-0.3.4-py3-none-any.whl",
    "35fbebf4338420c83047f0cb4a09d06b22bb493abf4d67e6082e59ae4fc35b23",
    "concord", "concord.pds_module:get_module_profile",
)
MANAGED_NATIVE_CONTRACT = (
    ("pypdfium2", ">=4.30,<5", "pypdfium2", "PdfDocument"),
    ("zxing-cpp", ">=3.1.1,<4", "zxingcpp", "read_barcodes"),
    ("Pillow", ">=11,<13", "PIL.Image", "open"),
)


def managed_installation() -> bool:
    return (Path(sys.prefix) / ".pds-suite-environment.json").is_file()


def managed_host_supported() -> bool:
    return (
        sys.platform == "win32"
        and (sysconfig.get_platform().casefold(), sys.version_info[:2])
        in MANAGED_RUNTIMES
        and Path(sys.prefix).resolve() != Path(sys.base_prefix).resolve()
        and Path(sys.executable).absolute().is_relative_to(
            Path(sys.prefix).absolute()
        )
        and managed_installation()
    )


def inspect_managed_paper_readiness(wheelhouse: Path) -> bool:
    """Check actual current bytes, native symbols, launchers and profiles.

    A true result is only a diagnostic. Live policy and independent teacher
    consent remain separate. Do not import or execute providers on Home entry.
    """
    if not managed_host_supported():
        return False
    try:
        audit_installed_paper_payloads(
            wheelhouse, specifications=MANAGED_PAPER_WHEELS,
        )
        _audit_one(
            wheelhouse, CONCORD_WHEEL, environment_root=Path(sys.prefix),
            distribution_lookup=metadata.distribution,
        )
        inventory = collect_local_launch_inventory()
        for name in ("scoreform", "quillan"):
            entries = [
                row for row in inventory.applications if row.component_id == name
            ]
            if (
                len(entries) != 1
                or entries[0].status is not ApplicationLaunchStatus.AVAILABLE
                or entries[0].launcher_path is None
            ):
                return False
        if not _pip_check_current_interpreter():
            return False
        if any(shutil.which(command) is None for command in ("pdfinfo", "pdftoppm")):
            return False
        _native_versions_and_symbols(MANAGED_NATIVE_CONTRACT)
        return qualify_installed_profiles(
            (*MANAGED_PAPER_WHEELS, CONCORD_WHEEL)
        ) == ("concord", "quillan", "scoreform")
    except (Exception, KeyboardInterrupt):
        return False
