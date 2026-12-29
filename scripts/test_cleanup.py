import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "cleanup", "scripts", "cleanup.py")
DRIVER = """import os, runpy, subprocess, sys
real = subprocess.run
data = sys.argv[1]
def fake(args, **kwargs):
    if args[0] != "gh":
        return real(args, **kwargs)
    if not os.path.exists(data):
        return subprocess.CompletedProcess(args, 1, "", "gh failed")
    with open(data, encoding="utf-8") as f:
        return subprocess.CompletedProcess(args, 0, f.read(), "")
subprocess.run = fake
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class CleanupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = os.path.realpath(tmp.name)
        self.repo = os.path.join(self.base, "repo")
        self.pulls = []
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", os.path.join(self.base, "origin.git")], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", self.repo], check=True)
        self.git("config", "user.name", "ci")
        self.git("config", "user.email", "ci@users.noreply.github.com")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", os.path.join(self.base, "origin.git"))
        self.write(self.repo, ".gitignore", ".env\nnode_modules/\n.tool/hook.cache.json\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.git("push", "-qu", "origin", "main")
        self.gh_works = True

    def write(self, folder, name, text):
        path = os.path.join(folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, branch, text="x"):
        self.git("commit", "-q", "--allow-empty", "-m", text)
        self.git("push", "-q", "origin", branch)

    def branch(self, name, state=None, base="main", fork=False):
        self.git("checkout", "-q", "-b", name, "main")
        self.commit(name, name)
        if state:
            self.pull(name, state, base, fork)
        self.git("checkout", "-q", "main")

    def pull(self, name, state, base="main", fork=False):
        self.pulls.append(
            {"number": len(self.pulls) + 1, "state": state, "headRefName": name, "headRefOid": self.git("rev-parse", name),
             "baseRefName": base, "isCrossRepository": fork}
        )

    def tree(self, name):
        path = os.path.join(self.base, "trees", name.replace("/", "-"))
        self.git("worktree", "add", "-q", path, name)
        return path

    def clean(self, *args, cwd=None):
        data = os.path.join(self.base, "pulls.json")
        if self.gh_works:
            self.write(self.base, "pulls.json", json.dumps(self.pulls))
        done = subprocess.run([sys.executable, "-c", DRIVER, data, SCRIPT, *args], cwd=cwd or self.repo, capture_output=True, text=True, encoding="utf-8")
        self.output = done.stdout + done.stderr
        return done.returncode

    def names(self):
        return set(self.git("for-each-ref", "refs/heads", "--format=%(refname:short)").splitlines())

    def test_removes_only_merged_work(self):
        for name, state in (("feat/done", "MERGED"), ("feat/open", "OPEN"), ("feat/closed", "CLOSED"), ("feat/alone", None), ("release/1.0", "MERGED"), ("chore/379-release-v0.7.4", "MERGED"), ("v2", "MERGED")):
            self.branch(name, state)
        self.branch("feat/fork", "MERGED", fork=True)
        self.branch("feat/base", "MERGED")
        self.branch("feat/stacked", "OPEN", base="feat/base")
        self.git("branch", "feat/fresh", "main")
        before = self.names()
        self.assertEqual(self.clean("--keep", "v2"), 0, self.output)
        self.assertEqual(self.names(), before)
        self.assertEqual(self.clean("--apply", "--keep", "v2"), 0, self.output)
        self.assertEqual(before - self.names(), {"feat/done"})
        self.assertIn("push origin --delete feat/done\n", self.output)
        self.assertIn("feat/closed: PR #3 closed without merging", self.output)
        self.assertIn("feat/fresh: no PR (no commits of its own", self.output)
        self.assertIn("feat/done", self.git("ls-remote", "--heads", "origin"))
        lines = {line.strip().split(":")[0]: line for line in self.output.splitlines()}
        self.assertIn("[also on origin]", lines["feat/closed"])
        self.assertNotIn("[also on origin]", lines["feat/fresh"])

    def test_two_clones_print_one_remote_command(self):
        self.branch("feat/done", "MERGED")
        clone = os.path.join(self.base, "clone")
        subprocess.run(["git", "clone", "-q", os.path.join(self.base, "origin.git"), clone], check=True)
        self.assertEqual(self.clean(self.repo, clone), 0, self.output)
        self.assertEqual(self.output.count("push origin --delete feat/done"), 1, self.output)

    def test_merged_branch_that_caught_up_with_base_goes(self):
        self.branch("feat/caught-up", "MERGED")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "feat/caught-up")
        self.commit("main", "other work")
        self.git("branch", "-f", "feat/caught-up", "main")
        self.clean("--apply")
        self.assertNotIn("feat/caught-up", self.names(), self.output)

    def test_commit_after_merge_keeps_branch(self):
        self.branch("feat/more", "MERGED")
        self.git("checkout", "-q", "feat/more")
        self.commit("feat/more", "later")
        self.git("checkout", "-q", "main")
        self.clean("--apply")
        self.assertIn("feat/more", self.names())
        self.assertIn("later commits", self.output)
        self.assertNotIn("--delete", self.output)

    def test_local_behind_merged_head_goes(self):
        self.branch("feat/behind")
        self.git("checkout", "-q", "feat/behind")
        self.commit("feat/behind", "more")
        self.pull("feat/behind", "MERGED")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.git("checkout", "-q", "main")
        self.clean("--apply")
        self.assertNotIn("feat/behind", self.names())

    def test_worktrees(self):
        paths = {}
        for name in ("clean", "dirty", "secret", "same", "locked", "here"):
            self.branch(name, "MERGED")
            paths[name] = self.tree(name)
        self.write(self.repo, ".env", "A=1")
        self.write(paths["same"], ".env", "A=1")
        self.write(paths["clean"], ".tool/hook.cache.json", "{}")
        self.write(paths["secret"], ".env", "A=2")
        self.write(paths["clean"], "node_modules/x/index.js", "x")
        self.write(paths["dirty"], "new.txt", "x")
        self.git("worktree", "lock", paths["locked"])
        self.clean("--apply", cwd=paths["here"])
        gone = set() if os.name == "nt" else {"clean", "same"}
        self.assertEqual({n for n, p in paths.items() if not os.path.exists(p)}, gone, self.output)
        self.assertEqual(self.names(), {"main", *paths} - gone)
        if os.name == "nt":
            self.assertIn("cannot tell whether a program is using", self.output)
        else:
            self.assertIn(".env", self.output)
            self.assertIn("in use by this session", self.output)
        self.assertNotIn("A=2", self.output)

    def test_other_process_in_worktree(self):
        self.branch("busy", "MERGED")
        path = self.tree("busy")
        other = subprocess.Popen([sys.executable, "-c", "input()"], cwd=path, stdin=subprocess.PIPE)
        try:
            self.clean("--apply")
        finally:
            other.communicate(b"\n")
        self.assertTrue(os.path.exists(path), self.output)
        if os.name != "nt":
            self.assertRegex(self.output, r"(?i)in use by .*python")

    def test_conventions(self):
        self.git("branch", "trunk", "main")
        self.git("push", "-q", "origin", "trunk")
        self.pull("trunk", "MERGED")
        self.branch("release/1.0", "MERGED")
        self.branch("release/2.0")
        self.branch("chore/release-v3.0", "MERGED")
        self.clean("--apply", "--integration", "trunk")
        self.assertEqual(self.names(), {"main", "trunk", "release/1.0", "release/2.0", "chore/release-v3.0"}, self.output)
        self.clean("--apply", "--integration", "trunk", "--release-branches")
        self.assertEqual(self.names(), {"main", "trunk", "release/2.0"}, self.output)
        self.assertIn("push origin --delete chore/release-v3.0 release/1.0\n", self.output)

    def test_gh_failure_deletes_nothing(self):
        self.branch("feat/done", "MERGED")
        self.gh_works = False
        self.assertEqual(self.clean("--apply"), 1)
        self.assertIn("feat/done", self.names())
        self.assertIn("SKIPPED", self.output)


if __name__ == "__main__":
    unittest.main()
