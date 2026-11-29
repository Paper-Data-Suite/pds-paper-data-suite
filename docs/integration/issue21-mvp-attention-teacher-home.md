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
