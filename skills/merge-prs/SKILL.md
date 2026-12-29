---
name: merge-prs
description: Merges open pull requests whose CI is green and resolves their merge conflicts, using the repo's merge method. Use when the user says "merge the PRs", "merge the green PRs", "fix the PR conflicts", "analyze the open PRs", "clear the PR queue", "PR #N has a conflict", "this branch is behind", or asks for PR status before merging. For a version release use /busywork:release.
license: MIT
---

# merge-prs

Gets open pull requests landed: inspects them, merges the green ones, unblocks conflicted or behind ones, and reports the rest with the cause. Never merges without green CI and never decides for the user what goes to production.

## Conventions

Read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). Needed: `merge-method`, `integration-branch`, `keep-release-branches`, `worktree-dir`. If one is missing, stop before changing anything and tell the user to run `/busywork:setup`.

- Merge flag from `merge-method`: `merge` -> `gh pr merge <n> --merge`, `squash` -> `--squash`, `rebase` -> `--rebase`.
- Bringing the base into a conflicted or behind branch: `git merge origin/<base>` for `merge` and `squash`, `git rebase origin/<base>` for `rebase` (then `git push --force-with-lease`, only for `rebase`). Otherwise never force-push.
- `--delete-branch`: used for normal branches. Never for the default branch and long-lived branches (`main`, `master`, `devel`, `develop`). For release branches (`release/*` and any branch the project calls a release branch) never when `keep-release-branches` is `yes`; when it is `no`, use it like for normal branches. If the repo has `delete_branch_on_merge` on, GitHub deletes the head branch itself and the flag is unneeded.
- New worktrees go in `worktree-dir`.

Other rules:

- Release PRs (into the default branch from `integration-branch` or `release/*`) are analyzed and reported, never merged without an explicit yes from the user in this session.
- Red or pending is not green. Never `--admin`, never merge with failing checks, never re-run CI until it passes by luck.
- The project's own instructions may add checks (merge order, ship scripts): follow them.

## The loop

Stay active until every open PR is in one of these states: merged; waiting on the user (release awaiting a yes, conflict whose two sides contradict, draft or stop label, `CHANGES_REQUESTED`, fork PR without push permission, `BLOCKED` by a rule you cannot satisfy); red for a cause you cannot safely fix (reported with the diagnosis).

Redo the full inventory (section 1) every round. While waiting on CI, work on other PRs. The loop also ends when a whole round makes no progress (no merge, no push, no state change): write the summary (section 7). Never end with PRs still green or pending on a CI you are watching.

## 1. Inventory

If the user names PR numbers, work on those only. Otherwise take all open PRs of the current repo:

```bash
gh pr list --state open --json number,title,headRefName,baseRefName,isDraft,isCrossRepository,maintainerCanModify,mergeable,mergeStateStatus,reviewDecision,labels \
  -q '.[] | [.number, .headRefName, .baseRefName, .isDraft, .mergeable, .mergeStateStatus, .reviewDecision, ([.labels[].name] | join(",")), .title] | @tsv'
```

`mergeable` can be `UNKNOWN` right after a push to the base: reread after a few seconds before classifying.

Checks: `gh pr checks <n>` (exit 0 all passed, 8 pending, 1 at least one failed). Exit 0 also happens with no checks at all ("no checks reported") and with a cancelled check, which the list shows as `fail`: never gate a merge on the exit code alone. Read the state column (`gh pr checks <n> | cut -f2`) and merge only when every line is `pass` or `skipping` and at least one is `pass`: only skipped checks usually mean the real CI has not appeared yet. One exception: where the base has required checks (the count in section 3A), a line still `pending` that is not required does not hold the merge. A PR without checks is not green, report it. A job cancelled while queued (no runner) is rerun with `gh run rerun <id> --failed`, not ignored.

A green result can hide a CI that never started: if `.github/workflows/` has workflows triggered on `pull_request` and the PR shows only external checks, count the runs of the head commit:

