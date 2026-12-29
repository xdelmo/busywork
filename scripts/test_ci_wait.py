import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "merge-prs", "scripts", "ci-wait.sh")
FAKE_GH = """#!/bin/sh
n=$(cat "$FAKE_DIR/count" 2>/dev/null || echo 0)
n=$((n + 1))
echo "$n" > "$FAKE_DIR/count"
[ -f "$FAKE_DIR/$n.out" ] || n=last
cat "$FAKE_DIR/$n.out"
exit "$(cat "$FAKE_DIR/$n.code")"
"""


def wait(*answers, extra=()):
    with tempfile.TemporaryDirectory() as tmp:
        named = [(str(i), a) for i, a in enumerate(answers, 1)] + [("last", answers[-1])]
        for name, (out, code) in named:
            for ext, text in (("out", out + "\n"), ("code", str(code))):
                with open(os.path.join(tmp, f"{name}.{ext}"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
        gh = os.path.join(tmp, "gh")
        with open(gh, "w", encoding="utf-8", newline="\n") as f:
            f.write(FAKE_GH)
        os.chmod(gh, 0o755)
        env = dict(os.environ, FAKE_DIR=tmp, CI_WAIT_PAUSE="0", CI_WAIT_TRIES="5")
        env["PATH"] = tmp + os.pathsep + env["PATH"]
        return subprocess.run(["sh", SCRIPT, "7", *extra], env=env, capture_output=True, text=True, encoding="utf-8")


class CiWaitTest(unittest.TestCase):
    def test_waits_for_checks_to_appear(self):
        r = wait(("no checks reported on the 'x' branch", 1), ("ci\tpending\t0\turl", 8), ("ci\tpass\t6m\turl", 0))
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, "CI GREEN"))

    def test_red_and_cancelled_are_not_green(self):
        self.assertEqual(wait(("ci\tfail\t1m\turl", 1)).returncode, 1)
        self.assertEqual(wait(("mac\tfail\t1m\turl", 0)).returncode, 1)

    def test_skipped_job_is_green(self):
        self.assertEqual(wait(("ci\tpass\t1m\turl\nauto-merge\tskipping\t0\turl", 0)).returncode, 0)

    def test_only_skipped_jobs_keep_waiting(self):
        skipped = ("review\tskipping\t0\turl", 0)
        r = wait(skipped, ("review\tskipping\t0\turl\nci\tpending\t0\turl", 8), ("review\tskipping\t0\turl\nci\tfail\t6m\turl", 1))
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (1, "CI RED"))
        r = wait(skipped, ("review\tskipping\t0\turl\nci\tpass\t6m\turl", 0))
        self.assertEqual((r.returncode, "ci" in r.stdout.split()), (0, True))
        self.assertEqual(wait(skipped).returncode, 8)

    def test_errors_are_shown_and_never_green(self):
        r = wait(("could not resolve host", 1))
        self.assertEqual(r.returncode, 8)
        self.assertEqual(r.stderr.count("could not resolve host"), 1)

    def test_required_waits_for_the_gate_job(self):
        r = wait(("no required checks reported on the 'x' branch", 1), ("ci-ok\tpass\t1m\turl", 0), extra=("--required",))
        self.assertEqual((r.returncode, r.stdout.splitlines()[-1]), (0, "CI GREEN"))

    def test_needs_a_pr_number(self):
        self.assertEqual(subprocess.run(["sh", SCRIPT], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
