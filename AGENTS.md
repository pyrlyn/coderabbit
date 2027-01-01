# AGENTS.md

Before changes, read the current
[Pyrlyn organization policy](https://github.com/pyrlyn/.github/blob/main/docs/Home.md),
including the Markdown filename rule. Apply only
[engineering profiles](https://github.com/pyrlyn/.github/blob/main/docs/profiles/index.md)
relevant to this repository.

Follow more-specific project and nested agent instructions without silently waiving
mandatory organization safety or owner-approval rules. If applicable instructions conflict
or the canonical policy is unavailable for a policy-sensitive change, ask the maintainer.

If an AGENTS.md or CLAUDE.md exists higher in the tree, follow it too; on conflict, ask the creator.

## What this repo is

The central CodeRabbit configuration for the pyrlyn organization. CodeRabbit reads
`.coderabbit.yaml` from this repository for every pyrlyn repository that has none of its own.
The `validate` workflow checks the file against CodeRabbit's schema and the quiet-mode settings.
The `sync` workflow copies the file into every pyrlyn repository that is neither archived nor a
fork, except `rtok-net`; it is a dry run unless started by hand with `dry_run` off, and it is
disabled at the moment.

| Path | Role |
| --- | --- |
| `.coderabbit.yaml` | The central configuration |
| `scripts/validate.py` | Schema and quiet-mode check |
| `scripts/sync.py` | Copies the configuration into the organization's repositories |
| `tests/` | Tests of the two scripts |
| `.github/workflows/` | The `validate` and `sync` workflows |

## Documentation

The repository root is the Obsidian vault (`.obsidian/`); notes live in `docs/` and start
from `docs/Home.md`. This vault uses internal wiki-links and embeds; use
Markdown links for external URLs and source files.
Follow the [organization Markdown vault rules](https://github.com/pyrlyn/.github/blob/main/docs/markdown-vault.md).

## CI workflows

The project-specific CUE definitions are in `ci/cue` and use [pyrlyn/ci](https://github.com/pyrlyn/ci).
Follow the [CUE-generated CI profile](https://github.com/pyrlyn/.github/blob/main/docs/profiles/ci-cue.md).
Use these actual generator commands:

```bash
bash ci/cue/gen.sh         # write the workflows
bash ci/cue/gen.sh check   # what CI checks
bash ci/cue/gen.sh update  # take the newest pyrlyn/ci, then write them
```
