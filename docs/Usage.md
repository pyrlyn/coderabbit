---
title: Usage
tags:
  - coderabbit
  - guide
---

# Usage

## Changing shared CodeRabbit behaviour

1. Edit [.coderabbit.yaml](../.coderabbit.yaml) in this repository. [[Configuration]] lists the
   current values.
2. Run the validation locally if you can; see [[Build#Validating the configuration]].
3. Open a pull request to `main`. The `validate` workflow checks the file.
4. After the merge, the `sync` workflow opens a pull request titled
   `chore: sync central CodeRabbit config` in every repository whose copy differs, with squash
   auto-merge.

## In the other repositories

- Do not edit `.coderabbit.yaml` there. A copy that differs from the central file is deleted from
  the default branch by the next sync and replaced through a sync pull request.
- The variants `.coderabbit.yml`, `.github/.coderabbit.yaml` and `.github/.coderabbit.yml` are
  deleted as well.
- A new repository needs no setup: CodeRabbit uses the central file when a repository has none,
  and the next sync adds the copy.

## Keeping a repository out of the sync

Archived repositories are skipped. Any other repository is skipped only when its name is in the
`EXCLUDE` set in [scripts/sync.py](../scripts/sync.py), which currently holds `rtok-net`.

See [[Architecture#Sync script]] for the exact steps.
