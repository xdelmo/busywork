import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_skills import check_privacy, check_repo

try:
    import yaml
except ImportError:
    yaml = None


def make_repo(root, skills, listed=None, frontmatter=None):
    (root / ".claude-plugin").mkdir()
    names = skills if listed is None else listed
    manifest = {"name": "busywork", "skills": [f"./skills/{n}" for n in names]}
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    for name in skills:
        d = root / "skills" / name
        d.mkdir(parents=True)
        fm = frontmatter or {"name": name, "description": "Does a thing. Use when a thing is needed.", "license": "MIT"}
        lines = ["---"] + [f"{k}: {v}" for k, v in fm.items()] + ["---", "", "Body."]
        (d / "SKILL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


class CheckRepoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def errors(self, skills, listed=None, **fm):
        frontmatter = None
        if fm:
            frontmatter = {"name": skills[0], "description": "Does a thing.", "license": "MIT"}
            frontmatter.update(fm)
        make_repo(self.root, skills, listed, frontmatter)
        return check_repo(self.root)

    def test_valid_skill_passes(self):
        self.assertEqual(self.errors(["fast-ci"]), [])

    def test_name_must_match_folder(self):
        errs = self.errors(["fast-ci"], name="fastci")
        self.assertEqual(len(errs), 1)
        self.assertIn("name", errs[0])

    def test_name_charset(self):
        make_repo(self.root, ["Fast_CI"])
        self.assertTrue(check_repo(self.root))

    def test_description_too_long(self):
        self.assertTrue(self.errors(["fast-ci"], description="a" * 1025))

    def test_description_max_length_ok(self):
        self.assertEqual(self.errors(["fast-ci"], description="a" * 1024), [])

    def test_description_angle_brackets(self):
        self.assertTrue(self.errors(["fast-ci"], description="Uses <x> tags."))

    def test_missing_license(self):
        make_repo(self.root, ["fast-ci"], frontmatter={"name": "fast-ci", "description": "Does a thing."})
        errs = check_repo(self.root)
        self.assertTrue(any("license" in e for e in errs))

    def test_unlisted_skill(self):
        self.assertTrue(self.errors(["fast-ci"], listed=[]))

    def test_listed_skill_without_folder(self):
        self.assertTrue(self.errors(["fast-ci"], listed=["fast-ci", "ghost"]))

    def test_block_description(self):
        make_repo(self.root, [])
        d = self.root / "skills" / "fast-ci"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: fast-ci\ndescription: >-\n  Does a thing\n  over two lines.\nlicense: MIT\n---\n", encoding="utf-8")
        (self.root / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "busywork", "skills": ["./skills/fast-ci"]}), encoding="utf-8")
        self.assertEqual(check_repo(self.root), [])

    @unittest.skipUnless(yaml, "PyYAML not installed")
    def test_frontmatter_must_be_valid_yaml(self):
        errs = self.errors(["fast-ci"], description="Checks things: with a colon.")
        self.assertTrue(any("YAML" in e for e in errs))

    def test_privacy_in_skill_file(self):
        make_repo(self.root, ["fast-ci"])
        (self.root / "skills" / "fast-ci" / "notes.md").write_text("see /home/someone/x\n", encoding="utf-8")
        self.assertTrue(check_repo(self.root))


class CheckPrivacyTest(unittest.TestCase):
    def test_flags_personal_data(self):
        for text in ["/home/someone/x", "/Users/someone/x", "C:\\Users\\someone", "someone@gmail.com"]:
            with self.subTest(text=text):
                self.assertEqual(len(check_privacy(text, "f.md")), 1)

    def test_allows_public_handles(self):
        for text in ["123+xdelmo@users.noreply.github.com", "https://github.com/xdelmo/busywork", "legacy agent files"]:
            with self.subTest(text=text):
                self.assertEqual(check_privacy(text, "f.md"), [])


def jobs_without_timeout(text):
    jobs = re.split(r"(?m)^(?=  [\w-]+:\s*$)", text[re.search(r"(?m)^jobs:", text).start():])[1:]
    return [job.split(":")[0].strip() for job in jobs if not re.search(r"(?m)^    (timeout-minutes: \d+|uses: .+)$", job)]


class WorkflowTimeouts(unittest.TestCase):
    def test_every_job_has_a_limit(self):
        root = Path(__file__).resolve().parent.parent
        files = [*root.glob(".github/workflows/*.yml"), *root.glob("skills/*/templates/.github/workflows/*.yml")]
        self.assertGreaterEqual(len(files), 3)
        for path in files:
            with self.subTest(path=path.name):
                self.assertEqual(jobs_without_timeout(path.read_text(encoding="utf-8")), [])

    def test_step_limit_does_not_count(self):
        text = "jobs:\n  a:\n    timeout-minutes: 5\n  b:\n    steps:\n      - run: x\n        timeout-minutes: 5\n"
        self.assertEqual(jobs_without_timeout(text), ["b"])


if __name__ == "__main__":
    unittest.main()
