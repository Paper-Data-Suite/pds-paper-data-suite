# Issue #27 — Native Windows installed-console acceptance

Use the ordinary release bootstrap and installed `pds.exe` on the actual
teacher devices. The pilot creates a new OS-temporary environment and a
fictional class; it does not activate or upgrade the classroom environment.
It downloads and authenticates official pinned component and tooling wheels
into its own temporary artifact directory, then invokes the same caller-supplied
artifact-directory bootstrap path qualified in CI. No manually curated
wheelhouse is required. It installs binary dependencies, verifies the managed
Attention artifact store, and
runs the previously qualified synthetic Attention journey before opening the
actual terminal application. No development wheelhouse override is supplied.
The parent process environment is not modified. This is a trusted-host
qualification, not an OS sandbox.

## Run once on each architecture

Use a clean checkout of the candidate branch and an existing native Windows
Python (3.11–3.14) with the build package available. Run in a real interactive
PowerShell terminal, not a redirected log or a piped process. Select an explicit
Python executable if the default is not the desired architecture. The script
checks both seed and installed interpreter platform tags.

```powershell
python -c "import sysconfig; print(sysconfig.get_platform())"
# On MSI Claw x64:
python -m scripts.issue27_physical_teacher_home --architecture win-amd64
# On Surface ARM64 (run using native ARM64 Python):
python -m scripts.issue27_physical_teacher_home --architecture win-arm64
```

A wrong-architecture interpreter refuses before installation. Do not use
emulated x64 Python as evidence of ARM64 qualification. If the required native
interpreter or binary dependency is unavailable, report the bounded
failure diagnostic rather than changing the existing teacher environment. The runner requires `build`
in the selected development interpreter; do not install it into the managed
classroom environment.

## Human acceptance checklist (each device)

1. Teacher Home opens clearly; screen clearing occurs by default, including
   returning from a view, and the report stays visible until you leave it.
2. Open Help with H, return with B. Open Recent Applications (11); return with M.
   No student-work aggregation is implied.
3. Choose Attention Needed (10), select fictional class 1, then all three
   modules (4). Cancel at confirmation. Repeat and enter E. Confirm partial
   coverage (3/6), three evaluated synthetic owners, unavailable owners not
   represented as zero. Return to Home.
4. Launch each of ScoreForm, Quillan and Concord from Home (1, 2, 3).
   Quit each owner's own menu normally; verify real return to Home and no
   launcher/settings failure. Do not create records in the owner menus.
   Recent Applications should reflect the applications just opened.
5. Use Help & Diagnostics (12), select 1, and review Doctor. The result
   must remain visible until Enter, B, M or Q. Press Enter to return to
   Home. Repeat with option 2 (command-line help) and verify it remains
   visible too. If Poppler is missing, report the warning separately;
   do not claim physical scanner/printing acceptance.
6. Q exits Suite normally and returns to the original PowerShell session.
   Confirm the pre-existing environment and workspace selection are unchanged.
   Report the printed interpreter, wheel SHA-256 and exit markers together
   with PASS/FAIL for checks 1–6 and any findings. The script prints
   `PDS27_HUMAN_REVIEW_REQUIRED`; it never infers a visual pass.

Physical paper custody (R10) remains a separate acceptance gate. Do not use
real student documents or attempt option 9 dispatch during this console pilot.
A successful automated preflight alone does not qualify screen clearing,
launcher returns, hardware, or the full human lifecycle.
