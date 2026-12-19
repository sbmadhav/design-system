# Repo layout: published paths stay, everything else has a folder

Status: accepted (2026-12-19). Points 1 and 2 were replaced the same day by [ADR 0004](0004-themes-folders.md): published files moved into `themes/`, and a build keeps their URLs. Points 3 and 4 stand.

GitHub Pages publishes this repo as it is, so a file's path is its URL. The root mixed files that other sites load with tools, tests and notes that nobody should load, and `_config.yml` had to name each of those one by one.

So:

1. **A published path never moves.** The root files, `v/`, `icons/`, `core/` and `kalvettu/` stay (ADR 0001, ADR 0002). `compose.py` stays at the root because each release publishes it.
2. **Repo tools live in `scripts/`**: `build.py`, `check_sites.py`, `sites.json`. `core/build.py` and `kalvettu/build.py` stay with the folder they build, and the stylesheets they have published name them.
3. **Tests live in `tests/`**: `tests/unit/` for Python, `tests/e2e/` for Playwright, with its specs in `tests/e2e/specs/`.
4. **Community files live in `.github/`**: `CONTRIBUTING.md`, `SECURITY.md`. GitHub finds them there.

## Considered Options

- **Sources in `src/` or `themes/<name>/`, with a build that writes the published tree**: a cleaner repo, deferred. Pages would have to deploy from GitHub Actions instead of the branch, and a mistake in the switch would take the styles off every site at once. It is the next step if the root grows.
- **Leave it**: rejected. Each new tool needed its own line in `_config.yml`, and a forgotten line publishes the tool.

## Consequences

- The build command is `python3 scripts/build.py`. No published file changed, so there is no new release.
- `_config.yml` excludes whole folders, so a new script or test stays private without a new line.
