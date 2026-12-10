# Suite teacher-experience v0.2 — public contract and dependency matrix

**Source observations, 2026-11-06:** Suite `main` `eeffc74ec2c20152c3d6cf8c46b1ad6d640a654a`; Core `main` `a0d5e1a50580bbe025f0cad23c7e8524203a52ec`. Revalidate at adoption. These are **source references**, not installed-wheel digests or qualification evidence.

**Critical release distinction:** Core #236/#237 are merged, but **latest published Core v0.6.6 predates `pds_core.teacher_experience`, `teacher_ui`, and `teacher_commands`**. These exact public symbols exist on Core source `main`; their first published, installed qualifying Core version is **NOT YET QUALIFIED**. Suite #49's manual-wheel launcher and doctor/setup were merged with PR #55, with CI acceptance, but that does not certify the new Core UI symbols. Historical Suite manifest pins remain immutable evidence, not current-version gates.

## One authoritative dependency matrix

| Teacher operation | Owner and exact public contract | Current source versus installed evidence | Safe absent / failed behavior | Owning follow-up |
| --- | --- | --- | --- | --- |
| Green header, screen title, validated optional context | Core `pds_core.teacher_ui.TeacherScreenHeader`, `render_teacher_header`, `print_teacher_header`; token `terminal.header.v1` | Core #237 **source implemented**; installed D2 **NOT YET QUALIFIED** | If pre-contract, preserve legible plain/default output; broken claimed API = explicit incompatibility; no arbitrary ANSI or student display context | [Suite #52](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/52) |
| Prompt-scoped `:notes` recognition | Core `pds_core.teacher_commands.PromptKind`, `SharedTeacherCommand`, `parse_shared_teacher_command`; token `terminal.notes_command.v1` | Core #237 source only; not a Notes service; D2 **NOT YET QUALIFIED** | Only exact interactive opted-in `MENU_CHOICE`, not data, confirmation, pause or unattended CLI; retain Quillan `N/W`, existing `B/M/Q`, local `H` | [Core #240](https://github.com/Paper-Data-Suite/pds-core/issues/240), [Suite #54](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/54), each producer |
| Back/main/quit, help and context | Existing Core `pds_core.menu_navigation.parse_navigation_choice`, `NavigationChoice`, `ReturnToMainMenu`, `QuitPDS`; future Core `pds_core.teacher_context` | Existing navigation available; new shared return/context contract **NOT YET QUALIFIED** | Preserve exception semantics and caller-owned return; invalidate stale workspace/class/work hints; no invented nested subprocess resume | [Suite #52](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/52), [#53](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/53) |
| Canonical workspace, year, class, roster, Standards and bulk roster import | Existing Core `pds_core.workspace`, `school_years`, `classes`, `rosters`, `standards`, `roster_imports`; Suite `workspace_setup`, `workspace_cli`, `classroom_setup_cli` | Core existing services; Suite #49 current-Core setup/doctor path; qualify exact installed combination separately | No Suite source of truth; no hidden workspace mutation; guarded canonical selection/currentness and teacher confirmation | [Suite #53](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/53) |
| Individual roster change and callable classroom menu | Planned `classroom.roster_edits.v1`, `classroom.menu.v1`, `pds_core.teacher_menus.run_workspace_classroom_menu` | [Core #241](https://github.com/Paper-Data-Suite/pds-core/issues/241)/[#242](https://github.com/Paper-Data-Suite/pds-core/issues/242) open; **NOT YET QUALIFIED** | Clearly unavailable; retain Core's existing standalone supported commands, not a duplicate Suite roster editor | [Suite #53](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/53) |
| Private Idea/Task/Reflection records and menu | Planned `notes.records.v1`, `notes.menu.v1`, `notes.cli.v1`, `pds_core.teacher_menus.run_notes_tasks_menu` | [Core #238](https://github.com/Paper-Data-Suite/pds-core/issues/238)–[#240](https://github.com/Paper-Data-Suite/pds-core/issues/240) open; **NOT YET QUALIFIED** | No fake Note/editor/record, student association, or dispatch merely from the parser token | [Suite #54](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/54) |
| Private Notes backup/transfer/recovery | Planned Core `notes.portability.v1` | [Core #243](https://github.com/Paper-Data-Suite/pds-core/issues/243) open; **NOT YET QUALIFIED** | Disclose that regular Suite workspace backup **excludes** private OS-user Notes storage; no invented portability guarantee | [Suite #54](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/54) |
| Approved installed module list and foreground launch | Suite `evergreen_local_registry.APPROVED_COMPONENTS`, `evergreen_local_application_inventory.collect_local_launch_inventory`, `cli._run_modules`, `cli._run_launch`, `application_launching` | Suite #49 / merged PR #55; current-source local metadata assessment, with dedicated installed/manual-wheel evidence; exact released artifacts separately identified | Missing/incompatible module does not disable healthy peers; local compatibility **is not official wheel provenance** or cross-module integration qualification; Core is not an application `pds launch` target | [Suite #52](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/52) |
| Producer readiness and attention | Core `pds_core.module_operations` v1, installed entry-point family `paper_data_suite.module_operations`, typed request/profile/readiness/attention reports | Core v1 exists; six producers declare entry points in `main`; installed callbacks and capability mix **NOT QUALIFIED HERE** | Provider missing, incompatible, failed, unavailable and successfully empty attention are distinct; never expose private producer data or execute inert owner-action references | [Suite #16](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/16), [#20](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/20)–[#23](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/23) |
| Mixed returned paper intake and routing | Core PDS2 retain-first custody and published routing contract; module-owned interpretation, evidence and results | Existing Core PDS2 interfaces; exact mixed installed composition **NOT QUALIFIED HERE** | Read-only preview first; no invented authorship, grades, scoring, behavior/support fact, or cross-repo atomicity | [Suite #17](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/17)–[#19](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/19) |
| Recent application, safe continuation and diagnostics | Suite `settings`, `settings_cli`, `evergreen_local_doctor`, `cli` plus **separate** module-specific public continuation contracts, if any | Suite top-level recent-component state and `pds doctor` exist; nested work-item continuity unqualified | Do not store student identifiers/Notes/scans; stale/deleted/unsupported nested work falls back to approved module entry, not a fabricated deep link | [Suite #24](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/24), [#25](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/25) |

## Producer metadata-only entry point census

All six producer repositories' current `pyproject.toml` declare the **same** `paper_data_suite.module_operations` family. A declaration does not certify a usable installed provider, supported readiness/attention callbacks, trust/provenance, or any owner action. Runtime assessment belongs to [Suite #16](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/16).

| Component | Declared name and public target |
| --- | --- |
| ScoreForm | `scoreform = scoreform.pds_operations:get_module_operations_profile` |
| Quillan | `quillan = quillan.pds_operations:get_module_operations_profile` |
| Concord | `concord = concord.pds_operations:get_module_operations_profile` |
| Meridian | `meridian = meridian.pds_operations:get_module_operations_profile` |
| Vitrine | `vitrine = vitrine.pds_operations:get_module_operations_profile` |
| Portia | `portia = portia.pds_operations:get_module_operations_profile` |

## Qualification / follow-up

- D0: [Suite design v0.2](../design/teacher-experience-design-specification.md) and [Core teacher contract v1](https://github.com/Paper-Data-Suite/pds-core/blob/main/docs/teacher_experience_contract_v1.md) specify shapes and ownership, not installed behavior.
- D1: Core #237 source implements only the header and pure command recognizer; [adoption note](teacher-experience-adoption.md) and `tests/test_issue51_teacher_experience_contracts.py` assert safe negative states and public shapes.
- D2: Actual *published* Core wheel containing those #237 symbols is **pending**. The installed-Core tests skip when the installed historical Core wheel lacks them; do not call skips a passed D2 gate.
- D3: Exact installed Suite teacher home and producer menu/collision adoption remain **pending #52/#54 and owner acceptance**.
- D4: Mixed-wheel and physical/synthetic teacher-journey acceptance remain **pending #27/#28**.

Do not substitute source SHA for an installed distribution hash. Keep #49 local-launch eligibility, Core provider readiness, authenticated release identity, and exact cross-module qualification independent. If a feature's public capability is missing, show its actual unavailable state and continue with qualified independent workflows.

### Suite #16 — provider discovery/diagnosis evidence after Slice 3

The [module-operations provider qualification record](module-operations-provider-qualification.md) is the authoritative #16 companion to this matrix. Suite provides `collect_module_operations_metadata()` (Core metadata-only discovery, six approved rows, no imports) and the **separately explicit** `collect_module_operations_profile_diagnosis(metadata_inventory=...)` (Core profile validation; possible installed code execution). Neither returns operational evaluation results or confers launcher/provenance privileges. The bounded [exact official wheel witness](../../scripts/issue16_official_wheel_acceptance.py) uses a dated GitHub-release SHA-256 manifest and requires a **real explicit wheelhouse run** before claiming installed acceptance; static/synthetic test results are not release qualification. Continue to mark readiness, attention, and owner-action execution **NOT QUALIFIED** until the owning #20–#23 integrations pass. Suite #52 must consume metadata-only availability by default.

### Suite #52 — teacher-home D1 source journey and two-track Core evidence (2026-11-07)

[Suite #52 source acceptance and handoff](issue52-teacher-home-source-acceptance.md) records the real interactive-home controller, exact six-app menu and guarded foreground delegation from feature branch `52-interactive-teacher-home` (Slice 3 parent `6d4b19f0104794a65ed0bebae4bf49534192eca5`). Slice 4's Windows test and synthetic journey evidence qualify only the **source-level teacher-home consumer**; the fixture launches no real producer, provider callback or record store. The accepted #49 launcher remains the launch authority.

The teacher's completed Slice 3 Windows witness verified Core source `a0d5e1a50580bbe025f0cad23c7e8524203a52ec` as a **developer-only build** with wheel SHA-256 `62a62f4f3da06e6926832ec22d2b071449f5424aa58566ee1f1ca32120bef2ef`, exercised `terminal.header.v1` and pure `terminal.notes_command.v1`, and **separately** verified the official published Core v0.6.6 wheel SHA-256 `d6d21e426092b0329bcfd69b6fbee44c345edc46794a914d847d5ea73a2b7301` for pre-contract plain-text fallback. **The official Core v1 header wheel D2/D3 acceptance is still NOT YET QUALIFIED.** Source evidence and a 0.6.6 version string are not publisher provenance; the existing matrix's installed-artifact qualification limits remain in force.

Handoff is capability-gated: #53 owns `classroom.menu.v1`; #54 owns real `notes.records.v1`/`notes.menu.v1`; #17–#23 own paper intake and evaluated attention; #24 owns deeper recent work; #25/#26 own extended diagnostic behavior. None of these is implemented by #52's disabled menu labels. Real supported interactive-console/ANSI behavior and the official newer-Core wheel gate remain pending, and the #52 merge/deferral decision must state that explicitly.

### Suite #20 — attention projection/renderer source handoff and D2 gate (2026-11-21)

The first three #20 slices establish a **source-level, pure** Suite attention
consumer with no automatic producer execution. The approved six-owner
`paper_data_suite.module_attention_projection.project_module_attention` view
consumes explicitly supplied #16 metadata/profile observations and Core v1
`ModuleOperationsInvocationResult`, checking owner/class boundaries and
keeping unavailable, failed, unevaluated, evaluated-empty and reported-item
states separate. `module_attention_rendering.filter_attention_projection`
and `format_attention_display` provide bounded exact filters, stable order,
privacy-safe generic labels, incomplete-coverage disclosure and inert actions.
`module_attention_label_policy` contains **no** producer category approvals
until #21/#22 qualify them from exact installed source and privacy review.

Source status: **Slices A–C committed** on the #20 development branch, with
Ruff, strict mypy and their focused regressions qualified on Windows; not
merged and not a published new Suite wheel. [Slice D evidence and consumer
handoff](issue20-attention-installed-handoff.md) adds a separately executable
clean installed Core **v0.6.6** + newly built Suite **0.1.0** synthetic contract
smoke. Actual installed outcome remains **PENDING until run and recorded**.
No real ScoreForm, Quillan, Concord, Meridian, Vitrine or Portia attention
callback evaluation is qualified by #20; those are **#21/#22**. Interactive
Attention Needed, live owner actions and Notes separation require **#23**;
physical/classroom release acceptance remains **#27/#28**. This note updates
the older #16/#52 source observations without changing their historical
published-release evidence or asserting a consolidated Core Notes/UI release.

### Suite #21 — Slice A tagged-provider audit and per-owner admission block (2026-11-21)

[Slice A release/category/authority audit](issue21-slice-a-released-attention-audit.md) inventories the exact **8 ScoreForm v0.13.0**, **17 Quillan v0.10.6**, and **20 Concord v0.3.4** published attention codes, literal source labels, inert action IDs and count/scope semantics. This is source/release-metadata evidence, **not downloaded-wheel, publisher-signing, installed callback, label-privacy or teacher dashboard qualification**. The #20 label allowlist remains empty; generic labels and six-owner unevaluated states remain unchanged.

A public Core v0.6.6 contract gap blocks safe targeted evaluation: `inspect_core_provider_entry_points` is metadata-only, while `diagnose_core_providers(provider_kind="module_operations")` loads **all** candidates rather than only the explicitly admitted named owner. Suite will not invoke this broad diagnostic or introduce a parallel/private loader. Targeted Core-owned candidate selection, separately checked installed provenance, explicit workspace authorization and real synthetic read-only provider callbacks remain **PENDING** in #21 Slices B–E. #49 launch and #52 home are unaffected; #22 and #23 are downstream, not silently activated.

### Suite #21 — Slice B0 explicit read-only scope preflight (2026-11-21)

[Slice B0 contract and focused synthetic gate](issue21-slice-b0-scope-preflight.md) adds `prepare_selected_attention_scope` with exact selected root/current Core root agreement, open school year, class existence, approved named owners and symlink/redirect refusals. It creates only an in-memory `ModuleOperationsRequest`, never a provider profile or attention result, and does not change startup, launch or Teacher Home. The caller's authorization, Core #249 targeted profile acquisition, SHA-qualified installed official producers and native read-only callbacks remain **PENDING**. Do not promote this preflight into a live evaluation or approved category label without the later release and privacy gates. Its source tests are committed but **not yet executed**.

### Suite #21 — Slice B1.0 offline ScoreForm release-evidence gate (2026-11-21)

[Slice B1.0 contract and focused synthetic tests](issue21-slice-b1-offline-scoreform.md) reuse Suite #16's exact Core 0.6.6 / ScoreForm 0.13.0 official wheel SHA-256 and metadata inspection, then require matching installed **metadata** for version and one exact ScoreForm operations entry-point. This is a deliberately invoked **script**, never a provider loader or ordinary startup/home path. Its strongest state is explicitly `metadata_consistent_not_admitted`: separate evidence of actual installed wheel bytes, provider profile validation, fresh user authorization, read-only callback behavior and the Core #249 new published API remain **PENDING**. Synthetic test source is committed; local B1 tests are **not yet executed**. B0 qualification passed 30 tests/Ruff/mypy with 3 Windows symlink skips.

### Suite #21 — C0/D0 offline Quillan and Concord release evidence (2026-11-21)

[Shared Core-plus-owner offline release inspector and new focused synthetic matrix](issue21-slice-c0d0-offline-producers.md) use the **same** #16 exact published-wheel hash/entry-point metadata contract for `quillan v0.10.6` and `pds-concord v0.3.4`, without a new Python provider loader. The B1 ScoreForm function/CLI remains preserved. The explicit C0/D0 CLI allows one named owner at a time and refuses unknown, foreign and duplicate candidates before provider import. Strongest result `metadata_consistent_not_admitted` is **not** installed wheel provenance or callback authority. **New C0/D0 source tests, Ruff and mypy pending local execution**; Core #249 blocks live attention invocation. B1.0 source gate qualified **55 passed, 4 Windows symlink skips, Ruff and mypy passed**.

### 2026-11-28 — Core v0.6.7 release now supersedes the historical development-only caveats

**Current release fact:** Official [Core v0.6.7](https://github.com/Paper-Data-Suite/pds-core/releases/tag/v0.6.7), source commit `0431ecb992898772f150dbda761c411f00a7ec21`, wheel SHA-256 `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd`, was published on 2026-11-28. It includes the seven `teacher_experience/1` capabilities, workspace-native Notes under `.pds/notes/v1/`, and Core #249's public exact-owner `diagnose_selected_core_provider`. Earlier entries in this matrix reporting that these public surfaces are not yet published describe **earlier point-in-time observations** only and must not be read as the current release state.

[Suite #21 E0 Core release adoption](issue21-slice-e0-core067-adoption.md) now explicitly pins **Core 0.6.7** with ScoreForm 0.13.0, Quillan 0.10.6 and Concord 0.3.4 for #21's dedicated offline inspector; it deliberately leaves the legacy #16 Core 0.6.6 release manifest unmodified. The new fixed SHA comes from published GitHub asset metadata; downloaded bytes, running-environment installed wheel provenance, callback authorization and read-only behavior, and explicit teacher category labels are **not yet accepted by Suite**. The former #249 **API availability blocker is resolved by release**; the downstream installed-admission/invocation gate remains.

### Suite #21 — E0 Windows acceptance and E1 installed profile candidate (2026-11-28)

Teacher E0 focused qualification passed **96 pytest, 4 Windows symlink skips and 1 expected XFAIL** (the active Suite environment still has `pds-core==0.6.6`); Ruff and mypy passed. The official Core 0.6.7 asset SHA-256 was independently verified on Windows. The XFAIL means the new public scoped API is **not yet installed into the live Suite interpreter**, not that Core #249 remains unpublished.

[E1 disposable selected-profile smoke](issue21-slice-e1-disposable-scoped-profiles.md) now supplies an explicit one-time test executable and synthetic refusal matrix. It requires official SHA-pinned Core 0.6.7 plus exact ScoreForm 0.13.0, Quillan 0.10.6 and Concord 0.3.4 wheels, copies/reverifies those artifacts in a scratch directory, installs offline into a temporary venv, and invokes **only** Core's selected zero-argument profile factories. No attention callbacks, teacher workspace reads, or startup hooks are present. E1 Windows source and physical installed smoke remain **PENDING**; even a passing E1 applies only to its disposable environment. Scope- and provenance-qualified real attention evaluation and privacy labels remain separate.

### Suite #21 — E1 accepted twice; E2A synthetic invocation candidate

The teacher qualified E1 **twice** on Windows at `d3832ce6`: **23 passed, Ruff passed, strict mypy passed**, exact four official wheel hashes accepted, and three independent public Core `diagnose_selected_core_provider` calls in the disposable environment returned `provider.valid` for ScoreForm, Quillan and Concord. **E1 accepted for installed profile factories only**; no attention callbacks were executed.

[E2A synthetic invocation tests](issue21-slice-e2a-synthetic-invocation.md) now exercise the existing B0 Core workspace/year/class/owner preflight and Core `invoke_module_attention` using in-memory synthetic callbacks, independently testing private failure isolation, six-owner partial coverage, inert action references and no writes for these synthetic callbacks. **E2A local source qualification pending.** This does not prove real released ScoreForm/Quillan/Concord attention behavior or authorize a live teacher workspace. Native E2B installed dependency-complete callback evaluation and post-invocation filesystem attestation remain future, explicit gates.

### Suite #21 E2B Windows accepted, E3A installed custody CI passed (2026-11-29)

Physical Windows E2B: **29 pytest passed, 1 expected synthetic symlink skip, Ruff and strict mypy passed**, official Core 0.6.7 + ScoreForm 0.13.0 + Quillan 0.10.6 + Concord 0.3.4 wheel hashes all **verified** and genuine released callbacks returned `module_operations.evaluated` for every owner with unchanged synthetic workspace snapshots. Combined with prior Linux native success, **E2B baseline accepted on both OSs** (not populated work nor real teacher workspace).

[E3A nonexecuting installed custody](issue21-slice-e3a-installed-custody.md) now compares exact actual installed Core+selected-owner package files to SHA-pinned release archives and rejects foreign executable files, invalid entry-point identity/duplicate names and unsafe payload paths. [CI 46276168716](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46276168716) passed **50 tests, Ruff, mypy across 6 files**, and real installed payload matches for ScoreForm, Quillan and Concord in a separate CI Python environment. This is **not proof of live Suite installed custody, user consent or an authorized callback**. The teacher's last-known Suite Core version is 0.6.6; retain it unchanged until an independently qualified migration. E3B explicit teacher-session, selected-owner invocation and privacy gate remains pending. No Teacher Home startup provider execution, owner action dispatch, Suite merge or release.

### Suite #21 E3B — explicit selected-owner source and genuine Linux native acceptance (2026-11-29)

[E3B exact-owner integration and Windows handoff](issue21-slice-e3b-explicit-evaluation.md) now combine **fresh Core B0** workspace/school-year/**required class** revalidation, independent E3A installed byte custody, Core #249 **selected** profile diagnosis and Core `invoke_module_attention` only after an explicit request flag (default false). An approved flag is **not** an actual authenticated teacher gesture/session receipt; therefore this library is intentionally unregistered in Teacher Home and CLI and **not** authorized for live teacher data. Each selected provider is independently evaluated, the current scope is rechecked before and after, missing or partial results remain unknown, and only the existing privacy-safe six-row #20 view is returned. Source-specific owner actions and readiness are never invoked.

[Fast CI 46277428884](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46277428884) **passed** 83 tests, Ruff and strict mypy in ten source files; [real native Ubuntu E3B 46277428860](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46277428860) **passed** with all four official release hashes, resolved dependencies, `pip check`, real Core selected invocations and all three released providers `evaluated` against synthetic work with unchanged before/after contents. The same run separately qualified the new **temporary virtual environment E3B runner** with `PDS21_E3B_DISPOSABLE selected_evaluated_synthetic` and all three owners evaluated. **Physical Windows E3B is pending**, and the live teacher Suite `.venv` remains on the last-known Core 0.6.6.

Next: Windows disposal acceptance, then E3C concrete session consent/worker confinement and populated-data review. No automatic startup, live dashboard, owner action dispatch, merge, or release.

### Suite #21 E3B Windows accepted and E3C1 consent preview source-qualified (2026-11-29)

E3B physical Windows owner result against `1827f37b`: **33 pytest passed, Ruff passed, mypy zero issues in four files**, disposable native official Core 0.6.7 + ScoreForm/Quillan/Concord callbacks all returned `evaluated`. E3B is now accepted on Windows and Linux for isolated **synthetic** exact-owner execution, not live workspace access or installed custody of the active interpreter.

[E3C1 consent-intent preview](issue21-slice-e3c1-session-consent.md) now implements a **one-use, 120-second challenge** bound to current Core workspace/year/class/selected owner set, with replay/expiration, wrong-code, concurrency and selected-context drift refusals; plus a bounded class/year/owner terminal preview. It remains **unregistered in Teacher Home**, produces no provider callback, no action token, and no authenticated identity claim. [Automated source CI 46278623931](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46278623931) passed **119 tests, Ruff and strict mypy across 14 source files** and actual E3A installed custody 3/3 in CI. E3C1 source gate accepted; no Windows source rerun needed to consider the synthetic contract qualified.

**E3C2 worker design decision:** never treat a Python venv or post-hoc SHA snapshots as OS-enforced read-only isolation. Plan a separate confined worker with a narrowly selected, purpose-built read-only source view, strict bounded message protocol, explicit teacher-session consent and cross-platform per-OS enforcement before any real teacher records are read. Source-specific labels and populated synthetic owner work still require separate review. No live Suite installation change, auto-startup attention, owner actions, merge or release.

### Suite #21 E3C2A — fixed synthetic worker protocol, cross-platform accepted (2026-11-29)

[E3C2A Windows worker design and receipt](issue21-slice-e3c2a-synthetic-worker.md) define a strict `pds21.synthetic-view.v1` fictional-only JSON protocol and separate clean subprocess with `-I -S -B`, sanitized environment, bounded accepted frames and conservative `synthetic_incomplete` for unknown input. No teacher workspace paths, student text, native providers, owner actions or authenticated consent pass through the protocol. The **live worker gate always refuses** with `live_confinement_unqualified`.

[Linux source CI 46280318968](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46280318968): **156 pytest passed**, Ruff clean and strict mypy clean in 18 files, plus E3A official installed-owner custody 3/3. [Windows x64 CI 46280318945](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46280318945): **37 passed**, Ruff/mypy clean, including a genuine synthetic subprocess invocation. **E3C2A protocol transport ACCEPTED** for these operating system CI hosts, not AppContainer or real student/teacher data.

**E3C2B decision:** test Windows AppContainer with explicit read-only snapshot ACL, resource-bound Job Object and actual denied file/network/out-of-scope access probes; Windows x64 Claw and native ARM64 Surface are separate physical acceptance targets. No bare Python venv, `-I`, hash snapshot or Job Object alone is a security boundary. Keep active Teacher Home attention, real workspace access and source-specific labels disabled until independently qualified. No merge/release.

### Suite #21 MVP product-first correction — Teacher Home option 10 (2026-11-29)

Owner explicitly directed that Suite #21 deliver a usable teacher feature rather than continue generalized security architecture detours. **AppContainer is deferred from the MVP critical path**; it is not claimed implemented or safe by a mere Python virtual environment. [Manual Attention Needed MVP](issue21-mvp-attention-teacher-home.md) now makes Teacher Home option **10** operational on demand: choose active Core class, ScoreForm/Quillan/Concord/All, confirm **E once**, and receive the existing private-label-safe six-row attention view. Invalid/cancelled inputs never invoke providers. Owner actions and automatic startup scans remain disabled. Trusted installed provider callback execution is still guarded by fresh B0 selection and exact E3A official Core/owner package custody.

[Source CI 46307694644](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46307694644): **212 tests passed**, Ruff/mypy green, installed official custody 3/3. [Native end-to-end Ubuntu workflow 46307829339](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46307829339): **PASS** — actual Teacher Home option 10 → synthetic class → all three released native callbacks → 3/6 privacy-safe view, no before/after synthetic workspace file change. [Windows pilot syntax CI 46307980518](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46307980518): **PASS** — PowerShell one-command disposable synthetic pilot parsed without execution; Windows x64 worker tests stayed green.

**Next physical step:** teacher runs [the committed Windows synthetic pilot script](../../scripts/issue21_mvp_synthetic_pilot.ps1) in a temporary separate environment and accepts/rejects the actual interactive workflow. The installed classroom Suite Core last observed as 0.6.6, so native on-host real class scanning will require a separately qualified migration to the published 0.6.7 contract. Do not auto-upgrade the active installation. No Suite merge/release yet.

### Suite #54 — workspace-native Notes adoption (development)

See [Notes & Tasks integration](issue54-notes-tasks.md). Core 0.6.7 implements `notes.records.v1`, `notes.menu.v1`, `notes.cli.v1` and `terminal.notes_command.v1`; #53's classroom integration is merged. Suite #54 option 8 requires local compatibility and the two Notes service/menu capabilities; the four audited menu-choice shortcuts additionally require the public parser. Notes uses the selected workspace tree and is included in whole-workspace backups, superseding the historical OS-user portability design. Source Batch A passed on the Claw (160 tests, released Core admission 3/3). Batch B and installed lifecycle/backup/conflict acceptance remain pending; producer adoption is independent.

### Suite #24 — recent navigation and continuation disposition

See [the #24 release-contract audit](issue24-recent-applications.md). #63 qualified
schema-v1 recent IDs and genuine installed reopening on x64 and ARM64. The
six reviewed release surfaces do not establish a qualified Suite-facing
work-specific handoff. Keep application history separate from owner-local
context and inert operations action references; defer work-specific continuation.
#24 targets fresh recent history/availability, safe selection and readable
failure recovery without extending settings or creating a second launch path.
Installed #24 qualification is pending.
