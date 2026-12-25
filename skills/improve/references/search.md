# Search and pick

## 2. Search

Look for 3 to 8 candidates in these sources, cheapest first. If neither of the last 2 entries of `recent_types` is `ui` or `feature`, start from "UI and features": it is expensive, and at the bottom of the list it never gets its turn. Go through it anyway before saying there are no candidates.

In `grep` searches, leave out data and generated files (JSON data, lockfiles, `dist`) and cut long lines.

- **Open issues** (`gh issue list --state open`): small and clear ones first; skip those waiting on a user decision. Ticked boxes of the digest count as open issues.
- **Measurable checks**: failing or flaky lint and tests, build warnings, bundle size, Lighthouse, axe, `npm audit`, CI times (`gh run list`). Run only what the project says it can run without hogging the machine, one at a time.
- **Code and debt**: TODO/FIXME, dead code, duplication, files over the project's limits, outdated dependencies (patch and minor).
- **Security**: open Dependabot and code scanning alerts (`gh api repos/<owner>/<repo>/dependabot/alerts` and `.../code-scanning/alerts`, if the API answers), the ecosystem's dependency audit, secrets in versioned files, workflows with broad permissions or `pull_request_target` on PR code, unvalidated input at trust boundaries (HTTP requests, uploaded files, shell commands).
- **Docs and lessons**: rules in `CLAUDE.md` or design docs that the code does not follow; docs describing commands or files that no longer exist.
- **UI and features**: look at the screens and try the flows as a user, as described below.
- **Quiet areas**: the other sources keep leading to the same places. Take the first area in alphabetical order that is not in `recent_areas` and read its code and tests for at least one candidate, even if no check points there.
- **Mutations**: if the project already has a mutation tool configured (Stryker, mutmut, cargo-mutants), run it only on the quiet area, with a time limit. Each surviving mutant is a `test` candidate, with the mutation at `file:line` as evidence.

Each candidate has:

- a title and an estimated size in lines;
- **evidence**: `file:line`, command output or issue number. Without evidence it is not a candidate;
- a type: `automation`, `test`, `perf`, `a11y`, `security`, `debt`, `docs`, `dependencies`, `bug`, `ui`, `feature`;
- an **area**: the top-level folder of the files it touches, the package in a monorepo, or `root`.

Discard those already in the log (merged, abandoned or to ask) unless the evidence changed or the user ticked them in the digest.

### UI and features

Code alone does not show a crooked page or a flow that leads nowhere: open the product. Use the published site or an app already running. Otherwise start the dev server in a detached worktree from `origin/<base>`, and at the end of the search stop it and remove the worktree. On `dry run`, do not start anything. On a published site only browse: submit no forms, buy nothing, write no data. Take screenshots with the project's Playwright or whatever browser tool is available, and save them in the state folder (a temporary folder on `dry run`). If the product cannot be opened, search the code and say you did not see it running.

Take 2 or 3 screens or one flow per round, not the whole product.

- **`ui`** (only with an interface): look at the screens at 390 and 1440 px, in the themes the project has. Look for content that overflows or overlaps, uneven alignment and spacing, confused hierarchy, colors and sizes outside the tokens, equal components drawn differently, missing empty, loading, error and focus states, long text that breaks the layout. Evidence: the screenshot with its width and theme, plus a measure or a `file:line`.
- **`feature`** (also for CLIs, APIs and libraries, where the flow is a command or a call): walk through the main tasks described in the README or product docs. Look for actions without feedback, errors that do not say how to recover, data lost on reload, an action present on one screen and absent on its sibling, features promised and never built. Evidence: the steps to repeat it, what happens and what is missing.

Behavior that differs from what the code intends is a `bug`; an accessibility requirement is `a11y`.

For each candidate find its **basis**, the place where the project already decided how it should be: a rule in the design or product docs, a token, the pattern of sibling screens, a flow already started, an issue, a ticked box.

- With a basis it can be a round: cite the basis next to the evidence.
- Without one (a new look, a feature nobody planned) it is an idea for the digest, with the problem it solves and the solution you propose. At most 2 per round, so the user reads them. "It would look better" with no observed problem is not evidence, not even for the digest.

## 3. Pick

One candidate only:

1. small (at most ~200 diff lines, ~500 for `test` and `docs`, which leave the code's behavior alone) and with undoubtable evidence. Split an approved feature that is larger: the round ships the first piece that is useful by itself and opens an issue for the rest (with `issue-first: no`, a log note);
2. `security` first when the evidence is concrete (open alert, vulnerability reachable from the code); then `ui` or `feature` with a basis, if neither of the last 2 rounds was one; then `automation` (CI, hooks, scripts, guards), since every later round benefits;
3. if the last 2 entries of `recent_types` share a type, pick a different type;
4. prefer an area outside `recent_areas`; concrete security evidence counts in any area;
5. on ties, the one that removes the most risk for the end user.

Security on a public repo (`gh repo view --json visibility`): only vulnerabilities already public in dependencies (CVEs, Dependabot alerts) follow the normal round. A flaw of the project not yet known publicly is "to ask" and stays in the local log. On any repo, a secret already in a pushed commit is "to ask" too: the user has to rotate it, and published git history is not rewritten.

On `dry run`, stop here: write the chosen candidate, the discarded ones with reasons, the ideas for the digest, the issue text and the plan (files, tests, docs to touch). Create no issue, branch, worktree or PR and write no state.
