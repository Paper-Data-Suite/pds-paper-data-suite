# Suite #21 — E3C1: one-use scope-bound teacher intent preview

**Status:** Source committed to issue #21 branch. E3B was accepted on Windows on 2026-11-29: **33 passed**, Ruff passed, strict mypy passed, and the released three callbacks returned `selected_evaluated_synthetic` inside a temporary Python environment. That test intentionally left the live Suite environment unchanged.

## E3C1 deliverable

- [`module_attention_session_consent.py`](../../paper_data_suite/module_attention_session_consent.py) issues a random eight-hex-character, **120-second**, single-consumption code only after the existing Core B0 scope preflight validates the **exact** active workspace, open school year, named class and nonempty ordered selection of ScoreForm/Quillan/Concord.
- [`module_attention_teacher_consent_preview.py`](../../paper_data_suite/module_attention_teacher_consent_preview.py) implements a bounded **preview-only** terminal prompt. It shows a school year, named class, and static approved producer names, never the workspace path, student names, raw reports, owner actions, or a full diagnosis. Pressing Enter, an incorrect code, EOF, unsupported input or interrupt never records consent.
- `AttentionConsentSession.consume()` consumes the code **before** any subsequent Core workspace revalidation, refusing replay, concurrent reuse, expiration, missing/changed root/year/class/owners, selection drift after preview, or invalid/malformed input. This is checked against **fresh** B0 selection rather than an earlier cached positive result.
- `ConsentObservation` returns only a fixed status such as `intent_confirmed`, `scope_changed`, `confirmation_rejected`, `confirmation_expired`, or `already_consumed`. It contains **no reusable execution token** or private scope. Path, class and confirmation code are hidden from object repr.
- [Session refusal tests](../../tests/test_issue21_slice_e3c1_session_consent.py) include concurrency (only one of eight attempts may succeed), expiration, replay, wrong/code injection, workspace switch, absent class, unordered/duplicate owners and unchanged synthetic workspace hashes. [Preview-only tests](../../tests/test_issue21_slice_e3c1_consent_preview.py) cover exact challenge, cancellation and no printing of raw paths/private data.

## Deliberate security boundary

This records **only deliberate intent in a testable session interaction**. An eight-character visible phrase is **not teacher authentication**, and ordinary in-process Python can call APIs directly, inspect objects or fake input streams. The preview does **not** grant executable authority, load a producer, call Core's selected diagnosis, invoke attention, or even create an E3B `teacher_confirmed=True` call. **Teacher Home and normal Suite startup remain unchanged.**

No server, district identity provider, privileged Windows token or OS sandbox is added. This consent gate cannot independently prove that the actor controls the selected teacher workspace. It is strictly a future consent/UI building block. It must not be passed to a live-data worker as proof of authenticated authorization.

## Qualifying the source

E3C1's two production modules and two test modules are included in the automatic [#21 Ruff/mypy/pytest GitHub workflow](../../.github/workflows/issue21-fast-ruff.yml). A qualified run uses the SHA-pinned official Core v0.6.7 wheel in CI, retains the established E2A–E3B regression tests and E3A installed custody smoke, and must pass before a Windows handoff.

For an explicit Windows source-only check, use the Suite interpreter selected by **absolute path**, not whichever unrelated `(.venv)` happens to be active:

```powershell
$repo = "C:\Dev\Python\Paper-Data-Suite\pds-paper-data-suite"
$python = Join-Path $repo ".venv\Scripts\python.exe"
& $python -m pytest -q -ra `
  tests/test_issue21_slice_e3c1_session_consent.py `
  tests/test_issue21_slice_e3c1_consent_preview.py
& $python -m ruff check `
  paper_data_suite/module_attention_session_consent.py `
  paper_data_suite/module_attention_teacher_consent_preview.py `
  tests/test_issue21_slice_e3c1_session_consent.py `
  tests/test_issue21_slice_e3c1_consent_preview.py
& $python -m mypy `
  paper_data_suite/module_attention_session_consent.py `
  paper_data_suite/module_attention_teacher_consent_preview.py `
  tests/test_issue21_slice_e3c1_session_consent.py `
  tests/test_issue21_slice_e3c1_consent_preview.py
```

Run after `git pull --ff-only`, with the Suite checkout as the current working directory. This does **not** request a real teacher confirmation or exercise provider callbacks.

## Next concrete engineering decision — E3C2

**Keep actual live attention execution outside the trusted Teacher Home process.** Before any live workspace read, qualify a separate worker confinement strategy on **Windows first** (the primary teacher-host target), with a deliberately constrained read-only view/snapshot of selected records, strict input/output schema, bounded time, no action channels and OS-enforced limits where achievable. Linux/Android can have platform-specific equivalents, but a venv, CLI `--read-only` flag, or before/after file hashes **alone** does not enforce filesystem read-only access.

E3C2 must separately test populated synthetic work collections, incomplete/damaged source states, cross-class references, and the privacy label vocabulary with installed real producer code. No live teacher consent-to-execution connection, automatic dashboard, owner action dispatch, merge or release is authorized by E3C1.
