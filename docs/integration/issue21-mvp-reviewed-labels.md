# Suite #21 — Source-reviewed attention category labels

**Decision (2026-11-30):** Return a useful teacher-facing Attention Needed MVP rather than another generic middleware component. The literal label table is in [`module_attention_label_policy.py`](../../paper_data_suite/module_attention_label_policy.py), and has no effects beyond rendering.

## Exact published source basis

| Owner | Fixed public codes reviewed | Source verified |
| --- | ---: | --- |
| ScoreForm 0.13.0 | 8 | [attention_model.py](https://github.com/Paper-Data-Suite/pds-scoreform/blob/v0.13.0/scoreform/attention_model.py), [scan classification](https://github.com/Paper-Data-Suite/pds-scoreform/blob/v0.13.0/scoreform/attention_scan.py), [Share Results classification](https://github.com/Paper-Data-Suite/pds-scoreform/blob/v0.13.0/scoreform/attention_share_results.py) |
| Quillan 0.10.6 | 17 | [attention_provider.py](https://github.com/Paper-Data-Suite/pds-quillan/blob/v0.10.6/quillan/attention_provider.py) |
| Concord 0.3.4 | 20 | [attention_provider.py](https://github.com/Paper-Data-Suite/pds-concord/blob/v0.3.4/concord/attention_provider.py) and [activity_attention.py](https://github.com/Paper-Data-Suite/pds-concord/blob/v0.3.4/concord/workflows/activity_attention.py) |

All **45 pairs** were reviewed as stable, literal (module ID, category code) pairs in these exact released source versions. Suite-authored labels describe a **workflow state**, not a student, assignment title, class name, private work reference, academic outcome, urgency, or action permission. No producer-provided label string is copied at runtime, even where it matches the table. **New or unknown codes always show `Module attention item`**, regardless of their apparent English meaning.

The display shows only owner-supplied bounded **category counts**, which can count attempts, assignments, returned evidence artifacts, plans, packets, review states, etc. **They are not distinct student counts and are never added across categories or modules.** In particular, the physical 2026-11-30 `english_11_pd6` pilot found ScoreForm's incomplete owner count **3**, Quillan's incomplete report with no confirmed items, and three fully evaluated Concord categories each count **6**. Those report counts cannot identify which exact categories they represent until this code is physically run on that class; assigning exact labels from counts alone would be speculation.

The label table is deliberately limited to information already encoded in these exact source definitions; it does not permit automatic owner action execution, traversal of underlying records, or showing student names. **E3B still requires explicit teacher consent, exact selected Core scope and installed official source custody**. Partial provider results can display confirmed positive items, but are still labeled **INCOMPLETE**, counted as **unknown** for coverage, and cannot imply an all-clear.

## Acceptance and future changes

[`test_issue21_slice_mvp_reviewed_labels.py`](../../tests/test_issue21_slice_mvp_reviewed_labels.py) asserts the exact released catalog of 45 codes, meaningful fixed label selection, cross-owner mismatches, unknown/private-code fallback, a real six-row renderer, and refusal of forged foreign labels. Existing #20 projection and privacy suites continue to test suppression of raw provider labels, actions, class/work identity and notice text. No source-specific records, real student names or private category strings should be added to release documentation or issue comments.

On release upgrades, revisit the corresponding owner source file and make a deliberate new reviewed code/wording decision; **do not dynamically import a provider's label table**. A mismatch in a new owner version should remain generic until approved rather than guessing or silently adding categories.

**Next physical user check:** pull the accepted Suite #21 branch, use the existing separately installed opt-in pilot in the same authorized backed-up workspace, select the class and all three owners, and verify that ScoreForm and Concord display **meaningful labels** while Quillan remains explicitly **incomplete/unknown** if it still has no confirmed items. The physical screen-clear probe already passed separately. No additional sandbox or installation architecture is a prerequisite to this MVP.
