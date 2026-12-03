# mypy: disable-error-code="import-not-found, import-untyped"
"""Qualification only: native two-owner rehearsal in the managed composition.

Run with a fresh managed Windows x64 or ARM64 interpreter, outside the
checkout. Only fictional data; no real workspace.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import sysconfig
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory

from issue18_native_mixed_pdf_rehearsal import _exercise_native_mixed_pdf
from issue19_g1_installed_teacher_home_rehearsal import (
    _FAILURE_CODES,
    HomeAcceptanceRefused,
    _run_case,
)

from paper_data_suite import returned_paper_installed_wheels as wheels
from paper_data_suite.attention_artifact_store import (
    managed_attention_artifact_directory,
)
from paper_data_suite.returned_paper_managed_readiness import (
    MANAGED_NATIVE_CONTRACT,
    MANAGED_PAPER_WHEELS,
    MANAGED_RUNTIMES,
    inspect_managed_paper_readiness,
)
from paper_data_suite.returned_paper_payload_audit import audit_installed_paper_payloads
from paper_data_suite.returned_paper_runtime_probe import _native_versions_and_symbols

_EXPECTED = {
    "pds-core": "0.6.7",
    "scoreform": "0.13.0",
    "quillan": "0.10.6",
    "pds-concord": "0.3.4",
    "pds-vitrine": "0.2.0",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheelhouse", type=Path, required=True)
    args = parser.parse_args()
    stage = "runtime"
    try:
        root = Path(sys.prefix).resolve(strict=True)
        if (
            (sysconfig.get_platform().casefold(), sys.version_info[:2])
            not in MANAGED_RUNTIMES
            or root == Path(sys.base_prefix).resolve(strict=True)
            or not (root / ".pds-suite-environment.json").is_file()
        ):
            raise ValueError("managed Windows qualification runtime required")
        stage = "composition"
        for distribution, version in _EXPECTED.items():
            if metadata.version(distribution) != version:
                raise ValueError("managed version mismatch")
        import paper_data_suite

        location = Path(str(paper_data_suite.__file__)).resolve(strict=True)
        if not location.is_relative_to(root):
            raise ValueError("source checkout import refused")
        stage = "payload"
        audit_installed_paper_payloads(
            args.wheelhouse, specifications=MANAGED_PAPER_WHEELS,
        )
        stage = "native_dependencies"
        for distribution, version in _native_versions_and_symbols(
            MANAGED_NATIVE_CONTRACT
        ):
            print(f"PDS27_NATIVE_DEPENDENCY={distribution}=={version}")
        stage = "external_prerequisites"
        for command in ("pdfinfo", "pdftoppm"):
            if shutil.which(command) is None:
                raise wheels.WheelQualificationError(
                    f"required Poppler command unavailable: {command}"
                )
            print(f"PDS27_EXTERNAL_PREREQUISITE={command}:available")
        stage = "profiles"
        from pds_core.module_profiles import build_module_registry

        registry = build_module_registry(discover_installed=True)
        if registry.module_ids() != ("concord", "quillan", "scoreform"):
            raise ValueError("managed profile membership differs")
        stage = "native_custody"
        with TemporaryDirectory(prefix="pds27_paper_") as temporary:
            workspace = Path(temporary).resolve() / "suite18_synthetic_workspace"
            workspace.mkdir()
            _exercise_native_mixed_pdf(workspace)
        print("PDS27_MANAGED_NATIVE_MIXED_PDF_PASSED", flush=True)
        stage = "managed_admission"
        store = managed_attention_artifact_directory()
        if not inspect_managed_paper_readiness(store):
            raise ValueError("managed action-time readiness refused")
        stage = "teacher_home"
        with TemporaryDirectory(prefix="pds27_paper_home_") as temporary:
            parent = Path(temporary).resolve()
            for scenario in (
                "cancel_first", "retain_only", "cancel_second", "dispatch"
            ):
                stage = "teacher_home_" + scenario
                _run_case(parent, None, scenario)
                print("PDS27_PAPER_HOME_" + scenario.upper() + "_PASSED",
                      flush=True)
    except (Exception, KeyboardInterrupt) as error:
        print(
            f"PDS27_MANAGED_PAPER_REFUSED={stage}:{type(error).__name__}",
            file=sys.stderr,
        )
        if isinstance(error, wheels.WheelQualificationError):
            print(str(error), file=sys.stderr)
        if isinstance(error, HomeAcceptanceRefused):
            print(_FAILURE_CODES.get(str(error), "unclassified"), file=sys.stderr)
        return 2
    print("PDS27_MANAGED_PAPER_HOME_PASSED")
    print("PDS27_PAPER_RUNTIME=" + sysconfig.get_platform().casefold())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
