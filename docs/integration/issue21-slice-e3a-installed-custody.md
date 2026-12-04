# Suite #21 — E3A: installed official-wheel payload custody

**Status:** Source and *real installed wheel* custody qualified on GitHub-hosted Ubuntu/Python 3.11; the teacher's Windows Suite interpreter has **not** been upgraded, retested or authorized for actual classroom attention.

## Dependency handoff

The owner accepted [E2B Windows](issue21-slice-e2b-native-attention.md) on 2026-11-29: 29 tests passed, 1 Windows directory-symlink skip, Ruff/mypy green, all four SHA-256 official wheel assets verified, and all three **real** native callbacks evaluated separate *synthetic* workspaces with no detected before/after contents or path changes. Ubuntu E2B had already passed. These gates do **not** authorize invoking providers in a selected live teacher workspace.

## Newly implemented E3A contract

[`paper_data_suite.module_attention_installed_custody.inspect_installed_owner`](../../paper_data_suite/module_attention_installed_custody.py) is a **nonexecuting, fail-closed** check of **Core 0.6.7 + exactly one selected producer**:

- Requires an exact, canonical wheelhouse directory and exact known GitHub-published official wheel SHA-256 for each component.
- Requires the currently installed distribution's reported version to match the fixed approved version.
- Compares each regular byte of each unmodified wheel payload member against the corresponding installed site-packages file, except `.dist-info/RECORD`, which installation tools may regenerate. Rejects duplicate/malformed, escaping and symlinked wheel members, missing files, nonmatching contents, or files resolving outside the expected installed distribution path.
- Rejects **additional executable Python/native files** inside the selected package root that are absent from that publisher's archived package, and symlink/junction entries encountered in the selected package tree.
- Checks the selected entry point occurs exactly once in both the owning installed distribution's metadata and the global installed operations entry-point group, with the exact known publisher target string.
- Does **not** import ScoreForm, Quillan or Concord, load entry points, invoke readiness/attention, resolve a teacher workspace, read rosters, or return private paths/messages. The only success is `installed_payload_matched`, never permission to execute.

The six bounded custody codes and three approved owner names are fixed in source. A missing or mismatched Core 0.6.7 wheel always refuses admission; **a matching version number alone is not enough**.

The check concerns the packages at the **moment of observation**, not proof of their actual installer, a digital signature, every `.pth`/import hook or runtime interpreter binding, cached/imported modules already resident in a process, or prevention of replacement between inspection and use. It is not a process sandbox, teacher identity/consent receipt or live callback gate. Scope and byte checking must be revalidated just before any future deliberately authorized invocation.

## Acceptance evidence

[Source + real installed qualification CI run 46276168716](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46276168716) **passed**:

- Ruff clean, including automated `--fix --diff` check.
- Strict mypy: **no issues found in six source files**.
- Synthetic E2A/E2B/E3A test corpus: **50 passed**.
- Downloaded and SHA-verified Core v0.6.7 and the three exact producer release wheels; installed them with `pip install --no-deps` into the ephemeral CI Python interpreter. This tests installed payload custody only; `--no-deps` here is intentional and **not** a dependency-complete native-callback test (E2B covered real dependencies separately).
- Actual installed inspection receipts:
  ```text
  PDS21_E3A_CUSTODY scoreform:installed_payload_matched
  PDS21_E3A_CUSTODY quillan:installed_payload_matched
  PDS21_E3A_CUSTODY concord:installed_payload_matched
  ```

**E3A accepted for nonexecuting installed payload matching in CI.** Existing teacher Suite environment was last observed on Core 0.6.6, so it should **refuse** the new Core 0.6.7 custody gate until an explicit, independently qualified environment migration. No teacher is asked to update that environment in this slice.

## Subsequent E3B execution seam (not delivered by E3A)

Create an explicit teacher-requested attention evaluation interface, rather than wiring to automatic Teacher Home startup. Require a fresh B0 active workspace/year/class/owner preflight, noncached E3A installed custody on the executing interpreter, and Core's public **selected** `diagnose_selected_core_provider` for one owner. Validate exact owner/target/contract; invoke `invoke_module_attention` independently **only after** all gates pass. Recheck current selected workspace afterward, treat selection drift and untrusted source as unavailable rather than "no work," and use Suite #20 privacy-redacted six-row projection and generic category labels. Never invoke readiness, owner actions or publication. Production release compatibility pins and the live Suite install transition are **separate** approvals, not silently changed by E3A.
