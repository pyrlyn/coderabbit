---
title: Overview
tags:
  - coderabbit
  - overview
---

# Overview

This repository holds the central [CodeRabbit](https://coderabbit.ai) configuration for the
pyrlyn organization. CodeRabbit reads `.coderabbit.yaml` from here for every pyrlyn repository
that has no `.coderabbit.yaml` of its own; this is CodeRabbit's
[central configuration](https://docs.coderabbit.ai/configuration/central-configuration). The
CodeRabbit GitHub App must have access to this repository for that to work.

A `.coderabbit.yaml` in a repository replaces the central one entirely. To keep every repository
on the same settings, a workflow here can also copy the central file into each repository and
remove configurations that differ; it is switched off, see [[#Current state]]. Shared CodeRabbit
behaviour is therefore changed in one place, through a pull request to this repository.

## What is in the repository

| Path | Role |
| --- | --- |
| [.coderabbit.yaml](../.coderabbit.yaml) | The central configuration. See [[Configuration]]. |
| [scripts/validate.py](../scripts/validate.py) | Checks the configuration against CodeRabbit's schema and the quiet-mode settings. |
| [scripts/sync.py](../scripts/sync.py) | Copies the configuration into the organization's repositories. |
| [tests/](../tests) | Tests of the validator and the sync. |
| [.github/workflows/](../.github/workflows) | The `validate` and `sync` workflows that run the two scripts. |
| `renovate.json` | Extends the organization's shared Renovate preset. |

[[Architecture]] explains how these parts work together.

## Current state

- The configuration keeps CodeRabbit quiet: reviews are on demand, and summary, status, poem and
  similar comments are switched off.
- Validation runs on every push to `main` and every pull request to `main`.
- **The sync is not running.** The `sync` workflow was disabled by hand after its last three runs
  failed (October 25 and 26 and November 23, 2026). A change here still applies to every repository
  without a `.coderabbit.yaml` of its own, because CodeRabbit reads the central file directly. A
  repository that has a copy keeps it as it is, even when it is older or different.
- When it is enabled, the sync runs when the configuration, the sync script or the sync workflow
  changes on `main`, once a day, and on manual dispatch. Only a manual run with `dry_run` switched
  off writes; the others print what would change.
- The sync skips this repository itself, archived repositories, forks and the repository `rtok-net`.

## Related projects

When the sync is applied, every pyrlyn repository that is neither archived nor a fork, except
`rtok-net`, receives a copy of
`.coderabbit.yaml` from here. The copy is not meant to be edited in those repositories; see [[Usage]].
