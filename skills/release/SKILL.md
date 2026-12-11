---
name: release
description: >-
  Publishes a release: opens the release PR from the integration branch (such as devel) to the default branch, then SemVer from Conventional Commits, version files, annotated tag, GitHub Release notes. Also closes leftover issues and cleans merged branches and worktrees. Use when a release PR lands or the user says "cut a release", "release this", "tag it", "publish a version", "create a GitHub release", "bump the version", "what version would this be?".
license: MIT
---

# release

A release keeps four places aligned: the version in the project files (`package.json`, `pyproject.toml`, `Cargo.toml`...), the `vX.Y.Z` tag, the GitHub Release, and what the site or published package shows. If one lags, readers see a number the code does not have.

## Conventions

Read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). Needed: `merge-method`, `integration-branch`, `issue-first`, `keep-release-branches`, `docs-with-change`. If one is missing, stop before changing anything and tell the user to run `/busywork:setup`.

- `issue-first: yes`: run section 5 (close leftover issues) and cite issues with `Closes #N` in any PR you open. `no`: skip section 5 and do not mention issue numbers you did not find in the PRs.
- `keep-release-branches: yes`: release branches are never deleted, locally or on the remote. `no`: a release branch whose PR is merged is deleted in section 6.
- `merge-method` decides how the release PR is merged and how section 5 finds the shipped PRs.
- `integration-branch`: with a branch name, section 4 ships it through a release PR to the default branch. With `none`, section 4 releases straight from the default branch.
- `docs-with-change: yes`: section 2 applies and suggests `/busywork:readme` and `/busywork:docs`. `no`: skip section 2.

## 1. Read the project first

Project rules win over this skill. Look, in order, for:
- `CLAUDE.md` and a release doc (`docs/release.md`, `RELEASING.md`, `CONTRIBUTING.md`): release branches, files to regenerate, post-deploy checks.
- A release script (`scripts/release.*`, `npm run release`, `release-please`, `changesets`, `semantic-release`) and a workflow (`.github/workflows/release*.yml`). If present, use it: first as a preview (`--dry-run` or equivalent), then for real.
- The default branch (`gh repo view --json defaultBranchRef -q .defaultBranchRef.name`) and `integration-branch`.

If a workflow already releases on merge, your job is to check its outcome (`gh run list --workflow <file> --limit 1`), not to release a second time.

## 2. Before merging: align what describes the repo

Only if `docs-with-change` is `yes`. Changes enter the released version only if they are on the branch when you tag it. Compare the draft notes against:
1. **GitHub**: `gh repo view --json description,homepageUrl,repositoryTopics`. If they no longer describe the project, fix with `gh repo edit --description ... --homepage ... --add-topic ... --remove-topic ...`.
2. **README and docs**: remove what the release removed, add what it introduced. Suggest `/busywork:readme` for the README and `/busywork:docs` for the docs site. File changes follow the project's normal flow (branch, PR), never a direct commit to the default branch.

## 3. Compute the version

Commits from the last SemVer tag to the branch being released (`origin/<integration-branch>`, or the default branch when it is `none`): `git log "$(git describe --tags --abbrev=0)..origin/<branch>" --format='%s%n%b'`. With no tag, the first release is the version already in the project files.

| Commit | Example | Bump |
| :--- | :--- | :--- |
| Breaking change | `feat!: ...` or footer `BREAKING CHANGE:` | major |
| Feature | `feat: ...`, `feat(scope): ...` | minor |
| Everything else | `fix:`, `perf:`, `refactor:`, `docs:`, `chore:` ... | patch |

The highest bump wins. On `0.x` a breaking change only raises the minor, unless the project says otherwise. If the user asks for a specific bump, use it. If they only ask for a preview ("what version would this be?"), stop here and show version and notes.

## 4. Release (no project script)

Set `new=vX.Y.Z` from section 3, and write the notes to `notes.md` (format below).

**With `integration-branch: none`**, release from the default branch:

```bash
npm version "${new#v}" --no-git-tag-version
git commit -am "chore(release): $new"
git tag -a "$new" -m "$new"
git push origin HEAD "$new"
gh release create "$new" --title "$new" --notes-file notes.md --verify-tag
```

**With an integration branch**, ship it through a release PR. `<int>` is `integration-branch`, `<default>` the default branch:

1. `git fetch origin`. If `git log --oneline origin/<default>..origin/<int>` prints nothing, there is nothing to release: stop and say so.
2. Release branch and version bump:
   ```bash
   git switch -c "release/$new" "origin/<int>"
   npm version "${new#v}" --no-git-tag-version
   git commit -am "chore(release): $new"
   git push -u origin "release/$new"
   ```
