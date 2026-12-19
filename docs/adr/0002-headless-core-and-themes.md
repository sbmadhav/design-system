# A headless core, with looks as themes

Status: accepted (owner decision, 2026-12-18). First release: core 1.0.0.

This repo held two whole design systems, one for sbmadhav.com and Kalvettu for Thirukkural for kids, and a third look existed only inside the Call Santa site. Each had its own button, card, switch and focus ring. An accessibility or touch-size fix had to be made in each, and starting a product meant copying one of them.

So:

1. **The design system is headless.** `core/` holds structure, states, accessibility and a little behaviour, as `ds-` classes. It has no colour, font, radius or shadow. Without a theme it falls back to system colours.
2. **A look is a theme, and a theme is data.** `core/contract.json` lists the roles. `core/themes/<name>.json` fills them from the theme's existing tokens, and the build writes `core/themes/<name>.css`. Harbor (sbmadhav.com), Kalvettu and Call Santa are the first three.
3. **What only one theme has is a pattern** and stays with it: the shared header, kid mode and Bolt (Harbor); the Garland, leaf tiles and Slab (Kalvettu); the lights and golden ticket (Call Santa).
4. **Nothing published moves.** `/design-system/tokens.css`, `/design-system/components.css`, `/design-system/kalvettu/` and every `v/<version>/` keep their URLs and bytes. The core is versioned on its own under `core/v/<version>/`, by the rules of ADR 0001.

## Considered Options

- **Move Harbor's files into `themes/harbor/`**: rejected. Live pages and a service worker pin the root paths, so each would need a copy left behind for no gain.
- **Rebuild `md-` and `kv-` on the core now**: deferred. It would change files that live pages load, for no visible result. The overlapping components (button, card, chip, switch, dialog, progress) can move in the next major version of each.
- **Let a theme ship its own CSS rules**: rejected. Themes would drift into forks of the components again. A theme that cannot say something gets a new role in the contract, for everyone.
- **One set of colours for page and cards**: tried first, and Call Santa broke it: its cream cards with dark ink sit on a night page. A card and the app bar can therefore each override the roles that differ.

## Consequences

- Until the overlap moves, a button exists as `ds-btn`, `md-btn` and `kv-btn`. New work uses `ds-btn` unless it is a page of sbmadhav.com.
- A token change in Harbor or Kalvettu that a theme map uses also needs a new core version. The immutability check says so.
- Call Santa's tokens are copied from that site, so they can fall behind it until the site loads the theme itself.
