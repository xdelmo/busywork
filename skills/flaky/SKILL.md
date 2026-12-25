---
name: flaky
description: >-
  Finds flaky tests, the ones that failed and passed on the same commit in GitHub Actions, then measures how often each fails, fixes the cause and proves the fix. Use when the user says "flaky tests", "unstable tests", "this test fails at random", "CI fails and passes when I rerun it", "find tests that only pass on retry", "why does CI go red for no reason". Not for a test that always fails and not for a slow CI.
license: MIT
---

# flaky

A test is flaky when the same commit gives both outcomes. Retries hide it: the CI stays green until the day it blocks an unrelated PR.

## Conventions

Read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). Needed: `issue-first`, `integration-branch`, `worktree-dir`, `merge-method`, `docs-with-change`, `code-comments`. If one is missing, stop before changing anything and tell the user to run `/busywork:setup`.

- `issue-first: yes`: section 2 opens issues, and the PR of a fix says `Closes #N`. `no`: skip section 2 and give the list in the report.
- `integration-branch`: a fix starts from it and its PR targets it. With `none`, use the default branch.
- `worktree-dir`: do the fix in a worktree there. `merge-method`: how its PR is merged.
- `docs-with-change: yes`: if the cause is a pattern other tests can repeat, write it as a rule in the project's testing doc, in the same PR.
- `code-comments`: `avoid` means no comments in the code you write.

## 1. Find them

```bash
python3 <skill folder>/scripts/flaky.py [--repo owner/name] [--days 7] [--limit 60]
```

Use `python` where `python3` does not start. The script only reads: it compares the attempts of each job on the same commit and reads the annotations GitHub keeps on them.

- **Unstable tests**: named by the CI. Tests that passed on an automatic retry inside a green job appear only with Playwright's `github` reporter. Tests from a job that someone reran appear with any reporter that writes annotations.
- **Jobs that failed, then passed, with no test named**: open the failed attempt (`gh run view <run> --attempt 1 --log-failed`) and look for the test. Skip a gate job such as `ci-ok`, which only repeats the outcome of the others.
- **Runner failures left out**: machines lost by GitHub, not tests.

If the first line says that fewer commits were read than exist, raise `--limit` or say so in the report. An empty list with a runner that retries on its own and writes no annotations proves nothing: say that too, and suggest the reporter that would show them.

If the user named the test, skip the scan and go to section 3. If they only asked for the list, report it and stop after section 2.

## 2. One issue per test

For tests seen in at least 2 runs, open an issue titled `flaky: <file> › <test>` with the run links, the browsers or jobs where it failed, and the first error line. Search first (`gh issue list --state open --search "<test> in:title"`): if there is one, comment on it with the new runs. A test seen once goes in the report only.

## 3. Measure

Repeat the test alone, with retries off, in the environment where it failed (same browser, same OS when possible), and count the failures:

| Runner | Command |
|---|---|
| Playwright | `npx playwright test <file>:<line> --project=<name> --repeat-each=20 --retries=0` |
| Go | `go test -run '^TestName$' -count=20 ./pkg` |
| Others | a shell loop of 20 runs of that one test, counting the non-zero exits |

Passes count only if the run reaches the step that failed. Print what the test touches there, or break that step on purpose and see the test go red: the same test can take another path on another OS (on macOS, WebKit skips links with `Tab`, so a keyboard test never got to the link that failed on Linux).

If it never fails alone, bring back what CI has and the local run does not: the whole file (order and shared state), the same number of workers, a slower CPU, another timezone. If it still does not fail, measure in CI on a branch.

Done when you have a rate, `failures / runs`, or a written reason why it could not be reproduced.

## 4. Fix the cause

Read the trace or the log of the failed attempt before touching the test. Usual causes: asserting before the page or the data has settled, one event read in place of the final state, order or data shared between tests, real clock or random values, a fixed port, a real network call.

The bug can be in the product: a race that a test sees one time in 20 reaches users too. Then fix the product and keep the test as it is.

A longer timeout, a fixed sleep, one more retry, a skip or a weaker assertion hides the failure. Use one only if the user chooses it, with an issue that stays open.

## 5. Prove it

Repeat the measure with the fix, in the same environment. The old test must fail under that same measure, simulated or real: if it passes too, the measure proves nothing about the fix. Zero failures count only over enough runs: about 3 divided by the rate from section 3. A test that failed 1 time in 20 needs 60 clean runs; 20 clean runs would happen by luck more than a third of the time.

Then follow the project's flow: branch, PR with the rate before and after, green CI, merge with `merge-method`.

If flaky tests keep entering with new PRs, suggest a CI job that repeats only the test files a PR adds or changes, 5 times each.

## 6. Report

One row per test: name, runs where it failed, rate before and after, cause, issue or PR. Then what was not reproduced, and what the scan could not see.
