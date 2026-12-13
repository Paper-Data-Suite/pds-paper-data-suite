"""Command-line interface for the Paper Data Suite shell."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from paper_data_suite._version import __version__
from paper_data_suite.application_launching import (
    ApplicationLaunchExecutionError,
    ApplicationLaunchRefusedError,
    launch_application,
)
from paper_data_suite.applications import (
    ApplicationInventory,
    ApplicationInventoryError,
    ApplicationLaunchStatus,
)
from paper_data_suite.classroom_setup_cli import run_classroom_setup
from paper_data_suite.compatibility import (
    CompatibilityManifestError,
    ComponentCompatibility,
    ReleaseCompatibilityManifest,
    load_release_compatibility_manifest,
)
from paper_data_suite.doctor import render_doctor_report
from paper_data_suite.evergreen_catalog_preview import (
    CatalogPreviewError,
    inspect_offline_catalog_preview,
)
from paper_data_suite.evergreen_local_application_inventory import (
    collect_local_launch_inventory,
)
from paper_data_suite.evergreen_local_compatibility import LocalInspectionError
from paper_data_suite.evergreen_local_doctor import (
    collect_version_tolerant_doctor_diagnostics as collect_doctor_diagnostics,
)
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.evergreen_selected_witness_cli import (
    SelectedWitnessCliError,
    inspect_selected_witness_catalog_audit,
)
from paper_data_suite.evergreen_signed_lab_cli import (
    add_signed_lab_arguments,
    dispatch_launch,
)
from paper_data_suite.evergreen_staged_catalog_cli import (
    StagedCatalogCliError,
    inspect_offline_staged_catalog_audit,
)
from paper_data_suite.evergreen_update_plan_cli import (
    UpdateReviewCliError,
    inspect_authenticated_update_review,
)
from paper_data_suite.settings import SuiteSettingsError, record_recent_component
from paper_data_suite.settings_cli import (
    run_settings_clear_recent,
    run_settings_reset,
    run_settings_show,
)
from paper_data_suite.workspace_backup_cli import (
    run_workspace_backup_create,
    run_workspace_backup_restore,
    run_workspace_backup_verify,
)
from paper_data_suite.workspace_cli import (
    run_workspace_reset,
    run_workspace_set,
    run_workspace_setup,
    run_workspace_show,
    run_workspace_validate,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the Paper Data Suite command-line parser."""
    parser = argparse.ArgumentParser(
        prog="pds",
        description=(
            "Paper Data Suite suite shell. Operational commands provide bounded, "
            "teacher-facing suite workflows."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")
    doctor = subparsers.add_parser(
        "doctor",
        help="diagnose the installed suite environment without modifying it",
        description=(
            "Diagnose Paper Data Suite runtime, packages, dependencies, public "
            "integration contracts, workspace access, and Core registry health."
        ),
    )
    doctor.add_argument(
        "--workspace",
        type=Path,
        help=(
            "inspect this workspace for this invocation only; do not save or "
            "initialize it"
        ),
    )
    workspace = subparsers.add_parser(
        "workspace",
        help="inspect, validate, select, or reset the shared Core workspace",
        description=(
            "Inspect or explicitly change the shared Paper Data Suite workspace "
            "through suite-qualified public Core services."
        ),
    )
    workspace.set_defaults(workspace_parser=workspace)
    workspace_subparsers = workspace.add_subparsers(dest="workspace_command")
    workspace_subparsers.add_parser(
        "setup",
        help="run guided review-before-write workspace setup",
        description=(
            "Guided workspace selection through Core with candidate preview, "
            "explicit confirmation, and safe cancellation."
        ),
    )
    workspace_subparsers.add_parser(
        "show",
        help="show the currently resolved workspace without changing it",
    )
    workspace_validate = workspace_subparsers.add_parser(
        "validate",
        help="validate an existing workspace without creating or saving it",
    )
    workspace_validate.add_argument(
        "path",
        nargs="?",
        type=Path,
        help="optional explicit workspace candidate; default is current resolution",
    )
    workspace_set = workspace_subparsers.add_parser(
        "set",
        help="initialize and save an explicit workspace through Core",
    )
    workspace_set.add_argument(
        "path",
        type=Path,
        help="workspace path to initialize and save",
    )
    workspace_subparsers.add_parser(
        "reset",
        help="clear only Core's saved workspace preference",
    )
    settings = subparsers.add_parser(
        "settings",
        help="inspect, clear, or reset suite-owned shell convenience settings",
        description=(
            "Inspect or manage privacy-minimized per-user Paper Data Suite shell "
            "settings. These settings never own Core workspace selection or "
            "module workflow state."
        ),
    )
    settings.set_defaults(settings_parser=settings)
    settings_subparsers = settings.add_subparsers(dest="settings_command")
    settings_subparsers.add_parser(
        "show",
        help="show bounded suite settings and current component availability",
        description=(
            "Show suite-owned convenience settings without dumping raw JSON or "
            "treating settings as a workspace authority."
        ),
    )
    settings_subparsers.add_parser(
        "clear-recent",
        help="clear only recent top-level suite component context",
        description=(
            "Clear only the bounded recent-component list. Core workspace "
            "selection and module-owned context are not changed."
        ),
    )
    settings_subparsers.add_parser(
        "reset",
        help="replace only suite shell settings with safe defaults",
        description=(
            "Atomically replace the suite preference document with schema-v1 "
            "defaults without changing Core workspace selection or module state."
        ),
    )
    backup = subparsers.add_parser(
        "backup",
        help="create, verify, or safely restore whole-workspace backups",
        description=(
            "Create protected whole-workspace backups, independently verify a "
            "completed backup, or restore verified opaque workspace bytes to a "
            "new explicit alternate location. Restore never automatically selects "
            "the recovered workspace."
        ),
    )
    backup.set_defaults(backup_parser=backup)
    backup_subparsers = backup.add_subparsers(dest="backup_command")
    backup_create = backup_subparsers.add_parser(
        "create",
        help="create one timestamped non-overwriting workspace backup",
        description=(
            "Create a timestamped, non-overwriting backup of the currently resolved "
            "Core workspace. --destination is the explicit parent directory for the "
            "new backup. The backup contains the same potentially sensitive data as "
            "the workspace. PDS does not encrypt, upload, or cloud-sync the backup."
        ),
    )
    backup_create.add_argument(
        "--destination",
        required=True,
        type=Path,
        help="explicit parent directory under which the timestamped backup is created",
    )
    backup_create.add_argument(
        "--yes",
        action="store_true",
        help="create after preflight without the interactive BACKUP confirmation",
    )
    backup_verify = backup_subparsers.add_parser(
        "verify",
        help="independently verify a completed workspace backup",
        description=(
            "Verify the completed backup-v1 manifest, exact payload inventory, "
            "sizes, and SHA-256 hashes without modifying the backup or resolving "
            "the active Core workspace. Integrity verification is not a digital "
            "signature or runtime-compatibility guarantee."
        ),
    )
    backup_verify.add_argument(
        "backup",
        type=Path,
        help="explicit completed backup root containing manifest.json and workspace/",
    )
    backup_restore = backup_subparsers.add_parser(
        "restore",
        help="restore a verified backup to a new alternate workspace location",
        description=(
            "Verify a completed backup and restore its opaque workspace payload to "
            "one explicit destination that must not already exist. The active Core "
            "workspace is protected and the restored workspace is not selected "
            "automatically."
        ),
    )
    backup_restore.add_argument(
        "backup",
        type=Path,
        help="explicit completed backup root containing manifest.json and workspace/",
    )
    backup_restore.add_argument(
        "--destination",
        required=True,
        type=Path,
        help="exact final restored workspace root; it must not already exist",
    )
    backup_restore.add_argument(
        "--yes",
        action="store_true",
        help="restore after full preflight without interactive RESTORE confirmation",
    )
    subparsers.add_parser(
        "setup",
        help="run guided shared school-year and classroom setup",
        description=(
            "Guided shared setup over the currently resolved Core workspace. "
            "Review school year, classes, rosters, standards, and an initial "
            "Academic Period calendar before any persistent change; only exact "
            "APPLY authorizes Core writes."
        ),
    )
    papers = subparsers.add_parser(
        "papers",
        help="inspect explicitly selected returned papers without processing",
        description=(
            "Read-only returned-paper preflight. No retention, dispatch, "
            "grades, or automatic inbox discovery."
        ),
    )
    papers.set_defaults(papers_parser=papers)
    paper_subparsers = papers.add_subparsers(dest="papers_command")
    preview = paper_subparsers.add_parser(
        "preview",
        help="inspect QR candidates and unresolved pages (read-only)",
    )
    preview.add_argument(
        "--source",
        type=Path,
        required=True,
        action="append",
        help="selected PDF, JPEG or PNG; repeat for multiple sources",
    )
    inbox = paper_subparsers.add_parser(
        "inbox",
        help="list or explicitly select Core scans_inbox files (read-only)",
        description=(
            "List only an explicitly selected, bounded Core scans_inbox. "
            "For a preview, --select must be paired with --snapshot from a "
            "prior listing. No retention or dispatch."
        ),
    )
    inbox.add_argument(
        "--workspace",
        required=True,
        type=Path,
        help="explicit existing Core workspace root; never auto-selected",
    )
    inbox.add_argument(
        "--select",
        type=int,
        action="append",
        help="one-based inventory position to preview; repeat at most eight",
    )
    inbox.add_argument(
        "--snapshot",
        help="64-character lowercase digest from the selected inbox listing",
    )
    modules = subparsers.add_parser(
        "modules",
        help="list installed approved applications or preview signed claims",
        description=(
            "List approved PDS applications and current-environment launcher "
            "availability without importing or starting them. Optional catalog "
            "preview authenticates signed metadata but never enables launch."
        ),
    )
    modules.add_argument(
        "--catalog-cache",
        type=Path,
        help="offline signed metadata cache to preview (read-only)",
    )
    modules.add_argument(
        "--trust-policy",
        type=Path,
        help="trusted public-key policy file for diagnostic verification",
    )
    modules.add_argument(
        "--trust-sha256",
        help="policy SHA-256 obtained from an independent trusted source",
    )
    modules.add_argument(
        "--compare-local-metadata",
        action="store_true",
        help="correlate signed release versions with untrusted local package metadata",
    )
    modules.add_argument(
        "--audit-staged-evidence",
        type=Path,
        help="read-only signed evidence directory for an isolated staged candidate",
    )
    modules.add_argument(
        "--audit-stage-root",
        type=Path,
        help="isolated installed candidate environment to audit (not active)",
    )
    modules.add_argument(
        "--audit-wheelhouse",
        type=Path,
        help="signed candidate wheelhouse to audit without installing anything",
    )
    modules.add_argument(
        "--audit-witness-selected",
        type=Path,
        help="explicit online witnessed selected-stage diagnostic config (no launch)",
    )
    update = subparsers.add_parser(
        "update",
        help="review an authenticated per-module or composition update plan",
        description=(
            "Read-only update planning against a freshly witnessed selected "
            "installation and independently pinned signed catalog. "
            "No installation or activation is supported by this command."
        ),
    )
    update.add_argument(
        "--plan",
        action="store_true",
        help="explicitly request read-only planning; no software changes",
    )
    update.add_argument(
        "--target",
        action="append",
        help="component=exact.version or component=REMOVE; may repeat",
    )
    update.add_argument("--catalog-cache", type=Path)
    update.add_argument("--trust-policy", type=Path)
    update.add_argument("--trust-sha256")
    update.add_argument("--witness-config", type=Path)
    launch = subparsers.add_parser(
        "launch",
        help="launch one locally compatible approved application menu",
        description=(
            "Launch one locally compatible approved application through its "
            "verified public console boundary."
        ),
    )
    launch.add_argument(
        "component_id",
        help="stable suite component ID, for example scoreform or quillan",
    )
    add_signed_lab_arguments(launch)
    return parser


def _status_label(status: ApplicationLaunchStatus) -> str:
    return {
        ApplicationLaunchStatus.AVAILABLE: "available",
        ApplicationLaunchStatus.NOT_INSTALLED: "not installed",
        ApplicationLaunchStatus.INCOMPATIBLE: "incompatible",
        ApplicationLaunchStatus.UNAVAILABLE: "unavailable",
    }[status]


def render_application_inventory(inventory: ApplicationInventory) -> str:
    """Render a concise deterministic teacher-facing application inventory."""
    lines = ["Paper Data Suite applications", ""]
    for application in inventory.applications:
        lines.extend(
            (
                application.display_name,
                f"  Purpose: {application.purpose}",
                f"  Status: {_status_label(application.status)}",
                f"  Component ID: {application.component_id}",
                f"  Historical manifest version: {application.qualified_version}",
                "  Installed version: "
                + (application.installed_version or "not installed"),
                "  Provenance: unverified "
                "(local metadata is not wheel authentication)",
                "  Integration: exact integration qualification not asserted",
            )
        )
        if (
            application.status is ApplicationLaunchStatus.AVAILABLE
            and application.launcher_path is not None
        ):
            lines.append(f"  Launch: pds launch {application.component_id}")
        else:
            lines.append(f"  Reason: {application.reason}")
            if application.remediation is not None:
                lines.append(f"  Remediation: {application.remediation}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _resolved_inventory(
    manifest: ReleaseCompatibilityManifest,
) -> ApplicationInventory:
    # Historic exact manifest is retained, not used as the active version pin.
    del manifest
    return collect_local_launch_inventory()


def _print_inventory_failure(error: Exception) -> None:
    message = str(error)[:500] or error.__class__.__name__
    print(f"Application inventory failed: {message}", file=sys.stderr)


def _run_modules(
    *,
    catalog_cache: Path | None = None,
    trust_policy: Path | None = None,
    trust_sha256: str | None = None,
    compare_local_metadata: bool = False,
    audit_staged_evidence: Path | None = None,
    audit_stage_root: Path | None = None,
    audit_wheelhouse: Path | None = None,
    audit_witness_selected: Path | None = None,
) -> int:
    supplied = (catalog_cache, trust_policy, trust_sha256)
    stage_options = (audit_staged_evidence, audit_stage_root, audit_wheelhouse)
    if audit_witness_selected is not None:
        if (
            any(option is not None for option in stage_options)
            or compare_local_metadata
        ):
            print(
                "Witness-selected audit cannot be combined with staged or "
                "local metadata modes.",
                file=sys.stderr,
            )
            return 2
        if not all(value is not None for value in supplied):
            print(
                "Witness-selected audit requires --catalog-cache, "
                "--trust-policy, and --trust-sha256.",
                file=sys.stderr,
            )
            return 2
        assert catalog_cache is not None
        assert trust_policy is not None
        assert trust_sha256 is not None
        from datetime import datetime, timezone

        try:
            report = inspect_selected_witness_catalog_audit(
                catalog_cache=catalog_cache,
                trust_policy=trust_policy,
                pinned_policy_sha256=trust_sha256,
                configuration=audit_witness_selected,
                now=datetime.now(timezone.utc),
            )
        except SelectedWitnessCliError as error:
            print(f"Witness-selected diagnostic refused: {error}", file=sys.stderr)
            return 1
        print(report, end="")
        return 0
    if any(item is not None for item in stage_options):
        if not all(item is not None for item in (*stage_options, *supplied)):
            print(
                "Staged candidate audit requires all three --audit-* options "
                "and --catalog-cache, --trust-policy, --trust-sha256.",
                file=sys.stderr,
            )
            return 2
        if compare_local_metadata:
            print(
                "Staged audit and --compare-local-metadata cannot be combined.",
                file=sys.stderr,
            )
            return 2
        assert catalog_cache is not None
        assert trust_policy is not None
        assert trust_sha256 is not None
        assert audit_staged_evidence is not None
        assert audit_stage_root is not None
        assert audit_wheelhouse is not None
        from datetime import datetime, timezone

        try:
            report = inspect_offline_staged_catalog_audit(
                catalog_cache=catalog_cache,
                trust_policy=trust_policy,
                pinned_policy_sha256=trust_sha256,
                evidence_directory=audit_staged_evidence,
                stage_root=audit_stage_root,
                wheelhouse=audit_wheelhouse,
                now=datetime.now(timezone.utc),
            )
        except StagedCatalogCliError as error:
            print(f"Staged candidate audit refused: {error}", file=sys.stderr)
            return 1
        print(report, end="")
        return 0
    if compare_local_metadata and not all(value is not None for value in supplied):
        print(
            "Local metadata correlation requires --catalog-cache, --trust-policy, "
            "and --trust-sha256 together.",
            file=sys.stderr,
        )
        return 2
    if any(value is not None for value in supplied):
        if not all(value is not None for value in supplied):
            print(
                "Catalog preview requires --catalog-cache, --trust-policy, "
                "and --trust-sha256 together.",
                file=sys.stderr,
            )
            return 2
        assert catalog_cache is not None
        assert trust_policy is not None
        assert trust_sha256 is not None
        from datetime import datetime, timezone

        try:
            preview = inspect_offline_catalog_preview(
                catalog_cache=catalog_cache,
                trust_policy=trust_policy,
                pinned_policy_sha256=trust_sha256,
                now=datetime.now(timezone.utc),
                compare_local_metadata=compare_local_metadata,
            )
        except CatalogPreviewError as error:
            print(f"Offline signed catalog preview refused: {error}", file=sys.stderr)
            return 1
        print(preview, end="")
        return 0
    try:
        manifest = load_release_compatibility_manifest()
        inventory = _resolved_inventory(manifest)
    except (
        ApplicationInventoryError,
        CompatibilityManifestError,
        LocalInspectionError,
        OSError,
    ) as error:
        _print_inventory_failure(error)
        return 1

    print(render_application_inventory(inventory), end="")
    return 0


def _run_update(
    *,
    plan: bool = False,
    target: tuple[str, ...] = (),
    catalog_cache: Path | None = None,
    trust_policy: Path | None = None,
    trust_sha256: str | None = None,
    witness_config: Path | None = None,
) -> int:
    """Explicitly read-only plan; absence of any required field is not a fallback."""
    if (
        not plan
        or not target
        or any(
            value is None
            for value in (catalog_cache, trust_policy, trust_sha256, witness_config)
        )
    ):
        print(
            "Update planning requires --plan, at least one --target, "
            "--catalog-cache, --trust-policy, --trust-sha256 and --witness-config.",
            file=sys.stderr,
        )
        return 2
    assert catalog_cache is not None
    assert trust_policy is not None
    assert trust_sha256 is not None
    assert witness_config is not None
    import sysconfig
    from datetime import datetime, timezone

    try:
        report = inspect_authenticated_update_review(
            catalog_cache=catalog_cache,
            trust_policy=trust_policy,
            pinned_policy_sha256=trust_sha256,
            witness_configuration=witness_config,
            target_specs=target,
            python_minor=f"{sys.version_info.major}.{sys.version_info.minor}",
            platform_tag=sysconfig.get_platform()
            .lower()
            .replace("-", "_")
            .replace(".", "_"),
            now=datetime.now(timezone.utc),
        )
    except UpdateReviewCliError as error:
        print(f"Authenticated update plan refused: {error}", file=sys.stderr)
        return 1
    print(report, end="")
    return 0


def _manifest_component(
    manifest: ReleaseCompatibilityManifest,
    component_id: str,
) -> ComponentCompatibility | None:
    return next(
        (
            component
            for component in manifest.components
            if component.component_id == component_id
        ),
        None,
    )


def _run_launch(
    component_id: str, *, quiet: bool = False,
    before_start: Callable[[], bool] | None = None,
) -> int:
    """Shared launch authority; dashboard may request fixed, private-safe output."""

    def report(message: str) -> None:
        if not quiet:
            print(message, file=sys.stderr)

    try:
        manifest = load_release_compatibility_manifest()
    except (CompatibilityManifestError, OSError) as error:
        if not quiet:
            _print_inventory_failure(error)
        return 1

    component = next(
        (item for item in APPROVED_COMPONENTS if item.component_id == component_id),
        None,
    )
    if component is None:
        report(
            f"Unknown Paper Data Suite component ID: {component_id}.",
        )
        return 2
    if not component.launchable:
        report(
            f"{component.display_name} is known to the approved registry but is not a "
            "suite-launchable application.",
        )
        return 1

    try:
        inventory = _resolved_inventory(manifest)
    except (
        ApplicationInventoryError,
        CompatibilityManifestError,
        LocalInspectionError,
        OSError,
    ) as error:
        if not quiet:
            _print_inventory_failure(error)
        return 1

    application = inventory.for_component(component_id)
    if application is None:
        report(
            f"Application inventory does not contain component {component_id}.",
        )
        return 1

    if (
        application.status is not ApplicationLaunchStatus.AVAILABLE
        or application.launcher_path is None
    ):
        report(
            f"Cannot launch {application.display_name}: "
            f"{_status_label(application.status)}; {application.reason}",
        )
        if application.remediation is not None:
            report(f"Remediation: {application.remediation}")
        return 1

    if "wheel provenance unverified" in application.reason:
        report(
            "Notice: local package checks passed, but official wheel "
            "provenance is unverified. Install PDS wheels only from "
            "official releases.",
        )
    if before_start is not None:
        try:
            if before_start() is not True:
                return 1
        except (Exception, KeyboardInterrupt):
            return 1
    try:
        result = launch_application(application)
    except (ApplicationLaunchExecutionError, ApplicationLaunchRefusedError) as error:
        report(f"Launch failed: {error}")
        return 1

    try:
        record_recent_component(result.component_id)
    except SuiteSettingsError as error:
        message = str(error)[:300] or error.__class__.__name__
        warning = (
            "Warning: application started, but recent component context was not saved."
        )
        if quiet:
            print(warning, file=sys.stderr)
        else:
            report(warning)
            report(f"Settings detail: {message}")

    if not result.succeeded:
        report(
            f"{result.display_name} exited with status {result.exit_code}.",
        )
        report(
            f"The {result.display_name} application reported a non-success status.",
        )
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Paper Data Suite command-line interface."""
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.command == "doctor":
        try:
            report = collect_doctor_diagnostics(workspace=arguments.workspace)
        except (LocalInspectionError, OSError, ValueError) as error:
            detail = str(error)[:300] or error.__class__.__name__
            print(f"Doctor inspection failed: {detail}", file=sys.stderr)
            return 1
        print(render_doctor_report(report), end="")
        return report.exit_code
    if arguments.command == "workspace":
        if arguments.workspace_command is None:
            arguments.workspace_parser.print_help()
            return 0
        if arguments.workspace_command == "setup":
            return run_workspace_setup()
        if arguments.workspace_command == "show":
            return run_workspace_show()
        if arguments.workspace_command == "validate":
            return run_workspace_validate(arguments.path)
        if arguments.workspace_command == "set":
            return run_workspace_set(arguments.path)
        if arguments.workspace_command == "reset":
            return run_workspace_reset()
        raise AssertionError(
            f"unhandled workspace command: {arguments.workspace_command}"
        )
    if arguments.command == "settings":
        if arguments.settings_command is None:
            arguments.settings_parser.print_help()
            return 0
        if arguments.settings_command == "show":
            return run_settings_show()
        if arguments.settings_command == "clear-recent":
            return run_settings_clear_recent()
        if arguments.settings_command == "reset":
            return run_settings_reset()
        raise AssertionError(
            f"unhandled settings command: {arguments.settings_command}"
        )
    if arguments.command == "backup":
        if arguments.backup_command is None:
            arguments.backup_parser.print_help()
            return 0
        if arguments.backup_command == "create":
            return run_workspace_backup_create(
                arguments.destination,
                assume_yes=arguments.yes,
            )
        if arguments.backup_command == "verify":
            return run_workspace_backup_verify(arguments.backup)
        if arguments.backup_command == "restore":
            return run_workspace_backup_restore(
                arguments.backup,
                arguments.destination,
                assume_yes=arguments.yes,
            )
        raise AssertionError(f"unhandled backup command: {arguments.backup_command}")
    if arguments.command == "setup":
        return run_classroom_setup()
    if arguments.command == "papers":
        if arguments.papers_command is None:
            arguments.papers_parser.print_help()
            return 0
        if arguments.papers_command == "preview":
            from paper_data_suite.returned_paper_preflight import (
                run_readonly_papers_preview,
            )
            return run_readonly_papers_preview(tuple(arguments.source))
        if arguments.papers_command == "inbox":
            from paper_data_suite.returned_paper_inbox import run_selected_inbox

            return run_selected_inbox(
                arguments.workspace,
                selected=tuple(arguments.select or ()),
                snapshot=arguments.snapshot,
            )
        raise AssertionError(f"unhandled papers command: {arguments.papers_command}")
    if arguments.command == "modules":
        return _run_modules(
            catalog_cache=arguments.catalog_cache,
            trust_policy=arguments.trust_policy,
            trust_sha256=arguments.trust_sha256,
            compare_local_metadata=arguments.compare_local_metadata,
            audit_staged_evidence=arguments.audit_staged_evidence,
            audit_stage_root=arguments.audit_stage_root,
            audit_wheelhouse=arguments.audit_wheelhouse,
            audit_witness_selected=arguments.audit_witness_selected,
        )
    if arguments.command == "update":
        return _run_update(
            plan=arguments.plan,
            target=tuple(arguments.target or ()),
            catalog_cache=arguments.catalog_cache,
            trust_policy=arguments.trust_policy,
            trust_sha256=arguments.trust_sha256,
            witness_config=arguments.witness_config,
        )
    if arguments.command == "launch":
        return dispatch_launch(arguments, historical_launch=_run_launch)
    if arguments.command is None:
        # Zero-argument automation and captured/subprocess runs retain CLI help.
        # Import the home only for genuine interactive input AND output.
        from paper_data_suite.teacher_home import (
            is_interactive_terminal,
            run_teacher_home,
        )

        if is_interactive_terminal(input_stream=sys.stdin, output=sys.stdout):
            return run_teacher_home(
                input_stream=sys.stdin,
                output=sys.stdout,
                launch=_run_launch,
                attention_launch=lambda owner, guard: _run_launch(
                    owner, quiet=True, before_start=guard,
                ),
                doctor=lambda: main(("doctor",)),
                show_help=parser.print_help,
            )
    parser.print_help()
    return 0
