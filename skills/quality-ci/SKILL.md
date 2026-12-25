---
name: quality-ci
description: >-
  Adds a quality CI to a frontend repo: lint, typecheck, tests, build, e2e with axe, Lighthouse, npm audit, Dependabot and CodeQL. Also adds a ci-ok gate job, Claude review on PRs and auto-merge for docs-only PRs. Use when the user says "add CI", "quality CI", "add checks to the frontend", "protect main", "automatic PR review", "dependabot", "codeql", or when a frontend with a GitHub remote has no code CI.
license: MIT
---

# Quality CI for a frontend

The template lives in `templates/` next to this file. Copy it into the project and adapt it.

Before changing anything, read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). If the section or any entry this skill uses is missing, stop and tell the user to run `/busywork:setup`; create no file. Then follow it:

- `issue-first: yes`: open a GitHub issue first and have the PR close it with `Closes #N`.
- `integration-branch`: new branches start from it and their PRs target it (`gh pr create --base <branch>`). With `none`, use the default branch.
- `worktree-dir`: do the work in a worktree there.
- `merge-method`: merge the PR with that method; enable the matching `allow_*_merge` setting in step 5.
- `docs-with-change: yes`: update docs the change makes stale in the same PR.
- `code-comments: avoid`: add no comments to the code you write.

## 1. Read the project

From `package.json`, the lockfile, the framework config and `.github/`: package manager, Node version (`.nvmrc`, `engines`, deploy config), existing scripts, static build output folder, main routes, existing workflows.

Done when you know, for each of the six CI commands (`lint`, `typecheck`, `test`, `build`, `e2e`, `lhci`), whether it exists and what it runs, and whether the project already uses Prettier.

## 2. Copy and adapt the template

- Copy `templates/` to the repo root. An existing workflow is merged by hand, never overwritten.
- Add the missing scripts: `e2e` (`playwright test`), `lhci` (`lhci autorun`). Dev dependencies: `@playwright/test`, `@axe-core/playwright`, `serve`, `@lhci/cli`.
- Do not add Prettier. If the project already uses it, add a `format:check` script (`prettier --check .`) and an `npm run format:check` step to the `check` job.
- Output folder: `BUILD_DIR` in `ci.yml`, the `serve` command in `playwright.config.ts`, `staticDistDir` in `lighthouserc.json`. A SPA without a static build uses `webServer` with the framework's preview command.
- Every main route goes both in `pages` of `e2e/a11y.e2e.ts` and in `url` of `lighthouserc.json`.
- With pnpm or yarn, replace `npm ci`, `cache` and `npm audit` with the equivalent commands; use the same Node version as the deploy.
- In `.gitignore`: `test-results/`, `playwright-report/`, `.lighthouseci/`.
- With Prettier already present, put the same folders, the build output, `.claude/` (third-party skills) and, if MkDocs is used, `docs/**/*.md` in `.prettierignore`: Prettier strips the indent from admonition content (`!!! note`) and moves it out of the box, even when a lint-staged hook runs it.

E2E tests are named `*.e2e.ts` because Vitest and Jest pick up `*.spec.ts` and `*.test.ts` as unit tests. Run axe on a settled page: the template waits for `networkidle` and for animations to finish, and a page that completes after a computation also waits for its own signal. A check in the middle of a transition gives false contrast errors.

If `verify` does not run ESLint, add it (`eslint --max-warnings=0`) so red lint is not discovered only in CI.

If the project already has a CI, add only the missing pieces and respect its checks (use `/busywork:fast-ci` to align or speed up an existing CI or to shard large suites). The `ci.yml` template already includes `workflow_dispatch`, the `changes` job (docs-only PRs skip `build`/`e2e`/`lighthouse`, post-merge `push` skips `e2e`/`lighthouse`), `--no-audit --no-fund`, the Playwright browser cache keyed on the `@playwright/test` version, `timeout-minutes` on every job (raise it if a normal run takes more than a third of it), and `ci-ok` accepting `skipped`. If PRs do not target the default branch (for example `devel`), add `target-branch` to `dependabot.yml`. Event values (`github.event.*`, `github.head_ref`) enter workflows only as the whole value of an `env:` key, then are read as `env.X`.

