# Suite #21 — E1: official installed scoped-profile acceptance

**Status:** Remote source and synthetic tests committed on the existing #21 branch; **Windows focused tests, downloaded producer wheel byte verification and executable installed profile smoke pending**. E0 was accepted locally (96 passed, 4 Windows symlink skips, 1 intentional XFAIL for still-installed Core 0.6.6; Ruff and mypy passed; official Core 0.6.7 asset bytes verified).

## Exact published release evidence

This follows [E0 Core 0.6.7 adoption](issue21-slice-e0-core067-adoption.md), not the historic Suite #16 Core v0.6.6 manifest. GitHub release asset digests rechecked on 2026-11-28:

| Component | Official wheel asset filename | Published SHA-256 |
| --- | --- | --- |
| Core 0.6.7 | `pds_core-0.6.7-py3-none-any.whl` | `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd` |
| ScoreForm 0.13.0 | `scoreform-0.13.0-py3-none-any.whl` | `4a4d158fda6e899f1835f3312ca8291622e2b1c7da219b349adf5e88b9b7c9b7` |
| Quillan 0.10.6 | `quillan-0.10.6-py3-none-any.whl` | `7dbe975c969e60cfda9a8489154450f95c4dc58a8d75afcfad92e7a3c026afbb` |
| Concord 0.3.4 | `pds_concord-0.3.4-py3-none-any.whl` | `35fbebf4338420c83047f0cb4a09d06b22bb493abf4d67e6082e59ae4fc35b23` |

The code and negative matrix are `scripts/issue21_disposable_selected_profiles.py` and `tests/test_issue21_slice_e1_disposable_profiles.py`. This witness verifies exact official wheel digests **before** execution and copies all four wheels to an isolated temporary directory, where it **reverifies the copied bytes**. Only those copied files are installed into a **new disposable virtual environment** via isolated, `--no-index --no-deps` pip; neither the live Suite environment nor Core checkout is modified.

The child interpreter uses `-I -B`, a clean temporary CWD/home, no inherited PDS/teacher workspace hints, minimal OS environment variables and exactly Core's newly published public `diagnose_selected_core_provider(provider_kind="module_operations", entry_point_name=<one named owner>, expected_distribution=<that exact owner distribution>)`. It invokes the three **selected zero-argument profile factories**, each separately, checks exact installed versions and validated profile identity/attention capability *presence*, and returns bounded static status codes.

**It does not execute `invoke_module_attention`, `invoke_module_readiness`, any teacher Notes operation, module action, classroom roster modification or publication.** It does not open or authorize an actual teacher workspace. It never uses the deprecated broad `diagnose_core_providers` path and never imports producer modules into ordinary Suite startup.

## Explicit Windows qualification

From the Suite checkout, `python -m pytest -q -ra tests/test_issue21_slice_e1_disposable_profiles.py tests/test_issue21_slice_e0_core067_release_pin.py tests/test_issue21_slice_c0d0_offline_producers.py tests/test_issue21_slice_b1_offline_scoreform.py`; then `python -m ruff check scripts/issue21_disposable_selected_profiles.py tests/test_issue21_slice_e1_disposable_profiles.py`; then `python -m mypy scripts/issue21_disposable_selected_profiles.py`. Tests are synthetic only and do not execute producers.

Download the **three** official producer wheels in the same existing wheelhouse containing verified Core 0.6.7; check each exact asset SHA256 before proceeding. The script does not download any file itself. Then run deliberately:

```powershell
python -m scripts.issue21_disposable_selected_profiles `
  --wheelhouse "$HOME\Downloads\pds-issue21-wheelhouse" `
  --run-selected-profiles
```

Accept only exit code 0 and these exact four static output lines:

```text
PDS21_E1_DISPOSABLE selected_profiles_valid
PDS21_E1_SELECTED scoreform:provider.valid
PDS21_E1_SELECTED quillan:provider.valid
PDS21_E1_SELECTED concord:provider.valid
```

Any unverified wheel, installed-version mismatch, malformed/duplicate target, import/factory failure, invalid/wrong-owner profile, missing attention capability or partially qualified owner **returns nonzero**. Raw provider exceptions, private local paths and arbitrary diagnostic text are not printed.

## Security limitations and next gate

A **venv is not an OS sandbox**: explicitly running signed-off official Python wheels executes their code with the current OS user's permissions. The test segregates workspace hints and environment variables but cannot prevent a malicious optional provider from independently discovering accessible files. Run only after deliberate review/approval of the exact official wheel bytes on an appropriate trusted/isolated host.

Installing exact verified wheels in a new venv provides direct installed-code custody for **that disposable venv only**, not an attestation of a user's existing Suite `.venv`. Because installation intentionally uses `--no-deps`, this smoke qualifies the Core/provider **profile factory boundary** only; it is not a complete normal dependency-install / `pip check` acceptance, nor a functioning ScoreForm/Quillan/Concord attention implementation.

After E1 passes, implement E2: explicitly teacher-authorized current B0 workspace/year/class revalidation, independent per-owner Core selected diagnosis and **genuine Core `invoke_module_attention`** against synthetic read-only workspaces with verified installed code and vetted category-label policy. Never run it implicitly in Teacher Home, treat all absent/unknown sources as pending, never execute `ModuleOwnerActionRef` or claim whole-Suite clearance from three owners. No merges or releases in Suite until separately authorized.

## 2026-11-28 Windows acceptance receipt

The teacher ran the E1 complete Windows qualification script **twice** against Suite branch commit `d3832ce6f010476680e0b326653ea39dd7ed93da`. Both runs completed with **23 passed**, Ruff **passed**, strict mypy **passed**, and exact SHA-256 verification for the three producer wheels; official Core 0.6.7 was previously verified in E0 and is independently reverifed from bytes by the E1 script before copying and installation. Each disposable smoke returned:

```text
PDS21_E1_DISPOSABLE selected_profiles_valid
PDS21_E1_SELECTED scoreform:provider.valid
PDS21_E1_SELECTED quillan:provider.valid
PDS21_E1_SELECTED concord:provider.valid
```

**E1 accepted for the disposable exact-wheel *profile-factory* gate.** This is not the teacher's installed Suite environment (still Core 0.6.6 as of E0), not actual provider attention evaluation, not read-only enforcement and not live workspace authorization. The source-only qualification and the disposable installed acceptance are now both complete; the release/admission limitations above remain in force.
