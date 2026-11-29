# Suite #21 MVP — Attention Needed from Teacher Home (product-first decision)

**Decision: deliver a manual, useful attention view before building an elaborate worker sandbox.** AppContainer/Job Object research from E3C2 is **deferred from the Suite #21 release path**, not falsely marked qualified. The existing E3B manual callback path uses publisher-owned released code, exact installed Core/owner payload checks, fresh Core class preflight and the #20 privacy-safe six-row display.

## What is implemented

Teacher Home **10. Attention Needed — manual, opt-in** now opens [the dedicated workflow](../../paper_data_suite/module_attention_teacher_workflow.py), imported only when selected. It:

1. Reads the currently selected Core workspace, open year and existing class IDs (no roster loading or write). Shows a numbered list of classes, not filesystem paths.
2. Accepts a teacher-selected class and **ScoreForm, Quillan, Concord, or all three**.
3. Shows the scope and requests one explicit **E** confirmation. Enter, Back, wrong selection and EOF never call a provider.
4. Calls existing E3B **once** after confirmation. E3B independently revalidates current Core workspace/year/class, checks exact installed official wheel payloads, selects the publisher-owned provider, and isolates owner failures. It invokes **no readiness**, owner actions, grading, publication or Notes mutation.
5. Prints only the bounded privacy-safe six-module attention report. Reports 1/6 or 3/6 coverage when appropriate; unselected, failed, unavailable, or partial owners are **unknown, never counted as zero**. No automatic startup scan, background indexing, or additional security daemons.

This MVP intentionally uses **one normal explicit confirmation**, not a second challenge code. E3C1's one-shot confirmation prototype remains available for future higher-risk actions, but should **not** be stacked on a read-only-status view without a threat-model justification.

The development handoff still requires the **exact four official wheel files** in an accessible wheelhouse (default `~/Downloads/pds-issue21-wheelhouse`, or explicitly `PDS_ATTENTION_WHEELHOUSE`). On a missing/mismatched installed Core 0.6.7 or module wheel, E3B **refuses** and Teacher Home displays a bounded installation message. This is temporary development custody, not an acceptable permanent teacher packaging experience; replace it with a streamlined Suite installer/release-embedded manifest before broader distribution.

## MVP acceptance checklist

- [x] Manual Teacher Home menu 10 route; no callback on Teacher Home startup
- [x] Current Core class/year discovery; selected single owner or all three
- [x] Explicit one-character confirmation and cancel / EOF refusal
- [x] Existing independent exact-wheel and Core B0 gates reused
- [x] Existing #20 six-row privacy-safe rendering reused; failures remain unknown
- [x] Local synthetic tests and existing Teacher Home regression tests in branch CI
- [ ] Native end-to-end teacher-home flow using exact released callbacks on a synthetic Core workspace
- [ ] Windows owner physical pilot in a **separate** qualified Suite test environment with Core 0.6.7
- [ ] Brief teacher usability acceptance: understandable summary, return to home, no unnecessary friction
- [ ] Release installation/upgrade path, with exact dependency pins verified and no required manual wheelhouse maintenance

**Release criterion:** A teacher can open Suite, choose 10, select a class and source, confirm once, see a useful privacy-safe status, and return to Home. No forced additional security architecture work if the current audited exact-owner native callbacks meet the read-only intended behavior. A serious demonstrated data/write boundary failure is a specific blocker to fix, not an excuse for indefinite generalized security development.

## Explicit limitations

This feature's callbacks currently execute inside the selected Suite interpreter, not an OS sandbox; the installed-wheel check is not a guarantee against concurrent code changes or arbitrary code's ability to write. Existing native tests demonstrated unchanged **synthetic** workspaces, not a full live-data write prohibition. Class-specific real input and source-specific category semantics need a controlled teacher pilot; keep opaque generic labels until approved. These risks are documented rather than hidden behind another proposed middleware layer.

No automatic live scans, consent-to-background-execution, owner actions, merge or release are approved by this candidate alone.

## 2026-11-29 qualification evidence and next user acceptance

[Branch source gate 46307694644](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46307694644) **PASS**: **212 pytest passed**, Ruff clean, strict mypy zero issues in **21 source files**, and exact official Core/ScoreForm/Quillan/Concord installed custody matched in CI.

[Native published callback MVP journey 46307829339](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46307829339) **PASS**: source used official published wheels and installed all dependencies; opened actual Teacher Home option 10, selected the synthetic `class_a`, all three owners and explicit E confirmation, returned a **3/6 partial six-row view**, and verified unchanged synthetic workspace file paths/content hashes. Its separate E3B disposable native callback gate also passed.

