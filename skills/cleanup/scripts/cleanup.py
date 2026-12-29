#!/usr/bin/env python3
import argparse
import filecmp
import glob
import json
import os
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

PROTECTED = re.compile(r"(main|master|devel|develop|gh-pages)$")
RELEASE = re.compile(r"(archive/.+|releases?/.+|(.*[/-])?releases?-v?\d.*)$")
REBUILT = re.compile(
    r"(node_modules|dist|build|out|coverage|target|test-results|playwright-report|__pycache__|\.next|\.nuxt|\.astro"
    r"|\.svelte-kit|\.turbo|\.cache|\.parcel-cache|\.vite|\.venv|venv|\.pytest_cache|\.ruff_cache|\.mypy_cache"
    r"|\.lighthouseci|\.eslintcache|\.DS_Store|next-env\.d\.ts|[^/]+\.(tsbuildinfo|pyc|log|cache\.json|generated\.\w+))$"
)


def run(args, cwd, check=True):
    done = subprocess.run(
        args, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120
    )
    if check and done.returncode:
        raise RuntimeError(f"{' '.join(args[:3])}: {done.stderr.strip() or done.returncode}")
    return done


def git(cwd, *args, check=True):
    return run(["git", "--no-optional-locks", *args], cwd, check)


def norm(path):
    return os.path.normcase(os.path.realpath(path))


