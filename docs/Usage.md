---
title: Usage
tags:
  - coderabbit
  - guide
---

# Usage

> [!note]
> The `sync` workflow is disabled at the moment, so step 4 below and the notes about copies in other
> repositories do not happen now. See [[Overview#Current state]].

## Changing shared CodeRabbit behaviour

1. Edit [.coderabbit.yaml](../.coderabbit.yaml) in this repository. [[Configuration]] lists the
   current values.
2. Run the validation locally if you can; see [[Build#Validating the configuration]].
3. Open a pull request to `main`. The `validate` workflow checks the file.
4. After the merge, the `sync` workflow prints what it would change in the other repositories.
   Read that plan, then start the workflow by hand with `dry_run` switched off. It opens a pull
   request titled `chore: sync central CodeRabbit config` in every repository whose copy differs,
   with squash auto-merge.

## Updating the schema

CodeRabbit publishes the schema that the validator checks against without a version. To take the
newest one, on a branch:

1. Run `python3 scripts/validate.py --update-schema`. It writes `schema/coderabbit.v2.json`.
2. Run `python3 scripts/validate.py`. If it fails, change `.coderabbit.yaml` in the same branch.
3. Open a pull request; the diff shows what CodeRabbit changed.

## In the other repositories

- Do not edit `.coderabbit.yaml` there. A copy that differs from the central file is deleted from
  the default branch by the next applied sync and replaced through a sync pull request.
- The variants `.coderabbit.yml`, `.github/.coderabbit.yaml` and `.github/.coderabbit.yml` are
  deleted as well.
- A new repository needs no setup: CodeRabbit uses the central file when a repository has none,
  and the next applied sync adds the copy.

## Keeping a repository out of the sync

Archived repositories and forks are skipped. Any other repository is skipped only when its name is in the
`EXCLUDE` set in [scripts/sync.py](../scripts/sync.py), which currently holds `rtok-net`.

See [[Architecture#Sync script]] for the exact steps.
