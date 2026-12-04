# Suite #21 — E2A: synthetic Core attention invocation boundary

**Status: source candidate committed; local focused pytest/Ruff pending.** This stage follows the teacher's twice-confirmed [E1 disposable real profile qualification](issue21-slice-e1-disposable-scoped-profiles.md), which accepted Core 0.6.7 + ScoreForm 0.13.0 + Quillan 0.10.6 + Concord 0.3.4 official wheel profiles.

## What E2A exercises

[`tests/test_issue21_slice_e2a_synthetic_invocation.py`](../../tests/test_issue21_slice_e2a_synthetic_invocation.py) creates a new synthetic workspace using Core's ordinary `ensure_workspace_root`, `open_school_year` and `ensure_class_folder`. Only a Core-root-matched **explicit selected workspace, year, class, and three named owners** passes the existing [Suite #21 B0 preflight](issue21-slice-b0-scope-preflight.md).

The test then supplies **synthetic in-memory Core v1 module attention profiles**, NOT imported actual producer providers. It deliberately calls the public `invoke_module_attention` once per owner and verifies:

- ScoreForm returns one class-scoped attention summary and an inert owner action reference.
- Quillan returns unavailable with a private-text notice; Core and Suite do not claim a zero count.
- Concord throws a private-text exception; Core returns the bounded failure state independently.
- Suite's existing #20 projection reports six fixed owners, **1/6 evaluated**; Meridian, Vitrine and Portia remain not evaluated. The approved generic label is used; private labels/notices/exception text and opaque action refs do not render.
- The synthetic workspace file inventory+digests are identical before and after these particular **known nonwriting test callbacks**.
- Year mismatch, absent class, and foreign/invalid owner fail B0 before synthetic callback execution; cross-class report validation fails closed.

**Limit:** this is an honest *source/contract witness*, not a production callback runner, installed-wheel admission, sandbox or cross-process IO monitor. It does **not** assert that arbitrary malicious callbacks cannot write, that the real three producer callbacks are read-only, or that teacher authorization follows from B0 alone.

## Next step after E2A local qualification

E2B must exercise the **genuine installed released producer callbacks** against a separately created synthetic workspace in a **dependency-complete disposable environment** (E1 used `--no-deps` and only profile factories). Record actual dependency installation, package provenance, and explicit selected owner/teacher scope. Capture directory inventories and content hashes before and after each independently invoked owner. Refuse unexpected writes/renames/removals and any cross-class/foreign module report. Keep the fail-closed UI/partial-result and generic-label policy. A virtual environment is **not** an OS sandbox; synthetic test data and a trustworthy host remain necessary. Do not touch the active teacher workspace or enable Teacher Home startup invocation.

Do **not** merge Suite #21 or infer that Core's positive `ModuleOperationsInvocationResult` alone proves no writes. Later Suite-owned live admission and per-owner native privacy review remain required.

## E2A acceptance and automatic pre-handoff qualification — 2026-11-28

The teacher's Windows-focused E2A test set passed **49 tests**, with **three Windows symlink-fixture skips** and **one expected XFAIL** because the active Suite interpreter still uses Core 0.6.6. The follow-up Ruff check detected an avoidable **I001 import-order** violation. It was corrected directly on the branch in commit `466ad8f7` (the observed synthetic pytest behavior did not change).

To prevent repeated remote-first qualification cycles for fixable Ruff errors, the Suite #21 branch now contains [`.github/workflows/issue21-fast-ruff.yml`](../../.github/workflows/issue21-fast-ruff.yml), automatically triggered by changes to issue #21 Python sources and the workflow itself. On commit `38894af2`, [GitHub Actions run 46200223805](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46200223805) **passed**:

- Ruff's nonmutating `check --fix --diff` detected no pending auto-fix diff.
- Focused Ruff `check` passed.
- The CI runner downloaded the **official Core 0.6.7 wheel**, verified its exact SHA-256, and installed it solely for CI checks.
- **Strict mypy succeeded for both E1 and E2A source files.**
- **E2A synthetic tests: 7 passed on Ubuntu with Core 0.6.7.**

**E2A accepted for synthetic B0 authorization + Core invocation + projection/label contract only**, combining the teacher's 49 locally passing tests with the successful CI lint, typing and 7 focused Linux tests. No real released ScoreForm, Quillan or Concord attention callback has been invoked in E2A; no installed native read-only attestation or production workspace permission is implied. An unresolved Core 0.6.6 XFAIL in the existing live interpreter is expected until an independent official installed upgrade, not a failing release.

**Process rule for subsequent #21 source handoffs:** examine and apply Ruff-fixable changes on the remote branch, then wait for this automated branch CI to pass **before** requesting another teacher-local qualification. CI provides read-only fix suggestions; the assistant, not a workflow bot or the teacher's local checkout, authors and commits repairs. A future full installed/native E2B gate remains separate.
