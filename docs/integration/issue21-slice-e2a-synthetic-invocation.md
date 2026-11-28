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
