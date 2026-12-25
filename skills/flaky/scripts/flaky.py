#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

RUN = re.compile(r"/actions/runs/(\d+)")
TEST = re.compile(r"^\s*(?:\d+\) )?(?:\[([^\]]+)\] › )?(\S.*?):\d+:\d+ › (.+?)[\s─]*$")
COUNT = re.compile(r"^\s*\d+ (failed|flaky|interrupted|skipped|did not run|passed)\b")
INFRA = re.compile(r"not acquired by Runner|lost communication|shutdown signal|operation was canceled", re.I)
EXIT = re.compile(r"^Process completed with exit code")
FAILED = {"failure", "timed_out"}


def gh(path, jq):
    done = subprocess.run(
        ["gh", "api", "--paginate", path, "--jq", jq], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=120
    )
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or f"gh api {path} failed")
    return [json.loads(line) for line in done.stdout.splitlines() if line.strip()]


def parse_test(line):
    match = TEST.match(line)
    return (f"{match[2]} › {match[3]}", match[1]) if match else None


def retried_tests(message):
    found, inside = [], False
    for line in message.splitlines():
        count = COUNT.match(line)
        if count:
            inside = count[1] == "flaky"
        elif inside and parse_test(line):
            found.append(parse_test(line))
    return found


def recovered(checks):
    groups = {}
    for check in checks:
        run = RUN.search(check["url"] or "")
        if run:
            groups.setdefault((run[1], check["name"]), []).append(check)
    found = []
    for attempts in groups.values():
        attempts.sort(key=lambda check: check["id"])
        passed = [i for i, check in enumerate(attempts) if check["conclusion"] == "success"]
        if passed:
            found += [check for check in attempts[: passed[-1]] if check["conclusion"] in FAILED]
    return found


def failed_tests(notes):
    tests, infra = [], False
    for note in notes:
        title, message = note["title"] or "", note["message"] or ""
        if INFRA.search(message):
            infra = True
        if note["level"] != "failure" or INFRA.search(message) or EXIT.match(message):
            continue
        first = (message.strip().splitlines() or [""])[0][:120]
        tests.append(parse_test(title) or (f"{note['path']} › {title or first}", None))
    return tests, infra


def tally(records):
    groups = {}
    for key, where, run in records:
        group = groups.setdefault(key, {"key": key, "runs": set(), "where": set()})
        group["runs"].add(run)
        group["where"].add(where)
    rows = [{**group, "runs": sorted(group["runs"]), "where": sorted(group["where"])} for group in groups.values()]
    return sorted(rows, key=lambda row: (-len(row["runs"]), row["key"]))


def scan(repo, days, limit):
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    runs = gh(f"repos/{repo}/actions/runs?status=completed&per_page=100&created=%3E%3D{since}", ".workflow_runs[] | {sha: .head_sha}")
    commits = list(dict.fromkeys(run["sha"] for run in runs))
    chosen = commits[:limit]
    query = ".check_runs[] | {id, name, conclusion, url: .details_url, notes: .output.annotations_count}"

    def checks_of(sha):
        return gh(f"repos/{repo}/commits/{sha}/check-runs?filter=all&per_page=100", query)

    def notes_of(check):
        return gh(f"repos/{repo}/check-runs/{check['id']}/annotations?per_page=100", ".[] | {level: .annotation_level, title, message, path}")

    records, jobs, infra = [], [], 0
    with ThreadPoolExecutor(8) as pool:
        by_commit = list(pool.map(checks_of, chosen))
        again = {check["id"] for checks in by_commit for check in recovered(checks)}
        useful = [
            check
            for checks in by_commit
            for check in checks
            if RUN.search(check["url"] or "") and (check["id"] in again or (check["notes"] and check["conclusion"] in FAILED | {"success"}))
        ]
        for check, notes in zip(useful, pool.map(notes_of, useful)):
            run = RUN.search(check["url"])[1]
            tests = [test for note in notes for test in retried_tests(note["message"] or "")]
            if check["id"] in again:
                failed, broken = failed_tests(notes)
                tests += failed
                infra += broken and not failed
                if not failed and not broken:
                    jobs.append((check["name"], check["name"], run))
            records += [(key, project or check["name"], run) for key, project in tests]
    return since, len(commits), len(chosen), tally(records), tally(jobs), infra


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Find tests and jobs that failed and passed on the same commit. Read-only.")
    parser.add_argument("--repo", metavar="OWNER/NAME")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--limit", type=int, default=60, help="most recent commits to read")
    options = parser.parse_args()
    try:
        repo = options.repo or gh("repos/{owner}/{repo}", "{name: .full_name}")[0]["name"]
        since, total, read, tests, jobs, infra = scan(repo, options.days, options.limit)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(f"flaky: {error}", file=sys.stderr)
        return 1
    print(f"{repo}: {read} of {total} commits with CI runs since {since}")
    for title, rows in (("Unstable tests", tests), ("Jobs that failed, then passed, with no test named", jobs)):
        print(f"\n{title} ({len(rows)})")
        for row in rows:
            print(f"  {len(row['runs'])} runs  {row['key']}  [{', '.join(row['where'])}]")
            print("\n".join(f"    https://github.com/{repo}/actions/runs/{run}" for run in row["runs"][-5:]))
    print(f"\nRunner failures left out: {infra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
