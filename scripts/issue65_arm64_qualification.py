"""Issue #65: one unattended native installation and functional qualification.

All data are fictional. Existing production settings, launchers and records
are not selected. Source-pinned owner acceptance programs are harnesses only;
the actual PDS packages and console entry points must come from the new venv.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

from scripts.issue65_arm64_baseline import (
    REPO,
    isolated_env,
    production_receipt,
    provision,
    sha256,
)

SOURCE_PINS = Path(__file__).with_name("issue65_acceptance_sources.json")


def collect_sources(root: Path) -> None:
    """Fetch only reviewed release-commit paths and verify Git blob identities."""
    pins = json.loads(SOURCE_PINS.read_text(encoding="utf-8"))
    for pin in pins:
        destination = root / pin["repo"] / Path(pin["path"]).name
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = (
            f"https://raw.githubusercontent.com/Paper-Data-Suite/{pin['repo']}/"
            f"{pin['ref']}/{pin['path']}"
        )
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(pin["size"] + 1)
        header = f"blob {len(data)}\0".encode("ascii")
        if (
            len(data) != pin["size"]
            or hashlib.sha1(header + data, usedforsecurity=False).hexdigest()
            != pin["blob"]
        ):
            raise ValueError("owner acceptance source identity mismatch")
        destination.write_bytes(data)


# Only explicit harness directories are inserted, not owner source checkouts.
# Keep this driver in a subprocess; every case has an independent synthetic
# workspace and HOME. This also avoids importing an owner package into the
# controller interpreter.
_CHILD = r'''
import importlib.util
import os
import runpy
import sys
from pathlib import Path

case, source, repo, workspace, work = sys.argv[1:]
source, repo, workspace, work = map(Path, (source, repo, workspace, work))
sys.path.insert(0, str(source))
sys.path.insert(0, str(work / "harness"))
sys.path.insert(0, str(work / "harness" / "scripts"))
prefix = Path(sys.prefix).resolve()
for name in ("paper_data_suite", "pds_core", "scoreform", "quillan",
             "concord", "meridian", "vitrine", "portia"):
    spec = importlib.util.find_spec(name)
    assert spec is not None and spec.origin is not None
    assert Path(spec.origin).resolve().is_relative_to(prefix)
# Some released harnesses require sibling modules not to have been imported
# before their own provenance checks. The find_spec calls above establish
# origin without importing sibling packages.
if case == "core":
    m = runpy.run_path(str(source / "verify_v067_installed_acceptance.py"))
    for function, directory in (
        ("_assert_consolidated_teacher_surfaces", "notes"),
        ("_assert_guarded_roster_import", "roster"),
        ("_assert_starter_pack_surface", "standards"),
        ("_assert_bounded_retained_source_contract", "custody"),
    ):
        m[function](workspace / directory)
elif case == "scoreform_generated":
    workspace.rmdir()
    m = runpy.run_path(str(
        source / "verify_installed_guided_scan_to_results_acceptance.py"
    ))
    m["verify"](workspace, version="0.13.0", expected_core_version="0.6.7")
elif case == "scoreform_publication":
    workspace.rmdir()
    m = runpy.run_path(str(source / "verify_installed_producer_acceptance.py"))
    m["run_acceptance"](workspace, version="0.13.0",
                        expected_core_version="0.6.7")
elif case == "quillan_review":
    fixture = runpy.run_path(str(source / "run_installed_acceptance.py"))
    workspace.rmdir()
    result = fixture["_run_full_workflow"](
        workspace, work=work, env=os.environ.copy(),
    )
    assert result["module_qualified"] is True
    m = runpy.run_path(str(source / "verify_installed_class_set_acceptance.py"))
    # Use the native workflow functions. Do not change the historical
    # command-line version choices or pretend this is its original release.
    for function in (
        "_exercise_assignment_copy", "_exercise_review_preset",
        "_exercise_context", "_exercise_class_review_state",
        "_exercise_mixed_matrix",
    ):
        m[function](workspace)
elif case == "concord_grouping":
    original = source / "smoke_test_issue136_grouping_installed.py"
    code = original.read_text(encoding="utf-8")
    old = '("pds-core", pds_core, "0.6.6")'
    assert code.count(old) == 1
    adapted = work / "grouping_migration.py"
    adapted.write_text(code.replace(old, '("pds-core", pds_core, "0.6.7")'),
                       encoding="utf-8")
    m = runpy.run_path(str(adapted))
    sys.argv = ["grouping", str(repo)]
    m["main"]()
elif case == "meridian_grade_items":
    m = runpy.run_path(str(source / "smoke_test_grade_items_wheel.py"))
    outside = work / "outside"
    outside.mkdir()
    m["run_prepared_smoke"](Path(sys.executable), work, outside)
elif case == "portia_workflow":
    m = runpy.run_path(str(source / "smoke_test_wheel.py"))
    m["_workflow_smoke"](Path(sys.executable), cwd=workspace, env=os.environ.copy())
elif case == "live_portfolio":
    import live_installed_acceptance_scenario as scenario
    # Only adapt the historical version guard to the separately pinned,
    # already verified composition. All workflow assertions remain intact.
    scenario.EXPECTED_VERSIONS = {
        "pds-core": "0.6.7", "scoreform": "0.13.0",
        "quillan": "0.10.6", "pds-concord": "0.3.4",
        "pds-vitrine": "0.3.0",
    }
    workspace.rmdir()  # The original scenario requires a new workspace.
    result = scenario.run(
        workspace=workspace, repository=source, work_root=work,
        portfolio_snapshot=True, negative_matrix=False, custody_verifier=False,
    )
    assert result.get("snapshot"), "live snapshot evidence absent"
elif case == "suite_launch":
    from scripts.issue21_native_attention_acceptance import _SETUP
    exec(_SETUP, {})
    from paper_data_suite.applications import ApplicationLaunchStatus
    from paper_data_suite.evergreen_local_application_inventory import (
        collect_local_launch_inventory,
    )
    import subprocess

    inventory = collect_local_launch_inventory()
    owners = {"scoreform", "quillan", "concord", "meridian", "vitrine", "portia"}
    applications = {
        row.component_id: row for row in inventory.applications
        if row.component_id in owners
    }
    assert set(applications) == owners
    for row in applications.values():
        assert row.status is ApplicationLaunchStatus.AVAILABLE
        assert row.launcher_path is not None
        result = subprocess.run(
            [str(row.launcher_path), "--help"], cwd=workspace,
            env=os.environ.copy(), text=True, capture_output=True, timeout=60,
        )
        assert result.returncode == 0, "installed launcher help failed"
    result = subprocess.run(
        [str(Path(sys.executable).with_name("pds.exe")), "doctor"],
        cwd=workspace, env=os.environ.copy(), text=True,
        capture_output=True, timeout=120,
    )
    assert result.returncode == 0, "Suite Doctor failed"
elif case == "suite_attention":
    from scripts.issue21_native_attention_acceptance import _SETUP, _snapshot
    from scripts.issue27_installed_teacher_home_acceptance import _CHILD as journey
    exec(_SETUP, {})
    before = _snapshot(workspace)
    # Additional installed module-operations providers are not eligible for
    # evaluation in this release. Do not require them to be absent.
    old = '    ("meridian", "Meridian: Provider not declared"),'
    assert old in journey
    journey = journey.replace(old, "")
    scope = {}
    exec(journey, scope)
    for label in ("Meridian", "Vitrine", "Portia"):
        lines = [line for line in scope["text"].splitlines()
                 if line.strip().startswith(label + ":")]
        assert lines and not any("Evaluated:" in line for line in lines)
    assert _snapshot(workspace) == before
elif case == "suite_paper":
    from issue18_native_mixed_pdf_rehearsal import _exercise_native_mixed_pdf
    from issue19_g1_installed_teacher_home_rehearsal import _run_case
    from paper_data_suite.attention_artifact_store import (
        managed_attention_artifact_directory,
    )
    from paper_data_suite.returned_paper_managed_readiness import (
        inspect_managed_paper_readiness,
    )
    from tempfile import TemporaryDirectory
    assert inspect_managed_paper_readiness(managed_attention_artifact_directory())
    with TemporaryDirectory(prefix="pds65-paper-native-") as tmp:
        native_workspace = Path(tmp).resolve() / "suite18_synthetic_workspace"
        native_workspace.mkdir()
        _exercise_native_mixed_pdf(native_workspace)
    with TemporaryDirectory(prefix="pds65-paper-home-") as tmp:
        parent = Path(tmp).resolve()
        for decision in ("cancel_first", "retain_only", "cancel_second", "dispatch"):
            _run_case(parent, None, decision)
else:
    raise ValueError("unknown qualification case")
print("PDS65_CASE_PASS=" + case, flush=True)
'''

CASES = (
    ("core", "pds-core"),
    ("scoreform_generated", "pds-scoreform"),
    ("scoreform_publication", "pds-scoreform"),
    ("quillan_review", "pds-quillan"),
    ("concord_grouping", "pds-concord"),
    ("meridian_grade_items", "pds-meridian"),
    ("portia_workflow", "pds-portia"),
    ("live_portfolio", "pds-vitrine"),
    ("suite_launch", "suite"),
    ("suite_attention", "suite"),
    ("suite_paper", "suite"),
)


def copy_suite_harness(destination: Path) -> None:
    """Copy only qualification scripts; never expose checkout package roots."""
    scripts = destination / "scripts"
    scripts.mkdir(parents=True)
    for path in (REPO / "scripts").glob("*.py"):
        shutil.copyfile(path, scripts / path.name)


def bounded_exception_type(stderr: str) -> str:
    """Return a type identifier only, never source lines or exception text."""
    for line in reversed(stderr.splitlines()):
        name = line.partition(":")[0].strip()
        if name.isidentifier() and name.endswith(("Error", "Failure", "Refused")):
            return name
    return "unclassified"


def run_case(
    python: Path, scratch: Path, sources: Path, case: str, owner: str,
    *, diagnostics: Path | None = None,
) -> dict[str, Any]:
    work = scratch / case
    work.mkdir()
    home = work / "home"
    workspace = work / "workspace"
    for directory in (home, workspace):
        directory.mkdir()
    env = isolated_env(home)
    env["PDS_WORKSPACE_ROOT"] = str(workspace)
    # Only Suite cases use the shared scripts. Keep the copies outside the
    # checkout; no package source is copied.
    if owner == "suite":
        copy_suite_harness(work / "harness")
    try:
        outcome = subprocess.run(
            [str(python), "-I", "-B", "-c", _CHILD, case,
             str(sources / owner), str(REPO), str(workspace), str(work)],
            cwd=work, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=900, check=False,
        )
        if diagnostics is not None:
            (diagnostics / (case + ".log")).write_text(
                "STDOUT\n" + outcome.stdout + "\nSTDERR\n" + outcome.stderr,
                encoding="utf-8",
            )
        passed = (
            outcome.returncode == 0
            and f"PDS65_CASE_PASS={case}" in outcome.stdout.splitlines()
        )
        if passed:
            return {"case": case, "status": "PASS"}
        # All child input records are synthetic. Do not export raw output;
        # use bounded failure classification in the consolidated receipt.
        return {
            "case": case, "status": "FAIL",
            "reason": f"child_exit_{outcome.returncode}",
            "exception_type": bounded_exception_type(outcome.stderr),
        }
    except subprocess.TimeoutExpired as error:
        if diagnostics is not None:
            def decoded(value: str | bytes | None) -> str:
                if isinstance(value, bytes):
                    return value.decode("utf-8", errors="replace")
                return value or ""
            (diagnostics / (case + ".log")).write_text(
                "STDOUT\n" + decoded(error.stdout) + "\nSTDERR\n"
                + decoded(error.stderr), encoding="utf-8",
            )
        return {"case": case, "status": "FAIL", "reason": "timeout"}


def qualify(args: argparse.Namespace) -> dict[str, Any]:
    """One controller, one provision, all independent functional cases."""
    target = args.candidate
    receipt = args.receipt
    if (
        not receipt.is_absolute()
        or receipt.exists()
        or any(receipt.resolve().is_relative_to(root.resolve()) for root in (
            args.production, args.candidate, REPO,
        ))
    ):
        raise ValueError("receipt path refused")
    baseline = receipt.with_name(receipt.stem + "-baseline.json")
    report: dict[str, Any] = {
        "schema": 1,
        "status": "FAIL",
        "stage": "provision",
        "cutover": "NOT_AUTHORIZED",
        "cases": [],
        "deferred": ["physical_print_scan", "performance_benchmark"],
        "limits": [
            "ScoreForm generated blank sheet and separate marked 4/4 fixture",
            "launcher help and inventory are not interactive launch/return",
            "Meridian grade-item fixture is not a live classroom import",
        ],
    }
    try:
        report["baseline"] = provision(
            production=args.production, candidate=target,
            launcher=args.launcher, receipt=baseline,
        )
        if report["baseline"]["status"] != "BASELINE_PASS":
            raise ValueError("baseline failed")
        report["stage"] = "functional"
        with tempfile.TemporaryDirectory(prefix="pds65-functional-") as tmp:
            scratch = Path(tmp).resolve()
            sources = scratch / "acceptance"
            sources.mkdir()
            home = scratch / "inventory"
            home.mkdir()
            env = isolated_env(home)
            before = production_receipt(args.production, cwd=home, env=env)
            launcher_hash = sha256(args.launcher)
            collect_sources(sources)
            python = target / "Scripts/python.exe"
            for case, owner in CASES:
                print("PDS65_CASE_STARTED=" + case, flush=True)
                row = run_case(python, scratch, sources, case, owner)
                report["cases"].append(row)
                print(f"PDS65_CASE_RESULT={case}:{row['status']}", flush=True)
            report["production_changed"] = (
                before != production_receipt(args.production, cwd=home, env=env)
                or launcher_hash != sha256(args.launcher)
            )
            if (
                not report["production_changed"]
                and all(row["status"] == "PASS" for row in report["cases"])
            ):
                report["status"] = "FUNCTIONAL_CANDIDATE_PASS"
                report["stage"] = "complete"
    except Exception as error:
        report["failure_type"] = type(error).__name__
    finally:
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("production", "candidate", "launcher", "receipt"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "FUNCTIONAL_CANDIDATE_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
