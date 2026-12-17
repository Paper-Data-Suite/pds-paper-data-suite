# Attention Needed — teacher-facing redesign

**Status:** Maintainer approved December 16, 2026, following independent UX review. Implementation candidate under source qualification; not installed or accepted.  
**Issue:** [Suite #23](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23), [UX rejection](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23#issuecomment-7788552396), [retained functional checkpoint](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23#issuecomment-7788643867).  
**Parent standard:** [Teacher Experience Design Specification](teacher-experience-design-specification.md) (#51).  
**Qualified predecessor (held):** `5b21bfdf31f0fad26c38a132a8847d395c9b5664` / tree `a4ded03d6fab3f079dc3f467b2f9db47c2a0da25`, wheel SHA-256 `7ef242f7523c19add455a4036abdb8ad18bf00ba4308ea2606e542d2e0913ce0`.

## 1. The teacher's job, not the software's architecture

A teacher opens Attention Needed to learn what classroom work needs review, where to go, and whether anything was missed. The routine screen answers those questions in that order. It is not a diagnostic report. The teacher does not need to understand a provider, owner, callback, projection, custody check, scope token, or release pin. Those remain implementation concepts. A classroom check is explicitly authorized, reads records, and never performs academic or recovery actions. The dashboard is not a to-do database, gradebook, cross-application risk score, or automatic monitoring system. An item is a reported kind of work, not necessarily one student or one assignment. Teacher-authored tasks remain separate.

The prior installed candidate is mechanically qualified in source and partially qualified in native interaction. G03/T17 **FAIL** on usability; G06 is incomplete; G08 is blocked. No new manual work against that interface. The two completed Claw runs remain historical evidence; prior-year scope and zero writes passed; MRU corroborates ScoreForm and Quillan only. Concord, Meridian and Portia entry, recovery and task journeys remain outstanding. Preserve the held wheel and both native runtimes, fixtures, receipts and clones. This document changes no product or Lab behavior.

## 2. Shared presentation rules

- One command per line, with an explicit key and short verb-led action; never combine B/M/Q, N/P or multiple unrelated numbered choices. A long choice may wrap onto indented continuation lines; it remains one choice. Group headings and whitespace separate content and navigation. Existing numbered choice meanings stay stable. M is always Teacher Home, B always moves back one step (at the class chooser it can return to Home), and Q quits. On results B returns to class/application selection; S remains a compatible alias, not a duplicate displayed option. Enter retains safe cancellation/back semantics; it never confirms a read or launch. Display one Notes command, “:notes. Notes & Tasks”, only at the qualified overview. T remains a compatible shortcut to the same interface, not a separate displayed feature. For all legacy aliases, document compatibility in help/test contracts; do not display redundant alternatives. The deliberate change to B from results is navigational only and must be tested.
- Content first, useful options last. Persistent application identity (existing shared green header when supported, plain text with NO_COLOR); no new ANSI literals or reliance on color. Target a single column at 60 columns and ordinary 80/120-column terminal widths. **An 80×24 terminal must show the entire routine results screen, including the input prompt, without scrolling.** Count actual wrapped display rows, not logical lines, including header, status, items, commands, and prompt. Use a compact one-line item where it fits (application, action, reported count), with indented continuation only when needed. Limit visible items to five and reduce page capacity when necessary. Preserve full validated class identity and labels; never clip or invent names. Use existing bounded output and terminal handling; no invented class display metadata or new Core dependencies. A deterministic viewport budget uses actual available width/height (including a conservative margin for the prompt), a documented 80×24 fallback, and worst-case applicable navigation overhead for that observation/filter. Compute capacity before rendering; keep it stable for a displayed generation and invalidate selection tokens on reflow/resize before accepting a new menu choice. An input must resolve against the exact numbered view actually displayed, never against newly reflowed positions. When even one wrapped item plus essential status/controls cannot fit a very small terminal, permit bounded natural scrolling rather than omit context, statuses or commands. For longer class/filter/detail lists, paginate or provide bounded continuation as needed. Do not reduce safety or suppress warnings to fit.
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

M. Teacher Home
Q. Quit

Selection:
```

If class metadata is unverified, add “Some classes are unavailable because their school year could not be confirmed. Review their class setup in PDS Core.” Do not list excluded IDs. No active year: “Open a workspace and school year in PDS Core before checking classroom work.” No verified classes: “No classes are available for this school year. Review class setup in PDS Core.” Offer M and Q with an explicit pause; do not immediately erase the reason. No provider discovery on entry.

### B. Choose applications

```text
Paper Data Suite
Attention Needed — Choose applications
lab_class_1 | 2026-2027

Which applications would you like to check?

1. ScoreForm — answer-sheet assessments
2. Quillan — written work and feedback
3. Concord — group activities
4. Assessment, writing and group work
   (ScoreForm, Quillan and Concord)
5. Meridian — grades and reporting
6. Portia — student support
7. All five classroom applications

Vitrine is not yet supported in Attention Needed.

B. Back to classes
M. Teacher Home
Q. Quit

Selection:
```

Choice 4 remains the original three-application shortcut; no new selection mechanism. No provider is called until E. B returns from application selection to class selection; Enter is a safe back/cancel alias. M always returns to Teacher Home. B on results returns to class selection, as does the compatible S alias.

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
M. Teacher Home
Q. Quit

Selection:
```

During the check: “Checking classroom work in the selected applications...” (no simulated progress, no invented percentage or duration). Refresh uses this same confirmation, with “Check again?” and the actual previously selected applications. Canceling refresh retains existing view, filter, page and timestamp; never starts a read. Canceling the initial confirmation returns to application selection, not a read or an accidental exit to Home.

### D. Empty result, all supported applications checked

```text
Paper Data Suite
Attention Needed
lab_class_2 | 2025-2026
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

No items reported for review.

All five classroom applications checked:
ScoreForm, Quillan, Concord, Meridian, Portia

Vitrine is not yet supported in Attention Needed.

R. Check again
D. Check details
:notes. Notes & Tasks
B. Choose another class or application
M. Teacher Home
Q. Quit

Selection:
```

This is the exact semantic replacement for the rejected screen. No “nothing needs your attention” blanket claim, no 5/6 partial coverage warning, no 0–0 page and no invalid item numbers. The five names in the check summary mean no items reported by those five at the time displayed.

### E. Populated result, all supported applications checked

```text
Paper Data Suite
Attention Needed — lab_class_1 | 2026-2027
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

Items to review (choose a number)
1. ScoreForm — Results to register as Academic Work (1 reported)
2. Quillan — Submissions to check for minimum requirements (3 reported)
3. Concord — Group plans to prepare (1 reported)
4. Meridian — Replacement reporting snapshot to select (1 reported)
5. Portia — Follow-ups due (1 reported)
Page 1 of 2
All five classroom applications checked.
Vitrine is not yet supported in Attention Needed.

N. Next page
F. Filter items
R. Check again
D. Check details
:notes. Notes & Tasks
B. Choose another class or application
M. Teacher Home
Q. Quit
Selection:
```

Preserve stable existing application and category ordering with up to five items per page. This specimen occupies 23 logical/display rows at width 80, including the prompt; its longest line is 71 characters. The accepted normal fixture has nine category rows, counts 1/3/1/1 and five Portia counts of one. Do not total these numbers. With five items on page 1, page 2 has the remaining four Portia categories; P appears only where a previous page exists, and N only where a later page exists. At smaller viewport budgets the same nine categories may occupy more pages. Keep the current item selection number associated with the exact displayed page/generation. A resize or filter change may require repagination without a new application check. No new reads from page/filter/detail/Check details. “Items to review” may include a category with count zero or no count, because the application explicitly reported a category; explain count literally.

### F. Partial, unavailable, unselected, and no matches

```text
Paper Data Suite
Attention Needed — lab_class_1 | 2026-2027
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

Some classroom work could not be checked. Results may be incomplete.
Items to review
1. ScoreForm — Results to register as Academic Work (1 reported)
2. Meridian — Replacement reporting snapshot to select (1 reported)
   Check incomplete
3 of 5 selected applications checked completely.
No items reported: Concord, Portia
Incomplete: Meridian
Could not check: Quillan
Vitrine is not yet supported in Attention Needed.

F. Filter items
R. Check again
D. Check details
:notes. Notes & Tasks
B. Choose another class or application
M. Teacher Home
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
Review the assignment review queue in Quillan.
This summary does not identify individual submissions.

O. Open Quillan
B. Back to results
M. Teacher Home
Q. Quit

Selection:
```

Use only fixed, release-reviewed guidance for exact category/action pairs. For unmatched guidance, “Review this item in [application].” Do not suggest a particular destination without evidence. No raw IDs, names or report text. O is offered only on a current, valid item with the existing launcher available. This remains an application entry, not deep navigation or automatic review. Selecting a number does not invoke owner actions.

### I. Application confirmation and direct return

```text
Paper Data Suite
Attention Needed — Open Quillan
lab_class_1 | 2026-2027

Open Quillan at its main menu?
Choose this class inside Quillan.

O. Confirm and open Quillan
B. Cancel
M. Teacher Home
Q. Quit

Selection:
```

O requests entry at the item-detail screen and explicitly confirms at this distinct confirmation screen. L remains an accepted legacy confirmation alias only here. A single O, Enter, B, M, Q, EOF or invalid input never launches the application. Keep the existing pre-confirmation, post-confirmation, immediate-before-launch scope and custody checks. Nothing is saved by this dashboard; any subsequent changes are made within the chosen application.

After the process returns, go directly to the stale overview (Screen J). Display “Returned from Quillan. Check again for updated results.” above the old items; R is immediately available. Do not insert an application-return pause or require B first. On failure display “Quillan did not open or return successfully. No review is confirmed. Check again before opening an application.” Preserve the message until the teacher leaves or obtains a fresh result. Do not claim the owner changed nothing. Mark stale and invalidate item selections before rendering any returned view, revalidate context, and discard if changed. Refresh still requires a separate explicit E confirmation; never evaluate on return, on R alone, or after cancellation.

### J. Stale result

```text
Paper Data Suite
Attention Needed — lab_class_1 | 2026-2027
Last checked: Dec 16, 2026, 5:54 PM (UTC-05:00)

Returned from Quillan.
These results may be out of date. Check again before opening an app.

Previously reported
Quillan — Submissions to check for minimum requirements (3 reported)
Quillan was checked.
Not checked: ScoreForm, Concord, Meridian, Portia
Vitrine is not yet supported in Attention Needed.

F. Filter items
R. Check again
D. Check details
:notes. Notes & Tasks
B. Choose another class or application
M. Teacher Home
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
   Open Meridian from Teacher Home to review the affected records.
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

Portia-only results show “Portia checked. Not checked: ScoreForm, Quillan, Concord, Meridian.” Six reported categories span two pages (5 + 1) when the viewport permits five items; smaller viewports may use more pages. Each shows “1 reported”. Recovery wording: “Interrupted operation needs recovery review”; detail directs to Portia Advanced Tools for review only if the existing guidance is qualified. No automatic repair or recovery operation. No fake seventh category. Other five labels remain available across both pages. N/P follows the relevant direction; detail shows O only under current authority.

The overview displays only :notes. Notes & Tasks, opening the existing Core-owned interface. T is an accepted, undisplayed legacy alias at that same qualified prompt; neither command is a different destination. Notes & Tasks covers the workspace, not just this class; explain this in help or on the Notes screen, not a redundant command. Keep the reserved :notes convention and no other prompt admission. A completed task does not clear application reports. B returns to identical observation, page, filter and timestamp without reevaluation; M/Q retain their existing behavior. If Core Notes unavailable, omit unlaunchable entries or explicitly indicate unavailable with a plain reason; do not advertise a command that cannot work without explanation. Do not rewrite the released Core Notes menu in #23. The actual task's native canonical readback is required in final acceptance.

## 4. Language policy: fixed status translation and category review

Status labels for implementation (one fixed table, no raw provider wording): fully checked with items = “Items reported”; fully checked empty = “No items reported”; incomplete = “Check incomplete”; unselected = “Not checked”; deferred = “Not supported in this dashboard”; qualification / callback / invalid / unavailable failure = “Could not check” in the overview plus distinct explanation in Check details. Changed context discards the result. Do not conflate unsupported with failed, incomplete with empty, or historical with current.

The full set of 72 released category labels is reviewed in Appendix A. The proposed wordings retain specific established domain terms where they matter: Academic Work, Focus Standard, Grade Item, Support Process, moderation, reporting snapshot. Avoid inventing units (“students,” “assignments,” or “papers”) unless the exact native category contract establishes that unit. Proposed wording is subject to source-semantic verification when implementing; do not rename canonical codes or change label admission rules. Generic fallback: “Work to review in this application.” Preserve “publication” and “manifest” when the exact workflow requires those distinctions; do not rename a required publication manifest a summary, or conflate a withdrawn publication with unpublished work. At implementation compare the displayed application menu names; prefer “Prepare the results sharing record” only if it still names the correct prerequisite and does not imply publication. The optional item detail explains specialized terms in ordinary language. A label alone never authorizes a route. If revised labels collide within a module, keep distinct source meanings or use a deterministic disambiguator in teacher words; do not make separate categories inaccessible. Guidance: revise the 26 reviewed action destinations to verb-led, plain directions, keeping the exact existing owner/category/action triple and documented menu names. Use “Review...” / “Open [actual named menu]...” instead of “Inspect state” or “owner review.” Retain “no automatic repair/creation” where consequential. Unknown or mismatched triples never acquire a specific route. No Core/owner domain changes.

## 5. Implementation scope and test gates

**One correction batch after design review.** Primary files: module_attention_dashboard_view.py (layout, labels, contextual menus, optional details), module_attention_teacher_workflow.py (selection/confirmation/fallback, empty/setup failure pause), module_attention_label_policy.py (literal wording only), module_attention_guidance.py (literal directions only), teacher_home.py (Attention-specific Notes hints). Inspect shared Notes helper for its existing convention; do not alter unrelated prompt admission. Preserve old CLI/legacy preview contracts as required; if the injected legacy display is reachable as a normal teacher fallback, replace diagnostic copy with safe plain-language fallback, not a different interpretation of provider results. Keep canonical data, class/year selection rules, custody, native providers, and write/launch authority unchanged. B/M navigation and the post-launch return are intentional UI-only flow changes. A narrow change to dashboard_page/move_dashboard_page/filter_dashboard and related immutable view state is permitted to support bounded viewport-aware pagination; keep the five-item maximum, 32-category bound, exact selection-token validation and read-only view transitions. Do not change the admitted observation or native request. No new application API.

| Gate | Acceptance evidence |
| --- | --- |
| U01 | Approved plain-text specimens above, including empty/all, positive, single, partial positive/empty, failure, stale, filter-no-match, recovery and details. |
| U02 | Snapshot and parser tests of all displayed commands: one per line; only relevant options; B/M/Q meanings on all screens, S/T/L compatibility at original safe boundaries, O twice for explicit launch consent, no implicit read on return, no duplicate visible Notes entry, no newly undisclosed consent or Notes interception. |
| U03 | Actual display row/column budget at 80×24 (ordinary positive, empty, mixed/failed, stale and filtered results including all applicable commands); 60×24 and 120×40, resize and long 64-character class IDs/labels, NO_COLOR and supported terminal color, bounded reflow or explicitly unavoidable scrolling on tiny terminals, no clipping, no lost warnings or controls. Measure wrapped rows including prompt; use exact displayed selection snapshot. |
| U04 | Label/guidance audit against exact released source meanings, all 72 codes and 26 guidance groups, unknown canaries, no raw private strings, duplicate labels or lost categories. |
| U05 | Zero/None count, no-match, 32-row bound, six Portia categories over five-item and smaller capacities, no invalid page/number; deterministic page, resize and filter transitions, unchanged timestamp and no callback replay. |
| U06 | Selected/unchecked/failed/incomplete/deferred separated; stale, refresh cancellation/failure and changed context cannot authorize handoff; direct return to stale overview, R then explicit E, no extra return prompt or callback; read-only details. |
| U07 | All existing #23 and #21 safety, custody, Core class-year, privacy, Notes, return and CLI invariants; update text assertions deliberately, not erase safety tests. Ruff, strict mypy, full local regression with explained skips. |
| U08 | One new exact candidate wheel after source PASS; minimal coordinated Lab admission reusing verified baselines/guards/companion wheels, no production access, no repeated successful fixture generation. New UI evidence from both native devices. Complete all five real application handoffs (verify expected MRU and actual entry/return), prior year, Portia recovery, My Tasks exact readback, no unrelated writes. |
| U09 | Maintainer approves teacher-facing usability (not just mechanical PASS) before G03/T17/G06 disposition. No promotion, normal install, standard CI or merge before applicable gates and approval. |

Do not repeat old UI merely to satisfy a test matrix. Preserve previous evidence with exact predecessor identity. New candidate has its own source/wheel/installed evidence. A single bounded operator round per device after representative source-generated transcripts are reviewed. If a failure occurs, preserve successful evidence and only rerun affected witnesses when rigorously equivalent. No real data, no changed owner pins, no hosted heavy CI. The approved design is the implementation contract. Source changes are now on the development candidate; the prior runtime remains held until new qualification.

## 6. Independent review disposition

Gemini's review identified duplicate Notes controls, inconsistent B/M destinations, unnecessary launch/return steps, and physical terminal overflow. All are addressed in the revised design. The decision to display only the reserved :notes command (retain T as an alias) preserves the maintainer's one-command-per-line rule. B returns to selection from results, M is consistently Home, and the original S remains accepted. The same O key is used across two distinct, explicit launch decisions; L remains compatible. Return goes directly to stale results with R available, never to an implicit refresh. App-selection option 4 now explains its domain grouping. Check details offers a safe next step for incomplete application checks; it does not launch or repair. Specialized vocabulary remains precise pending comparison with actual released menu labels. No categorical semantic change to publication/manifest states. These are design decisions for review; not implemented or tested in the installed application.

The populated example is 23 rows at width 80 (longest line 71 characters). This is a static specimen check, not actual terminal qualification. For a filtered middle page with both P/N and C, reserve those rows in the viewport budget; reduce page capacity if needed. Partial and stale warnings take priority over the number of visible items. A screen may never drop a necessary warning or command to meet a line count. Test 80×24 through the actual plain renderer, including long validated labels and the input prompt; when fixed essential content alone exceeds a particularly small viewport, document the unavoidable bounded scroll behavior.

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


## 7. Implementation disposition

The approved correction uses a separate fixed teacher vocabulary over admitted labels and guidance; the release-reviewed admission tables remain unchanged. The literal wording review preserves answer-sheet attempts, publication manifests, withdrawn publications, native mapping, accepted planning reviews, and broad recovery scopes. One visible `:notes` entry is preferred; if the existing Core parser is unavailable but the admitted menu works, show `T. Notes & Tasks` as the single safe fallback. The legacy injected preview adapter is retained for compatibility; normal dashboard failure uses plain language. The actual source screen generator is `tests/test_issue23_teacher_ux.py::test_emit_source_generated_screen_specimens`; the viewport, resize, privacy, and direct-navigation tests are separate witnesses. No new wheel, native admission, or production access is authorized by this source checkpoint.
