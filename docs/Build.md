---
title: Build and test
tags:
  - coderabbit
  - guide
---

# Build and test

Nothing is built. The repository has two Python scripts and three workflows.

## Tools

| Tool | Used for |
| --- | --- |
| Python 3 | Both scripts. `sync.py` uses only the standard library. |
| `pyyaml` 6.0.3, `jsonschema` 4.25.1 | `validate.py`. The versions are the ones the `validate` workflow installs. |
| `gh` CLI | `sync.py` calls `gh pr merge` to enable auto-merge. |

## Validating the configuration

The commands the `validate` workflow runs, from the repository root:

```bash
python3 -m pip install --quiet pyyaml==6.0.3 jsonschema==4.25.1
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

`validate.py` reads the schema from `schema/coderabbit.v2.json`. While that file is not in the
repository, the script downloads the published schema and needs network access; the tests never do.
[[Usage#Updating the schema]] says how the file is written. The script prints `OK` and exits with
status 0 when the file passes. See [[Architecture#Validator]] for what it checks.

## Running the sync

> [!warning]
> With `--apply`, `scripts/sync.py` writes to every repository of the organization: it deletes files
> on default branches and opens pull requests. Read a dry run first.

```bash
python3 scripts/sync.py            # dry run: prints what would happen, writes nothing
python3 scripts/sync.py --apply    # does it
```

The workflow runs it with `GH_TOKEN` set from the secret `CODERABBIT_SYNC_TOKEN`. The script also
reads `ORG` (default `pyrlyn`) and `GITHUB_REPOSITORY`, which tells it the name of this repository so that it
skips itself.

The README describes the token: a fine-grained personal access token or GitHub App token on the
organization, for all repositories, with Contents read and write, Pull requests read and write
and Metadata read. A classic token needs the `repo` scope.

## CI

| Workflow | Triggers | Job |
| --- | --- | --- |
| [validate](../.github/workflows/validate.yml) | Push to `main`, pull request to `main` (once), manual | Installs the two Python packages, runs `scripts/validate.py` and the tests. Timeout 10 minutes. |
| [sync](../.github/workflows/sync.yml) | Push to `main` touching `.coderabbit.yaml`, `scripts/sync.py` or the workflow; daily at 04:41 UTC; manual | Runs `scripts/sync.py` as a dry run; a manual run with `dry_run` switched off applies the changes. Timeout 20 minutes. |
| [SonarCloud](../.github/workflows/sonarcloud.yml) | Called by `validate` after its check passed, except for forks and Dependabot; manual | Runs the tests with coverage, then static analysis of the Python utilities and workflow/configuration YAML; uses the organization's `SONAR_TOKEN`. |

A pull request starts `validate` once, when it is opened or marked ready for review. Drafts and
later pushes start nothing; comment `/ci` on the pull request to run it for the last commit.

`scripts/validate.py` and `scripts/sync.py` have unit tests that need no network. The SonarCloud
workflow runs the tests under `coverage` 7.10.6 ([.coveragerc](../.coveragerc)) and passes the
report to the scan. To see the same numbers locally:

```bash
python3 -m pip install --quiet coverage==7.10.6
python3 -m coverage run -m unittest discover -s tests
python3 -m coverage report --show-missing
```

The SonarCloud project uses CI-based analysis (Automatic Analysis must be disabled). Fork PRs
do not receive the token; the `validate` job runs before the scan and does not depend on it.
