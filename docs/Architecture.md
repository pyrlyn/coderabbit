---
title: Architecture
tags:
  - coderabbit
  - architecture
---

# Architecture

Three parts: the configuration file, a validator and a sync script. Two GitHub Actions workflows
run the scripts.

```mermaid
flowchart TD
    PR[Pull request to main] --> V[validate workflow<br>scripts/validate.py]
    V -->|schema and quiet mode pass| M[main: .coderabbit.yaml]
    M --> S[sync workflow<br>scripts/sync.py]
    CRON[Daily schedule / manual run] --> S
    S -->|for each repository| R{Same as central?}
    R -- yes --> SKIP[Skip]
    R -- no --> DEL[Delete differing and stray configs<br>on the default branch]
    DEL --> SPR[PR from chore/sync-coderabbit-config<br>squash auto-merge]
    M -.->|read directly by CodeRabbit when a<br>repository has no file of its own| CR[CodeRabbit]
```

## Configuration file

[.coderabbit.yaml](../.coderabbit.yaml) at the root is the single source. [[Configuration]] lists
what it sets.

## Validator

[scripts/validate.py](../scripts/validate.py) loads `.coderabbit.yaml` and reports every problem
as a GitHub Actions error annotation. It exits with status 1 when it finds any.

- **Schema.** It validates the file with `jsonschema` (Draft 7) against the stored schema,
  `schema/coderabbit.v2.json`. While the repository holds none, it downloads
  `https://coderabbit.ai/integrations/schema.v2.json`. `--update-schema` stores the published one;
  see [[Usage#Updating the schema]].
- **Quiet mode.** It requires these keys to be exactly `false`:
  `reviews.auto_review.enabled`, `reviews.high_level_summary`, `reviews.review_status`,
  `reviews.poem` and `chat.auto_reply`. A missing key fails the check.

The `validate` workflow runs it on pushes to `main`, pull requests to `main` and manual dispatch.

## Sync script

[scripts/sync.py](../scripts/sync.py) uses the GitHub REST API with the token in `GH_TOKEN`, and
the `gh` CLI to enable auto-merge. It reads the central file once, then goes through the
organization's repositories.

The workflow is disabled at the moment; see [[Overview#Current state]].

**Dry run.** Without `--apply` the script reads, prints what it would do and writes nothing;
`--dry-run` says the same explicitly. In the workflow only a manual run with the input `dry_run`
switched off passes `--apply`.

**Which repositories.** All repositories of the organization (`ORG`, default `pyrlyn`) that are
neither archived nor a fork, except this repository and the names in `EXCLUDE` (currently
`rtok-net`).

**Per repository:**

1. Read the default branch, the configurations on it and the open sync pull request. If GitHub
   answers 403 or 404, or the repository is empty, report the repository as not reachable and go on
   with the next one; nothing has been written to it.
2. If the central file is present and identical and there is no stray variant, the repository is up
   to date and is skipped. If a sync pull request is open and its branch already holds the central
   file and no stray variant, it is left alone and only waits for its merge.
3. In a dry run, print the deletions and the pull request that would follow, and stop here.
4. If the repository's `.coderabbit.yaml` differs from the central one, and for each stray
   variant that exists (`.coderabbit.yml`, `.github/.coderabbit.yaml`,
   `.github/.coderabbit.yml`), delete the file with a direct commit to the default branch.
   If a deletion is refused, for example by a ruleset, record it and carry the deletion into the
   pull request instead. Rulesets are not bypassed.
5. If the central file is missing or a deletion is pending, point the branch
   `chore/sync-coderabbit-config` at the head of the default branch (creating it, or force-moving it
   if it exists), apply the pending deletions and write the central `.coderabbit.yaml` on it.
6. If a pull request from that branch is still open, the script reports it as updated. If not,
   open one titled `chore: sync central CodeRabbit config` and enable squash auto-merge with
   `gh pr merge --auto --squash`. When auto-merge cannot be enabled, the reason is logged and the
   pull request stays open.

> [!warning]
> An open sync pull request that is out of date does not survive step 5. Force-moving the branch to
> the head of the default branch leaves the pull request with no commits, and GitHub closes it; the
> script then opens a new one.

**Failure handling.** A repository that is not reachable is printed as a warning and does not fail
the run, unless none can be reached: then the token is the likely cause. Any other error, a rate
limit included, is printed as an error annotation and the run continues with the next repository.
The script exits with status 1 if any repository failed. The last line counts all three.

The `sync` workflow runs it on pushes to `main` that touch `.coderabbit.yaml`, `scripts/sync.py`
or the workflow file, daily by schedule, and on manual dispatch. Runs do not overlap: the workflow
uses one concurrency group and does not cancel a run in progress.

## Design decisions stated in the repository

- A repository-level file replaces the central configuration entirely, so repositories should not
  keep their own; the sync removes configurations that differ (README).
- The central file is added through a pull request rather than a direct commit, and blocked
  deletions go into that pull request, so branch rulesets are respected (README, `sync.py`).
- Both workflows declare no default permissions and give the job read access to contents only.
  Writing to other repositories is done with the separate secret `CODERABBIT_SYNC_TOKEN`.
