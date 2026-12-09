---
name: readme
description: Creates or updates a GitHub README with real screenshots, banner and diagrams, and aligns the repo description, topics, website link and social preview. Use when the user says "update the README", "write the README", "README with screenshots", "make the repo look good", "fix the GitHub page", "update description and topics", "check the README", "the README is stale", "get the repo ready to publish", or when a change makes the README's screenshots or commands stale. Not for documentation sites (use /busywork:docs).
license: MIT
---

# README and GitHub page

Someone opening the repo should understand in under a minute what it is, whether it is for them and how to try it. A false sentence does more harm than a missing one: the code is the source, the old README and memory are only hints.

Before changing anything, read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). If the section or any entry this skill uses is missing, stop and tell the user to run `/busywork:setup`. Then follow it: with `issue-first: yes`, open an issue before a change and have the PR close it with `Closes #N`; start branches from `integration-branch` and open PRs against it (the default branch when it is `none`); use `worktree-dir` for worktrees; with `docs-with-change: yes`, keep README and docs in the same PR as the change that made them stale.

## 1. Choose what to do

| Request | Steps |
|---|---|
| Full README, or generic request | 2, 3, 4, 5, 6, 7 |
| Check only | 2, 3, then the report; change nothing |
| Images only | 2, 4, 7; README text stays as is, except the requested image tags |
| GitHub info only | 2, 6 |

If the request is clear, start. Ask only what the repo cannot tell you and that changes the result, for example the audience when it is unclear.

## 2. Gather facts

Read in full only the README, manifests and repo rules. For the rest, start from precise questions (what it does, how it starts, what it produces, what limits it has): search each answer with `grep` and read only the lines you need. List images and recent commits. Then:

```sh
gh repo view --json nameWithOwner,description,repositoryTopics,homepageUrl,visibility,licenseInfo,defaultBranchRef,usesCustomOpenGraphImage
gh pr list --json number,title,headRefName,files
gh run list -L 5
```

- **Open PRs:** if one touches the README, images or the interface, start from its branch and say so in the summary. If it comes from a fork, ask.
- **Red CI:** find the cause with `gh run view <id> --log-failed` before editing. If it is unrelated to the README, handle it as a separate issue per the repo conventions and continue. If the request is only a check, just report it.

If `gh` is not authenticated, say so and continue with local files.

Write down for yourself five lines: audience, value in one sentence, best proof, first useful command, project status. Do not invent users, numbers, compatibility or features.

## 3. Check the README

Run the script from this skill's folder with `python3`, falling back to `python`:

```sh
PY=$(command -v python3 || command -v python)
"$PY" scripts/readme_check.py <repo-root>
```

It finds broken local images and links, missing alt text, heavy images, personal paths and placeholders. Then check by hand:

1. **Every fact:** commands, options, defaults, variables, versions, paths and behaviors. Find the definition in the code. If it is missing, fix or remove it.
2. **The first run:** read the commands before running them, then try them in a clean copy. Do not run deploys, migrations or commands on real data. If you cannot try them, say so.
3. **The first seconds:** name and a clear sentence at the top; a copyable command or visual proof near the start.
4. **Honesty:** status, limits and license are easy to find.
5. **Badges:** at most four, only if backed by a service (CI, version, license). No "PRs welcome" or star requests.

Report each problem with `file:line` and proof. Fix in this order: false facts, first run, top of the page, images, the rest.

## 4. Prepare the images

Real proof comes before decoration. Choose by project type:

| Project | Image |
|---|---|
| Web app | Screenshot of the running app |
| Mobile or desktop app | Screenshot from simulator or app |
| CLI or bot | Real output in a code block; an image only if it adds something |
| Library | Example with its result; no forced screenshots |
| Complex architecture | Mermaid diagram, which GitHub renders natively |
| Hardware or physical object | Photos supplied by the user; never generate one that looks real |

### Screenshots

Reuse the project's own script or Storybook stories first. Otherwise pick the source in this order:

1. **The project's public site**, if it answers `200` and shows the current version: `curl -sL -o /dev/null -w "%{http_code}" --max-time 20 <url>`.
2. **The project running locally**, if the site does not exist, does not answer, errors or shows an old version. Use the repo's start command with sample data and wait until the local address answers `200`. If the site was supposed to be up, note in the summary that it does not answer.
3. If it does not even start locally, report the error and keep the existing screenshots. Do not invent any.

