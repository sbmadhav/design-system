# One folder per theme, and a build that keeps the URLs

Status: proposed (2026-12-19). Replaces points 1 and 2 of ADR 0003, and point 4 of ADR 0002 as far as folders go: the URLs still never move.

The core has three themes, and each lived somewhere else: Harbor across the repo root, Kalvettu in a top-level folder from when it was a second design system, Call Santa only in `core/themes/`. Harbor's releases sat in a top-level `v/` that did not say whose they were. The cause was that GitHub Pages published the repo as it was, so a folder was a URL and could not move.

So:

1. **A theme is a folder**, `themes/<name>/`, with its map (`theme.json`), its generated stylesheet (`theme.css`), and whatever else it has: tokens, components, guidelines, fonts, build and releases.
2. **`scripts/publish.py` maps folders to URLs** and writes `_site/`. It copies files and never rewrites them. Nothing else knows the mapping.
3. **GitHub Actions deploys `_site/`** after the checks pass.
4. **A URL never goes away.** `--compare <ref>` fails when a URL that the ref publishes is missing, or when a published release changed. `--live` compares every file with the live site.

The move itself changed no published file except two reference pages whose text names repo paths.

## Considered Options

- **Move the folder and keep a copy at the old path**: rejected. Two copies of every file, and the top-level folder stays.
- **Redirects from the old paths**: not possible. GitHub Pages cannot redirect a stylesheet, and pages pin these URLs with integrity hashes.
- **Rewrite the paths inside released files**: rejected. Releases never change. The comments in them, and the paths in `theme.json`, therefore still name the published paths.

## Consequences

- Pages must have its source set to GitHub Actions. CI fails while it publishes from a branch, so the new layout cannot be merged before the switch.
- A preview needs a build first: `python3 scripts/build.py`, then the local server, which serves `_site/`.
- A new theme is one new folder. A theme with pages of its own also needs a line in `MOUNTS`.
