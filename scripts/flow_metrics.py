#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

DASH = "–"
RUN_CAP = 1000


def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def in_window(ts, start, end):
    return bool(ts) and start <= parse(ts) < end


def median(values):
    if not values:
        return None
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def _pr_runs(runs):
    return [r for r in runs if r.get("event") == "pull_request" and r.get("status") == "completed"]


def ci_minutes(runs, start, end):
    return [
        (parse(r["updated_at"]) - parse(r["run_started_at"])).total_seconds() / 60
        for r in _pr_runs(runs)
        if r.get("conclusion") == "success" and in_window(r["run_started_at"], start, end)
    ]


def _merged(prs, start, end):
    return [p for p in prs if in_window(p.get("merged_at"), start, end)]


def merge_hours(prs, start, end):
    return [(parse(p["merged_at"]) - parse(p["created_at"])).total_seconds() / 3600 for p in _merged(prs, start, end)]


def red_first(prs, runs, start, end):
    first = {}
    for r in sorted(_pr_runs(runs), key=lambda r: r["run_started_at"]):
        first.setdefault(r["head_branch"], r)
    red = seen = 0
    for p in _merged(prs, start, end):
        r = first.get(p["head"]["ref"])
        if r is None:
            continue
        seen += 1
        red += r.get("conclusion") == "failure"
    return red, seen


def releases(rels, start, end):
    return sum(1 for r in rels if in_window(r.get("published_at"), start, end))


def _fmt(v):
    return DASH if v is None else f"{v:.1f}"


def _change(before, after, points):
    if before is None or after is None:
        return DASH
    if points:
        return f"{after - before:+.1f} pp"
    if before == 0:
        return DASH
    return f"{(after - before) / before * 100:+.0f}%".replace("+0%", "0%")


def table(rows):
    lines = ["| Metric | Before | After | Change | n before | n after |", "|---|---|---|---|---|---|"]
    for row in rows:
        label, before, after, nb, na = row[:5]
        points = len(row) > 5 and row[5]
        lines.append(f"| {label} | {_fmt(before)} | {_fmt(after)} | {_change(before, after, points)} | {nb} | {na} |")
    return "\n".join(lines)


def gh(path):
    out = subprocess.run(
        ["gh", "api", "--paginate", path, "--jq", ".[]" if "/runs" not in path else ".workflow_runs[]"],
        capture_output=True,
        text=True,
    )
    if out.returncode:
        raise RuntimeError(out.stderr.strip() or f"gh api {path} failed")
    return [json.loads(line) for line in out.stdout.splitlines() if line.strip()]


def total(path):
    out = subprocess.run(["gh", "api", path, "--jq", ".total_count"], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(out.stderr.strip() or f"gh api {path} failed")
    return int(out.stdout.strip() or 0)


def pick_workflow(repo, name):
    flows = subprocess.run(
        ["gh", "api", f"repos/{repo}/actions/workflows", "--jq", ".workflows[] | [.id, .name] | @tsv"],
        capture_output=True,
        text=True,
    )
    if flows.returncode:
        raise RuntimeError(flows.stderr.strip())
    pairs = [line.split("\t", 1) for line in flows.stdout.splitlines() if line]
    if name:
        match = [p for p in pairs if p[1] == name]
        if not match:
            raise RuntimeError(f"no workflow named {name!r} in {repo}")
        return match[0]
    return max(pairs, key=lambda p: total(f"repos/{repo}/actions/workflows/{p[0]}/runs?per_page=1"))


def load_runs(repo, flow_id, start, end):
    day = timedelta(days=1)
    runs = gh(
        f"repos/{repo}/actions/workflows/{flow_id}/runs?event=pull_request&per_page=100"
        f"&created={start.date()}..{(end - day).date()}"
    )
    if len(runs) >= RUN_CAP:
        print(f"warning: GitHub returns at most {RUN_CAP} runs per query, use fewer --days", file=sys.stderr)
    return runs


def measure(prs, runs, rels, start, end):
    minutes = ci_minutes(runs, start, end)
    hours = merge_hours(prs, start, end)
    red, seen = red_first(prs, runs, start, end)
    weeks = (end - start).days / 7
    return {
        "ci": (median(minutes), len(minutes)),
        "merge": (median(hours), len(hours)),
        "red": (red / seen * 100 if seen else None, seen),
        "rate": (len(hours) / weeks, len(hours)),
        "releases": (float(releases(rels, start, end)), releases(rels, start, end)),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare a repo's delivery flow before and after a date.")
    ap.add_argument("--repo", required=True, help="OWNER/NAME")
    ap.add_argument("--split", required=True, help="YYYY-MM-DD, first day of the after window")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--workflow", help="workflow name (default: the one with the most runs)")
    args = ap.parse_args(argv)
    if not shutil.which("gh"):
        print("error: the gh CLI is required (https://cli.github.com)", file=sys.stderr)
        return 2
    split = datetime.strptime(args.split, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    span = timedelta(days=args.days)
    available = (datetime.now(timezone.utc) - split).days
    if available < 1:
        print("error: --split must be at least one day in the past", file=sys.stderr)
        return 2
    if available < args.days:
        print(f"note: only {available} full days after the split, both windows shortened to {available}", file=sys.stderr)
        span = timedelta(days=available)
    before, after = (split - span, split), (split, split + span)
    try:
        flow_id, flow_name = pick_workflow(args.repo, args.workflow)
        runs = load_runs(args.repo, flow_id, *before) + load_runs(args.repo, flow_id, *after)
        prs = gh(f"repos/{args.repo}/pulls?state=closed&per_page=100")
        rels = gh(f"repos/{args.repo}/releases?per_page=100")
    except RuntimeError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    b, a = measure(prs, runs, rels, *before), measure(prs, runs, rels, *after)
    labels = [
        ("ci", f"{flow_name} run on a PR, minutes (median of green runs)", False),
        ("merge", "PR opened to merged, hours (median)", False),
        ("red", "PRs whose first CI run failed, %", True),
        ("rate", "PRs merged per week", False),
        ("releases", "Releases", False),
    ]
    print(f"{args.repo}, before {before[0].date()} to {before[1].date()}, after {after[0].date()} to {after[1].date()}\n")
    print(table([(label, b[k][0], a[k][0], b[k][1], a[k][1], pts) for k, label, pts in labels]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
