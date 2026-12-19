# Data-only themes with a reference page, and themes that extend one

Status: proposed (2026-12-19).

Call Santa had a map for the core and no page: its patterns existed only in its own site. Learn Vedic Math had nothing here, although it is Harbor with four tokens changed. Harbor and Kalvettu each have a build script of several hundred lines, and two more copies would be two more to keep in step.

So:

1. **One script builds every data-only theme.** `scripts/themes.py` reads `theme.json`, `tokens.json`, `components.css`, `patterns.html` and `README.md`, and writes `tokens.css`, the reference page and the release. The page is made of the core's own components, so it also shows that the theme works.
2. **A theme can extend another.** `"extends": "harbor"` takes its schemes, roles and tokens, and lists only what differs.
3. **Patterns are versioned with the theme**, at `/design-system/<name>/v/<version>/`, apart from the core.
4. **Character art stays with its site.** The product repos are private and all rights reserved. This one is public and MIT, and a licence once given cannot be taken back.

## Considered Options

- **Copy Harbor's map for Learn Vedic Math**: rejected. Sixty values would drift from Harbor, and only one role differs.
- **Move Harbor and Kalvettu to the new script now**: deferred. Their pages hold things it does not cover, such as kid mode and the script tests, and nothing is gained for a reader.

## Consequences

- Core 1.1.0 adds one theme stylesheet. The other three hold the same values as in 1.0.0.
- A Harbor release that changes a token also changes Learn Vedic Math in the next core release.
- The two sites still carry their own copies of these patterns. Moving them to `cs-` and `lv-` from here is a change in each site.