Done when every command that `ci.yml` runs exists in `package.json`.

## 3. Make it green locally

Run in order `lint -- --max-warnings=0`, `typecheck`, `test`, `build`, `e2e`, `lhci`, `npm audit --omit=dev --audit-level=high`.

Fix the cause of every failure: axe violations, lint warnings, Lighthouse scores, `npm audit` advisories. Lower a threshold only when the fix is a job of its own (for example the performance of a 3D scene): the new threshold acts as a floor against regressions, and the work to raise it becomes an issue cited in the PR. The same applies to a lint rule disabled with a directive. Set the floor from the CI measurement, not the local one: GitHub runners give lower performance scores, so open the PR first, then set the threshold below the CI median with some margin.

Lighthouse on Linux without a system Chrome: set `CHROME_PATH` to Playwright's Chromium and use `--no-sandbox` locally only.

Done when every command exits 0.

## 4. PR and CI

Open the PR. Done when every job in the PR is green, `ci-ok` included.

## 5. Repo settings

With `gh` (owner and name from `gh repo view --json nameWithOwner`):

```sh
gh api -X PATCH repos/OWNER/REPO -F allow_auto_merge=true
gh api -X PATCH repos/OWNER/REPO/code-scanning/default-setup -f state=configured
gh api -X POST repos/OWNER/REPO/rulesets --input - <<'EOF'
{"name": "protect default branch", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
 "rules": [{"type": "deletion"}, {"type": "non_fast_forward"},
  {"type": "required_status_checks", "parameters": {"strict_required_status_checks_policy": false,
   "required_status_checks": [{"context": "ci-ok"}]}}]}
EOF
```

Also enable the merge setting that matches `merge-method`: `allow_merge_commit=true` for `merge`, `allow_squash_merge=true` for `squash`, `allow_rebase_merge=true` for `rebase`.

The ruleset makes `ci-ok` required and blocks direct and force pushes to the default branch: this is what makes auto-merge wait. CodeQL default setup works on public repos; on a private repo without GitHub Advanced Security the call fails, so say so in one line.

Done when `gh api repos/OWNER/REPO/rulesets` lists the ruleset and `code-scanning/default-setup` returns `configured`.

## 6. Claude review

The `CLAUDE_CODE_OAUTH_TOKEN` secret is needed and only the user can create it: `claude setup-token`, then `gh secret set CLAUDE_CODE_OAUTH_TOKEN -R OWNER/REPO`. Until it exists, the review job passes and prints a notice. Ask for it with `needs input:` if it is missing.

The review does not run on a PR that modifies `claude-review.yml` itself: the action rejects a workflow that differs from the one on the default branch and ends the job green. The first real review arrives on the PR after the merge.

## 7. Project rule

Add to the project's `CLAUDE.md`, in the same PR (use the `merge-method` flag `--merge`, `--squash` or `--rebase` below):

```md
# CI and merge
- The CI (`.github/workflows/ci.yml`) and the ruleset on the default branch require a green `ci-ok`. Locally: `npm run lint -- --max-warnings=0`, `typecheck`, `test`, `build`, `e2e`, `lhci`.
- A PR that touches only `*.md`, `docs/` or `mkdocs.yml` (check with `gh pr diff N --name-only`) goes to auto-merge with `gh pr merge N --auto <merge-method flag>`: GitHub merges it when `ci-ok` is green. Every other PR waits for the user's review.
```

Auto-merge starts from the user's token and not from a workflow: a merge made with `GITHUB_TOKEN` does not trigger `push` workflows on the default branch, such as the docs deploy.