[One-command Windows synthetic pilot](../../scripts/issue21_mvp_synthetic_pilot.ps1) is the next hands-on teacher acceptance. It **does not upgrade the existing Suite venv**, checks all four official release SHA-256 hashes from the existing wheelhouse, creates a separate temporary Python venv and fictional `demo_class`, and opens the actual Teacher Home console for the teacher to choose 10 → class 1 → module 4 → E. Upon exiting with Q, the script restores the prior workspace environment and deletes its temporary workspace/venv. It does not use real student records. A Windows-hosted syntax gate checks the PowerShell file before the handoff; actual physical teacher-host execution is still pending.

**Next after the physical synthetic pilot:** optionally qualify a *separate, exact-version test installation* with one teacher-chosen real class for a read-only-intended manual pilot. This requires an informed explicit owner decision and a rollback plan. Do not silently upgrade the active classroom Suite interpreter, enable automatic scanning or claim that an OS sandbox has been implemented.

## 2026-11-29 physical Windows owner pilot and corrected follow-up

**Observed physical Windows functional acceptance:** owner pulled `90617463`, installed the four official wheels and resolved dependencies into the temporary environment; `pip check` returned **No broken requirements found**. Actual Teacher Home option 10 → `demo_class` → All three → E returned `Coverage: 3/6 modules evaluated (partial)`; ScoreForm, Quillan and Concord each displayed **Evaluated: no items reported**. Meridian, Vitrine and Portia correctly did not imply clearance. This qualifies the **synthetic empty-class functional journey** on the owner's Windows host. The pasted output ended at the second Teacher Home `Selection:` prompt and does **not** demonstrate a final Q exit or the script's scratch-directory cleanup; request Q if the original session is still open.

**Pilot UX defect observed and fixed:** the initial script injected `ApplicationInventory(())`, so the Applications section misleadingly printed the actually installed three producers as **unavailable**. [Revised synthetic pilot](../../scripts/issue21_mvp_synthetic_pilot.ps1) now calls real `collect_local_launch_inventory` from the temporary exact-wheel installation, while clearly disabling *other* application launches. [Released-native end-to-end CI 46309129194](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46309129194) **PASS** and explicitly asserted that all three installed producers show **available** as well as returning the 3/6 attention result. This has **not yet been physically repeated** by the owner and does not invalidate the earlier qualified functionality.

**New next deliverable:** [separate opt-in existing-workspace pilot](../../scripts/issue21_mvp_optin_workspace_pilot.ps1), not an installation upgrade. It requires an explicit absolute workspace path, rejects a missing/linked root, displays a risk disclosure and requires the exact manual phrase `READ CLASSROOM RECORDS` before creating the separate venv and using real class content. Then option 10 still requires a specific class selection and explicit E. Other app launches are disabled. The script restores all affected process environment variables and removes the temporary venv on exit; the active Suite interpreter is unmodified.

**Scope:** The opt-in pilot's PowerShell syntax is CI-gated, but no real classroom content is accessed or qualified by CI, and there is no OS-enforced sandbox or proof of absolute no-write behavior. Run only with an independent backup and when district handling policy permits. Do not paste unredacted roster/classroom data into GitHub or chat. A real pilot is an explicit **teacher decision**, not automatic startup or a requirement to finish the already qualified synthetic MVP.

## 2026-11-29 physical pilot findings — current data and screen lifecycle

Owner's real-workspace pilot completed installation and native evaluation, but **has not yet exited the running Teacher Home** (the posted transcript ended at the second `Selection:` prompt). Press **Q** in that original session to exit and trigger the pilot's `finally` cleanup. Do not assume that scratch/venv cleanup occurred merely because a transcript ended.

The selected real class returned **1/6 evaluated**: **Concord** evaluated and supplied four generic, privacy-redacted attention items with reported owner counts; **ScoreForm and Quillan were not evaluated**, so neither is evidence of zero attention. These are observations about this one real pilot, not approval of all populated-work category semantics. Avoid embedding actual roster information or source-specific private labels in issue logs.

**Confirmed UI defect:** Neither the pilot disabled a screen-clear setting nor did Core's `print_teacher_header` ever clear the screen. Core's v0.6.7 teacher header explicitly only renders the header, and Suite's `_Header.print` had failed to own the screen lifecycle. Consequently Teacher Home and Attention stages appended to the console instead of replacing it, and the results immediately returned to Home.

