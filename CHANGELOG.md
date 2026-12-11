# Changelog

## 1.2.0

- Added: `scripts/flow_metrics.py` compares a repo's delivery flow in two windows around a date; the README shows the results on a real repo (#27).
- Fixed: `release` reads closing keywords from the PR body, so the leftover-issue loop works on `gh` without `closingIssuesReferences` (#25).
- CI: docs-only PRs skip the heavy jobs, post-merge runs test on Ubuntu only, and the ruleset on `devel` and `main` requires the `ci-ok` gate (#29, #33, #35).
- The README opens with an illustration (#31).

## 1.1.0

- Fixed: `fast-ci`, `improve`, `quality-ci` and `release` had a `description` that was not valid YAML, so Claude Code dropped every frontmatter field. `scripts/check_skills.py` now rejects such frontmatter.
- Added: `scripts/skill_novelty.py` measures what each skill teaches the model beyond what it already knows.
- The README links the blog post about busywork.

## 1.0.0

First release, with eight skills:

- `setup`: writes the `## Repo conventions` section the other skills follow.
- `improve`: one evidenced improvement per round, shipped with green CI.
- `fast-ci`: speeds up GitHub Actions workflows.
- `quality-ci`: adds a quality CI to a frontend repo.
- `merge-prs`: merges green PRs and resolves conflicts.
- `release`: release PR from the integration branch, version, tag, GitHub Release.
- `readme`: README with real screenshots, repo description and topics.
- `docs`: MkDocs Material site kept current with every change.
