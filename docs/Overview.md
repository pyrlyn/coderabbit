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
on the same settings, a workflow here also copies the central file into each repository and
removes configurations that differ. Shared CodeRabbit behaviour is therefore changed in one
place, through a pull request to this repository.

## What is in the repository

| Path | Role |
| --- | --- |
| [.coderabbit.yaml](../.coderabbit.yaml) | The central configuration. See [[Configuration]]. |
| [scripts/validate.py](../scripts/validate.py) | Checks the configuration against CodeRabbit's schema and the quiet-mode settings. |
| [scripts/sync.py](../scripts/sync.py) | Copies the configuration into the organization's repositories. |
| [.github/workflows/](../.github/workflows) | The `validate` and `sync` workflows that run the two scripts. |
| `renovate.json` | Extends the organization's shared Renovate preset. |

[[Architecture]] explains how these parts work together.

## Current state

- The configuration keeps CodeRabbit quiet: reviews are on demand, and summary, status, poem and
  similar comments are switched off.
- Validation runs on every push to `main` and every pull request to `main`.
- The sync runs when the configuration, the sync script or the sync workflow changes on `main`,
  once a day, and on manual dispatch.
- The sync skips this repository itself, archived repositories and the repository `rtok-net`.

## Related projects

Every non-archived pyrlyn repository except `rtok-net` receives a copy of `.coderabbit.yaml` from
here. The copy is not meant to be edited in those repositories; see [[Usage]].
