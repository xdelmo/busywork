# Changelog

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
