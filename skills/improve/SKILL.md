---
name: improve
description: >-
  Improves a repo on its own, one round at a time: finds an evidenced improvement, fixes it with docs in a worktree, verifies, ships with green CI, logs the round. Use when the user says "improve the project by yourself", "self-improvement loop", "keep improving the repo", "work on the project on your own", "/loop /busywork:improve", "find what to fix and fix it", even without naming the skill. Not for raising one metric chosen beforehand, and not for an audit that changes nothing.
license: MIT
---

# improve

One round = one improvement = one issue (when the repo uses issues first) = one PR merged with green CI. `/loop` keeps the cycle: each call does a round (or resumes the open one) and schedules the next.

```text
/loop /busywork:improve            rounds until a stop condition (default max 10)
/loop /busywork:improve max 3      at most 3 rounds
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
- A choice that belongs to the user (changes the product, public copy, design, a large dependency, anything irreversible) is not a round: write it in the log as "to ask" and move on.

## State

Outside the repo, so no round dirties the tree: `$HOME/.claude/improve/<owner>-<repo>/` (`gh repo view --json nameWithOwner -q .nameWithOwner | tr / -`).

- `state.json`: `{"rounds": 0, "max": 10, "consecutive_failures": 0, "recent_types": [], "in_progress": null}`. `in_progress` holds issue, branch, worktree, PR and step of the open round.
- `log.md`: one row per round, `| date | type | issue | PR | outcome | lesson |`, outcome `merged`, `abandoned` or `to ask`.
- `STOP`: if the user creates this file, the loop stops at the next round.

## The round

### 0. Preflight

1. Read `state.json` and `log.md` (create them if missing; `max N` in the arguments updates `max`).
2. If `in_progress` is not empty, resume from that step instead of starting a new round: a long ship spans several turns.
3. Read the project's `CLAUDE.md` and extract: base branch, branch prefixes, verification gate, quick check, rules on concurrent suites. Without a GitHub remote, stop: without PRs the cycle makes no sense.
4. Check that no suite or build is already running and no PR of the cycle is still open.

### 1. Stop

Stop if `STOP` exists, if `rounds >= max`, if `consecutive_failures >= 3`, or if the search in step 2 finds no candidate with evidence. To stop: final log row, summary to the user (rounds, merged PRs, abandoned, things to ask), then `ScheduleWakeup` with `stop: true`.

### 2. Search

Look for 3 to 8 candidates in these sources, cheapest first:

- **Open issues** (`gh issue list --state open`): small and clear ones first; skip those waiting on a user decision.
- **Measurable checks**: failing or flaky lint and tests, build warnings, bundle size, Lighthouse, axe, `npm audit`, CI times (`gh run list`). Run only what the project says it can run without hogging the machine, one at a time.
- **Code and debt**: TODO/FIXME, dead code, duplication, files over the project's limits, outdated dependencies (patch and minor).
- **Docs and lessons**: rules in `CLAUDE.md` or design docs that the code does not follow; docs describing commands or files that no longer exist.

Each candidate has: title, **evidence** (`file:line`, command output, issue number: without evidence it is not a candidate), type (`automation`, `test`, `perf`, `a11y`, `debt`, `docs`, `dependencies`, `bug`), estimated size in lines. Discard those already in the log (merged, abandoned or to ask) unless the evidence changed.

### 3. Pick

One candidate only:

1. small (at most ~200 diff lines) and with undoubtable evidence;
2. `automation` first (CI, hooks, scripts, guards): every later round benefits;
3. if the last 2 entries of `recent_types` share a type, pick a different type;
4. on ties, the one that removes the most risk for the end user.

On `dry run`, stop here: write the chosen candidate, the discarded ones with reasons, the issue text and the plan (files, tests, docs to touch). Create no issue, branch, worktree or PR and write no state.

### 4. Issue and worktree

1. Recheck the candidate's evidence (reread the cited lines, rerun the command). If `issue-first` is `yes`, `gh issue create` with the project's template if any: problem, evidence, what will change, how it is verified.
2. `git fetch origin`, then a worktree in `<worktree-dir>/<slug>` with branch `<prefix>/<n>-<topic>` (or `<prefix>/<topic>` without issues) from `origin/<base>`.
3. Install dependencies in the worktree (never symlink another checkout's `node_modules`).
4. Write `in_progress` to `state.json`.

### 5. Change and docs

Make the smallest change that fixes the problem, with a test when the logic is not trivial. Follow `code-comments`. If `docs-with-change` is `yes`, update in the same PR the docs the change makes stale; if the round showed a pattern (a recurring error, a missing guard), write it as a rule in the right project doc.

### 6. Verify

First the tests the change touches, then the project's gate, judged by exit code. If red, at most 2 fixes within the issue's scope. If it stays red or the fix would leave the scope: abandon the round (step 8).

### 7. Ship

Push, `gh pr create` against the base, wait for green CI, then merge using `merge-method` (see `/busywork:merge-prs` for waiting on CI and merging). With `issue-first: yes` the PR body says `Closes #<n>`. A red CI is read and fixed on the branch (counts in the 2 fixes of step 6); never merge red, never rerun until it passes.

### 8. Close

- **Merged**: log row, `consecutive_failures = 0`, type appended to `recent_types` (keep the last 3).
- **Abandoned**: comment on the issue (if any) with what you tried and the lesson, close the PR if it exists (the issue stays open), log row with the lesson, `consecutive_failures += 1`.
- Either way: remove the worktree (`git worktree remove`), `rounds += 1`, `in_progress = null`, 3-line summary to the user (what, PR, outcome).
- Then `ScheduleWakeup` for the next round (60 to 300 s; longer when waiting on CI) with the same prompt as the `/loop`.
