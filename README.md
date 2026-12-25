# busywork

![busywork: one line runs out of the logo and crosses off the chores (speed up the CI, fix the flaky test, merge the green PRs, tag the release, delete old branches, update the README) and leaves "the work that matters"](assets/readme-hero.svg)

Let agents do the busywork. You do the work that matters.

Every repo carries the same chores: a slow CI, PRs waiting to be merged, a release to tag, a README that drifted from the code, docs one change behind. busywork is a Claude Code plugin with ten skills that do those chores the way your repo wants them done, and stop to ask when they cannot know.

Why it exists and how the skills fit together: [busywork, handing a repository’s chores to agents](https://www.emanueledelmonte.it/en/blog/busywork-agent-skills).

## Install

In Claude Code:

```
/plugin marketplace add xdelmo/busywork
/plugin install busywork@xdelmo
```

You need:

- A repo on GitHub and the [`gh` CLI](https://cli.github.com), authenticated.
- Python 3 for `/busywork:cleanup`, `/busywork:flaky` and `/busywork:readme`, which run small scripts with no packages to install.

To update later, run these in a terminal and restart Claude Code:

```
claude plugin marketplace update xdelmo
claude plugin update busywork@xdelmo
```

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

Call a skill by name, or describe the chore ("clean up the branches", "why is CI slow?") and Claude picks it. To let the repo improve itself round after round:

```
/loop /busywork:improve
```

| Skill | What it does |
|---|---|
| `/busywork:setup` | Writes the repo conventions the other skills follow. |
| `/busywork:improve` | Improves the repo on its own, one round at a time: finds an improvement backed by evidence, fixes it with its docs, ships it with green CI and logs the round. Pair it with `/loop`. |
| `/busywork:fast-ci` | Speeds up slow GitHub Actions: concurrency cancellation, docs-only and post-merge filtering, correct cache keys, balanced shards. |
| `/busywork:quality-ci` | Adds a quality CI to a frontend repo: lint, typecheck, tests, build, e2e with axe, Lighthouse, npm audit, Dependabot, CodeQL, a `ci-ok` gate. |
| `/busywork:flaky` | Finds tests that failed and passed on the same commit, measures how often each fails, fixes the cause and proves the fix. |
| `/busywork:merge-prs` | Merges open PRs whose CI is green and resolves their conflicts with the repo's merge method. |
| `/busywork:release` | Opens the release PR from the integration branch to the default branch, then versions, tags, publishes the GitHub Release, closes leftover issues and cleans up. |
| `/busywork:cleanup` | Removes local branches and worktrees whose PR is merged, after a preview, explains the doubtful ones, and prepares the command for the remote ones. |
| `/busywork:readme` | Creates or updates the README with real screenshots, and aligns the repo description and topics. |
| `/busywork:docs` | Creates a MkDocs Material site styled like the project and keeps it current with every change. |

These skills act on your repo: they push branches, open and merge PRs, and publish releases. They are built for GitHub: GitLab and Bitbucket are not supported. `/busywork:quality-ci` is for frontend projects only.

## Results

Measured on [Portfolio-minimal](https://github.com/xdelmo/Portfolio-minimal), the repo these skills were written for. The split is 2026-12-07, when its CI got the `/busywork:fast-ci` changes (concurrency cancellation, docs-only and post-merge filtering, cache keys) in [PR #725](https://github.com/xdelmo/Portfolio-minimal/pull/725). Each window is 14 days, Monday to Sunday: 23 November to 6 December, and 7 to 20 December.

```
python3 scripts/flow_metrics.py --repo xdelmo/Portfolio-minimal --split 2026-12-07 --days 14 --workflow CI
```

| Metric | Before | After | Change | n before | n after |
|---|---|---|---|---|---|
| CI run on a PR, minutes (median of green runs) | 12.4 | 6.5 | -48% | 58 | 64 |
| PR opened to merged, hours (median) | 0.3 | 0.1 | -64% | 52 | 65 |
| PRs whose first CI run failed, % | 15.4 | 6.2 | -9.2 pp | 52 | 65 |
| PRs merged per week | 26.0 | 32.5 | +25% | 52 | 65 |
| Releases | 7.0 | 5.0 | -29% | 7 | 5 |

Read it with its limits: one maintainer, one repo, two weeks per side, and the other skills were already in use before the split, so this measures the CI change, not the whole plugin. Other work landed in the same days. The numbers will be measured again with 30-day windows.

To measure your own repo, pick the day you adopted a skill:

```
python3 scripts/flow_metrics.py --repo OWNER/NAME --split YYYY-MM-DD [--days 30] [--workflow NAME]
```

It needs Python 3 and an authenticated `gh`, and prints a Markdown table ready to paste.

## Scope

What this repo accepts is in [SCOPE.md](SCOPE.md). Changes per version are in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
