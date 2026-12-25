# busywork

![A developer works on one piece that matters while small robots run CI, merge branches, tag a release and update the docs around them](assets/readme-hero.webp)

Let agents do the busywork. You do the work that matters.

Every repo carries the same chores: a slow CI, PRs waiting to be merged, a release to tag, a README that drifted from the code, docs one change behind. busywork is a Claude Code plugin with ten skills that do those chores the way your repo wants them done, and stop to ask when they cannot know.

Why it exists and how the skills fit together: [busywork, handing a repository’s chores to agents](https://www.emanueledelmonte.it/en/blog/busywork-agent-skills).

## Install

In Claude Code:

```
/plugin marketplace add xdelmo/busywork
/plugin install busywork@xdelmo
```

Update later with `/plugin marketplace update xdelmo`.

## First step: `/busywork:setup`

The skills never guess how your repo works. Run `/busywork:setup` once per repo: it asks a few questions and writes a `## Repo conventions` section to the project's `CLAUDE.md` (following an `AGENTS.md` symlink). Every other skill reads that section, and stops with a pointer to `/busywork:setup` when an entry it needs is missing.

```markdown
## Repo conventions

- merge-method: merge
- integration-branch: devel
- issue-first: yes
- keep-release-branches: yes
- worktree-dir: .claude/worktrees
- docs-with-change: yes
- code-comments: avoid
```

| Entry | Values | Default |
|---|---|---|
| `merge-method` | `merge`, `squash`, `rebase` | `merge` |
| `integration-branch` | branch name, `none` | `devel` |
| `issue-first` | `yes`, `no` | `yes` |
| `keep-release-branches` | `yes`, `no` | `yes` |
| `worktree-dir` | relative path | `.claude/worktrees` |
| `docs-with-change` | `yes`, `no` | `yes` |
| `code-comments` | `avoid`, `allow` | `avoid` |

## Skills

| Skill | What it does |
|---|---|
| `/busywork:improve` | Improves the repo on its own, one round at a time: finds an improvement backed by evidence, fixes it with its docs, ships it with green CI and logs the round. Pair it with `/loop`. |
| `/busywork:setup` | Writes the repo conventions the other skills follow. |
| `/busywork:fast-ci` | Speeds up slow GitHub Actions: concurrency cancellation, docs-only and post-merge filtering, correct cache keys, balanced shards. |
| `/busywork:quality-ci` | Adds a quality CI to a frontend repo: lint, typecheck, tests, build, e2e with axe, Lighthouse, npm audit, Dependabot, CodeQL, a `ci-ok` gate. |
| `/busywork:flaky` | Finds tests that failed and passed on the same commit, measures how often each fails, fixes the cause and proves the fix. |
| `/busywork:merge-prs` | Merges open PRs whose CI is green and resolves their conflicts with the repo's merge method. |
| `/busywork:release` | Opens the release PR from the integration branch to the default branch, then versions, tags, publishes the GitHub Release, closes leftover issues and cleans up. |
| `/busywork:cleanup` | Removes local branches and worktrees whose PR is merged, after a preview, explains the doubtful ones, and prepares the command for the remote ones. |
| `/busywork:readme` | Creates or updates the README with real screenshots, and aligns the repo description and topics. |
| `/busywork:docs` | Creates a MkDocs Material site styled like the project and keeps it current with every change. |

The skills need the `gh` CLI, authenticated, for anything that touches GitHub.

## Results

Measured on [Portfolio-minimal](https://github.com/xdelmo/Portfolio-minimal), the repo these skills were written for. The split is 2026-12-07, when its CI got the `/busywork:fast-ci` changes (concurrency cancellation, docs-only and post-merge filtering, cache keys) in [PR #725](https://github.com/xdelmo/Portfolio-minimal/pull/725). Only four days had passed, so both windows are four days long.

```
python3 scripts/flow_metrics.py --repo xdelmo/Portfolio-minimal --split 2026-12-07 --workflow CI
```

| Metric | Before | After | Change | n before | n after |
|---|---|---|---|---|---|
| CI run on a PR, minutes (median of green runs) | 9.2 | 6.4 | -30% | 17 | 48 |
| PR opened to merged, hours (median) | 0.3 | 0.1 | -57% | 16 | 49 |
| PRs whose first CI run failed, % | 12.5 | 6.1 | -6.4 pp | 16 | 49 |
| PRs merged per week | 28.0 | 85.8 | +206% | 16 | 49 |
| Releases | 2.0 | 3.0 | +50% | 2 | 3 |

Read it with its limits: one maintainer, one repo, four days per side (Thursday to Sunday before, Monday to Thursday after), and the other skills were already in use before the split, so this measures the CI change, not the whole plugin. Other work landed in the same days. The numbers will be measured again with 30-day windows.

To measure your own repo, pick the day you adopted a skill:

```
python3 scripts/flow_metrics.py --repo OWNER/NAME --split YYYY-MM-DD [--days 30] [--workflow NAME]
```

It needs Python 3 and an authenticated `gh`, and prints a Markdown table ready to paste.

## Scope

What this repo accepts is in [SCOPE.md](SCOPE.md). Changes per version are in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