3. Open the PR. With `issue-first: yes`, add a `Closes #N` line to the body for each open issue of the shipped PRs (section 5 finds them): GitHub closes them when the PR enters the default branch.
   ```bash
   gh pr create --base <default> --head "release/$new" --title "chore(release): $new" --body-file notes.md
   ```
4. Wait for green CI (`gh pr checks <n> --watch`), then merge with the `merge-method` flag. Asking for the release is the user's yes for this PR. Add `--delete-branch` only when `keep-release-branches` is `no`.
5. Tag what landed and publish:
   ```bash
   git fetch origin
   git tag -a "$new" "origin/<default>" -m "$new"
   git push origin "$new"
   gh release create "$new" --title "$new" --notes-file notes.md --verify-tag
   ```
6. Bring the release back into the integration branch, so the next release starts from the bumped version: `git push origin "origin/<default>:refs/heads/<int>"`. Git refuses it unless it is a fast-forward; if refused, open a PR from `<default>` to `<int>` and merge it with the `merge-method` flag. Never force-push.

Use the language's own version command in place of `npm version` (it should also update the lockfile), and regenerate any file that depends on the version.

- Without an integration branch, the release commit goes on the default branch only if the project allows it (pushes are often protected: use a PR or the escape hatch the project documents, never `--force`).
- No `[skip ci]` in the message if a deploy starts from the push: the site would stay on the previous version.
- Notes in `notes.md`, grouped by type: `### Features`, `### Bug Fixes`, `### Other changes`, a breaking change on top. Each entry cites its PR (`#N`).

## 5. Close leftover issues

Only if `issue-first` is `yes`. GitHub runs `Closes #N` only when a PR enters the default branch. If work PRs merge into an integration branch, their issues stay open after the release. Collect the issues of the PRs that shipped and close the ones still open.

First plain `git log`, which prints PR numbers. `new` is the tag from section 4; with no previous tag, use only `"$new"` as the range. Before the tag exists (step 3 of the release PR), use `origin/<int>` in place of `$new`:

```bash
new=vX.Y.Z
prev=$(git describe --tags --abbrev=0 "$new^")
git log --format=%s "$prev..$new" | grep -oE 'pull request #[0-9]+|\(#[0-9]+\)' | grep -oE '[0-9]+'
```

`merge` produces `Merge pull request #N` subjects; `squash` and `rebase` usually leave `(#N)` at the end of the subject. If the list is empty, take the PRs from `gh pr list --state merged --base <default branch> --search "merged:>=<date of $prev>" --json number -q '.[].number'`.

Then the `gh` loop over the printed numbers, with no git inside. It reads the closing keywords from the PR body, so it also works on `gh` releases that lack the `closingIssuesReferences` field:

```bash
printf '%s\n' 12 14 16 |
  while read pr; do
    gh pr view "$pr" --json body,headRefName \
      -q '(.body | [scan("(?i)\\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):? +#([0-9]+)")[0]] | .[]), (.headRefName | capture("/(?<n>[0-9]+)-").n // empty)'
  done | sort -un |
  while read n; do
    [ "$(gh issue view "$n" --json state -q .state)" = OPEN ] || continue
    gh issue close "$n" --reason completed --comment "Released in $new."
  done
```

Review the list before closing: a branch `<prefix>/<n>-...` that only solved part of an issue would close it too early; leave that one open with a comment.

## 6. Clean up branches and worktrees

If the project has a cleanup script, use it (plan first, then run). Otherwise:
- `git fetch --prune` and `git worktree prune`.
- A branch goes only if a **merged** PR has exactly its tip as head (`gh pr list --state merged --head <branch> --json headRefOid`): a commit added after the merge keeps it alive.
- A worktree goes only if it is clean (no untracked files either), not `locked`, not the main checkout, and no session works in it. `git worktree remove <path>` without `--force` already refuses one with changes.
- Show the plan to the user before deleting. No `--force`, no `git worktree remove --force`.
- The default branch and integration branches (`main`, `master`, `devel`, `develop`) are never deleted. Release branches (`release/*`, and `archive/*`) are never deleted when `keep-release-branches` is `yes`, locally or on the remote; when it is `no`, a merged release branch is deleted with the rest of the plan.

## 7. Final checks

1. `git ls-remote --tags origin "$new"` returns the tag.
2. `gh release view "$new"` shows notes and changelog.
3. The version files and the `chore(release): $new` commit are on the default branch. With an integration branch, `git merge-base --is-ancestor origin/<default> origin/<int>` succeeds: the bump is back in `<int>`.
4. If there is a deploy, the site or published package shows the new version (the project's release doc gives the command).
5. If `issue-first` is `yes`, rerunning section 5 without `gh issue close` prints no open issues.
6. Cleanup lists nothing more, apart from what you left on purpose (say so in the summary).
