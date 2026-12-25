---
name: improve
description: >-
  Improves a repo on its own, one round at a time: finds an evidenced improvement (UI, broken flows, failing checks, security, debt, open issues, docs), fixes it with docs in a worktree, verifies, ships with green CI, logs the round. Use when the user says "improve the project by yourself", "self-improvement loop", "keep improving the repo", "work on the project on your own", "/loop /busywork:improve", "find what to fix and fix it", even without naming the skill. Not for raising one metric chosen beforehand, and not for an audit that changes nothing.
license: MIT
---

# improve

One round = one improvement = one issue (when the repo uses issues first) = one PR merged with green CI. `/loop` keeps the cycle: each call does a round (or resumes the open one) and schedules the next.

```text
/loop /busywork:improve            rounds until a stop condition (default max 10)
/loop /busywork:improve max 3      at most 3 rounds
/loop 15m /busywork:improve        fixed interval: longer than a CI run, or the wakeups find nothing to do
/busywork:improve dry run          one round without writing anything: pick, issue text and plan
```

## Conventions

Read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). Needed: `merge-method`, `issue-first`, `worktree-dir`, `docs-with-change`, `code-comments`. On the first round (empty state, section "State"), if any is missing, stop before starting `/loop` or changing anything and ask the user to run `/busywork:setup`. Later rounds ask nothing and reuse the values.

- `worktree-dir`: where round worktrees go.
- `issue-first: yes`: every round opens an issue first and the PR says `Closes #N`. `no`: no issue, the PR describes the evidence itself.
- `merge-method`: how the PR is merged, as in `/busywork:merge-prs`.
- `integration-branch`: new branches start from it and their PRs target it (`gh pr create --base <branch>`). With `none`, use the default branch.
- `docs-with-change: yes`: docs that the change makes stale go in the same PR.
- `code-comments`: `avoid` means no comments in new code (only lines a program reads stay); `allow` leaves it to the project style.

## Rules that win over everything

- The project's own instructions apply (branch prefixes, base branch, verification commands). Where the project is more specific, the project wins.
- Never a release: that stays with the user (`/busywork:release`). Never direct pushes to the base or default branch, never `--no-verify`, never `--force`.
- The user's main checkout is never touched: work only in the round's worktree.
- Never weaken a check to make a round pass: existing tests (you may only add), thresholds (Lighthouse, coverage, budgets), CI workflows, hooks and guards stay as they are unless the round's issue is about them.
- A UI or feature change is a round when it takes the project where it already decided to be: a rule in its design or product docs, the pattern of sibling screens, an existing flow that breaks off. `references/search.md` has the test.
- A choice that belongs to the user (a new look, a feature the project does not plan, public copy, a large dependency, anything irreversible) is not a round: log it as "to ask", add it to the digest (`references/digest.md`) and move on.
- On a public repo, a vulnerability of the project that is not publicly known stays out of issues, PRs, commits and the digest. Log it locally as "to ask" and tell the user, who can open a private security advisory.

## State

Outside the repo, so no round dirties the tree: `$HOME/.claude/improve/<owner>-<repo>/` (`gh repo view --json nameWithOwner -q .nameWithOwner | tr / -`).

- `state.json`: `{"rounds": 0, "max": 10, "consecutive_failures": 0, "recent_types": [], "recent_areas": [], "in_progress": null}`. `recent_areas` holds the areas of the last 5 rounds, merged or abandoned. `in_progress` holds issue, branch, worktree, PR and step of the open round. A field missing from an older file starts empty.
- `log.md`: one row per round, `| date | type | area | issue | PR | outcome | lesson |`, outcome `merged`, `abandoned` or `to ask`.
- `STOP`: if the user creates this file, the loop stops at the next round.

## The round

### 0. Preflight

1. Read `state.json` and `log.md` (create them if missing; `max N` in the arguments updates `max`).
2. If `in_progress` is not empty, resume from that step instead of starting a new round: a long ship spans several turns. At step 7, `gh pr view <pr> --json state` and `gh pr checks <pr>` are enough. CI still running: one line to the user and end the turn. PR merged: go to step 8.
3. Read the project's `CLAUDE.md` and extract: base branch, branch prefixes, verification gate, quick check, rules on concurrent suites. Without a GitHub remote, stop: without PRs the cycle makes no sense.
4. Check that no suite or build is already running and no PR of the cycle is still open.