def inside(path, folder):
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def process_folders():
    found = {norm(os.getcwd()): "this session"}
    if os.path.isdir("/proc/self"):
        for link in glob.glob("/proc/[0-9]*/cwd"):
            try:
                folder = norm(os.readlink(link))
                with open(os.path.join(os.path.dirname(link), "comm"), encoding="utf-8", errors="replace") as name:
                    found.setdefault(folder, name.read().strip())
            except OSError:
                pass
        return found
    try:
        listed = run(["lsof", "-a", "-d", "cwd", "-Fcn"], None, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        print("WARNING: cannot see which folders other programs have open, so no worktree is removed")
        return None
    program = ""
    for line in listed.splitlines():
        if line.startswith("c"):
            program = line[1:]
        elif line.startswith("n/"):
            found.setdefault(norm(line[1:]), program)
    return found


def refs(repo, prefix):
    out = git(repo, "for-each-ref", prefix, "--format=%(refname)%09%(objectname)%09%(committerdate:short)%09%(symref)").stdout
    rows = [line.split("\t") for line in out.splitlines()]
    return {name[len(prefix) + 1:]: (oid, date) for name, oid, date, symref in rows if not symref}


def worktrees(repo):
    found = []
    for block in git(repo, "worktree", "list", "--porcelain").stdout.strip().split("\n\n"):
        keys = dict(line.partition(" ")[::2] for line in block.splitlines())
        found.append(
            {
                "path": keys["worktree"],
                "branch": keys.get("branch", "")[len("refs/heads/"):],
                "locked": "locked" in keys,
                "main": not found,
                "exists": os.path.isdir(keys["worktree"]),
            }
        )
    return found


def only_here(tree, main):
    listed = git(tree, "status", "--porcelain", "-z", "--ignored=matching").stdout.split("\0")
    names = [entry[3:].rstrip("/") for entry in listed if entry.startswith("!! ")]
    kept = []
    for name in names:
        if REBUILT.search(name):
            continue
        here, there = os.path.join(tree, name), os.path.join(main, name)
        if os.path.isfile(here) and os.path.isfile(there) and filecmp.cmp(here, there, shallow=False):
            continue
        kept.append(name)
    return kept


def worktree_problem(tree, trees, main, busy):
    path = norm(tree["path"])
    if tree["main"]:
        return "it is checked out in the main checkout: switch to another branch first"
    if tree["locked"]:
        return "the worktree is locked"
    if not tree["exists"]:
        return "the worktree folder is missing"
    if busy is None:
        return "cannot tell whether a program is using the worktree"
    users = sorted({program for folder, program in busy.items() if inside(folder, path)})
    if users:
        return f"the worktree is in use by {', '.join(users)}"
    if any(other is not tree and inside(norm(other["path"]), path) for other in trees):
        return "the worktree contains another one"
    changed = git(tree["path"], "status", "--porcelain").stdout.splitlines()
    if changed:
        return f"the worktree has {len(changed)} uncommitted files"
    kept = only_here(tree["path"], main)
    if kept:
        return "the worktree has git-ignored files that would be lost: " + ", ".join(kept[:5]) + (" …" if len(kept) > 5 else "")
    return None


def clean(repo, apply, keep, integration, release_too, busy, listed):
    top = git(repo, "rev-parse", "--show-toplevel").stdout.strip()
    git(top, "fetch", "--prune", "--quiet", "origin")
    if apply:
        git(top, "worktree", "prune")
    trees = worktrees(top)
    main = trees[0]["path"]
    head = re.search(r"ref: refs/heads/(\S+)\s+HEAD", git(main, "ls-remote", "--symref", "origin", "HEAD").stdout)
    default = head.group(1) if head else "main"
    url = git(main, "remote", "get-url", "origin").stdout.strip()
    fields = "number,state,headRefName,headRefOid,baseRefName,isCrossRepository"
    pulls = json.loads(run(["gh", "pr", "list", "-R", url, "--state", "all", "--limit", "3000", "--json", fields], main).stdout)
    own = [pull for pull in pulls if not pull["isCrossRepository"]]
    needed = {name for pull in pulls if pull["state"] == "OPEN" for name in (pull["headRefName"], pull["baseRefName"])}
    local, remote = refs(main, "refs/heads"), refs(main, "refs/remotes/origin")
    trunks = [f"origin/{name}" for name in sorted({default, integration, "devel", "develop"} - {None}) if name in remote]

    def protected(name):
        if name in {default, integration} or name in keep or PROTECTED.match(name):
            return True
        return bool(RELEASE.match(name)) and not release_too

    def outside(oid):
        return git(main, "rev-list", "--count", oid, "--not", *trunks).stdout.strip()

    def merged(name, oid):
        for pull in own:
            if pull["state"] == "MERGED" and pull["headRefName"] == name:
                if oid == pull["headRefOid"] or outside(oid) == "0" or git(main, "merge-base", "--is-ancestor", oid, pull["headRefOid"], check=False).returncode == 0:
                    return pull["number"]
        return None

    def doubt(name, oid, date):
        numbers = [pull for pull in own if pull["headRefName"] == name]
        ahead = outside(oid)
        work = f"{ahead} commits not in {', '.join(trunks)}, last {date}" if ahead != "0" else f"no commits of its own, last {date}"
        if any(pull["state"] == "MERGED" for pull in numbers):
            return f"PR #{numbers[0]['number']} merged, but the branch has later commits ({work})"
        if numbers:
            return f"PR #{numbers[0]['number']} closed without merging ({work})"
        return f"no PR ({work})"

    removed, doubts, kept = [], [], []
    by_branch = {tree["branch"]: tree for tree in trees if tree["branch"]}
    for name, (oid, date) in local.items():
        tree = by_branch.get(name)
        if protected(name):
            continue
        if name in needed:
            kept.append(f"{name} (open PR)")
            continue
        number = merged(name, oid)
        problem = worktree_problem(tree, trees, main, busy) if tree else None
        if number is None:
            also = " [also on origin]" if name in remote and merged(name, remote[name][0]) is None else ""
            doubts.append(f"{name}: {doubt(name, oid, date)}{also}" + (f" [worktree {tree['path']}]" if tree else ""))
        elif problem:
            doubts.append(f"{name}: PR #{number} merged, but {problem} [{tree['path']}]")
        else:
            removed.append((name, oid, number, tree))
    doubts += [f"worktree without a branch: {tree['path']}" for tree in trees if not tree["branch"] and not tree["main"]]

    gone, spots = [], []
    for name, (oid, date) in remote.items():
        if protected(name) or name in needed:
            continue
        if merged(name, oid) is not None:
            gone.append(name)
        elif name not in local:
            spots.append(f"origin/{name}: {doubt(name, oid, date)}")

    lines = [f"\n== {os.path.basename(main)}"]
    lines.append(f"{'Removed locally' if apply else 'To remove locally'} ({len(removed)})")
    failed = False
    for name, oid, number, tree in removed:
        try:
            if apply:
                if tree:
                    git(main, "worktree", "remove", tree["path"])
                git(main, "branch", "-D", name)
            lines.append(f"  {name} (PR #{number}, {oid[:10]})" + (f" + worktree {tree['path']}" if tree else ""))
        except RuntimeError as error:
            failed = True
            lines.append(f"  NOT REMOVED {name}: {error}")
    for title, rows in (("To decide", doubts + spots), ("Kept", kept)):
        if rows:
            lines.append(f"{title} ({len(rows)})")
            lines.append("\n".join(f"  {row}" for row in rows))
    first = listed.setdefault(re.sub(r"\.git$", "", url).lower(), main) if gone else main
    if first != main:
        lines.append(f"Merged on origin: same origin as {first}, command already listed there")
    elif gone:
        lines.append(f"Merged on origin ({len(gone)}), command ready:")
        lines.append(f"  git -C {shlex.quote(main)} push origin --delete {' '.join(map(shlex.quote, gone))}")
    return not failed, "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("repos", nargs="*", default=["."])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--keep", action="append", default=[], metavar="BRANCH")
    parser.add_argument("--integration", metavar="BRANCH")
    parser.add_argument("--release-branches", action="store_true")
    options = parser.parse_args()
    busy = process_folders()
    listed = {}
    repos = [repo for repo in options.repos if len(options.repos) == 1 or os.path.isdir(os.path.join(repo, ".git"))]

    def attempt(repo):
        try:
            return clean(repo, options.apply, set(options.keep), options.integration, options.release_branches, busy, listed)
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as error:
            return False, f"\n== {os.path.basename(os.path.abspath(repo))}\nSKIPPED: {error}"

    ok = True
    with ThreadPoolExecutor(6) as pool:
        for done, text in pool.map(attempt, repos):
            ok = ok and done
            print(text, flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
