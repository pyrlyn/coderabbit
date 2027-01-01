---
title: Review notes (Dec 27)
tags:
  - coderabbit
  - research
---

# Review notes (Dec 27)

Findings of the Dec 27 review. No bugs were found that need a code change; these are design and
maintenance remarks.

## A compiled Python file is committed

`scripts/__pycache__/sync.cpython-312.pyc` is tracked, and `.gitignore` has no `__pycache__/`
entry. Suggestion: delete the file and ignore `__pycache__/`.

Fixed: the file is deleted and `__pycache__/` is ignored (issue #20).

## The README and the sync disagree about repository copies

`README.md` says that repositories should not keep their own `.coderabbit.yaml`, because the
central file applies to every repository without one. `scripts/sync.py` deletes a differing copy
and then opens a pull request that adds the central file to every repository. The copies are not
needed for the central configuration to apply, and every copy is one more file to keep in step.
Suggestion: decide which behaviour is wanted and make the README and `sync.py` say the same.

## One repository stops the whole sync run

`main()` in `scripts/sync.py` keeps going after a failed repository but exits 1, so a repository
the token cannot fully reach makes every run red. The last run (2026-11-23) failed on such a
repository (the pulls endpoint answered 404), and the `sync` workflow is now disabled by hand,
so the configuration no longer reaches new repositories. Suggestion: a skip list or
a "not reachable" outcome that does not fail the run, then re-enable the workflow.

## Forks are synced too

`repos()` (`scripts/sync.py:46-54`) lists `type=all`, which includes forks. A fork then gets a
direct-delete commit and a sync pull request like any other repository. Suggestion: skip
`r["fork"]`.

## Direct commits to default branches without a dry run

The sync deletes differing configurations by direct commits to the default branches of every
repository. There is no dry-run mode, so the effect of a change to `.coderabbit.yaml` or
`sync.py` is first seen in the other repositories. Suggestion: a `--dry-run` flag (and a
`workflow_dispatch` input for it) that only prints the planned actions.

## The schema is fetched at run time

`scripts/validate.py:10` downloads `schema.v2.json` on every run. A change on CodeRabbit's side
can turn CI red with no change here, and a run without network fails. Suggestion: vendor the
schema in the repository and let Renovate or a scheduled job propose updates.

Partly fixed (issue #20): the validator prefers a stored schema and can store the published one. The
file itself is not in the repository yet.

## No tests for the sync

`scripts/sync.py` is the script with the widest reach in the organization and has no tests.
A small test with a stubbed `api()` covering "identical", "differs, delete allowed", "delete
blocked by a ruleset" and "stray variant" would protect it.
