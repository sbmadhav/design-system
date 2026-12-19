# Madhav design system

A headless design system and its themes. The core holds structure, states, accessibility and behaviour, with no look of its own. A theme is a look. See the same app in each one at [sbmadhav.com/themes](https://sbmadhav.com/themes/).

| | For | Folder | Reference |
|---|---|---|---|
| **Core** | Any product | [`core/`](core/README.md) | [/design-system/core/](https://sbmadhav.com/design-system/core/) |
| **Harbor** | sbmadhav.com | [`themes/harbor/`](themes/harbor/README.md) | [/design-system/](https://sbmadhav.com/design-system/) |
| **Kalvettu** | [Thirukkural for kids of all ages](https://github.com/sbmadhav/ceyarkai-kural) | [`themes/kalvettu/`](themes/kalvettu/README.md) | [/design-system/kalvettu/](https://sbmadhav.com/design-system/kalvettu/) |
| **Call Santa** | [callfromnorthpole.live](https://callfromnorthpole.live/) | [`themes/santa/`](themes/santa/README.md) | [/design-system/santa/](https://sbmadhav.com/design-system/santa/) |
| **Learn Vedic Math** | [learnvedicmath.com](https://learnvedicmath.com/) | [`themes/vedic-math/`](themes/vedic-math/README.md) | [/design-system/vedic-math/](https://sbmadhav.com/design-system/vedic-math/) |

Part of [sbmadhav.com](https://sbmadhav.com). A push to `main` builds this repo and publishes it with GitHub Pages as a project site, and the user site's custom domain puts it at https://sbmadhav.com/design-system/. Pages from [sbmadhav/sbmadhav.github.io](https://github.com/sbmadhav/sbmadhav.github.io), [sbmadhav/vedic-math](https://github.com/sbmadhav/vedic-math) and [sbmadhav/state-of-voice-agents](https://github.com/sbmadhav/state-of-voice-agents) load its CSS by absolute URL. Local setup, the build and the checks are under "This repo" in [Harbor's README](themes/harbor/README.md).

`main` is protected: every change from someone else arrives as a pull request, needs the owner's review and passing checks, and nothing merges without approval.

## Layout

| Folder | What it holds |
|---|---|
| `core/` | The headless core, with its releases in `core/v/` |
| `themes/<name>/` | One theme: `theme.json` maps the core's roles to its tokens, `theme.css` is generated from it. Each also keeps its own tokens, components, guidelines and releases (`v/`) here. Harbor and Kalvettu have a build of their own; Call Santa and Learn Vedic Math are data only, built by `scripts/themes.py` |
| `scripts/` | `build.py` builds and checks everything, `themes.py` builds the data-only themes and their reference pages, `publish.py` puts the site together, `check_sites.py` checks the sites that use the tokens |
| `tests/unit/`, `tests/e2e/` | Python unit tests, Playwright end-to-end tests |
| `docs/adr/` | Decisions |

**Folders are not URLs.** `scripts/publish.py` maps one to the other and writes `_site/`, which GitHub Actions deploys. URLs never move, because other sites pin them: `themes/harbor/tokens.css` is served at `/design-system/tokens.css`, and `themes/harbor/v/` at `/design-system/v/`. See [ADR 0004](docs/adr/0004-themes-folders.md).

## Build

```sh
pip install markdown
python3 scripts/build.py                                   # build, check, write _site/
python3 scripts/build.py --check-immutable origin/main     # also fail if a published URL or release would change
python3 -m unittest discover -s tests/unit
```

## Which sites use the tokens

`scripts/sites.json` lists the public sites that should use these tokens. `check_sites.py` fetches each one and prints one line per site (Python standard library only):

```sh
python3 scripts/check_sites.py            # add --latest to exit 4 when a site uses an older release
```

| Line starts with | Meaning | Exit code |
|---|---|---|
| `OK` | It uses the latest release | 0 |
| `OLDER` | It uses an older release. Pages pin a version on purpose, so this is a warning | 0, or 4 with `--latest` |
| `KNOWN` | A gap listed under `known` in `sites.json`, with its reason | 0 |
| `FAIL` | It loads no tokens or a version that was never released, its copy differs from the release, it redefines a token that `overrides` does not allow, or it answers with an error such as 404 | 1 |
| `UNCHECKED` | A fetch failed, so the site could not be fully checked | 3 |

The workflow `.github/workflows/sites.yml` runs it every Monday and on demand, and fails only on `FAIL`. To add a site, add it to `sites.json` (public URLs only); the fields are described at the top of `check_sites.py`.

## Contributing

Accessibility fixes, bug fixes and clearer guidelines are welcome. See [CONTRIBUTING.md](.github/CONTRIBUTING.md) for how to propose a change, and [SECURITY.md](.github/SECURITY.md) to report a security problem privately.

## License

The code in this repo is released under the [MIT License](LICENSE), and the written guidelines under CC BY 4.0 (see [LICENSE-CONTENT.md](LICENSE-CONTENT.md)). The fonts it declares are self-hosted by sbmadhav.github.io and keep their own license, the SIL Open Font License 1.1.

## Thank you, Claude

Built with Claude: much of this design system was designed and written together with Claude, Anthropic's AI assistant, through Claude Code. Thank you, Claude.
