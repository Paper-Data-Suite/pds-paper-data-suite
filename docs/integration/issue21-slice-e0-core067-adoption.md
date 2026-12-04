# Suite #21 — E0: adopt official Core v0.6.7 release

**Status:** Tagged public source/release metadata verified on GitHub 2026-11-28. Suite #21 pin and source regression tests committed; **local source qualification, downloaded wheel-byte verification, installed environment and Core attention invocation pending**. No normal startup/home evaluation or producer execution is enabled.

## Authoritative release provenance

[Official Core v0.6.7 release](https://github.com/Paper-Data-Suite/pds-core/releases/tag/v0.6.7) was published **2026-11-28**. Its release record identifies source commit `0431ecb992898772f150dbda761c411f00a7ec21`, tree `f97b9d07f543953509e423431084060454013bc5`, [PR #254](https://github.com/Paper-Data-Suite/pds-core/pull/254), and [post-merge CI](https://github.com/Paper-Data-Suite/pds-core/actions/runs/46186021142). The exact `v0.6.7` tagged source includes public `pds_core.provider_diagnostics.diagnose_selected_core_provider(*, provider_kind, entry_point_name, expected_distribution)`, implementing Core [#249](https://github.com/Paper-Data-Suite/pds-core/issues/249) without a broad unselected provider load.

| Exact release asset | GitHub-published SHA-256 |
| --- | --- |
| `pds_core-0.6.7-py3-none-any.whl` | `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd` |

**Do not confuse GitHub's published asset digest with a separately downloaded and byte-verified local wheel.** Suite #21's new `_CORE_067` fixed `OfficialWheel` pin is tested in `tests/test_issue21_slice_e0_core067_release_pin.py`. All three producers retain their last independently audited published versions:

- ScoreForm **0.13.0**
- Quillan **0.10.6**
- Concord **0.3.4**

Suite #16's original `scripts/issue16_official_wheel_acceptance.py` retains the **historical Core 0.6.6** manifest and independently accepted evidence. It is deliberately not rewritten. The #21 named-producer offline inspector now uses the **Core 0.6.7 + exact one producer** wheel pair, continuing to reuse #16's byte/hash/metadata inspector and keeping the strongest offline result `metadata_consistent_not_admitted`.

The Core 0.6.7 release notes report fresh isolated installation and compatibility with all six current published consumers. They **do not** assert that a teacher's live Suite environment was upgraded, that provider code has been invoked by Suite #21, or that Suite's installed bytes were independently attested.

## Retest and local wheel acceptance

From a checked-out Suite `21-integrate-scoreform-quillan-concord-attention` branch, run:

```powershell
& {
    $ErrorActionPreference = "Stop"

    git pull --ff-only origin 21-integrate-scoreform-quillan-concord-attention
    if ($LASTEXITCODE -ne 0) { throw "Git pull failed." }

    python -m pytest -q -ra `
        tests/test_issue21_slice_e0_core067_release_pin.py `
        tests/test_issue21_slice_c0d0_offline_producers.py `
        tests/test_issue21_slice_b1_offline_scoreform.py `
        tests/test_issue21_slice_b0_scope_selection.py `
        tests/test_issue21_slice_a_contract_audit.py
    if ($LASTEXITCODE -ne 0) { throw "Suite #21 tests failed." }

    python -m ruff check `
        scripts/issue21_scoreform_offline_preflight.py `
        scripts/issue21_other_producers_offline_preflight.py `
        tests/test_issue21_slice_e0_core067_release_pin.py `
        tests/test_issue21_slice_a_contract_audit.py
    if ($LASTEXITCODE -ne 0) { throw "Ruff failed." }

    python -m mypy scripts/issue21_scoreform_offline_preflight.py
    if ($LASTEXITCODE -ne 0) { throw "Mypy failed." }
}
```

An older Core 0.6.6 in the invoking interpreter means the public #249 API check reports **XFAIL** rather than an unearned success. Source checks can qualify while that installed boundary remains pending; for new API acceptance use a separate environment containing official **Core 0.6.7**.

To verify an already downloaded official Core wheel with Windows PowerShell, do this **before any installation**:

```powershell
$wheel = "C:\Path\To\Wheelhouse\pds_core-0.6.7-py3-none-any.whl"
$expected = "f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd"
if (-not (Test-Path -LiteralPath $wheel -PathType Leaf)) {
    throw "Core v0.6.7 wheel is missing."
}
if ((Get-FileHash -LiteralPath $wheel -Algorithm SHA256).Hash -ine $expected) {
    throw "Official Core v0.6.7 wheel digest mismatch."
}
Write-Host "CORE v0.6.7 OFFICIAL WHEEL BYTES VERIFIED."
```

Then run `python -m scripts.issue21_scoreform_offline_preflight --wheelhouse "C:\Path\To\Wheelhouse"`, and the C0/D0 Quillan/Concord counterparts, **only** in an interpreter where the matching exact Core 0.6.7 and producer versions are installed. Their verified output still means *metadata consistency, not executable authorization*.

## Next gate: genuine selected Core v1 invocation

Build and accept a **deliberate** Suite evaluation adapter based on Core's now-published public `diagnose_selected_core_provider`, after proving that the **running** Core and producer implementations are the exact admitted, installed official wheels. The existing B0 explicit active workspace/year/class preflight must be rerun before each requested owner. Use **Core's** `invoke_module_attention` and #20 pure projection; preserve independent failure states, all six rows, privacy fallback, bounded partial/unknown results, no owner-action execution and startup isolation.

No live producer invocation or production installation has yet been performed by E0. No issue branch has been merged or released by this change.
