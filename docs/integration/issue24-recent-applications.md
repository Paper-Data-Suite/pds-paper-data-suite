# Issue #24 — Recent Applications contract and gap audit

Baseline: Suite `5f4913aea1cf7706528ade1519a85eb06b02e174`, tree `4dd1a44efea494202c63cddda0bf294a52f1d4ad`.
Core release reference: 0.6.7; owner release references are the #63 installed
acceptance composition. This is a tag-source/documentation audit, not fresh
installed capability execution. The exact #63 receipts (issue #63/PR #69) pin
the official wheel hashes; no production dependency or manifest change.

## Released owner surfaces

| Owner / tag | Reviewed public documentation and entry boundary | Existing local continuation | Suite-facing work handoff |
| --- | --- | --- | --- |
| ScoreForm v0.13.0 | [CLI contract](https://github.com/Paper-Data-Suite/pds-scoreform/blob/v0.13.0/docs/cli_contract.md), [CLI](https://github.com/Paper-Data-Suite/pds-scoreform/blob/v0.13.0/scoreform/cli.py) | Assignment Context is process-local, max five; new process empty; explicit direct commands independent | Not established; injecting an internal menu session is not an advertised external handoff |
| Quillan v0.10.6 | [CLI](https://github.com/Paper-Data-Suite/pds-quillan/blob/v0.10.6/docs/cli_contract.md), [session context](https://github.com/Paper-Data-Suite/pds-quillan/blob/v0.10.6/docs/teacher_session_context.md), [Continue Review](https://github.com/Paper-Data-Suite/pds-quillan/blob/v0.10.6/docs/review_continuation.md), [parser](https://github.com/Paper-Data-Suite/pds-quillan/blob/v0.10.6/quillan/cli_app/parser.py) | Process-local class/assignment; selected-student Continue Review is owner-local, no direct continue-review command | Not established; no Suite contract for recent assignment/student handoff |
| Concord v0.3.4 | [CLI/menu contract](https://github.com/Paper-Data-Suite/pds-concord/blob/v0.3.4/docs/cli-contract.md), [parser](https://github.com/Paper-Data-Suite/pds-concord/blob/v0.3.4/concord/cli_app/parser.py) | Opened Activity Plan/Continue setup; packet instantiate-resume reconciles an exact generation | Not established; packet recovery is an explicit domain operation, not session reopen |
| Meridian v0.4.3 | [navigation guide](https://github.com/Paper-Data-Suite/pds-meridian/blob/v0.4.3/docs/teacher-navigation-guide-issue123.md) (guide itself labels candidate evidence), [CLI](https://github.com/Paper-Data-Suite/pds-meridian/blob/v0.4.3/meridian/cli.py), [verified continuation](https://github.com/Paper-Data-Suite/pds-meridian/blob/v0.4.3/meridian/menu_teacher_verified_continuation.py) | Owner-held verified class preference/hint, internal evidence/Standards continuation and interrupted-save review | Not established; menu parser supplies no work handoff, internal verified continuation depends on exact fresh authority |
| Vitrine v0.3.0 | [README](https://github.com/Paper-Data-Suite/pds-vitrine/blob/v0.3.0/README.md), [interface workflows](https://github.com/Paper-Data-Suite/pds-vitrine/blob/v0.3.0/docs/development/interface-workflows.md), [CLI](https://github.com/Paper-Data-Suite/pds-vitrine/blob/v0.3.0/vitrine/cli.py) | Interactive Portfolio selection; direct noninteractive exact record operations | Not established; exact direct operations are not recent-work entry |
| Portia v0.2.0 | [task menu](https://github.com/Paper-Data-Suite/pds-portia/blob/v0.2.0/docs/task-oriented-teacher-menu.md), [CLI](https://github.com/Paper-Data-Suite/pds-portia/blob/v0.2.0/portia/cli.py) | Process-local Event/Support Process context; workspace change clears it | Not established; menu/status/help/version only, support-process continuation is a domain lifecycle concept |

All six reviewed tag trees were nontruncated. Reviewed console menu entry
surfaces accept ordinary menu launch, not an owner-issued recent-work
reference. Other exact-ID CLI operations and internal dependency-injection
hooks are not evidence of an advertised, authorized Suite handoff.

The [Core v0.6.7 operations contract](https://github.com/Paper-Data-Suite/pds-core/blob/v0.6.7/docs/module_operations.md)
is read-only readiness/attention; its owner action reference is explicitly
inert. The six released `pds_operations.py` profiles supply readiness/attention,
not continuation. Core context reference types describe context and do not
provide an owner dispatcher.

**C05 disposition:** no work-specific Suite Continue capability is established
on this reviewed composition. Explicitly defer such handoffs; C06 conditional
cases are not applicable, not executed passes. A future owner may expose a
separately qualified public contract. Do not create producer tickets merely
because a capability is absent. No schema or launcher changes needed.

## Existing acceptance and actual gaps

#63 exact baseline: 184 focused passes, 6,084 full local passes, 63 existing
skips, strict mypy 243 files; 20/20 installed cases on Claw and Surface with
official Meridian 0.4.3 and Quillan; 21/21 PR and 19/19 post-merge checks.
These are historical evidence for the unchanged registry, settings persistence,
launch authority, clear/reset and privacy boundaries. The #24 changed
Recent-screen interaction requires new focused and installed evidence.

| Gap at baseline | B correction |
| --- | --- |
| Home inventory snapshot can be old on option 11 entry | Fresh metadata-only inventory and real history on entry |
| No explicit refresh; old unavailable row refuses even if now repaired | R refresh, fresh observation before selection |
| Row numbering can be stale if another process changes history | Bind the displayed ID; if the order or membership changes, refuse and request a new choice |
| Empty/unreadable share the same empty message | Separate normal empty and bounded read-error presentations; no implicit rewrite |
| Unavailable feedback disappears on Home redraw | Keep Recent open with bounded reason and next step, preserve unrelated rows |
| Failed child result immediately clears on return | Pause only after a failed Recent launch, using existing result-pause navigation; no shortcut interception |

No changes to ordinary Home launch sequence, CLI persistence, workspace
resolution, provider admission, schema, Core/module code or release policy.
The existing CLI remains the final action-time launch authority; the extra
metadata refresh is not a new authorization decision.

## Scope freeze and qualification

A/B source: review above, targeted screen change and focused real-file tests.
C: qualify changed installed interaction with the existing #63 pinned composition
where applicable. Record actual new cases separately from reused historical
evidence. No physical-console claim, production action, or intermediate release.

### A/B regression correction

Initial focused run at `2d0f4387bd2d04009e922d28c3b66d85ac6e0113`: Ruff and mypy passed; 193 tests passed,
5 existing platform skips, 2 failures. Both failures originate from the same
#52 synthetic witness expecting exactly one history read. #24 deliberately
rechecks the history at selection, so the witness now requires exactly two
read-only observations (entry and selection). Its two launch calls, owner
routing, explicit doctor/help gates, no Notes writes, zero actual producer
launches, privacy and historical source-only evidence classification remain
unchanged. The test additionally checks the emitted recent-read count.
No production implementation change. Corrected candidate retest pending.

### Batch C installed qualification

A/B-R1 passed at `e7899dd8611d059b8f3f2513594519d496cd127d`: 195 focused passes, five existing
platform skips, zero failures, Ruff and mypy (two files), clean checkout.

Run `python -m scripts.issue24_installed_acceptance --architecture win-amd64
--output <new-directory>` (or native `win-arm64`). The runner reuses #63's
disposable exact-source build, verified official owner wheels, native interpreter
checks and receipt validation. Its ten inherited cases run in the same venv
as six new navigation cases: distinct empty/unreadable state, actual launcher
repair and refresh/reopen, stale launcher refusal preserving other rows, changed
history with deliberate new selection, genuine CLI refusal after Home's recheck
with acknowledged result pause, and metadata-only refresh without owner imports.
Only the disposable Meridian launcher is temporarily renamed and restored,
with its bytes verified. History is established by actual installed launches;
the source-only race injection uses scripted terminal inputs. No physical
console, production installation, or academic record mutation is claimed.
Conditional work-specific cases remain N/A. Execution pending.
