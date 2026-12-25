---
name: fast-ci
description: >-
  Speeds up slow GitHub Actions CI: concurrency cancellation, docs-only and post-merge filtering, correct cache keys, balanced shards. Use when the user says "CI is slow", "speed up the CI", "cancel old runs", "skip CI on docs PRs", "fix the cache keys", "balance the shards", or when a repo's workflows lack concurrency, run heavy build/E2E jobs on docs-only PRs or post-merge pushes, or key browser caches on the full lockfile.
license: MIT
---

# Fast CI

Audit, tighten, and port fast GitHub Actions CI workflows for any repository without weakening quality gates.

Before changing anything, read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). If the section or any entry this skill uses is missing, stop and tell the user to run `/busywork:setup`. Then follow it:

- `issue-first: yes`: open a GitHub issue first and have the PR close it with `Closes #N`.
- `integration-branch`: new branches start from it and their PRs target it (`gh pr create --base <branch>`). With `none`, use the default branch.
- `worktree-dir`: create the worktree for the change there.
- `merge-method`: merge the PR with that method.
- `docs-with-change: yes`: update the CI docs in the same branch.

## 1. Measure before editing

- Inspect `.github/workflows/*.yml`, branch protections/rulesets (`gh api repos/OWNER/REPO/rulesets` for `required_status_checks`), and deploy hooks (Netlify, Vercel, Pages).
- Pull timings for recent `pull_request` (code and docs) and `push` runs (`gh run list -R OWNER/REPO -L 20` and `gh api repos/OWNER/REPO/actions/runs/<id>/jobs?per_page=100`). Separate **queue time** from **run time** per job and step.
- Check total concurrent jobs against the runner pool ceiling (20 concurrent jobs on GitHub's free tier for public repos): oversized matrices and duplicate post-merge runs cause runner starvation.

*Done when*: baseline wall-clock times (code PR, docs PR, post-merge `push`), slowest steps, and exact required check names are recorded.

## 2. Apply language-agnostic guardrails

Apply these structural fixes in `.github/workflows/` before touching stack-specific steps:

- **Cancel superseded runs**: add `concurrency: { group: <workflow>-${{ github.ref }}, cancel-in-progress: true }` on verification workflows. Keep `cancel-in-progress: false` on deploy jobs that must finish.
- **Limit every job**: set `timeout-minutes` at job level (a limit on a step does not cover the job). Without it a stuck job holds the PR and a runner for GitHub's default of 6 hours. Use about 3 times the slowest normal run from step 1, at least 5 minutes, so a slow runner does not turn a good run red. A job that calls a reusable workflow (`uses:`) cannot have it: set it inside the called workflow.
- **Keep manual escape hatches**: add `workflow_dispatch:` to run the full suite on demand on any branch.
- **Classify changes instead of `paths-ignore:`**: `paths-ignore:` skips the whole workflow and leaves ruleset-required checks (`ci-ok`) pending forever. Add an initial `changes` (`Detect Changes`) job (`permissions: { contents: read, pull-requests: read }`) that outputs booleans for downstream jobs:
  - `pull_request`: query `gh api --paginate "repos/$GH_REPO/pulls/$PR_NUMBER/files"` and capture both `.filename` and `.previous_filename` (for renames/deletions).
  - `push`: query `gh api "repos/$GH_REPO/compare/$BEFORE...$AFTER"`; fall back to full code checks when `BEFORE` is all-zeros, the API fails, or `(.files | length) >= 300`.
  - Allowlist safe docs/meta paths explicitly (`*.md`, `LICENSE`, `docs/`, `mkdocs.yml`, `.agents/`, `.claude/` excluding executable scripts/tests, `.github/ISSUE_TEMPLATE/`, non-CI workflows); treat any empty file list or unrecognized path as full code (`fail-safe`).
  - Route by event and paths:
    - Docs-only PR → fast checks only (branch name, doc/secret checks, zero-dep workflow guards); skip dependency install, build, E2E, and perf.
    - Check-only PR (linter config, hooks, test-only tooling) → run lint/unit/script checks; skip build, E2E, and perf.
    - Post-merge `push` on protected/integration branches → run `check` + `build` (or unit tests); skip heavy E2E/perf suites already gated on the PR.
- **Keep the ruleset gate healthy**: keep the exact aggregator job name (`ci-ok` or `CI ok`) with `if: always()`, failing only on `contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')` — allow `skipped`.
- **Keep event inputs safe**: pass `github.event.*`, `github.head_ref`, and `inputs.*` only as the entire value of an `env:` key, then read `"$VAR"` in shell scripts.
- **Preserve external deploys**: keep `[skip ci]` out of release commits when external hosting (Netlify, Vercel, etc.) skips deploys on it; rely on `push` filtering in `changes` instead.

*Done when*: workflow YAML parses cleanly, input-safety checks pass, and every required ruleset check still reports on every PR and `push`.

## 3. Optimize stack caching, parallelism, and sharding

Read [`REFERENCE.md`](REFERENCE.md) for the repository's stack (JS/TS, Playwright, Lighthouse, Python, Go, Rust, JVM, .NET, Docker) and apply only the optimizations that target the bottlenecks measured in Step 1.

*Done when*: dependency and tool/browser caches are keyed cleanly (never invalidating heavy browser binaries on unrelated lockfile bumps), install overhead on cache hits is minimized, and shard counts/worker counts match runner vCPUs without flakiness.

## 4. Verify live on PR and merge

- Run local checks (`lint`, unit/script tests, workflow syntax/input guards) and update the repository's CI documentation in the same branch when `docs-with-change` is `yes`.
- Open the PR (with `Closes #N` when `issue-first` is `yes`), inspect every job's queue and run time via `gh api .../actions/runs/<id>/jobs?per_page=100`, and resolve any flakiness or contention from logs before merging.
- Merge using the `merge-method` entry, wait for the post-merge `push` CI run on the base branch to pass, and report measured Before vs After timings for both PR and merge CI.

*Done when*: PR CI and post-merge `push` CI are both green with verified timings.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Using `paths-ignore:` on a ruleset-required workflow | Replace with a `changes` job so `ci-ok` always completes |
| Failing `ci-ok` on `skipped` | Check only `failure` and `cancelled` in `ci-ok` |
| Keying Playwright browser caches on the full lockfile | Key on the installed `@playwright/test` version |
| Over-subscribing workers with software WebGL (SwiftShader) | Keep `workers: 2` on Chromium/Android when tests use WebGL on 4-vCPU runners |
| Putting `${{ github.event.* }}` inside `run:` or `concurrency.group` | Pass event payloads through `env:` and group concurrency by `github.ref` |
| Adding `[skip ci]` to release bumps | Keep post-merge CI fast via `changes` so external deploy hooks still fire |
