# busywork

Agent skills for the busywork of a repo, shipped as the Claude Code plugin `busywork` from the marketplace `xdelmo` (this repo is both).

## Layout

- `skills/<name>/SKILL.md`: one folder per skill. Every published skill is listed in the `skills` array of `.claude-plugin/plugin.json`; a folder not listed there is not shipped.
- `.claude-plugin/marketplace.json` and `.claude-plugin/plugin.json`: the plugin `name` is `busywork` in both.
- `scripts/check_skills.py`: checks frontmatter, manifest and personal data. Run it before every commit, with PyYAML installed (`pip install pyyaml`): without it the YAML check is skipped, and CI runs it anyway.
- `scripts/skill_novelty.py` and `evals/novelty/<skill>.json`: measure what a skill teaches the model (see Measuring a skill). The questions live outside `skills/` so the plugin does not ship them.
- `scripts/flow_metrics.py`: compares a repo's delivery flow (CI minutes, PR time to merge, red first runs, merges per week, releases) in two equal windows around a date; its output is the README's Results table. Rerun it there when the numbers change.

## Skill rules

- `name` equals the folder name, matches `^[a-z0-9]+(-[a-z0-9]+)*$`, at most 64 characters.
- `description`: 1 to 1024 characters, English, third person, main use case in the first sentence, no `<` or `>`.
- `license: MIT` in every frontmatter.
- The frontmatter must parse as YAML: if it does not, Claude Code drops every field without a warning. A `description` that contains `: ` goes in a `>-` block.
- Skills refer to each other as `/busywork:<name>`.
- No required dependency on skills or plugins outside this repo. Built-in Claude Code features such as `/loop` and the `gh` CLI are fine; anything else is an optional suggestion.
- Project conventions are read from the `## Repo conventions` section written by `/busywork:setup`. A skill that needs a missing entry stops and suggests `/busywork:setup` instead of guessing.

## Measuring a skill

`python3 scripts/skill_novelty.py all <skill>` writes 25-30 questions about situations the skill covers to `evals/novelty/<skill>.json`, has `claude -p` answer them without and with the `SKILL.md`, and has `claude --model sonnet` grade both. Each question ends up as `known` (right without the skill), `teaches` (right only with it), `hurts` (right only without it: fix that line first) or `missed` (wrong both ways). Results go to `.skill-novelty/<skill>/`, which git ignores. After editing the skill, `--fresh` reruns the `with` arm and the judge and lists the questions that stopped being taught.

The questions measure what the model knows when asked, not whether it applies a procedure unprompted. So a `known` line is a candidate, not a verdict: cut only explanations that change no behavior, and keep every step, command, value and trap. A `lost after the edit` question means the cut went too far, unless the judge is plainly inconsistent on an unchanged line.

## Code rules

- No comments in code, workflows or templates. Only lines a program reads stay (shebangs, linter directives).
- Scripts run on macOS, Linux and Windows Git Bash: find Python as `python3`, then `python`; no GNU-only or BSD-only flags.

## Privacy

This repo is public from the first commit. Before every commit, check the staged diff for real names, personal emails (only `@users.noreply.github.com`), home paths, hostnames, tokens. Commits are authored as `xdelmo` with the noreply email.

## Workflow

Every change starts as an issue, then a branch from `devel` in `.claude/worktrees/<slug>`, then a PR into `devel` with `Closes #N`. Merge with a merge commit (`gh pr merge --merge`) once CI is green: the ruleset "CI required" on `devel` and `main` blocks direct pushes and any merge before `ci-ok` passes, with no bypass (issues #28, #34). `check.yml` starts with a `Detect Changes` job: a PR that touches only `README.md`, `CHANGELOG.md`, `SCOPE.md`, `CLAUDE.md`, `AGENTS.md`, `LICENSE`, `assets/`, `docs/` or `.github/ISSUE_TEMPLATE/` skips `skills` and `validate`; any other path, an empty list or an API error runs everything. Code PRs and manual runs test on Ubuntu and Windows, plus macOS in its own job `skills (macos-latest)` that `ci-ok` does not wait for; post-merge pushes test on Ubuntu only. The macOS steps reuse the matrix steps through the YAML anchor `&skills-steps`. `ci-ok` fails only on a failed or cancelled job, never on a skipped one, so a new docs path goes in the allowlist and a new job goes in its `needs`. macOS stays out of the gate because GitHub's queue once held it 15 minutes and cancelled it unrun (issue #32): if it fails for real, fix it before merging. Auto-merge is on, so `gh pr merge <n> --merge --auto` merges as soon as the required checks pass. A job renamed in `check.yml` must be renamed in the ruleset too, or every PR waits forever. Step 6 of `/busywork:release` therefore goes through its PR fallback. Docs that a change makes stale are updated in the same PR.

Releases go from `devel` to `main` through a release PR, with `/busywork:release`: GitHub closes the issues only when their `Closes #N` reaches `main`, so the release PR lists them again. `main` and `devel` are never deleted.

## Repo conventions

- merge-method: merge
- integration-branch: devel
- issue-first: yes
- keep-release-branches: yes
- worktree-dir: .claude/worktrees
- docs-with-change: yes
- code-comments: avoid
