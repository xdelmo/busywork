# busywork

Agent skills for the busywork of a repo, shipped as the Claude Code plugin `busywork` from the marketplace `xdelmo` (this repo is both).

## Layout

- `skills/<name>/SKILL.md`: one folder per skill. Every published skill is listed in the `skills` array of `.claude-plugin/plugin.json`; a folder not listed there is not shipped.
- `.claude-plugin/marketplace.json` and `.claude-plugin/plugin.json`: the plugin `name` is `busywork` in both.
- `scripts/check_skills.py`: checks frontmatter, manifest and personal data. Run it before every commit.

## Skill rules

- `name` equals the folder name, matches `^[a-z0-9]+(-[a-z0-9]+)*$`, at most 64 characters.
- `description`: 1 to 1024 characters, English, third person, main use case in the first sentence, no `<` or `>`.
- `license: MIT` in every frontmatter.
- Skills refer to each other as `/busywork:<name>`.
- No required dependency on skills or plugins outside this repo. Built-in Claude Code features such as `/loop` and the `gh` CLI are fine; anything else is an optional suggestion.
- Project conventions are read from the `## Repo conventions` section written by `/busywork:setup`. A skill that needs a missing entry stops and suggests `/busywork:setup` instead of guessing.

## Code rules

- No comments in code, workflows or templates. Only lines a program reads stay (shebangs, linter directives).
- Scripts run on macOS, Linux and Windows Git Bash: find Python as `python3`, then `python`; no GNU-only or BSD-only flags.

## Privacy

This repo is public from the first commit. Before every commit, check the staged diff for real names, personal emails (only `@users.noreply.github.com`), home paths, hostnames, tokens. Commits are authored as `xdelmo` with the noreply email.

## Workflow

Every change starts as an issue, then a branch from `devel` in `.claude/worktrees/<slug>`, then a PR into `devel` with `Closes #N`. Merge with a merge commit (`gh pr merge --merge`) once CI is green. Docs that a change makes stale are updated in the same PR.

Releases go from `devel` to `main` through a release PR, with `/busywork:release`: GitHub closes the issues only when their `Closes #N` reaches `main`, so the release PR lists them again. `main` and `devel` are never deleted.

## Repo conventions

- merge-method: merge
- integration-branch: devel
- issue-first: yes
- keep-release-branches: yes
- worktree-dir: .claude/worktrees
- docs-with-change: yes
- code-comments: avoid
