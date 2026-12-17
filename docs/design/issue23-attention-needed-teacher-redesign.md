# Attention Needed — teacher-facing redesign

**Status:** Design for maintainer review; not implemented or qualified.  
**Issue:** [Suite #23](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23), [UX rejection](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23#issuecomment-7788552396), [retained functional checkpoint](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23#issuecomment-7788643867).  
**Parent standard:** [Teacher Experience Design Specification](teacher-experience-design-specification.md) (#51).  
**Qualified predecessor (held):** `5b21bfdf31f0fad26c38a132a8847d395c9b5664` / tree `a4ded03d6fab3f079dc3f467b2f9db47c2a0da25`, wheel SHA-256 `7ef242f7523c19add455a4036abdb8ad18bf00ba4308ea2606e542d2e0913ce0`.

## 1. The teacher's job, not the software's architecture

A teacher opens Attention Needed to learn what classroom work needs review, where to go, and whether anything was missed. The routine screen answers those questions in that order. It is not a diagnostic report. The teacher does not need to understand a provider, owner, callback, projection, custody check, scope token, or release pin. Those remain implementation concepts. A classroom check is explicitly authorized, reads records, and never performs academic or recovery actions. The dashboard is not a to-do database, gradebook, cross-application risk score, or automatic monitoring system. An item is a reported kind of work, not necessarily one student or one assignment. Teacher-authored tasks remain separate.

The prior installed candidate is mechanically qualified in source and partially qualified in native interaction. G03/T17 **FAIL** on usability; G06 is incomplete; G08 is blocked. No new manual work against that interface. The two completed Claw runs remain historical evidence; prior-year scope and zero writes passed; MRU corroborates ScoreForm and Quillan only. Concord, Meridian and Portia entry, recovery and task journeys remain outstanding. Preserve the held wheel and both native runtimes, fixtures, receipts and clones. This document changes no product or Lab behavior.

## 2. Shared presentation rules

- One command per line, with an explicit key and short verb-led action; never combine B/M/Q, N/P or multiple unrelated numbered choices. A long choice may wrap onto indented continuation lines; it remains one choice. Group headings and whitespace separate content and navigation. Existing keys/number meanings stay stable; B is Back where appropriate, M is Teacher Home and Q is Quit; show M separately where its destination differs. Accepted Enter aliases can be stated as a separate line where needed. Do not remove the reserved :notes shortcut. It appears only at the qualified overview menu, on its own line; T is the existing My Tasks entry.
- Content first, useful options last. Persistent application identity (existing shared green header when supported, plain text with NO_COLOR); no new ANSI literals or reliance on color. Target a single column at 60 columns and ordinary 80/120-column terminal widths. Wrap at words, indent continuation lines, preserve full validated class identity and distinguish wrapped IDs without truncating or inventing class names. Use existing bounded output and terminal handling; no invented class display metadata or new Core dependencies.
- Replace repeated coverage fractions with a single scope summary: “All five classroom applications checked.” / “Quillan checked. Four other classroom applications not checked.” / “2 of 3 selected applications checked completely.” The latter is useful if one failed or was incomplete. Names of unchecked, incomplete, unavailable and unsupported applications remain visible. No combined numerical urgency, student count or sum. Positive count is shown as a number reported by the named application, not an inferred unit. For zero use “0 reported” without converting the category to an all-clear; None is “Count not provided.” Empty checked applications say “No items reported.” Empty all-selected output does not imply that every task, student or application is clear.
- Last checked uses the observation instant converted to the local timezone with an explicit offset, human date/time, not a new evaluation. UTC remains canonical in tests/receipts; fallback to UTC with explicit label if local conversion unavailable. No test depends on workstation timezone. Stale results are prominently labeled before any item; do not display selectable item numbers or open-app commands while stale. Old data can be read/paged but cannot authorize action. The same context-change and consent boundaries apply.
- Show commands only when relevant: next page only if another page exists; previous page only if available; filter if reported rows exist; clear filters only when set; no page counter for zero matches or one page; no item numbers for zero/stale rows. Old accepted navigation inputs remain safe (no surprise evaluation/launch); invalid input explains the useful choices. Do not hide required controls. Never solicit Notes at a confirmation, filter value, detail, result pause, redirected input or non-menu prompt.
- Keep one bounded read-only “D. Check details” view on current or stale overview, using already validated states. It explains why an application could not be checked and the limits of the prior check. No additional calls, raw exception, paths, IDs, arbitrary provider text, or new diagnostic service. The fixed technical reason may say “The installed application could not be verified. Check its installation from Suite's diagnostic tools.” Do not assert the install needs repair or recommend bypass. No debug information in routine overview. Existing command-line diagnostics remain separate.

## 3. Proposed terminal screens

The following are plain-text screen contracts, not graphical mockups. Examples use fictional Lab class IDs and counts, never live classroom records. The header, words, and interaction are the design; exact wrapping depends on width. In all examples, **one numbered or lettered command per line**. Existing 1–7 application choices remain unchanged; do not silently choose a class even when only one is eligible. Time examples assume a local UTC−05:00 clock solely for review.

### A. Choose class

```text
Paper Data Suite
Attention Needed

See what needs review in your classroom.

School year: 2026-2027

Choose a class:
1. lab_class_1

B. Teacher Home
Q. Quit

Selection:
```

If class metadata is unverified, add “Some classes are unavailable because their school year could not be confirmed. Review their class setup in PDS Core.” Do not list excluded IDs. No active year: “Open a workspace and school year in PDS Core before checking classroom work.” No verified classes: “No classes are available for this school year. Review class setup in PDS Core.” Offer B and Q with an explicit pause; do not immediately erase the reason. No provider discovery on entry.

### B. Choose applications

```text
Paper Data Suite
Attention Needed — Choose applications
lab_class_1 | 2026-2027

Which applications would you like to check?

1. ScoreForm — answer-sheet assessments
2. Quillan — written work and feedback
3. Concord — group activities
4. ScoreForm, Quillan and Concord
5. Meridian — grades and reporting
6. Portia — student support
7. All five classroom applications

Vitrine is not yet supported in Attention Needed.

B. Teacher Home
Q. Quit

Selection:
```

Choice 4 remains the original three-application shortcut; no new selection mechanism. No provider is called until E. B/Enter preserve existing cancel destination. S on results returns to class selection.

### C. Check confirmation and progress

```text
Paper Data Suite
Attention Needed — Check classroom work
lab_class_1 | 2026-2027

Check ScoreForm, Quillan, Concord, Meridian and Portia?

This reads classroom records without changing them.
It may take a moment to check the selected applications.

E. Check now
B. Cancel
Q. Quit

Selection:
```

During the check: “Checking classroom work in the selected applications...” (no simulated progress, no invented percentage or duration). Refresh uses this same confirmation, with “Check again?” and the actual previously selected applications. Canceling refresh retains existing view, filter, page and timestamp; never starts a read.

### D. Empty result, all supported applications checked

```text
Paper Data Suite
Attention Needed
lab_class_2 | 2025-2026
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

No items reported for review.

All five classroom applications checked.
  ScoreForm
  Quillan
  Concord
  Meridian
  Portia

Vitrine is not yet supported in Attention Needed.

R. Check again
S. Choose another class or application
D. Check details
T. My Tasks
:notes. Notes & Tasks
B. Teacher Home
Q. Quit

Selection:
```

This is the exact semantic replacement for the rejected screen. No “nothing needs your attention” blanket claim, no 5/6 partial coverage warning, no 0–0 page and no invalid item numbers. The five names under the check summary mean no items reported by those five at the time displayed.

### E. Populated result, all supported applications checked

```text
Paper Data Suite
Attention Needed
lab_class_1 | 2026-2027
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

Items to review
Choose a numbered item for details.

1. ScoreForm — Results to register as Academic Work
   1 reported
2. Quillan — Submissions to check for minimum requirements
   3 reported
3. Concord — Group plans to prepare
   1 reported
4. Meridian — Replacement reporting snapshot to select
   1 reported
5. Portia — Follow-ups due
   1 reported

Page 1 of 2
All five classroom applications checked.
Vitrine is not yet supported in Attention Needed.

N. Next page
F. Filter items
R. Check again
S. Choose another class or application
D. Check details
T. My Tasks
:notes. Notes & Tasks
B. Teacher Home
Q. Quit

Selection:
```

Preserve stable existing application and category ordering and five rows per page. The accepted normal fixture has nine category rows, counts 1/3/1/1 and five Portia counts of one. Do not total these numbers. Page 2 has the remaining four Portia categories, not a different result; use P only (and N if a later page actually exists). Keep the current item selection number associated with the current page/generation. No new reads from page/filter/detail/Check details. “Items to review” may include a category with count zero or no count, because the application explicitly reported a category; explain count literally.

### F. Partial, unavailable, unselected, and no matches

```text
Paper Data Suite
Attention Needed
lab_class_1 | 2026-2027
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

Some classroom work could not be checked.
The list below may be incomplete.

Items to review
1. ScoreForm — Results to register as Academic Work
   1 reported
2. Meridian — Replacement reporting snapshot to select
   1 reported (check incomplete)

3 of 5 selected applications checked completely.
No items reported: Concord, Portia
Incomplete: Meridian
Could not check: Quillan
Vitrine is not yet supported in Attention Needed.

F. Filter items
R. Check again
S. Choose another class or application
D. Check details
T. My Tasks
:notes. Notes & Tasks
B. Teacher Home
Q. Quit

Selection:
```

This is an illustrative mixed state, not a claim that this exact combination was generated by Lab. For a partial report with no items, say “No items reported in the records that could be checked. Some work may still need review.” For total failure: “No selected application could be checked. There is no current result.” For single application checked successfully with no items: “Quillan reported no items for review. Not checked: ScoreForm, Concord, Meridian, Portia.” State names are plain words, not machine outcomes. Incomplete notice text is never printed; explain in D that some records could not be checked, optionally count notices there. If filters exclude existing reported rows use “No items match these filters.” Show the active filters, C and F. Do not call it an empty classroom. If filters are active but the original result contains no rows, C remains available. Failed/unselected/unsupported states are never translated into zero.

### G. Filters and page navigation

```text
Paper Data Suite
Attention Needed — Filter items

Show items by:

1. Application
2. Kind of work
3. Check status

B. Back to results
M. Teacher Home
Q. Quit

Selection:
```

```text
Paper Data Suite
Attention Needed — Filter by application

0. All applications
1. ScoreForm
2. Quillan
3. Concord
4. Meridian
5. Vitrine

N. Next page
B. Back
M. Teacher Home
Q. Quit

Selection:
```

The above first-page order retains the current observation ordering (Vitrine remains visible as unsupported; selecting it cannot imply clearance). Page 2 shows Portia at position 1, plus P. The current filter value is visible as a heading (e.g., “Showing: Portia”; for multiple filters, “Application: Portia” / “Kind of work: Follow-ups due” / “Check status: Check complete”). Each filter value screen has 0 for any/all, separate N/P only when relevant, and numbered actual choices. “Kind of work” lists only reviewed observed labels; “Check status” uses fixed distinct plain names for each underlying state, or a clearly grouped state with an explicitly tested mapping. No raw codes. C clears filters and resets page, not the original result. B from filter menus cancels the pending choice, not the previous result. Do not change filter order or state semantics invisibly.

### H. Item detail

```text
Paper Data Suite
Attention Needed — Review item
lab_class_1 | 2026-2027

Quillan
Submissions to check for minimum requirements
3 reported

What to do
Open Quillan and review the assignment review queue.
Choose this class inside Quillan.

This summary does not identify individual submissions.

O. Open Quillan
B. Back to results
M. Teacher Home
Q. Quit

Selection:
```

Use only fixed, release-reviewed guidance for exact category/action pairs. For unmatched guidance, “Review this item in [application].” Do not suggest a particular destination without evidence. No raw IDs, names or report text. O is offered only on a current, valid item with the existing launcher available. This remains an application entry, not deep navigation or automatic review. Selecting a number does not invoke owner actions.

### I. Application confirmation and return

```text
Paper Data Suite
Attention Needed — Open Quillan
lab_class_1 | 2026-2027

Open Quillan to review this classroom?
Quillan will open at its own menu.
Choose the class and review the work there.
Nothing will be changed by this dashboard.

L. Open Quillan
B. Cancel
M. Teacher Home
Q. Quit

Selection:
```

```text
Paper Data Suite
Attention Needed — Returned from Quillan

You have returned from Quillan.
Check again to see whether the classroom work has changed.

B. Back to results
M. Teacher Home
Q. Quit

Selection:
```

On failure: “Quillan could not be opened or did not return successfully. No review is confirmed. Check again before opening another application.” Do not claim the owner changed nothing when its process might have saved work. Retain existing result pause and mark stale on return/attempt. B returns to stale overview, not automatic evaluation.

### J. Stale result

```text
Paper Data Suite
Attention Needed
lab_class_1 | 2026-2027
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

These results may be out of date.
Check again before opening an application from this list.

Previously reported
Quillan — Submissions to check for minimum requirements
   3 reported

Quillan was checked. Four other classroom applications
were not checked.
Vitrine is not yet supported in Attention Needed.

R. Check again
S. Choose another class or application
D. Check details
T. My Tasks
:notes. Notes & Tasks
B. Teacher Home
Q. Quit

Selection:
```

Preserve read-only browsing of old pages and filters as appropriate, without numbering stale items or making O reachable. Failed refresh: keep stale banner and explain no new results. Changed class/year/workspace: discard old observations completely; show “Your classroom selection changed. Choose a class and check again.” Return to safe home/selection via existing route, never guess. The prior timestamp and results never become current on cancellation.

### K. Check details (optional read-only)

```text
Paper Data Suite
Attention Needed — Check details
lab_class_1 | 2026-2027

ScoreForm: Check complete; items reported
Quillan: Could not check
   The installed application could not be verified.
   Check its installation using Suite's diagnostic tools.
Concord: Check complete; no items reported
Meridian: Check incomplete; items reported
   Some records could not be checked.
Vitrine: Not supported in this dashboard
Portia: Check complete; no items reported

Counts describe work reported by each application.
They are not a count of students or a combined total.

B. Back to results
M. Teacher Home
Q. Quit

Selection:
```

The details are constructed only from the minimized observation and a fixed translation table for distinct failure states. For missing metadata, failed compatibility, missing capability, failed provider, invalid report and unavailable records, use separate clear fixed explanations; never include private text or raw identifiers. This is not a new provider inspection, diagnostic action, launch, or consent prompt. Preserve current page/filter on B. Stale view uses past tense and banner. No Notes entry at this added non-overview prompt.

### L. Portia recovery and My Tasks

Portia-only results show “Portia checked. Not checked: ScoreForm, Quillan, Concord, Meridian.” Six reported categories span two pages (5 + 1); each shows “1 reported”. Recovery wording: “Interrupted operation needs recovery review”; detail directs to Portia Advanced Tools for review only if the existing guidance is qualified. No automatic repair or recovery operation. No fake seventh row. Other five labels remain available across both pages. N/P follows the relevant direction; detail shows O only under current authority.

Overview T / :notes opens the existing Core-owned Notes & Tasks interface. My Tasks covers the workspace, not just the selected class: the menu hint may say “My Tasks (all classes)” or display one plain explanatory line; keep :notes as its own choice. A completed task does not clear application reports. B returns to identical observation, page, filter and timestamp without reevaluation; M/Q retain their existing behavior. If Core Notes unavailable, omit unlaunchable entries or explicitly indicate unavailable with a plain reason; do not advertise a command that cannot work without explanation. Do not rewrite the released Core Notes menu in #23. The actual task's native canonical readback is required in final acceptance.

## 4. Language policy: fixed status translation and category review

Status labels for implementation (one fixed table, no raw provider wording): fully checked with items = “Items reported”; fully checked empty = “No items reported”; incomplete = “Check incomplete”; unselected = “Not checked”; deferred = “Not supported in this dashboard”; qualification / callback / invalid / unavailable failure = “Could not check” in the overview plus distinct explanation in Check details. Changed context discards the result. Do not conflate unsupported with failed, incomplete with empty, or historical with current.

The full set of 72 released category labels is reviewed in Appendix A. The proposed wordings retain specific established domain terms where they matter: Academic Work, Focus Standard, Grade Item, Support Process, moderation, reporting snapshot. Avoid inventing units (“students,” “assignments,” or “papers”) unless the exact native category contract establishes that unit. Proposed wording is subject to source-semantic verification when implementing; do not rename canonical codes or change label admission rules. Generic fallback: “Work to review in this application.” A label alone never authorizes a route. If revised labels collide within a module, keep distinct source meanings or use a deterministic disambiguator in teacher words; do not make separate categories inaccessible. Guidance: revise the 26 reviewed action destinations to verb-led, plain directions, keeping the exact existing owner/category/action triple and documented menu names. Use “Review...” / “Open [actual named menu]...” instead of “Inspect state” or “owner review.” Retain “no automatic repair/creation” where consequential. Unknown or mismatched triples never acquire a specific route. No Core/owner domain changes.

## 5. Implementation scope and test gates

**One correction batch after design review.** Primary files: module_attention_dashboard_view.py (layout, labels, contextual menus, optional details), module_attention_teacher_workflow.py (selection/confirmation/fallback, empty/setup failure pause), module_attention_label_policy.py (literal wording only), module_attention_guidance.py (literal directions only), teacher_home.py (Attention-specific Notes hints). Inspect shared Notes helper for its existing convention; do not alter unrelated prompt admission. Preserve old CLI/legacy preview contracts as required; if the injected legacy display is reachable as a normal teacher fallback, replace diagnostic copy with safe plain-language fallback, not a different interpretation of provider results. Keep the data model, selection, custody, native providers, and write/launch authority unchanged unless a concrete new defect is separately dispositioned.

| Gate | Acceptance evidence |
| --- | --- |
| U01 | Approved plain-text specimens above, including empty/all, positive, single, partial positive/empty, failure, stale, filter-no-match, recovery and details. |
| U02 | Snapshot and parser tests of all displayed commands: one per line; only relevant options; exact keys and B/M/Q/Enter aliases; no newly undisclosed consent or Notes interception. |
| U03 | Width 60/80/120, NO_COLOR and supported terminal color, long 64-character class IDs, long reviewed labels, bounded wrapping, no clipped content or ANSI-dependent status. |
| U04 | Label/guidance audit against exact released source meanings, all 72 codes and 26 guidance groups, unknown canaries, no raw private strings, duplicate labels or lost categories. |
| U05 | Zero/None count, no-match, 32-row bound, six Portia categories, no invalid page/number; deterministic page and filter transitions, unchanged timestamp and no callback replay. |
| U06 | Selected/unchecked/failed/incomplete/deferred separated; stale, refresh cancellation/failure and changed context cannot authorize handoff; read-only details. |
| U07 | All existing #23 and #21 safety, custody, Core class-year, privacy, Notes, return and CLI invariants; update text assertions deliberately, not erase safety tests. Ruff, strict mypy, full local regression with explained skips. |
| U08 | One new exact candidate wheel after source PASS; minimal coordinated Lab admission reusing verified baselines/guards/companion wheels, no production access, no repeated successful fixture generation. New UI evidence from both native devices. Complete all five real application handoffs (verify expected MRU and actual entry/return), prior year, Portia recovery, My Tasks exact readback, no unrelated writes. |
| U09 | Maintainer approves teacher-facing usability (not just mechanical PASS) before G03/T17/G06 disposition. No promotion, normal install, standard CI or merge before applicable gates and approval. |

Do not repeat old UI merely to satisfy a test matrix. Preserve previous evidence with exact predecessor identity. New candidate has its own source/wheel/installed evidence. A single bounded operator round per device after representative source-generated transcripts are reviewed. If a failure occurs, preserve successful evidence and only rerun affected witnesses when rigorously equivalent. No real data, no changed owner pins, no hosted heavy CI. The current document is the review artifact: no product code or runtime changes.

## Appendix A — proposed review of all 72 fixed category labels

The two columns follow the exact literal table order of the predecessor. These are proposed display changes, not changes to native categories, counts, academic definitions, or authorization. The table is exhaustive for the pinned five supported applications.

### Scoreform

| Existing reviewed label | Proposed teacher wording |
| --- | --- |
| Incomplete answer-sheet attempts need review | Incomplete answer sheets to review |
| Returned-paper scans need review | Returned-paper scans to review |
| Results need Academic Work registration | Results to register as Academic Work |
| Results need a current publication manifest | Results need a current sharing manifest |
| Results ready for teacher-approved publication | Results ready to publish with approval |
| Newer results ready for teacher-approved replacement | Newer results ready to replace published results |
| Withdrawn results publication needs review | Withdrawn results publication to review |
| Results-sharing state needs inspection | Results sharing needs review |

### Quillan

| Existing reviewed label | Proposed teacher wording |
| --- | --- |
| Returned-paper scan review needed | Returned-paper scans to review |
| Post-dispatch recovery needs review | Paper dispatch recovery to review |
| Routed evidence awaits submission assembly | Returned work to assemble into submissions |
| Minimum-requirement review pending | Submissions to check for minimum requirements |
| Review observations pending | Review observations to record |
| Focus Standard ratings pending | Focus Standard ratings to complete |
| Teacher feedback pending | Teacher feedback to complete |
| Feedback export missing or outdated | Feedback export missing or out of date |
| Review state needs inspection | Assignment reviews needing attention |
| Results need Academic Work registration | Results to register as Academic Work |
| Results registration needs review | Results registration to review |
| Completed-result state needs inspection | Completed results to review |
| Current results need a publication manifest | Results need a current sharing manifest |
| Results ready for teacher-approved publication | Results ready to publish with approval |
| Newer results ready for teacher-approved replacement | Newer results ready to replace published results |
| Withdrawn publication needs further review | Withdrawn results publication to review |
| Results publication state needs inspection | Results sharing needs review |

### Concord

| Existing reviewed label | Proposed teacher wording |
| --- | --- |
| Group plans need preparation | Group plans to prepare |
| Group placements remain unresolved | Group placements to resolve |
| Group plans await teacher approval | Group plans to approve |
| Approved group plans ready to apply | Approved group plans to apply |
| Packet materials need preparation | Activity packets to prepare |
| Packet routing needs recovery | Packet routing recovery to review |
| Packet generation needs recovery | Packet generation recovery to review |
| Returned evidence awaits assembly | Returned work to assemble |
| Returned evidence needs author confirmation | Authors of returned work to confirm |
| Returned evidence needs subject confirmation | Subjects of returned work to confirm |
| Assembled evidence ready for first review | Assembled work ready for first review |
| Evidence review needs teacher attention | Work reviews needing attention |
| Reviewed evidence awaits moderation | Reviewed work awaiting moderation |
| Review needs update after moderation | Reviews to update after moderation |
| Reviewed evidence ready for scoring | Reviewed work ready to score |
| Results-sharing state needs inspection | Results sharing needs review |
| Withdrawn publication needs teacher review | Withdrawn results publication to review |
| Registered result needs a publication manifest | Registered results need a sharing manifest |
| Current result ready for teacher-approved publication | Results ready to publish with approval |
| Newer result ready to replace published result | Newer results ready to replace published results |

### Meridian

| Existing reviewed label | Proposed teacher wording |
| --- | --- |
| New evidence needs review | New evidence to review |
| Grade Item membership needs review | Grade Item membership to review |
| Attempt decisions pending | Attempt decisions to make |
| Evidence contract needs owner review | Evidence that Meridian cannot use yet |
| Withdrawn evidence source needs review | Withdrawn evidence sources to review |
| Superseded evidence source needs review | Replaced evidence sources to review |
| Native evidence value mapping needs review | Evidence values needing mapping review |
| Grade Item calculation needs review | Grade Item calculations to review |
| Academic Period calculation needs review | Academic Period calculations to review |
| Selected Grade result needs review | Selected Grade results to review |
| Reporting publication basis changed | Shared results used for reporting have changed |
| Selected reporting snapshot needs refresh review | Selected reporting snapshot needs an update review |
| Reporting snapshot replacement awaits selection | Replacement reporting snapshot to select |
| Planning review pending | Planning reviews to complete |
| Planning review selection pending | Planning review to select |
| Selected planning review needs update | Selected planning review needs an update |

### Portia

| Existing reviewed label | Proposed teacher wording |
| --- | --- |
| Follow-Ups due | Follow-ups due |
| Follow-Ups overdue | Overdue follow-ups |
| Reviews incomplete | Reviews to complete |
| Integrity conflicts need review | Conflicting records to review |
| Integrity findings need review | Record integrity findings to review |
| Recovery inspection required | Interrupted operation needs recovery review |
| Active Quarantine needs owner attention | Quarantined records to review |
| Derived state needs review | Calculated support information to review |
| Support Process reviews due | Support Process reviews due |
| Support Process reviews overdue | Overdue Support Process reviews |
| Support Process dependencies need review | Support Process dependencies to review |

