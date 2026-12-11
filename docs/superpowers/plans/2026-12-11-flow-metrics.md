# Flow metrics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** a script that measures a repo's delivery flow before and after a date, and a README Results section produced by it.

**Architecture:** one file `scripts/flow_metrics.py`: pure functions over plain dicts (as returned by the GitHub REST API) plus a thin `gh api --paginate` loader and a CLI. Tests use dict fixtures, no network.

**Tech Stack:** Python 3 standard library, `gh` CLI, `unittest` (as `scripts/test_check_skills.py`).

**Spec:** `docs/superpowers/specs/2026-12-11-flow-metrics-design.md`

## Global Constraints

- Standard library and `gh` only; no comments in code; runs on macOS, Linux, Windows Git Bash.
- Both windows have `--days` days (default 30): before = [split - days, split), after = [split, split + days).
- Every figure shows its `n`; a metric with no data prints `–`, never 0.

## Review Focus

- A window with no runs or PRs: the row prints `–` and the change `–`, no crash (test `test_empty_window`).
- Timestamps with `Z` suffix parse as UTC (test `test_parse_z`).
- A PR whose branch had no CI run is left out of the red-first share, not counted as green (test `test_first_run_missing`).
- `gh` missing or not authenticated: exit 2 with one-line message, no traceback.
- Runs that are not `pull_request` or not completed are ignored for duration.

---

### Task 1: pure metrics and table

**Files:** Create `scripts/flow_metrics.py`, `scripts/test_flow_metrics.py`

**Interfaces (produces):**
- `parse(ts: str) -> datetime`
- `in_window(ts: str, start: datetime, end: datetime) -> bool`
- `median(values: list[float]) -> float | None`
- `ci_minutes(runs, start, end) -> list[float]`: successful `pull_request` runs started in window, minutes from `run_started_at` to `updated_at`
- `merge_hours(prs, start, end) -> list[float]`: PRs merged in window, hours from `created_at` to `merged_at`
- `red_first(prs, runs, start, end) -> tuple[int, int]`: (PRs whose first `pull_request` run on `head.ref` failed, PRs with any run), for PRs merged in window
- `releases(rels, start, end) -> int` by `published_at`
- `table(rows: list[tuple[str, float|None, float|None, int, int] | tuple[..., bool]]` (optional 6th item: change in percentage points)`) -> str`: Markdown, columns Metric, Before, After, Change, n before, n after

- [ ] Write tests: median odd/even/empty; `test_parse_z`; `test_empty_window`; ci_minutes filters event/conclusion; merge_hours; red_first incl. `test_first_run_missing`; table formats `–` for None.
- [ ] Run `python3 -m unittest scripts/test_flow_metrics.py` → FAIL
- [ ] Implement, run → PASS

### Task 2: loader and CLI, run on Portfolio-minimal, README

**Files:** Modify `scripts/flow_metrics.py`, `README.md`, `CLAUDE.md` (layout line)

- [ ] `main(argv)`: `--repo`, `--split`, `--days 30`, `--workflow` (default: workflow with most runs); loads `actions/workflows/{id}/runs?created=>=START`, `pulls?state=closed`, `releases` via `gh api --paginate --jq '.[]'` style calls; prints the table and a header line with windows.
- [ ] Find the split date in Portfolio-minimal history (first commit adding `concurrency` with `cancel-in-progress` to `ci.yml`), run the script, paste output into README `## Results` with the command, the date's meaning and caveats.
- [ ] `python3 scripts/check_skills.py` and the unit tests pass; commit; PR `Closes #26`.
