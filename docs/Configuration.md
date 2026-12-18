---
title: Configuration
tags:
  - coderabbit
  - reference
---

# Configuration

What the central [.coderabbit.yaml](../.coderabbit.yaml) sets. The file's own header states the
intent: CodeRabbit speaks only through review findings, with no summary, walkthrough extras,
poem, status or fortune comments and no unprompted chat replies, and reviews stay on demand.

The meaning of each key is defined by CodeRabbit's schema,
[schema.v2.json](https://coderabbit.ai/integrations/schema.v2.json).

## reviews

| Key | Value |
| --- | --- |
| `auto_review.enabled` | `false` |
| `high_level_summary` | `false` |
| `review_status` | `false` |
| `in_progress_fortune` | `false` |
| `poem` | `false` |
| `collapse_walkthrough` | `true` |
| `changed_files_summary` | `false` |
| `sequence_diagrams` | `false` |
| `estimate_code_review_effort` | `false` |
| `assess_linked_issues` | `false` |
| `related_issues` | `false` |
| `related_prs` | `false` |
| `suggested_labels` | `false` |
| `suggested_reviewers` | `false` |
| `request_changes_workflow` | `false` |
| `auto_assign_reviewers` | `false` |
| `auto_apply_labels` | `false` |
| `auto_title_placeholder` | `""` |
| `commit_status` | `true` |
| `fail_commit_status` | `false` |
| `finishing_touches.docstrings.enabled` | `false` |
| `finishing_touches.unit_tests.enabled` | `false` |

## chat

| Key | Value |
| --- | --- |
| `auto_reply` | `false` |
| `art` | `false` |
| `integrations.jira.usage` | `disabled` |
| `integrations.linear.usage` | `disabled` |

## issue_enrichment

| Key | Value |
| --- | --- |
| `auto_enrich.enabled` | `false` |

## Keys the validator protects

> [!warning]
> [scripts/validate.py](../scripts/validate.py) fails when any of these is not `false`:
> `reviews.auto_review.enabled`, `reviews.high_level_summary`, `reviews.review_status`,
> `reviews.poem`, `chat.auto_reply`. Changing one of them also means changing the validator.

See [[Architecture#Validator]].