```bash
sha=$(gh pr view <n> --json headRefOid -q .headRefOid)
gh api "repos/{owner}/{repo}/actions/runs?head_sha=$sha" -q .total_count
```

Zero runs means no CI, so not green: report it instead of merging. A new non-empty commit on the branch unblocks it.

## 2. Classify

| State | Signal | Action |
|---|---|---|
| Draft or held | `isDraft`, label `do-not-merge`/`hold`/`blocked`/`wip`, `[WIP]` in title | skip, report |
| Changes requested | `reviewDecision: CHANGES_REQUESTED` | do not merge, report who asked |
| Release | base default branch from `integration-branch`/`release/*` | analyze, then ask for the yes |
| Green | checks passed, `mergeStateStatus` `CLEAN` or `HAS_HOOKS` | merge (section 4) |
| Pending | `gh pr checks` exit 8 (even if `BLOCKED`: often only the running check blocks) | wait (section 3) |
| Red | failed checks. `UNSTABLE` can also mean that an optional check is still `pending`: with the required ones passed and no `fail` line, that is green | diagnose and report (section 5) |
| Behind | `BEHIND` | bring in the base (section 6), then wait for CI |
| Conflict | `mergeable: CONFLICTING` / `DIRTY` | resolve (section 6), then wait for CI |
| Blocked | `BLOCKED` with all checks green | review required or protection rule: report, do not bypass |
| Not computed | `UNKNOWN` | reread in a few seconds |

With more than one PR, show the table (one row per PR, state and planned action) before acting, then proceed without waiting, except for releases.

## 3. Waiting for CI

Waiting costs tokens only when you poll. In order of preference:

**A. Let GitHub merge (auto-merge).** Only if the repo has auto-merge on and the base has required checks. Without required checks `--auto` merges immediately, even with red or running CI:

```bash
gh api repos/{owner}/{repo} -q .allow_auto_merge
gh api repos/{owner}/{repo}/rules/branches/<base> -q '[.[] | select(.type=="required_status_checks")] | length'
```

If `allow_auto_merge` is true and the count is above 0, run `gh pr merge <n> --auto <merge flag>` (plus `--delete-branch` per the rules above) on each green or pending PR (not releases, not held ones). Then one background wait for all, exiting on the first change:

```bash
prev=$(gh pr list --state open --json number,statusCheckRollup -q '[.[] | {n: .number, s: [.statusCheckRollup[].conclusion]}]')
while sleep 60; do
  now=$(gh pr list --state open --json number,statusCheckRollup -q '[.[] | {n: .number, s: [.statusCheckRollup[].conclusion]}]')
  [ "$now" = "$prev" ] || break
done
```

On notification redo the inventory: merged ones are gone, red ones go to section 5, ones sent behind to section 6.

**B. Otherwise** run the wait in the background, alone in its call, and wait for the notification. Never poll by hand, and do not use `gh pr checks --watch`: started right after a push, it exits before GitHub has created the checks.

```bash
sh <skill folder>/scripts/ci-wait.sh <n>
```

It keeps waiting while there are no checks or only skipped ones. Exit 0 is green, 1 is red (at the first failed or cancelled check), 8 means still not finished after 30 minutes: read the list and report it, never merge on it.

Where the base has required checks, add `--required`, because an optional job stuck in the queue would hold you for nothing. Then read the full list (`gh pr checks <n> | cut -f1,2`) as in section 1: an optional check that failed still stops the merge.

If a required check appears twice, a push run and a pull request run share the commit: trust the one from `gh run list --event pull_request --commit <sha>`.

## 4. Merging

One at a time. After each merge reclassify the others: the base moved, so a green PR may now be `BEHIND` or conflicted.

Finish (CI included) a PR you updated before merging another. If a PR falls behind more than twice because others merge first, put it at the head of the next round and merge nothing else until it lands.

Order: PRs that improve automation (CI, hooks, scripts, guards) first, then features and content; ties go to the oldest.

