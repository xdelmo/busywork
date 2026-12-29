---
name: cleanup
description: >-
  Removes branches and worktrees whose pull request is already merged, without losing work: previews the plan, deletes local ones after a yes, explains the doubtful cases, prepares the command for the remote ones. Use when the user says "clean up the branches", "delete merged branches", "remove old worktrees", "too many branches", "which branches can I delete?", "prune the repo", even if they name only branches or only worktrees. Not for merging PRs and not for publishing a release.
license: MIT
---

# cleanup

`scripts/cleanup.py`, in this skill's folder, decides what is safe to remove. Trust it over `git branch --merged`, which lists a branch just created and misses one merged with squash.

## Conventions

Read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). Needed: `integration-branch`, `keep-release-branches`. If one is missing, stop before changing anything and tell the user to run `/busywork:setup`.

- `integration-branch`: with a branch name, pass `--integration <branch>`. With `none`, omit it.
- `keep-release-branches: yes`: pass nothing, release branches (`release/*`, `archive/*`, and names like `chore/release-v1.2.0`) are kept. `no`: pass `--release-branches`, so merged ones are treated like the others.

The default branch, `main`, `master`, `devel`, `develop` and `gh-pages` are always kept. If the project protects other branches (its `CLAUDE.md` or release doc says so), pass `--keep <branch>` for each.

## 1. Preview

```bash
python3 <skill folder>/scripts/cleanup.py [--integration devel] [--release-branches] [--keep v2]
```

Use `python` where `python3` does not start. Without `--apply` nothing is deleted. The script lists a branch for removal only when its tip is inside a merged PR and its worktree, if any, is clean, unlocked and unused.

Show the plan. If the user only asked what can go, stop here.

For several repos, only when the user asks, pass their folders; the ones that are not repos are skipped. The options apply to all of them, so run repos with different conventions separately.

`SKIPPED` means the script stopped on that repo: report the error (often `gh` not authenticated, or an origin outside GitHub).

## 2. Remove local ones

After the user's yes, run the same command with `--apply`.

On systems where the script cannot see which folders are open in other programs (Windows), it removes no worktree and lists them under "To decide". Ask the user to confirm that nothing is using them, then go on as in section 4.

## 3. Remote branches

The script never deletes from origin: it prints one `git push origin --delete ...` per repo. Show it and ask for one yes for all of them. After the yes, run the script again without `--apply` and use the fresh command, since someone may have pushed in the meantime.

Run the command as printed, with the names written out. If a hook or a branch rule refuses a name, drop that name and say so.

## 4. Cases to decide

"To decide" lists branches that hold work, or might. For each, say what it contains and what you recommend, then let the user choose:

| Reason | What to look at |
|---|---|
| no PR, own commits | `git log --oneline origin/<base>..<branch>`: work to finish or an abandoned try? |
| no PR, no commits of its own | often just created: ask before removing it |
| PR closed without merging | was the work dropped, or redone elsewhere? |
| later commits after the merge | those commits are in no PR: they usually need a new one |
| uncommitted or git-ignored files | which files; for a `.env` give only the name, never the content |
| checked out in the main checkout | suggest `git switch <base>`, then run the script again |
| in use (the program is named) or locked | leave it: another session may be working there |

`[also on origin]` means the branch has an unmerged copy there too: removing the local one does not remove that copy, so say it.

With more than five cases, group them by recommendation.

After the choice, use `git worktree remove <path>` and `git branch -D <branch>`. Add `--force` only if the user said the listed files can be lost.

## 5. Summary

Say how many branches and worktrees went, which cases wait for a choice, and the command for the remote ones. The script prints the hash of each removed branch: `git branch <name> <hash>` brings one back.
