---
title: Remaining work
tags:
  - coderabbit
  - reference
---

# Remaining work

State as of 2026-12-31: the central configuration is in use and its validation is green on
`main`. The `sync` workflow is switched off by hand after three failed runs (the last on
2026-11-23), so changes no longer reach repositories that keep their own copy. Repositories
without a copy still get the central file from CodeRabbit directly.

## P2: planned scope

- [ ] **Decide between the central file and copies.** The README says that repositories should
  not keep a copy; the sync adds one everywhere. Done when one rule is chosen, the README and
  [[Overview]] state it, and the existing copies follow it.
  Source: [[2026-12-27-review-notes#The README and the sync disagree about repository copies]].
- [ ] **Make the sync safe to switch on again.** One unreachable repository should not fail the
  whole run. Done when unreachable repositories are only reported, forks are skipped, a
  `--dry-run` mode exists (also as a dispatch input), tests with a stubbed `api()` run in CI,
  and the workflow is enabled again or removed. Depends on the decision above.
  Source: [[2026-12-27-review-notes#One repository stops the whole sync run]],
  [`scripts/sync.py`](../scripts/sync.py).

## P3: polish

- [ ] **Remove the committed Python cache.** Done when `scripts/__pycache__/` is deleted and
  ignored. Source: [[2026-12-27-review-notes#A compiled Python file is committed]].
- [ ] **Validate without downloading the schema.** Done when the CodeRabbit schema is kept in the
  repository and updated by pull request.
  Source: [[2026-12-27-review-notes#The schema is fetched at run time]],
  [`scripts/validate.py`](../scripts/validate.py).
- [ ] **Describe the sync as it is.** Done when [[Overview]] no longer says that it runs once a
  day while it is switched off.

## In progress

- [#10](https://github.com/pyrlyn/coderabbit/pull/10): an older copy of a configuration change;
  its block is already on `main`, so it looks ready to close.
- [#9](https://github.com/pyrlyn/coderabbit/issues/9): Renovate dashboard with a pending mise
  update.