Then capture:

```sh
npx -y playwright screenshot --channel chrome --viewport-size "1280,800" --wait-for-timeout 2000 <url> docs/images/<name>.png
```

For a phone add `--device "Pixel 7"` and drop `--viewport-size`. For dark theme add `--color-scheme dark`. If Chrome is missing, drop `--channel chrome` and install Chromium with `npx -y playwright install chromium`. Use `--wait-for-selector` if content arrives late. For login or clicks use the available browser tools.

- Use sample data. No names, emails, tokens, customers, browser tabs or personal paths.
- Third-party works (cards, photos, other people's logos): before committing, replace them with placeholders by intercepting image requests in the browser (Playwright `page.route`). Keep them only if the user asks: a PR keeps a copy that cannot be deleted.
- 1 to 4 screens: the main one, then only those that show different things.
- Open every image in a copy scaled to 900 px: no loading states, errors, cookie banners or unreadable text.
- Redo a screenshot with the same name, format and size so links stay valid.
- Stop the servers you started.

### Banners and diagrams

Add a banner only if requested or if the README has no identity and no strong screen. Use the project's logo, colors and shapes: if it would fit another repo once the name is removed, redo it.

- SVG with a 1200-wide `viewBox`, `<title>`, system fonts, important text at least 20 units and its own background. No `<script>`, `foreignObject`, remote fonts or images. GitHub does not guarantee SVG animations.
- PNG or WebP for realistic images. Keep text out of the generated image.
- GIF only if the user asks or motion explains the product; aim for 2 MB, 5 MB at most.
- For a new logo, use a dedicated logo or SVG design skill if you have one installed.

Put images where the repo already keeps them, otherwise in `docs/images/`. Aim for under 1 MB each. Before publishing photos, strip location and other metadata. Do not delete old images without searching for their uses; do not touch those still used.

```html
<p align="center">
  <img src="docs/images/home.png" width="100%" alt="Main screen showing the card list">
</p>
```

If the README also appears on npm or PyPI, relative paths can break: use absolute URLs or check there.

## 5. Write the README

Keep the language, tone and good parts already there. If README translations exist, update them together. Base order, removing what is not needed:

1. Name and one sentence: what it does and for whom.
2. Proof: screenshot, output or example.
3. Why use it, with verifiable differences, and when not to.
4. Quick start: requirements and tested commands.
5. Main usage, with one complete example.
6. How it works, briefly.
7. Status and limits.
8. Links to docs, contributing and license.

Use short sentences and concrete words. Drop "powerful", "simple", "fast" if you cannot prove it. Commands and needed information live in the text, never only in an image. A small project can have four sections. Move long details to the docs. GitHub already builds the table of contents. If the license is missing, flag it: the user chooses it.

## 6. Align the GitHub info

Start from the code, not the old description:

- **Description:** one sentence with the real value, about 120 characters, consistent with the README.
- **Topics:** 5 to 12, lowercase with hyphens, on purpose, technologies and domain. Remove false or old ones.
- **Website:** only a public URL that answers and belongs to the project. If none exists or it does not answer, leave the value as is and flag it; never a local address.
- **Social preview:** if useful, prepare a 1280x640 PNG under 1 MB. The user uploads it in Settings, Social preview, because `gh repo edit` cannot.

Show a table with current and proposed values, plus the exact command, for example:

```sh
gh repo edit OWNER/REPO --description "..." --homepage "https://..." --add-topic new --remove-topic old
```

**Wait for a yes before running it:** these changes are public immediately and do not go through a PR. "Update the repo" authorizes the proposal, not the command. Afterwards, re-read with `gh repo view`. Do not change name, visibility or other settings.

The text may end up in quotes in a shell: do not use `$`, backticks or `!` taken from files.

## 7. Verify and deliver

1. Rerun `readme_check.py`: no errors. Explain remaining warnings.
2. Re-read only the README and answer: what is it, why use it, how to try it, what limits does it have, is it maintained? If an answer is missing, fix it.
3. Look at images and page at about 900 px and 360 px, light and dark. If delivery is a PR, push the branch and open the README on that branch in GitHub with the browser tools. If you have no access, say so and continue. For other preview services on a private repo, ask first.
4. Check the diff: no personal data, secrets or unrelated files.

In the summary write: what changed, what you really tried, what you could not verify and the GitHub proposal to approve. Do not add signatures or links to this skill.
