# Suite #21 — E2B native released attention / no-write qualification

**Status:** Source candidate and nonexecuting negative tests committed; **branch CI and physical Windows E2B native acceptance pending**. E1 genuine exact-owner *profile factories* are qualified twice against official release wheels; E2A *synthetic in-memory attention callbacks* are source-qualified on Windows and in CI with Core 0.6.7. Neither proves real released attention callback behavior.

## Scope and authority

This is a **deliberately invoked, isolated disposable acceptance script**, not the Suite production attention evaluator or Teacher Home. Entry point:

`python -m scripts.issue21_native_attention_acceptance --wheelhouse PATH --allow-index-dependencies --run-native-attention`

**Both** opt-ins are required. The parent script imports no producer. It uses Suite's E0 fixed official wheel manifest and #16's SHA-256+metadata inspector to verify **Core v0.6.7, ScoreForm v0.13.0, Quillan v0.10.6 and Concord v0.3.4** before doing any executable work. Copies are **rehashed** after transfer into a fresh temporary directory.

Unlike E1, this stage needs actual runtime third-party dependencies. The script explicitly uses PyPI over HTTPS to **download binary-only dependencies** into the temporary directory, installs the verified four local release wheels plus downloaded dependencies via offline `pip install --no-index --find-links`, and checks the resulting isolated environment with `pip check`. Index dependency versions are chosen by the resolver and are **not independently pinned to SHA-256** by this test. The four Core/producer wheels remain exact published release bytes; E2B is **not** a complete supply-chain attestation for every transitive library. Any dependency resolution/install/check failure refuses E2B with a static status, not a substituted "pass".

The temporary environment is never the teacher's live Suite `.venv` (previously Core 0.6.6). Sensitive PDS/teacher workspace environment variables, personal home/config locations, `PYTHONPATH`, user site and index credentials are not forwarded to child processes. A temporary `PDS_WORKSPACE_ROOT` is explicitly set to each synthetic fixture.

## Synthetic fixture and genuine callback

The child creates a **new Core workspace per named owner** inside the temporary acceptance directory, using published Core `ensure_workspace_root`, `open_school_year`, `ensure_class_folder`, canonical module work collection directories and a canary. The school year is `2026-2027` and the synthetic class is `class_a`. These are *test-only* identifiers. No teacher or student records are read from live locations.

After fixture creation, the **parent** inventories every directory and hashes every file under the selected fixture. Each owner then runs in a **separate isolated Python process**. The worker verifies exact installed versions, current Core-selected workspace, active year/class, calls **public** `diagnose_selected_core_provider` for only the one authorized entry-point/distribution, and if `provider.valid`, calls **Core** `invoke_module_attention` exactly once. It neither invokes readiness nor action references.

The worker captures stdout/stderr internally and emits only one bounded JSON status marker. Parent validates owner identity, fixed Core codes, attempted callback, numeric bounds, and rejects raw labels, notices, private exceptions, missing/duplicate markers, malformed states and partial claims. Even an otherwise successful `module_operations.evaluated` with provider notices is kept as **`evaluated_partial`** and cannot satisfy the complete E2B gate.

Immediately after each owner, the **parent** inventories and rehashes the entire corresponding synthetic workspace. A changed path, file hash, unexpected directory, file removal, link/junction or unsupported file refuses no-write qualification for that owner. Owners remain separate so one failure does not erase others. Output has only three known owner IDs and bounded status codes, **never teacher paths, student data, owner labels or raw provider traceback**.

Expected success (only when all owners return validated evaluated results with no partial notices and no changes):

```text
PDS21_E2B_DISPOSABLE native_evaluated_read_only
PDS21_E2B_OWNER scoreform:provider.valid:module_operations.evaluated
PDS21_E2B_OWNER quillan:provider.valid:module_operations.evaluated
PDS21_E2B_OWNER concord:provider.valid:module_operations.evaluated
```

A missing dependency, unavailable source, partial notice, invalid owner, provider exception, uncertain report, missing callback, filesystem mutation or subprocess timeout must instead produce a **nonzero** exit and bounded refusal status. Do **not** silently convert these to "no attention" or a valid full suite dashboard.

## Acceptance sequence

