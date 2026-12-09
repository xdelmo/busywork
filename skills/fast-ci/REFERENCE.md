# Stack Optimization Reference

Companion to [`SKILL.md`](SKILL.md). Apply only the section(s) matching the repository's stack and measured bottlenecks.

## JS / TS & Frontend (Node, Playwright, Lighthouse)

- **Dependency install**: pass `--no-audit --no-fund` (`npm ci --no-audit --no-fund`) in jobs where `npm audit` is already a separate step in `check` (use equivalent flags for `pnpm` / `yarn`).
- **Build once, share artifact**: run the production build once in `build`, upload the output artifact (`retention-days: 1`), and reuse it across E2E and Lighthouse jobs.
- **Playwright browser cache**: export the exact version from `node_modules/@playwright/test/package.json` in `build` (`outputs.pw_version`) and key browser caches on `playwright-<os>-<browser>-<pw_version>`, not `package-lock.json`.
- **Playwright system deps (`ubuntu-24.04`)**:
  - Chromium and Firefox: install with `npx playwright install <browser>` only on cache miss; skip `install-deps` on cache hit.
  - WebKit: run `npx playwright install --with-deps webkit` on miss and `npx playwright install-deps webkit` on hit.
- **Worker tuning on 4-vCPU GitHub runners**:
  - Chromium / Android running WebGL (SwiftShader software rendering): `workers: 2` prevents CPU thrashing and stability timeouts.
  - Firefox (without WebGL) or pure-DOM suites: `workers: 4`.
  - WebKit / iPhone: `workers: 3` with balanced shards (`WebKit` 3 shards, `iPhone` 2 shards).
- **Avoid duplicate E2E coverage**:
  - Use `testIgnore` per project in `playwright.config.ts` for static/HTTP/CSP specs (Chromium only) and mobile-only vs desktop-only specs so skipped tests do not skew shards.
  - Combine light/dark theme axe scans into a single route navigation when the app updates `prefers-color-scheme` live (wait for `CSSTransition.finished` + `requestAnimationFrame` after switching).
- **Changed-spec stress runs (`e2e-changed`)**: trigger only when PR diffs add or modify spec files, run one job per Playwright project in parallel (avoid combining two projects into one runner), and pass `--pass-with-no-tests` so single-project specs exit `0` on excluded projects.
- **Lighthouse CI**: shard URLs across parallel jobs (`--collect.url=<url>`, always using `=` because `@lhci/cli` splits `--collect.` overrides per token) rather than running concurrent Chrome instances on one runner.

## Python

- **Environment & cache**: prefer `astral-sh/setup-uv` with `enable-cache: true` (or `actions/setup-python` with `cache: pip` / `poetry`) keyed on `uv.lock` / `requirements*.txt`.
- **Test parallelism**: run `pytest -n auto` (`pytest-xdist`) when test suites are I/O or CPU bound across independent tests.
- **Split fast vs slow**: run lint (`ruff`), typecheck (`mypy` / `pyright`), and unit tests on `push`; gate slow `@pytest.mark.integration` or browser tests to PRs (`workflow_dispatch` for manual full runs).

## Go

- **Cache**: `actions/setup-go` caches module and Go build caches automatically (`cache: true` by default); verify `cache-dependency-path` when `go.mod` is not at the repo root.
- **Split fast vs slow**: run `go vet` and `go test -race ./...` in parallel packages; isolate slow integration suites behind `-tags=integration` so post-merge `push` skips redundant heavy runs.

## Rust

- **Cache**: use `Swatinem/rust-cache@v2` to persist `target/` and Cargo registries cleanly across runs.
- **Test runner**: use `cargo nextest run` for faster per-test process parallelism; avoid `--release` builds in check jobs unless testing release-only behavior or benchmarks.

## JVM (Gradle / Maven)

- **Cache**: use `gradle/actions/setup-gradle` (Gradle build + dependency cache) or `actions/setup-java` with `cache: gradle` / `maven`.
- **Tasks**: run `test` separately from `integrationTest`, build artifacts once, and pass `--no-daemon` when not using the build cache action.

## .NET

- **Cache & restore**: restore once with `--locked-mode` and cache `~/.nuget/packages` keyed on `**/*.csproj` and `packages.lock.json`.
- **Build once**: run `dotnet build --no-restore` and `dotnet test --no-build --no-restore` (or share build output across parallel test slices).

## Docker / Containers

- **Layer cache**: configure `docker/setup-buildx-action` with `cache-from: type=gha` and `cache-to: type=gha,mode=max` scoped per image target.
- **Build once**: build and test the image once (or export via artifact/registry cache) instead of rebuilding per matrix shard.