### 1. Stop

Stop if `STOP` exists, if `rounds >= max`, if `consecutive_failures >= 3`, or if the search in step 2 finds no candidate with evidence. To stop: final log row, summary to the user (rounds, merged PRs, abandoned, things to ask with the digest link), then end the cycle: `ScheduleWakeup` with `stop: true` when the loop paces itself, `CronDelete` with the id from `CronList` when `/loop` has an interval (`ScheduleWakeup` does not stop a cron).

### 2-3. Search and pick

Read [`references/search.md`](references/search.md) and follow it: 3 to 8 candidates with evidence, one picked. On `dry run` the round ends there.

When a candidate waits on a user decision, or the digest has a ticked box, read [`references/digest.md`](references/digest.md). The candidate goes in the digest in the same round that finds it, besides the log.

### 4. Issue and worktree

1. Recheck the candidate's evidence (reread the cited lines, rerun the command). If `issue-first` is `yes`, `gh issue create` with the project's template if any: problem, evidence, what will change, how it is verified.
2. `git fetch origin`, then a worktree in `<worktree-dir>/<slug>` with branch `<prefix>/<n>-<topic>` (or `<prefix>/<topic>` without issues) from `origin/<base>`.
3. Install dependencies in the worktree (never symlink another checkout's `node_modules`).
4. Write `in_progress` to `state.json`.

### 5. Change and docs

Make the smallest change that fixes the problem, with a test when the logic is not trivial. Follow `code-comments`. If `docs-with-change` is `yes`, update in the same PR the docs the change makes stale; if the round showed a pattern (a recurring error, a missing guard), write it as a rule in the right project doc.

A bug found during the round but outside its scope stays out of the PR: open a separate issue with its evidence (`file:line`) and note it in the log, so a later round finds it among the open issues. With `issue-first: no`, note it only in the log. An undisclosed vulnerability on a public repo follows its own rule above.

### 6. Verify

First the tests the change touches, then the project's gate, judged by exit code.

For a `ui` round, retake the evidence screenshots at the same widths and themes and compare them with the old ones: a green gate does not say whether a page looks right. For a `feature` round, repeat the steps of the evidence and cover the flow with a test. Update visual snapshots only for the screens the round names, after looking at them.

Then the **revert test**: every test the round added must go red without the change. From the worktree, with `<files>` the non-test files of the change and `<state>` the state folder:

```bash
git add -N <files>
git diff --binary "$(git merge-base HEAD origin/<base>)" -- <files> > <state>/fix.patch
git apply -R <state>/fix.patch
```

Run the new tests, then restore with `git apply <state>/fix.patch`. It counts only if they fail on the behavior the change fixes, not on a missing dependency or browser. For a `test` round, which changes no code, break the covered line by hand (or reintroduce the surviving mutant), check that the test goes red, and restore the line. A test that stays green proves nothing: fix it or abandon the round. Do not use `git stash`: every worktree of the repo shares its stack.

If the gate is red, at most 2 fixes within the round's scope. If it stays red or the fix would leave the scope: abandon the round (step 8).

### 7. Ship

Push, `gh pr create` against the base, wait for green CI, then merge using `merge-method` (see `/busywork:merge-prs` for waiting on CI and merging). With `issue-first: yes` the PR body says `Closes #<n>`. A red CI is read and fixed on the branch (counts in the 2 fixes of step 6); never merge red, never rerun until it passes.

Start every background wait from the main checkout, not from the worktree: step 8 removes the worktree, and a wait running inside it fails even when the PR merged.

### 8. Close

- **Merged**: log row, `consecutive_failures = 0`, type appended to `recent_types` (keep the last 3).
- **Abandoned**: comment on the issue (if any) with what you tried and the lesson, close the PR if it exists (the issue stays open), log row with the lesson, `consecutive_failures += 1`.
- Either way: append the area to `recent_areas` (keep the last 5), remove the worktree once no background command runs inside it (`git worktree remove`), `rounds += 1`, `in_progress = null`, 3-line summary to the user (what, PR, outcome).
- Then `ScheduleWakeup` for the next round (60 to 300 s; longer when waiting on CI) with the same prompt as the `/loop`. When the loop has an interval, its cron does this.
