# Issue #65 — Surface native ARM64 migration

Status: baseline implementation candidate; not production cutover approval.

Owner inventory established the existing x64 Python 3.13.15 environment
at C:\Dev\Paper-Data-Suite\envs\latest-modules, its PDS-Terminal.cmd launcher,
eight PDS distributions and a clean pip check. Native Python 3.13.17 was
previously qualified for digital returned-paper dispatch.

## Composition decision

Use Suite 0.2.0 and Core 0.6.7. Preserve all six application versions.
The separate migration contract pins eight exact official release wheels.
Do not change the v0.2.0 compatibility manifest or pretend Vitrine 0.3.0
is its managed Vitrine 0.2.0. Bootstrap the supported base with Core,
ScoreForm, Quillan and Concord, retaining the four official paper/Attention
wheels, then install the independently authenticated Meridian, Vitrine and
Portia wheels without dependency substitution. All three declare compatible
Core dependencies. Test the version-tolerant launcher and Doctor on the
full local composition. Exact-manifest bootstrap reruns may refuse the
extended Vitrine version; do not use them for an in-place update.

The candidate is a new persistent sibling environment and uses a temporary
app profile for qualification. It is not an OS security sandbox. Native
dependencies must resolve from binary wheels, import successfully, and pass
pip check. Their versions may differ from x64 due to ARM64 wheel availability.
No source builds, production package/launcher/workspace changes or removal
of the fallback are authorized.

## Finite qualification

- Read-only inventory: accepted.
- Authenticated composition and native installation: candidate baseline.
- Comprehensive unattended functional qualification: still required. Reuse
  released acceptance programs only where their actual preconditions fit.
  Qualify real installed Core/Notes/roster/registry, digitally generated
  ScoreForm/Quillan/Concord paper and evidence, Meridian grades/reports,
  Vitrine snapshot, Portia representative workflow, and Suite launcher,
  Attention and custody. Adapt #27 harnesses for the wider composition.
  Attention remains limited to its three approved providers.
- Consolidated PASS/FAIL/SKIP receipt, no student data; separate approval
  before backup, schema review and launcher cutover.

The baseline is a foundation for the final unattended run, not an additional
human gate. No physical printing/scanning, benchmark, or live classroom access.
