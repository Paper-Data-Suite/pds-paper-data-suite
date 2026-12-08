# Issue #54 — Suite workspace-native Notes & Tasks

Status: development candidate; source and installed qualification are separate.
Core v0.6.7 is the released authority (see Core #244). Suite does not copy or
index Notes, launch a Core subprocess, or create a new workspace.

## Teacher entry and exact shortcut allowlist

Teacher Home option 8 is available when the installed local compatibility and
the public Core `notes.records.v1` and `notes.menu.v1` contract pass.
The shortcut additionally requires `terminal.notes_command.v1` and its
usable public parser. Availability is local interface readiness, not provenance
or authorization to use a particular workspace. Recheck at action time.

Only these Suite-owned interactive menu-choice prompts opt in:
- Teacher Home
- Teacher Home Help
- Recent Applications selection
- Help & Diagnostics selection

The pure Core parser receives the original input with MENU_CHOICE, interactive
status and explicit allow_notes. Exact case-insensitive trimmed :notes is the
only shared command. No interception in data entry, free text, confirmation,
result pauses, returned-paper or attention workflows, redirected CLI, Core
menus, or producer-owned subprocesses. No shell :notes command.

B reconstructs the caller; Recent Applications rereads inventory and history.
M goes Home, Q quits. Confirmed Core writes survive navigation. A significant
receipt stays visible without a second screen clear; acknowledgement respects
the receipt destination, or the teacher can explicitly choose M/Q. A malformed
or interrupted receipt is uncertain; inspect Core state before retrying.
No previously selected application, diagnostic operation or academic action
is replayed. Neither Notes text nor return tokens belong in Suite diagnostics,
settings or recent-application history. Core owns display and editing.

## Workspace, privacy and backup

Core stores Ideas, Tasks and Reflections in `.pds/notes/v1/` in the effective
workspace, respecting PDS_WORKSPACE_ROOT. No active school year is required.
Notes are not student records or Attention Needed. Existing access permissions
govern privacy; there is no separate per-user encryption or account binding.
Whole-workspace backups can contain private Notes and conflict evidence.
Core #244 records a historical genuine Suite 0.1.0 backup/restore of synthetic
Notes and conflict evidence; this is not current candidate qualification.
Batch C must assess the current composition. Existing OneDrive synchronization
is eventual and provider-managed; no distributed locking or automatic merge.
The owner waived a dedicated physical Notes sync trial in Core #244.
Do not claim it was performed. No new backup or sync mechanism is introduced.

## Batch C installed acceptance

Run `python -m scripts.issue54_installed_acceptance --architecture win-amd64 --output <new-directory>` or `win-arm64` with the corresponding native interpreter. The runner builds from the clean Git snapshot, pins seven released component wheels, uses a disposable profile and fictional workspaces, and emits only case statuses, artifact digest and version/architecture metadata in the receipt. Its synthetic failure log is not a production diagnostic bundle. The installed candidate uses the existing admitted Core 0.6.7 composition; genuine backup/verify/restore must preserve canonical and conflict bytes and refuse the unresolved restored conflict through Core. The prior [Core #244 closeout](https://github.com/Paper-Data-Suite/pds-core/issues/244#issuecomment-7245473616) used genuine Suite v0.1.0/Core v0.6.3, not this candidate. No physical console or Notes-specific OneDrive transport acceptance is claimed. Batch B passed 223 focused tests; Batch C execution is pending.
