import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "flaky" / "scripts"))

import flaky

SUMMARY = "  1 failed\n    [chromium] › e2e/a.spec.ts:3:1 › broken ───\n  2 flaky\n    [webkit] › e2e/b.spec.ts:9:3 › menu › opens ─────\n    e2e/c.spec.ts:4:1 › loads\n  10 passed (2.0m)"


def check(id, conclusion, name="test", run=1, notes=0):
    return {"id": id, "name": name, "conclusion": conclusion, "url": f"https://github.com/o/r/actions/runs/{run}/job/{id}", "notes": notes}


def note(message, title="", level="failure", path=".github"):
    return {"level": level, "title": title, "message": message, "path": path}


class FlakyTest(unittest.TestCase):
    def test_summary_gives_only_flaky_tests(self):
        self.assertEqual(flaky.retried_tests(SUMMARY), [("e2e/b.spec.ts › menu › opens", "webkit"), ("e2e/c.spec.ts › loads", None)])
        self.assertEqual(flaky.retried_tests("  5 skipped\n  154 passed (2.9m)"), [])

    def test_recovered_needs_a_later_success_in_the_same_run(self):
        checks = [check(2, "success"), check(1, "failure"), check(3, "failure", "always"), check(4, "failure", "always"),
                  check(5, "failure", "other", run=1), check(6, "success", "other", run=2), check(7, "cancelled", "stop"), check(8, "success", "stop"),
                  check(9, "success", "worse"), check(10, "failure", "worse")]
        self.assertEqual([c["id"] for c in flaky.recovered(checks)], [1])

    def test_failed_tests_skip_exit_codes_and_runner_errors(self):
        notes = [note("Process completed with exit code 1."), note("Error: boom", "[webkit] › e2e/b.spec.ts:9:3 › menu", path="e2e/b.spec.ts"),
                 note("AssertionError: 1 != 2\nmore", path="tests/test_x.py"), note("read me", level="notice")]
        self.assertEqual(flaky.failed_tests(notes), ([("e2e/b.spec.ts › menu", "webkit"), ("tests/test_x.py › AssertionError: 1 != 2", None)], False))
        self.assertEqual(flaky.failed_tests([note("The job was not acquired by Runner")]), ([], True))

    def test_tally_counts_runs_once(self):
        rows = flaky.tally([("b", "x", "1"), ("a", "x", "1"), ("a", "y", "1"), ("a", "x", "2")])
        self.assertEqual([(r["key"], r["runs"], r["where"]) for r in rows], [("a", ["1", "2"], ["x", "y"]), ("b", ["1"], ["x"])])

    def test_scan(self):
        data = {
            "actions/runs?": [{"sha": "new"}, {"sha": "new"}, {"sha": "old"}],
            "commits/new": [check(1, "failure", "unit"), check(2, "success", "unit"), check(3, "success", "e2e", notes=1), check(4, "failure", "gone"), check(5, "success", "gone")],
            "check-runs/1/": [note("Process completed with exit code 1.")],
            "check-runs/3/": [note(SUMMARY, "Run Summary", "notice")],
            "check-runs/4/": [note("The job was not acquired by Runner")],
        }
        with mock.patch.object(flaky, "gh", lambda path, jq: next(rows for part, rows in data.items() if part in path)):
            since, total, read, tests, jobs, infra = flaky.scan("o/r", 7, 1)
        self.assertEqual((total, read, infra), (2, 1, 1))
        self.assertEqual([(t["key"], t["where"]) for t in tests], [("e2e/b.spec.ts › menu › opens", ["webkit"]), ("e2e/c.spec.ts › loads", ["e2e"])])
        self.assertEqual([j["key"] for j in jobs], ["unit"])


if __name__ == "__main__":
    unittest.main()
