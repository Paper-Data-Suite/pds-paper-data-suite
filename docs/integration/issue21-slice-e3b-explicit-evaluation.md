# Suite #21 — E3B: explicit exact-owner evaluation, installed custody and synthetic native acceptance

**Status:** E3B source and native disposable Linux acceptance **PASS** as of 2026-11-29. **Windows owner qualification remains pending.** E2B is accepted on Windows and Linux, and E3A exact installed-file custody is accepted in CI. This E3B source is **not** registered in Teacher Home, automatic startup, launch hooks or a normal CLI command.

## Delivered code

The unregistered [`evaluate_explicit_selected_attention`](../../paper_data_suite/module_attention_explicit_evaluation.py) library entry point has five required explicit selection inputs: canonical **current** Core workspace, active open school year, an **existing named class** (classless requests fail closed), a nonempty unique subset of ScoreForm/Quillan/Concord and the official four-wheel evidence directory. `teacher_confirmed` defaults to **False**; without exact `True`, the function returns `approval_required` before profile metadata, wheel checks or any code execution.

**Important authorization boundary:** a caller-provided Boolean is **not authenticated teacher identity, a captured user-consent receipt or a one-use session capability**. Only a future explicitly approved teacher UI or caller with a real current-session user action could supply it. This E3B code is not invoked automatically, and it does **not** authorize use on real student/teacher data. Tests use fictional workspaces and selected profiles; Ubuntu genuine-native acceptance uses a clean synthetic workspace. A live Suite process running older Core 0.6.6 will also fail the official Core 0.6.7 installed-custody gate.

For each selected owner, independently, the library:

1. Runs the existing read-only **B0** preflight on the exact active Core-selected workspace, open year, and class; validates a six-owner metadata-only inventory without factory calls.
2. Requires **E3A** exact Core 0.6.7 + named producer installed-file custody, including SHA-pinned wheel bytes, package payload and entry-point identity. Owner mismatch or unavailable custody refuses **before** diagnosis.
3. Uses only Core's public `diagnose_selected_core_provider(provider_kind="module_operations", entry_point_name=owner, expected_distribution=exact_distribution)`. Checks Core's full successful diagnostic fields, validated profile identity, v1 support and attention capability; no broad `diagnose_core_providers`.
4. Rechecks the exact B0 selection **and** installed custody immediately before Core's `invoke_module_attention`. Never invokes readiness, publication, teacher Notes mutation or a `ModuleOwnerActionRef`.
5. Rechecks selection **after** callback and suppresses any report if it drifted. Each failure is recorded as an independent fixed nonprivate owner state. A Core `evaluated` report containing **notices** is deliberately marked `evaluated_partial` rather than "no attention."
6. Projects only qualified Core results through existing #20 **six-owner**, privacy-reviewed, bounded, category-safe display. The function returns only fixed owner statuses and `AttentionDisplay`; never raw Core notices, labels, actions, workspace roots or callback exceptions.

An E3B `selected_evaluated` means **all expressly selected owners**, not the whole six-module Suite, evaluated. The display correctly remains **partial** when only three of six modules were evaluated; unselected Meridian/Vitrine/Portia cannot be claimed cleared.

## Synthetic tests and genuine native evidence

[`tests/test_issue21_slice_e3b_explicit_evaluation.py`](../../tests/test_issue21_slice_e3b_explicit_evaluation.py) covers no-consent refusal, class/owner mismatch, exact custody mismatch, diagnosis identity, missing attention, independent provider exception, privacy-safe generic labels, cross-class report rejection and selection drift before/after provider code. [`tests/test_issue21_slice_e3b_disposable_acceptance.py`](../../tests/test_issue21_slice_e3b_disposable_acceptance.py) covers four-wheel verification, two explicit runner opt-ins, malformed/foreign/private results, and partial coverage.

[Fast branch CI 46277428884](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46277428884): **83 tests passed**, Ruff clean (including auto-fix diff check), strict mypy **zero issues in 10 files**, and continued E3A real installed-file custody matches for all three owners. Ruff's import/unused-code fixes were committed remotely before this green run.

[Full native E3B Ubuntu CI 46277428860](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46277428860): **SUCCESS** after downloading and SHA-verifying all four exact published release wheels, installing them with a dependency-complete `pip check` in the ephemeral runner, and constructing a fresh Core-owned `2026-2027/class_a` workspace. First, it verifies **no confirmation means no evaluation**. Then it invokes all three **genuine** selected owners with current B0 selection and E3A installed custody, yielding `scoreform:evaluated`, `quillan:evaluated`, `concord:evaluated`, six display rows with **3/6 partial coverage**, and unchanged synthetic workspace snapshots.

