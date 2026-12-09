---
name: setup
description: Sets up the repo conventions the busywork skills follow (merge method, issue-first, release branches, worktree folder, docs, code comments) and writes them to the project's CLAUDE.md. Use once per repo before the other busywork skills, when a busywork skill asks for it, or when the user wants to change how the agent merges, branches or documents in this repo.
license: MIT
---

# Setup

The other busywork skills never guess how a repo works. They read a `## Repo conventions` section from the project's agent instructions. This skill writes that section.

## The section

```markdown
## Repo conventions

- merge-method: merge
- issue-first: yes
- keep-release-branches: yes
- worktree-dir: .claude/worktrees
- docs-with-change: yes
- code-comments: avoid
```

| Entry | Values | Default | What it controls |
|---|---|---|---|
| `merge-method` | `merge`, `squash`, `rebase` | `merge` | How pull requests are merged, and how a branch takes in its base on conflicts (`git merge` for `merge` and `squash`, `git rebase` for `rebase`). |
| `issue-first` | `yes`, `no` | `yes` | Every bug or change becomes a GitHub issue before work starts, and the PR closes it with `Closes #N`. |
| `keep-release-branches` | `yes`, `no` | `yes` | Release branches are never deleted, locally or on the remote. |
| `worktree-dir` | relative path | `.claude/worktrees` | Where new git worktrees go. The folder must be in `.gitignore`. |
| `docs-with-change` | `yes`, `no` | `yes` | Docs that a change makes stale are updated in the same branch and PR. |
| `code-comments` | `avoid`, `allow` | `avoid` | Whether new code gets comments. With `avoid`, only lines a program reads stay (shebangs, linter directives, license headers). |

## Steps

1. **Find the file.**
   - `CLAUDE.md` at the repo root. If it is a symlink, edit the file it points to and leave the link alone.
   - If there is no `CLAUDE.md` but there is an `AGENTS.md`, use `AGENTS.md`, following its symlink the same way.
   - If neither exists, create `CLAUDE.md`.
   - If both are regular files with different content, use `CLAUDE.md` and tell the user that `AGENTS.md` was left as is.
2. **Read the current values.** If the file already has a `## Repo conventions` section, read its entries. They are the starting values; entries it lacks start from the defaults.
3. **Ask.** Ask about every entry in one message: the table above with the current value of each, and the question "Which ones should change?". If the user already said what they want (for example "use the defaults" or "set merge-method to squash"), apply it without asking.
4. **Write.** The section runs from its heading to the next `## ` heading or the end of the file. Replace it in place, or append it at the end of the file. If there are several, write the result into the first and delete the others. Keep exactly one `## Repo conventions` section, in the order of the table, and touch nothing else in the file.
5. **Worktree folder.** If `worktree-dir` is not ignored by git (`git check-ignore -q <dir>/x` fails), add it to `.gitignore`.
6. **Report.** Show the section as written and the file it went to.

## Rules for the other skills

Every busywork skill that depends on a convention reads it from this section. When an entry it needs is missing, it stops before changing anything and tells the user to run `/busywork:setup`.
