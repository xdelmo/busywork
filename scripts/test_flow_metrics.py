import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flow_metrics import (
    ci_minutes,
    in_window,
    median,
    merge_hours,
    parse,
    red_first,
    releases,
    table,
)

START = parse("2026-01-01T00:00:00Z")
END = parse("2026-01-31T00:00:00Z")


def run(started, minutes, conclusion="success", event="pull_request", branch="a"):
    end = parse(started).timestamp() + minutes * 60
    from datetime import datetime, timezone

    return {
        "event": event,
        "status": "completed",
        "conclusion": conclusion,
        "head_branch": branch,
        "run_started_at": started,
        "updated_at": datetime.fromtimestamp(end, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def pr(created, merged, branch="a"):
    return {"created_at": created, "merged_at": merged, "head": {"ref": branch}}


class FlowMetricsTest(unittest.TestCase):
    def test_parse_z(self):
        self.assertEqual(parse("2026-01-01T00:00:00Z").utcoffset().total_seconds(), 0)

    def test_in_window_is_half_open(self):
        self.assertTrue(in_window("2026-01-01T00:00:00Z", START, END))
        self.assertFalse(in_window("2026-01-31T00:00:00Z", START, END))
        self.assertFalse(in_window(None, START, END))

    def test_median(self):
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([1, 2, 3, 4]), 2.5)
        self.assertIsNone(median([]))

    def test_ci_minutes_filters_event_conclusion_and_window(self):
        runs = [
            run("2026-01-02T00:00:00Z", 10),
            run("2026-01-02T00:00:00Z", 99, conclusion="failure"),
            run("2026-01-02T00:00:00Z", 99, event="push"),
            run("2026-02-02T00:00:00Z", 99),
            dict(run("2026-01-02T00:00:00Z", 99), status="in_progress"),
        ]
        self.assertEqual(ci_minutes(runs, START, END), [10])

    def test_merge_hours_skips_unmerged(self):
        prs = [
            pr("2026-01-02T00:00:00Z", "2026-01-02T06:00:00Z"),
            pr("2026-01-02T00:00:00Z", None),
            pr("2025-12-30T00:00:00Z", "2026-02-01T00:00:00Z"),
        ]
        self.assertEqual(merge_hours(prs, START, END), [6])

    def test_red_first(self):
        runs = [
            run("2026-01-02T01:00:00Z", 5, conclusion="success", branch="a"),
            run("2026-01-02T00:00:00Z", 5, conclusion="failure", branch="a"),
            run("2026-01-03T00:00:00Z", 5, conclusion="success", branch="b"),
        ]
        prs = [
            pr("2026-01-02T00:00:00Z", "2026-01-02T02:00:00Z", "a"),
            pr("2026-01-03T00:00:00Z", "2026-01-03T02:00:00Z", "b"),
        ]
        self.assertEqual(red_first(prs, runs, START, END), (1, 2))

    def test_first_run_missing(self):
        prs = [pr("2026-01-02T00:00:00Z", "2026-01-02T02:00:00Z", "nobuild")]
        self.assertEqual(red_first(prs, [], START, END), (0, 0))

    def test_releases(self):
        rels = [{"published_at": "2026-01-05T00:00:00Z"}, {"published_at": "2026-03-01T00:00:00Z"}, {"published_at": None}]
        self.assertEqual(releases(rels, START, END), 1)

    def test_empty_window(self):
        out = table([("CI minutes (median)", None, None, 0, 0)])
        self.assertIn("| CI minutes (median) | – | – | – | 0 | 0 |", out)

    def test_table_change(self):
        out = table([("CI minutes (median)", 10.0, 5.0, 4, 6)])
        self.assertIn("| CI minutes (median) | 10.0 | 5.0 | -50% | 4 | 6 |", out)


if __name__ == "__main__":
    unittest.main()
