# Repository working instructions

## Required mechanical hygiene before a handoff

The maintainer has repeatedly requested automated Ruff cleanup rather than manual operator rounds for import ordering or formatting. This is a standing requirement, not an optional final release check.

For Python changes, before publishing a candidate or asking the maintainer to execute qualification:

1. Work in an isolated development checkout; never run against a real teacher workspace or data.
2. Run `python -m ruff check --fix --no-unsafe-fixes .` using the project's development environment. Review the resulting diff; separate unrelated baseline defects rather than sweeping them into the current change.
3. Run `python -m ruff format` on changed Python files (include new files). Do not mass-reformat unrelated historical files. For a deliberately repository-wide formatting task, run it on the whole tree.
4. Run `python -m ruff check .`, `python -m ruff format --check` on changed Python files, and `git diff --check`. Record commands, tool versions, exit codes, and exact checked source identity. Run affected tests and strict mypy before a source qualification handoff when the environment permits.
5. Do not claim any gate was executed merely because source was visually reviewed, compiled, or checked by a different tool. If a connected agent lacks the actual development tools, explicitly record that limitation. Prefer a single developer-owned automated preparation/qualification run in the available isolated environment, with safe autofix output and all independent check diagnostics collected together. Do not require separate operator rounds to correct mechanical defects. Never silently change a frozen candidate or build/install an unreviewed auto-fixed artifact; bind qualification to the exact reviewed bytes.

The current Issue #23 correction follows an observed Ruff I001 failure. The one known import ordering defect is corrected explicitly. The available retained Windows source-only environment is the real Ruff authority; the connector-only editing environment cannot certify a Ruff execution. Historical formatting outside this change is not a release prerequisite. Existing safety, synthetic-only data, local-first qualification, and explicit merge/release gates remain in force.