That CI also ran the new [`scripts/issue21_e3b_disposable_acceptance.py`](../../scripts/issue21_e3b_disposable_acceptance.py) **in a second independent temporary virtual environment** with the same four exact wheels and resolved third-party dependencies. It returned:

```text
PDS21_E3B_DISPOSABLE selected_evaluated_synthetic
PDS21_E3B_OWNER scoreform:evaluated
PDS21_E3B_OWNER quillan:evaluated
PDS21_E3B_OWNER concord:evaluated
```

The disposable runner requires both `--allow-index-dependencies` and `--run-selected-attention`, verifies original and copied release-wheel hashes, uses `pip check`, creates an isolated Core synthetic workspace, rechecks before/after file inventories and SHA-256, accepts only one bounded static receipt, and cleans up its temporary venv. It **does not install** into the caller's current Suite virtual environment.

## Owner's next gate — Windows

With the original Suite `.venv` active, the four previously SHA-verified wheel files already in `$HOME\Downloads\pds-issue21-wheelhouse`, and the exact #21 branch checked out, execute:

```powershell
python -m pytest -q -ra `
  tests/test_issue21_slice_e3b_explicit_evaluation.py `
  tests/test_issue21_slice_e3b_disposable_acceptance.py

python -m ruff check `
  paper_data_suite/module_attention_explicit_evaluation.py `
  scripts/issue21_e3b_disposable_acceptance.py `
  tests/test_issue21_slice_e3b_explicit_evaluation.py `
  tests/test_issue21_slice_e3b_disposable_acceptance.py

python -m mypy `
  paper_data_suite/module_attention_explicit_evaluation.py `
  scripts/issue21_e3b_disposable_acceptance.py `
  tests/test_issue21_slice_e3b_explicit_evaluation.py `
  tests/test_issue21_slice_e3b_disposable_acceptance.py

python -m scripts.issue21_e3b_disposable_acceptance `
  --wheelhouse "$HOME\Downloads\pds-issue21-wheelhouse" `
  --allow-index-dependencies `
  --run-selected-attention
```

Each command must return exit code 0. Windows symlink-fixture skips in older tests remain host-conditional and do not count as positive symlink safety acceptance. A physical Windows positive E3B result closes only the **synthetic genuine-native selected-owner seam**, not production authorization.

## Remaining risks and next design decision

A virtual environment is **not an OS sandbox**. Python producers may access paths outside the inspected synthetic workspace; content hashes cannot prove absence of transient writes. PyPI binary dependencies are resolved but **not per-wheel SHA pinned** in E3B. In-process inspection cannot prove race-free future loads or already-cached imported modules. Empty synthetic owner collections do not exercise populated assignment/scanning workflows, partial data, or every real attention code/label.

**Do not enable live Teacher Home attention or upgrade the live teacher Suite environment implicitly.** The next **E3C** production-boundary deliverable must capture an actual teacher session gesture with a concrete current scope, qualify the Suite/producer installation, determine whether to use a more confined read-only worker for live data, and independently review source-specific labels and populated-work behavior. No automatic owner action dispatch, publishing, or global clearance. No merge/release.

## 2026-11-29 physical Windows E3B acceptance — supersedes pending notice

Owner executed source + disposable native E3B against commit `1827f37b167477a2cebe6132430e1c11d09a5060`, from a terminal that initially showed the Concord virtual-environment prompt (the script explicitly changed its current directory to the Suite checkout, but `python` itself was inherited from the activated environment). **33 source tests passed**, Ruff all checks passed, strict mypy zero issues in 4 files. The self-contained E3B runner verified the four official release wheel bytes and used a new disposable environment with released Core 0.6.7 and all three owner wheels. It returned:

```text
PDS21_E3B_DISPOSABLE selected_evaluated_synthetic
PDS21_E3B_OWNER scoreform:evaluated
PDS21_E3B_OWNER quillan:evaluated
PDS21_E3B_OWNER concord:evaluated
SUITE #21 E3B WINDOWS QUALIFIED.
```

**E3B Windows synthetic native acceptance PASS.** It does **not** prove the installed contents of the user's currently active Suite virtual environment, and the source-test interpreter should not be assumed to be Suite's `.venv` merely because PowerShell's working directory was changed. Future Windows handoffs explicitly address the Suite venv's Python executable by full path. No real workspace evaluation, E3C authenticated teacher consent or production permission is claimed.

[E3C1 scope-bound one-shot consent preview](issue21-slice-e3c1-session-consent.md) is the next separately qualified source gate, with no real provider invocation or live teacher UI wiring.
