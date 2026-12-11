# Flow metrics in the README: design

Issue #26.

## Why

The README says what each skill does but proves nothing. Two readers need evidence:

- a developer deciding whether to install the plugin wants to know what it would change on their repo;
- a recruiter or tech lead looking at the author's work wants to see that the result is measured, not claimed.

## Goals

- A script that measures a repository's delivery flow before and after a date, which anyone can run on their own repo.
- A Results section in the README with the numbers measured on Portfolio-minimal (public, where the skills were born), and the exact command that produced them.

## Non-goals

- No dashboard, no CI job that refreshes the numbers, no badge.
- No new dependency: Python standard library and the `gh` CLI only.
- No eval of skill quality (that is `skill_novelty.py`).

## Anti-goals

- Cherry-picked windows: both windows have the same length and the README states them.
- Numbers without their sample size: every figure shows its `n`.
- Causation claims: the README says what changed in the window, one maintainer, one repo, other changes landed too.
- Hiding a bad result: if a metric got worse or did not move, the README shows it anyway.

## Approaches

- A, a hand-written Results table: fast, but the numbers go stale and nobody can reproduce them.
- **B, a measuring script plus a generated Results section (chosen)**: the developer runs it on their repo, the tech lead can rerun the README's numbers. More work, and it needs a credible adoption date.
- C, skill evals with and without the skill on sample repos: measures skill quality, not the workflow, and costs the most.

## Design

`scripts/flow_metrics.py --repo OWNER/NAME --split YYYY-MM-DD [--days 30] [--workflow NAME]`

- Two windows of `--days` days each, ending and starting at `--split`.
- Data through `gh api` (paginated): workflow runs, merged pull requests, releases.
- Metrics per window:
  - median duration of successful `pull_request` runs of the workflow (default: the workflow with the most runs), from `run_started_at` to `updated_at`;
  - median hours from PR opened to merged;
  - share of merged PRs whose first CI run failed (first run per head branch, by `run_started_at`);
  - merged PRs per week and releases in the window.
- Output: a Markdown table (metric, before, after, change, n before, n after) on stdout, ready to paste.
- Pure functions (windowing, median, first-run failure, table) are separate from the `gh` calls and tested in `scripts/test_flow_metrics.py` with fixtures, no network, like `test_check_skills.py`.
- Runs on macOS, Linux and Windows Git Bash; no comments in code.

README: a `## Results` section after Skills with the table for Portfolio-minimal, the command, the split date and what it marks, and a caveats paragraph. CLAUDE.md layout gets one line for the script.

## Left to the builder

- The split date for Portfolio-minimal: the date the busywork-style CI changes (concurrency, docs-only filtering, cache keys) landed there, found in its git history and named in the README. If no single date fits all metrics, use the fast-ci one and say so.
- Workflow name for the portfolio: `CI`.
