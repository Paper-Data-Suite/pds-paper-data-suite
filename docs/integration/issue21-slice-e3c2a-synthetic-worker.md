# Suite #21 — E3C2A: synthetic-only worker protocol and Windows confinement decision

**Status:** Source candidate committed; Windows x64 and Linux branch checks must pass before acceptance. E3B was qualified on the owner's Windows host. E3C1 consent *intent*, not authenticated execution authority, is source-qualified. Neither authorizes reading teacher/student records.

## Implemented deliverable

The new [wire contract](../../paper_data_suite/module_attention_worker_protocol.py), [isolated synthetic subprocess launcher](../../paper_data_suite/module_attention_synthetic_worker.py) and [child executable](../../scripts/issue21_e3c2_synthetic_worker.py) form a versioned **fictional-only** worker prototype.

The request contract is exactly `pds21.synthetic-view.v1`, `kind=synthetic_only`, one named ScoreForm/Quillan/Concord owner, and 1–16 values from only three synthetic fixed categories: `fictional_pending`, `fictional_complete`, or `fictional_unknown`. Input and output frames have a 2 KiB acceptance limit, require valid UTF-8/JSON, reject duplicate keys and extra properties, and never contain a file path, active workspace, teacher identity, student name, arbitrary report, free-text summary, module action, or executable expression.

The worker returns only **fixed synthetic states** and bounded counts. Any `fictional_unknown` item forces `synthetic_incomplete`, and no count is returned: an unreadable source cannot be interpreted as a zero-count all-clear. The parent independently checks owner identity, fixed schema, count consistency, and the result's relationship to the original approved fictional input. Forged successes and foreign owner responses are invalid.

The launcher runs **the current Python executable by absolute path**, with `-I -S -B` (isolated Python runtime, no site startup/customizers, no bytecode creation), `shell=False`, a fresh temporary working directory/home, minimal OS environment variables, binary stdin/stdout, and a 5-second timeout. Its stdout is accepted only if at most 2 KiB, stderr is not shown, and exceptions become fixed refusal codes. It neither imports native producers nor invokes Core attention, readiness, owner actions, teacher home, or any selected real workspace. A separate `refuse_live_worker_access()` gate **always** returns `live_confinement_unqualified`.

**Important limits:** A virtual environment, Python `-I/-S`, environment filtering, a timeout, or bounded *accepted* output is **not an OS security boundary**. The current `subprocess.run(capture_output=True)` can buffer more than the accepted output limit until the process ends. Job-tree containment, hard output pipe caps, write-denying ACLs, network denial, filesystem read confinement, handle restrictions, and a fully authenticated teacher authority are **not implemented** in E3C2A. Even the trusted synthetic worker can technically access any filesystem resource allowed to its host OS user; it is categorically prohibited from receiving live records.

## Security enforcement decision for E3C2B

**Target Windows AppContainer identity with deliberately granted read access to a minimal broker-produced snapshot and no access to the original workspace.** Use a Windows **Job Object** for worker process-tree lifetime and resource limits, not as a substitute for filesystem access control. Avoid requiring Windows Sandbox as the production worker; Windows Sandbox depends on edition/virtualization and is not available on Home editions. An AppContainer with an explicit ACL policy is a better candidate for teacher-host installations, but successful Python/native-package loading and actual OS-enforced denies must be demonstrated on the target system before accepting it.

Microsoft references:

- [AppContainer isolation](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) — explicit resource, filesystem/registry and process restrictions
- [Launch an AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) — process creation with security capabilities and profile requirements
- [Restricted tokens](https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens) — access-check semantics and limits
- [Job Object security](https://learn.microsoft.com/en-us/windows/win32/procthread/job-object-security-and-access-rights) — job security does not itself grant read-only source isolation
- [Windows Sandbox requirements](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-install) — edition, virtualization and architecture requirements

E3C2B must not use speculative `icacls` mutations on the real teacher workspace. The trusted broker will create an *entirely separate* synthetic fixture or ultimately a policy-reviewed, least-data copied **snapshot**, then configure a new worker identity's **read-only** ACL. The AppContainer process must be proved unable to read unrelated canaries, overwrite/delete/rename source files, open the original workspace, write through inherited handles, start unconstrained child processes, or reach the network without an approved capability. Verify successful reads of the explicitly allowed view and reliable bounded response through inherited pipes. Record **actual OS access-denied results**, not merely `os.access()` predictions, hashes, or read-only file attributes. Fail closed if AppContainer/profile creation, ACL grants, architecture-dependent Python runtime loading or Job Object enforcement cannot be qualified.

**Platform qualification:** Windows x64 first, then Windows ARM64. Ubuntu/Linux should receive an independently verified OS-specific boundary, not reuse a Windows flag as evidence. The source prototype is not a cross-platform confinement attestation.

## Verification and handoff

[Cross-platform synthetic refusal tests](../../tests/test_issue21_slice_e3c2_synthetic_worker.py) cover strict wire framing, missing/duplicate keys, path and text injections, fake owner and count, unknown-as-incomplete, worker exceptions and timeout, credential/environment stripping, unchanged synthetic canary, and a genuine child-process exchange. A [dedicated Windows x64 CI workflow](../../.github/workflows/issue21-e3c2-windows.yml) runs the subprocess and Ruff/mypy checks, while [the existing #21 source workflow](../../.github/workflows/issue21-fast-ruff.yml) covers the full issue-specific regression test set.

The immediate acceptance criterion for E3C2A is **green Linux Ruff/mypy/pytest and green Windows actual subprocess pytest**. No physical teacher-host data is necessary. Once qualified, proceed directly to E3C2B's separate **AppContainer OS-access denial** proof, not a live Suite integration. Keep all teacher-startup wiring, live consent-to-execution, and source-specific non-generic labels disabled. No merge or release.

## 2026-11-29 completed source and actual Windows worker qualification

**E3C2A ACCEPTED as a fictional-only transport/protocol prototype** after applying Ruff and mypy suggestions remotely, including the worker's `-I -S -B` launch mode. The successful source/installed-custody [Linux branch CI run 46280318968](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46280318968) recorded **156 tests passed**, Ruff all checks passed and strict mypy no issues in **18 source files**. E3A actual installed official Core + three owner payload custody remained qualified for each owner.

The [Windows Server 2022 x64 Python 3.11 worker CI run 46280318945](https://github.com/Paper-Data-Suite/pds-paper-data-suite/actions/runs/46280318945) recorded **37 passed**, Ruff all checks passed and mypy no issues in **4 source files**. Those tests physically spawned the subprocess with the fixed, synthetic-only stdin frame and validated the bounded reply; they also exercised timeout, malformed input, credential/environment stripping and tampered output refusals.

**This success is not AppContainer admission**, not Windows 11 or ARM64 hardware qualification, not read-only ACL enforcement, not real producer execution and not a live teacher data authorization. The direct OS security proof remains **E3C2B pending**, with the AppContainer/Job Object architecture and mandatory negative access tests specified above.
