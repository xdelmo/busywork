import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import skill_novelty
from skill_novelty import outcome, drop_leaky, parse_json_block, summary, build_arm_prompt, build_judge_prompt


class SkillNoveltyTest(unittest.TestCase):
    def test_outcome(self):
        self.assertEqual(outcome(True, True), "known")
        self.assertEqual(outcome(False, True), "teaches")
        self.assertEqual(outcome(True, False), "hurts")
        self.assertEqual(outcome(False, False), "missed")

    def test_drop_leaky(self):
        items = [
            {"id": "a", "question": "Which flag does gh pr merge take?", "answer": "--merge"},
            {"id": "b", "question": "Is it --MERGE?", "answer": "--merge"},
        ]
        self.assertEqual([i["id"] for i in drop_leaky(items)], ["a"])

    def test_parse_json_block(self):
        self.assertEqual(parse_json_block('Here:\n```json\n{"q1": "x"}\n```'), {"q1": "x"})
        self.assertEqual(parse_json_block('text [1, 2] tail'), [1, 2])
        self.assertIsNone(parse_json_block("no json"))

    def test_summary_missing_or_malformed_vote_counts_as_wrong(self):
        items = [{"id": "q1"}, {"id": "q2"}, {"id": "q3"}]
        votes = {"q1": True, "q2": {"without": "x", "with": {"strict": True}}}
        counts = summary(items, votes)
        self.assertEqual(counts["missed"], 2)
        self.assertEqual(counts["teaches"], 1)

    def test_build_prompts(self):
        items = [{"id": "q1", "question": "Which merge?", "answer": "--merge"}]
        self.assertIn("q1: Which merge?", build_arm_prompt(items))
        judge = build_judge_prompt(items, {"q1": "squash"}, None)
        self.assertIn("Answer without: squash", judge)
        self.assertIn("Answer with: (no answer)", judge)


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        patcher = mock.patch.object(skill_novelty, "_load", side_effect=lambda p: [{"id": "q1", "question": "d", "answer": "r"}] if p.endswith(".json") and "novelty" in p.split(os.sep)[-2] else None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_arms_non_json_is_not_cached(self):
        with mock.patch.object(skill_novelty, "run_claude", return_value=None):
            with self.assertRaises(RuntimeError):
                skill_novelty.cmd_arms("merge-prs", self.out)
        self.assertEqual(os.listdir(self.out), [])

    def test_judge_non_json_is_not_cached(self):
        with mock.patch.object(skill_novelty, "run_claude", return_value="nope"):
            with self.assertRaises(RuntimeError):
                skill_novelty.cmd_judge("merge-prs", self.out)
        self.assertEqual(os.listdir(self.out), [])

    def test_report_without_judge_raises(self):
        with self.assertRaises(RuntimeError):
            skill_novelty.cmd_report("merge-prs", self.out)

    def test_fresh_keeps_without_and_moves_judge(self):
        for f in ("with.json", "without.json", "judge.json"):
            open(os.path.join(self.out, f), "w").close()
        with mock.patch.object(skill_novelty, "cmd_report"):
            skill_novelty.main(["report", "merge-prs", "--out", self.out, "--fresh"])
        self.assertEqual(sorted(os.listdir(self.out)), ["judge.prev.json", "without.json"])


if __name__ == "__main__":
    unittest.main()