1. Wait for the automatic [issue #21 Ruff, mypy and nonexecuting E2B gate](../../.github/workflows/issue21-fast-ruff.yml) to pass on the exact new branch HEAD. This gate uses official hash-verified Core 0.6.7, but **does not run native producers** or download their dependencies.
2. From the existing Suite branch, verify the four official wheel SHA-256 values in `$HOME\Downloads\pds-issue21-wheelhouse` using the E1 receipt and exact manifest. Download any missing official assets by their approved release URLs before running E2B; the E2B script refuses absent/mismatched files.
3. Run the explicit E2B command above. It **does not mutate** the current Suite installation and does not target any saved real teacher workspace. Check all four output lines and exit code. Record the actual result for Windows; do not invent a positive outcome based on source tests or older Core v0.6.6.
4. If an owner returns `native_attention_unavailable` or `evaluated_partial`, inspect that source's **synthetic-fixture requirements** on the released producer code. Improve the fixture only where independently justified by the owner contract; do not suppress partial notices, weaken the no-write snapshot, or call unrelated owners. An empty work collection is a baseline native callback test, **not a full workflow/attention-code census**.

## Safety and downstream boundary

A virtual environment is **not an OS sandbox**. Although the child has no inherited teacher workspace hints, installed Python can exercise the host OS user's permissions and discover other accessible paths. Execute only with trusted official release wheels and on a test host appropriate for this acceptance. The filesystem snapshot detects changes **inside the synthetic workspace tree**, not arbitrary writes elsewhere on the computer, and does not establish distributed read-only guarantees.

Even a successful E2B remains **disposable synthetic native callback evidence**, not a live teacher-workspace integration, full privacy-reviewed category vocabulary, installed byte custody of the live Suite interpreter, or permission for generic Teacher Home startup evaluation. Suite E3 must separately implement explicit user consent and fresh B0 scope revalidation **in the running Suite process**, verify actual installed wheel provenance, isolate independent owner states and preserve the generic privacy label until exact owner/code review. No owner action may be executed by dashboard evaluation. No Suite issue #21 merge or release is authorized by E2B alone.

## 2026-11-28 Linux native qualification receipt

The branch's [E2B native GitHub Actions run 46207657230](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46207657230) **passed** on Ubuntu/Python 3.11 after [source Ruff/mypy/37 negative tests run 46207600071](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46207600071) passed. The native workflow downloaded and SHA-verified all **four** official wheel assets, installed published Core 0.6.7 in the runner for static acceptance, and invoked the explicit E2B disposable dependency-complete test. Exact bounded native output:

```text
PDS21_E2B_DISPOSABLE native_evaluated_read_only
PDS21_E2B_OWNER scoreform:provider.valid:module_operations.evaluated
PDS21_E2B_OWNER quillan:provider.valid:module_operations.evaluated
PDS21_E2B_OWNER concord:provider.valid:module_operations.evaluated
```

These are **real published provider callbacks** on empty synthetic owner work collections and a Core-created synthetic school year/class, with no before/after synthetic workspace path or file-content changes detected. The negative tests and parent receipt parser distinguish partial/unavailable results rather than counting them as all-clear. This is **Linux E2B baseline acceptance**; it is not a real teacher-workspace trial, verified absence of transient writes, proof of safety outside the synthetic workspace subtree, full attention-code/category coverage, pinned transitive dependency hashes or **Windows E2B qualification**. Do not upgrade this limited result to live teacher authorization.

Physical Windows E2B remains the next acceptance gate, using the existing verified wheelhouse and the identical explicit two-opt-in script. If Windows fails, preserve the exact fixed result codes and inspect only the relevant synthetic/native source; never expose real teacher workspace data.

## 2026-11-29 Windows physical acceptance receipt

Owner ran the exact four-wheel, dual-opt-in E2B Windows script against Suite branch `81ee9508fc7f70177e8d07801152c2d1446e5bc7`. Results:

- **29 pytest passed**, **1 skipped** (Windows host does not permit the synthetic directory-symlink fixture).
- Ruff **all checks passed**.
- Strict mypy **success: no issues found in 2 source files**.
- Official Core **0.6.7**, ScoreForm **0.13.0**, Quillan **0.10.6**, Concord **0.3.4** wheel SHA-256 checks all **VERIFIED**.
- Actual dependency-complete disposable native callback smoke **PASS**:

```text
PDS21_E2B_DISPOSABLE native_evaluated_read_only
PDS21_E2B_OWNER scoreform:provider.valid:module_operations.evaluated
PDS21_E2B_OWNER quillan:provider.valid:module_operations.evaluated
PDS21_E2B_OWNER concord:provider.valid:module_operations.evaluated
SUITE #21 E2B WINDOWS QUALIFIED.
```

**E2B accepted on Windows and Ubuntu** for real released baseline callbacks with an unmodified *synthetic* fixture. This does **not** yet prove clean installed live Suite-wheel custody, teacher authorization, read-only semantics on populated work, lack of transient/outside-root writes, or approved non-generic source labels. Do not enable Teacher Home startup evaluation, perform owner action dispatch, or merge/release based on E2B alone.
