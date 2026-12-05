"""Retest the four outstanding Issue #65 synthetic cases, without reinstalling.

The accepted first-run receipt must match the installed candidate exactly.
Only the retained native environment is exercised; no production launch.
Diagnostics contain fictional qualification records and local technical paths.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

from scripts.issue65_arm64_baseline import (
    REPO,
    isolated_env,
    production_receipt,
    read_contract,
    run,
    sha256,
    validate_production,
)
from scripts.issue65_arm64_qualification import CASES, collect_sources, run_case

PENDING = (
    "scoreform_generated", "scoreform_publication", "quillan_review", "suite_paper",
)


def validate_prior(prior: dict[str, Any]) -> None:
    baseline = prior["baseline"]
    if (
        prior["status"] != "FAIL" or prior["stage"] != "functional"
        or prior["cutover"] != "NOT_AUTHORIZED"
        or prior["production_changed"] is not False
        or baseline["status"] != "BASELINE_PASS"
        or baseline["production_changed"] is not False
    ):
        raise ValueError("prior receipt is not the accepted partial qualification")
    rows = prior["cases"]
    expected = {
        name: "FAIL" if name in PENDING else "PASS" for name, _ in CASES
    }
    if len(rows) != len(expected) or {
        row["case"]: row["status"] for row in rows
    } != expected:
        raise ValueError("prior case results differ from the accepted partial run")


def retry(args: argparse.Namespace) -> dict[str, Any]:
    production = args.production.resolve(strict=True)
    candidate = args.candidate.resolve(strict=True)
    launcher = args.launcher.resolve(strict=True)
    output = args.output.resolve()
    if (
        candidate.parent != production.parent
        or production.name != "latest-modules"
        or candidate.name != "latest-modules-arm64"
        or output.exists()
        or any(output.is_relative_to(root) for root in (production, candidate, REPO))
        or not (candidate / ".pds-suite-environment.json").is_file()
    ):
        raise ValueError("retry paths refused")
    prior = json.loads(args.prior.read_text(encoding="utf-8"))
    validate_prior(prior)
    output.mkdir(parents=True)
    report: dict[str, Any] = {
        "schema": 1, "status": "FAIL", "stage": "revalidation",
        "cutover": "NOT_AUTHORIZED", "prior_receipt_sha256": sha256(args.prior),
        "retested": [], "production_changed": None,
        "prior_passes": [name for name, _ in CASES if name not in PENDING],
    }
    try:
        with tempfile.TemporaryDirectory(prefix="pds65-retry-") as tmp:
            scratch = Path(tmp).resolve()
            sources = scratch / "sources"
            home = scratch / "home"
            sources.mkdir()
            home.mkdir()
            env = isolated_env(home)
            env["PDS_WORKSPACE_ROOT"] = str(scratch / "probe-workspace")
            before = production_receipt(production, cwd=home, env=env)
            validate_production(before, read_contract())
            observed = {**before, "distributions": [
                list(row) for row in before["distributions"]
            ]}
            if observed != prior["baseline"]["production"]:
                raise ValueError("production inventory differs from original receipt")
            launcher_before = sha256(launcher)
            python = candidate / "Scripts/python.exe"
            try:
                probe = run(
                    [str(python), "-I", "-B",
                     str(REPO / "scripts/issue65_arm64_baseline.py"), "--probe"],
                    cwd=home, env=env,
                )
                if json.loads(probe.stdout) != prior["baseline"]["candidate"]:
                    raise ValueError("candidate composition differs from original")
                run([str(python), "-I", "-m", "pip", "check"], cwd=home, env=env)
                report["stage"] = "retest"
                collect_sources(sources)
                for case, owner in CASES:
                    if case not in PENDING:
                        continue
                    print("PDS65_RETEST_STARTED=" + case, flush=True)
                    row = run_case(
                        python, scratch, sources, case, owner, diagnostics=output,
                    )
                    report["retested"].append(row)
                    print(
                        f"PDS65_RETEST_RESULT={case}:{row['status']}", flush=True,
                    )
            finally:
                report["production_changed"] = (
                    before != production_receipt(production, cwd=home, env=env)
                    or launcher_before != sha256(launcher)
                )
            if (
                report["production_changed"] is False
                and len(report["retested"]) == len(PENDING)
                and all(row["status"] == "PASS" for row in report["retested"])
            ):
                report["status"] = "RETEST_PASS"
                report["stage"] = "complete"
    except Exception as error:
        report["failure_type"] = type(error).__name__
        print("PDS65_RETEST_FAILURE=" + str(error), flush=True)
    finally:
        (output / "receipt.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8",
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("production", "candidate", "launcher", "prior", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    result = retry(parser.parse_args())
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "RETEST_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
