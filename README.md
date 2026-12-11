# busywork

Let agents do the busywork. You do the work that matters.

Every repo carries the same chores: a slow CI, PRs waiting to be merged, a release to tag, a README that drifted from the code, docs one change behind. busywork is a Claude Code plugin with eight skills that do those chores the way your repo wants them done, and stop to ask when they cannot know.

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
| `/busywork:merge-prs` | Merges open PRs whose CI is green and resolves their conflicts with the repo's merge method. |
| `/busywork:release` | Opens the release PR from the integration branch to the default branch, then versions, tags, publishes the GitHub Release, closes leftover issues and cleans up. |
| `/busywork:readme` | Creates or updates the README with real screenshots, and aligns the repo description and topics. |
| `/busywork:docs` | Creates a MkDocs Material site styled like the project and keeps it current with every change. |

The skills need the `gh` CLI, authenticated, for anything that touches GitHub.

## Scope

What this repo accepts is in [SCOPE.md](SCOPE.md). Changes per version are in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
