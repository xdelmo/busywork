---
name: docs
description: Creates a MkDocs Material documentation site styled like the project and keeps it updated in the same branch as every change. Use when the user says "create the docs", "make a documentation site", "mkdocs", "technical case study", "document the architecture", "update the docs", and also unprompted whenever a feature, command or behavior changes in a project that already has `mkdocs.yml`.
license: MIT
---

# MkDocs for any project

The template is a Material for MkDocs site: technical case study plus developer guide, automatic deploy. The starting files are in `assets/` (`*.example`) and are copied from there. They provide structure only: **colors, fonts, logo, language and tone come from the project**.

Before changing anything, read the `## Repo conventions` section of the project's `CLAUDE.md` (or `AGENTS.md`). If the section or any entry this skill uses is missing, stop and tell the user to run `/busywork:setup`. Then follow it: with `docs-with-change: yes`, docs are updated in the same branch and PR as the code change (section 3 applies); with `issue-first: yes`, open an issue first and have the PR close it with `Closes #N`; start branches from `integration-branch` and open PRs against it (the default branch when it is `none`); use `worktree-dir` for worktrees; with `code-comments: avoid`, add no comments to config, CSS or workflow files.

## 1. Find out why you are here

- **The project already has `mkdocs.yml`**: go to "Keep the docs updated".
- **It does not**: "Create the docs".

## 2. Create the docs

### Derive the style from the project (before writing CSS)

Look in this order and use the first thing you find:
1. Design docs or tokens: `DESIGN.md`, `PRODUCT.md`, `tokens.*`, `tailwind.config.*`, `theme.*`, `:root` variables in CSS, `ThemeData`/`colors.xml` in mobile apps.
2. The project's logo and favicon (extract the dominant colors from the logo).
3. Fonts the frontend already uses (`@font-face`, Google Fonts in the HTML, theme config).
4. Only if there is nothing: Material with a neutral palette, Inter + JetBrains Mono, and tell the user.

Site language = the project's interface language (`theme.language`); if the project is bilingual, write the docs in the README's main language and do not create a multilingual site unless asked.

### Structure

Copy and adapt (do not paste blindly: remove what the project does not have):
- `assets/mkdocs.yml.example` to `mkdocs.yml`. Keep the navigation `features`, the auto/light/dark theme toggle with `primary: custom`, and the extensions (mermaid via superfences, admonition, details, highlight, attr_list, md_in_html, toc with permalink). Replace the `<...>` placeholders: `site_name`, `site_url`, `repo_url`, `repo_name`, `copyright`, `extra.social`, `logo`, `favicon`; remove the `nav` deep-dive entry until a page exists.
- `assets/extra.css.example` to `docs/stylesheets/extra.css`. Rename the `--proj-*` variables with a project prefix and put the project's colors in them. For the `slate` scheme choose variants that keep AA contrast (lighter links). Keep visible focus and `prefers-reduced-motion`.
- Logo/favicon in `docs/assets/images/`. If the project has no logo, do not invent one: remove `theme.logo` and use `theme.icon.logo: material/<suitable icon>`; the app's own favicon (`favicon.ico`, `public/`) works if present.
- Fill the `<...>` placeholders (public author, social links) only with what the project already exposes (LICENSE, README, `repo_url`); otherwise remove the line.
- Add `site/` to `.gitignore`.

Pages (adapt names to the project):
- `index.md`: executive summary with the problem, the solution, a mermaid diagram of the typical flow, and a stack table.
- `architecture.md`: system design with mermaid (component flowchart), layers and responsibilities.
- `deep-dives/*.md`: one page for each non-obvious technical decision: why, discarded alternatives, a real snippet with its file path in the line above it.
- `dev-guide/setup.md`, `dev-guide/ci-cd.md`: how to start, test and release, with the project's real commands.

Every claim comes from code you read: no invented features, snippets copied from real files and shortened.

If `docs/` already holds material not meant for the site (plans, specs), exclude it with `exclude_docs:` in `mkdocs.yml` instead of moving it.

### Deploy

Use the hosting the project already has (`vercel.json`, `netlify.toml`, existing Pages workflows). If it has none, use GitHub Pages and say so in the summary, without stopping to ask:
- GitHub Pages: `assets/docs.yml.example` to `.github/workflows/docs.yml`. Action versions: those of the repo's other workflows; if there are none, the latest major actually read (`gh api repos/actions/checkout/releases/latest --jq .tag_name`), not from memory.
- Vercel: `assets/vercel.json.example`.
- Netlify: `netlify.toml` with `command = "pip install mkdocs-material && mkdocs build"` and `publish = "site"`.

### Project rule

If `docs-with-change` is `yes`, nothing more is needed: the entry already tells every agent to update docs with the change. If the project's `CLAUDE.md` should name the site, add one line saying that new features, commands and behavior changes must update the README and the MkDocs site in `docs/`, and that new pages are registered in `mkdocs.yml`.

## 3. Keep the docs updated

On every code change in a project with `mkdocs.yml`, in the same branch and PR (when `docs-with-change` is `yes`):
1. Look at the diff and ask: which pages describe what changed? (`grep -rl` in `docs/` for touched file names, functions, commands.)
2. Update text, snippets and mermaid diagrams that are no longer true. A snippet with a file path must match the current code.
3. New feature with a non-obvious technical decision: new `deep-dives/` page, registered in `nav`.
4. Renamed or deleted files: remove or fix references and `nav` entries.
5. Do not change the existing style: new pages follow the tone and structure of the existing ones.

## 4. Verify

- `mkdocs build --strict` (install with `pip install mkdocs-material` or `uv pip install`, in a venv): no warnings about broken links or pages outside nav.
- If you show the site locally with `mkdocs serve`, check with `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/` that it answers 200 before giving the link.
- Privacy: no absolute home paths, emails, tokens or `.env` in the docs. Name and social links only if already public in the project (README, site).
