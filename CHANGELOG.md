# Changelog

## 1.3.3

- Fixed: where the base branch has required checks, `merge-prs` and `release` wait only for those. An optional job stuck in the queue no longer holds the merge; one that failed still stops it (#62).
- Fixed: `merge-prs` no longer treats a PR as red when an optional check is only pending (#62).
- Changed: `flaky` counts a local pass only if the run reaches the step that fails in CI (#60).

## 1.3.2

- The text in the README hero is redrawn with Archivo, an open font, and the crossed-out chores are easier to read (#54).
- Removed the internal working notes in `docs/superpowers` (#56).

## 1.3.1

- Fixed: the README gives the full update steps. Refreshing the marketplace alone does not update the installed plugin (#49).
- The README lists the requirements (GitHub, `gh`, Python 3 for three skills), how to call the skills and their limits (#49).
- The README results are measured again on two weeks per side (#49).
- New logo, and a README hero built from it (#49).

## 1.3.0

- Added: `flaky` finds tests that failed and passed on the same commit, measures how often each fails, fixes the cause and proves the fix (#45).
- Added: `cleanup` removes merged branches and worktrees after a preview, and explains the doubtful ones. `release` uses it for its last step (#41).
- Changed: `improve` rotates across the areas of the repo, also takes on security, UI and broken flows, checks that new tests fail without the change, and collects the questions for the user in one issue (#40).
- Changed: `improve` keeps undisclosed vulnerabilities out of public issues, and stops a `/loop` that runs on a fixed interval (#40).
- Changed: every job in the `quality-ci` template has a time limit, and `fast-ci` explains how to choose it (#44).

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
