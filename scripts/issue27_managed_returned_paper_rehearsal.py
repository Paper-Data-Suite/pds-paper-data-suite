# mypy: disable-error-code="import-not-found, import-untyped"
"""Qualification only: native two-owner rehearsal in the managed composition.

Run with the fresh managed Windows x64 Python 3.11 interpreter, outside the
checkout. Never grants live admission, and never opens a real workspace.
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

from paper_data_suite import returned_paper_installed_wheels as wheels
from paper_data_suite.returned_paper_payload_audit import audit_installed_paper_payloads
from paper_data_suite.returned_paper_runtime_probe import _native_versions_and_symbols

_CANDIDATES = (
    wheels.OfficialWheel(
        "pds-core", "0.6.7", "pds_core-0.6.7-py3-none-any.whl",
        "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd",
    ),
    *wheels.OFFICIAL_WHEELS[1:],
)
# Match Concord 0.3.4's declared native dependencies. This contract is
# qualification-only until actual installed E2E acceptance is established.
_MANAGED_NATIVE_CONTRACT = (
    ("pypdfium2", ">=4.30,<5", "pypdfium2", "PdfDocument"),
    ("zxing-cpp", ">=3.1.1,<4", "zxingcpp", "read_barcodes"),
    ("Pillow", ">=11,<13", "PIL.Image", "open"),
)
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
            sysconfig.get_platform().casefold() != "win-amd64"
            or sys.version_info[:2] != (3, 11)
            or root == Path(sys.base_prefix).resolve(strict=True)
            or not (root / ".pds-suite-environment.json").is_file()
        ):
            raise ValueError("managed x64 Python 3.11 required")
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
            args.wheelhouse, specifications=_CANDIDATES,
        )
        stage = "native_dependencies"
        for distribution, version in _native_versions_and_symbols(
            _MANAGED_NATIVE_CONTRACT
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
    except (Exception, KeyboardInterrupt) as error:
        print(
            f"PDS27_MANAGED_PAPER_REFUSED={stage}:{type(error).__name__}",
            file=sys.stderr,
        )
        if isinstance(error, wheels.WheelQualificationError):
            print(str(error), file=sys.stderr)
        return 2
    print("PDS27_MANAGED_NATIVE_MIXED_PDF_PASSED")
    print("PDS27_PAPER_LIVE_ADMISSION_UNCHANGED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