```bash
gh pr merge <n> <merge flag> </dev/null
```

Run every command that talks to the remote (`gh pr merge`, `git push`, `git pull`, `git fetch`) with `</dev/null` and a 60-second limit from your shell tool's own timeout: git over HTTPS sometimes hangs silently, and the `timeout` command is missing on macOS and Git Bash. One irreversible action per Bash command (merge, tag, tag push, branch deletion separately).

If the repo requires an up-to-date branch and the PR is `BEHIND`, do not use `gh pr update-branch` with a method that differs from `merge-method`: use section 6.

## 5. Red PRs

Never merged. Find the cause and report it in one line:

```bash
gh run list --branch <head> --limit 3
gh run view <run-id> --log-failed | tail -80
```

- Runner infrastructure error ("The job was not acquired by Runner", infra timeout): `gh run rerun <id> --failed`, once.
- Code failure: read the failing test or lint and the PR diff. If the cause is clear and the fix stays within the PR's scope, fix it as in section 6 (worktree, commit, normal push) and wait for CI again. If the cause is ambiguous, the fix changes what the PR does, or the same test fails again after your fix, stop on that PR and report file, test and message.
- A failure that appears only after bringing in the base is a semantic conflict: yours to resolve.

## 6. Conflicts and behind branches

Work in a separate worktree under `worktree-dir`, never in the user's checkout:

```bash
git fetch origin
git worktree list | grep "\[<head>\]"
```

- If the branch is already open in a worktree, work there if it is clean (`git -C <path> status --porcelain` empty); if it has uncommitted changes, leave it alone and report the PR.
- Otherwise create a detached worktree and let `gh` check out the branch (it sets branch and remote correctly, also for forks):

```bash
git worktree add --detach <worktree-dir>/pr-<n> origin/<base>
cd <worktree-dir>/pr-<n> && gh pr checkout <n>
git pull --ff-only
git merge origin/<base>
```

(Use `git rebase origin/<base>` instead of the last line when `merge-method` is `rebase`.) Install dependencies inside the worktree with the project's package manager; never symlink another checkout's `node_modules`.

Fork PRs (`isCrossRepository`): push only if `maintainerCanModify` is true; otherwise report that the author is needed.

**Resolving a conflict means understanding what each side wanted, not picking a side.** For each conflicted file:

1. Read both intentions: `git log --oneline origin/<base> ^HEAD -- <file>` (what entered the base) and `git log --oneline HEAD ^origin/<base> -- <file>` (what the PR does), plus commit messages and linked PRs if needed.
2. Independent changes (nearby lines, each adding something): keep both.
3. Same logic touched: rewrite so it does what both want; if they truly contradict, stop and ask the user with both versions side by side.
4. Generated files and lockfiles: do not merge by hand, take the base version and regenerate.
5. Append-only tables or lists (changelog, spec rows): keep all rows in the right order.

Never `git checkout --ours/--theirs` on a whole file without reading the other side.

After resolving:

```bash
git grep -nE '^(<{7}|={7}|>{7})( |$)'
```

It must print nothing. Run the tests that touch the conflicted files (not the whole suite: CI does that) and the linter if there is one. Commit the merge with the default message plus one line per file on how you resolved it, push normally (never `--force`, except `--force-with-lease` after a rebase), and go back to section 3.

At the end remove every worktree you created (`git worktree remove <path>`), also for PRs left red or held. Keep one only if it holds unpushed work, and then name its path in the summary.

## 7. Final summary

One table, one row per PR:

| PR | Outcome | Notes |
|---|---|---|
| #512 fix/510-menu | merged | conflict in `header.ts` resolved keeping both listeners |
| #514 feat/blog-rss | red | `e2e/rss.spec.ts:22` timeout on WebKit, untouched |
| #515 devel -> main | awaiting your yes | 14 commits, CI green |

Then, for anything that needs the user (release, contradicting conflicts, blocked fork PRs), one line each with the exact action needed.