**Fix committed on branch:** [Suite terminal display helper](../../paper_data_suite/teacher_screen_display.py) clears **real interactive consoles** before teacher screens using VT ANSI when supported, with a newline-scrolling fallback for older Windows consoles. Redirected streams, files, test transcripts and nonterminal output are unchanged; no shell command or console-mode mutation is performed. [Teacher Home](../../paper_data_suite/teacher_home.py) calls this helper before each header, and [Attention Needed](../../paper_data_suite/module_attention_teacher_workflow.py) now has separate class, module, confirm and result screens. **Results remain visible until Enter/B/M returns to Home, or Q quits the shell.** The actual owner evaluation is still executed only once after E; clearing does not repeat it.

**Qualification:** [Linux source gate 46311905255](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46311905255) passed **221 pytest tests**, Ruff and strict mypy **23 files**, and official installed Core/owner custody. [Released-native end-to-end gate 46311859457](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46311859457) passed the actual synthetic Teacher Home → all three provider callback journey, with only one callback set. [Windows x64 CI 46311971532](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46311971532) passed six console clear tests, 37 worker tests, Ruff, mypy and pilot PowerShell parsing. These are CI/synthetic evidence, **not proof that the exact user's PowerShell terminal supports VT**; physically view the screen after closing the original pilot and pulling the new branch. No additional real classroom-data scan is necessary to test the screen-clear behavior.

**Next physical check:** press Q in the original still-open real pilot; pull the branch; run the **disposable synthetic** `scripts/issue21_mvp_synthetic_pilot.ps1` and navigate 10 → class 1 → All → E. Confirm that each screen replaces the previous screen and the result **remains displayed** until an explicit Enter/B/M/Q action. This test should never select the live district workspace.

## 2026-11-29 physical Windows terminal screen-clear repair follow-up

Owner's **second physical synthetic pilot** still *visibly did not clear* previous screens after the earlier `output.isatty()`-based fix. The uploaded transcript shows each stage and retained results. A captured transcript alone is not a reliable visual clear signal, but the owner's direct observation confirms this remained a product defect. The prior implementation had required both `output.isatty()` and `os.isatty(output.fileno())`; PowerShell can pipe a native Python process's stdout, making those conditions false even while the interactive terminal is available.

**Repair, focused on real Windows pilots:** [`windows_console_clear.py`](../../paper_data_suite/windows_console_clear.py) uses Windows `CreateFileW("CONOUT$")` and `GetConsoleScreenBufferInfo` / `FillConsoleOutputCharacterW` / `FillConsoleOutputAttribute` / `SetConsoleCursorPosition` to clear the process's *attached console directly*, independent of a PowerShell stdout pipe. [`teacher_screen_display.py`](../../paper_data_suite/teacher_screen_display.py) enables that direct path only for the actual `sys.stdout` and explicit `PDS_TEACHER_DIRECT_CONSOLE_CLEAR=1`, set temporarily by both interactive pilot launchers and restored afterward. Ordinary redirected transcripts/test streams do not trigger direct console clearing. No shelling out, console-mode mutation, workspace read, provider action or background task was added.

**Low-friction physical gate:** [`scripts/issue21_screen_clear_probe.py`](../../scripts/issue21_screen_clear_probe.py) is a one-command **no-wheel-install, no-Core-version-dependency, no-classroom-data** probe. Run from the Suite checkout using its existing `.venv\Scripts\python.exe`. It writes `PDS21_SCREEN_PROBE BEFORE`, pauses for Enter, clears the attached console using the same Win32 primitive, and writes `PDS21_SCREEN_PROBE AFTER`. The owner must confirm that BEFORE actually disappeared. If it returns `unavailable_attached_console`, or BEFORE visually remains, the terminal host needs a different screen transport. Do **not** claim actual attached-console success based solely on CI or textual logs.

**Automatic gates:** [Linux source CI 46314400223](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46314400223) passed **225 tests**, Ruff and strict mypy in **25 source files**, with official installed source custody checks. [Windows CI 46314400189](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46314400189) passed **10 terminal helper tests**, 37 prior Windows worker tests, Ruff and mypy and both pilot PowerShell syntax parsers. The follow-up dependency-free probe commit has its own checks; no true interactive attached console is available in hosted CI. Next acceptance is the **single physical screen probe**, not a repeat 100 MB+ wheel installation or any scan of district records.
