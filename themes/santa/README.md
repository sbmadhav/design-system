# Call Santa

Call Santa is the look of [callfromnorthpole.live](https://callfromnorthpole.live/), a phone line to the North Pole that a grown-up sets up and a child calls. It is a pine-dark snowy night with warm, bright things in it.

It is a theme of the [headless core](/design-system/core/). Buttons, cards, fields and dialogs are the core's. This page holds the colours, the rules and the five patterns that are only Call Santa's.

## Use it

```html
<html lang="en" data-ds-theme="santa">
<link rel="stylesheet" href="/design-system/core/v/1.1.0/core.css">
<link rel="stylesheet" href="/design-system/core/v/1.1.0/themes/santa.css">
<link rel="stylesheet" href="/design-system/santa/v/1.0.0/tokens.css">
<link rel="stylesheet" href="/design-system/santa/v/1.0.0/components.css">
<body class="ds-root ds-page">
```

- The first two files are enough for a page without patterns. The last two add the tokens by name and the `cs-` classes.
- Pin a version. `/design-system/santa/v/<version>/` never changes; the same files without `v/<version>/` are the latest.
- It is always night. There is no light scheme, and the system setting changes nothing.
- A site on another domain copies the files and the two font families, and changes nothing else in them. The site adds its own Nunito; without it the body text is Nunito Sans.

## Principles

1. **Night outside, paper inside.** The page is dark. Anything a parent reads closely or fills in sits on a cream card with dark ink.
2. **One red button.** Red is the next thing to do, so a screen has one. The hard shadow under it makes it look pressable.
3. **Gold is where you are.** The current step, the code to say, a tag. Mint is what is done.
4. **Decoration stays out of the way.** Snow, stars and lights never sit over text, never take a tap, and are hidden from screen readers.

## Colour

- Text at night is `snow`, secondary text `muted-on-dark`. On a card it is `ink` and `muted`. The core switches them, so use the `--ds-` roles and not the tokens for text.
- `candy` is for stripes and bulbs. White text needs `red`, which is darker.
- `gold` and `mint` always carry `ink`.
- Never tell done from current by colour alone: done also has a tick, and current has `aria-current="step"`.

## Type

Fredoka for headings, buttons and labels. Nunito for running text at 17px. No text below 14px, and no all caps.

## Patterns

- **String of lights** (`cs-lights`): hangs from the app bar, which needs `position: relative` or `sticky`. One on a page.
- **Snowfall** (`cs-sky`, `cs-snow`): fixed behind the page. Give the content `position: relative` and a `z-index` so it sits above.
- **The three voices** (`cs-cast`): always in the order Pip, Santa, Mrs. Claus, with Santa larger. The letters here stand in for the portraits, which belong to the site and are not in this repo.
- **Golden ticket** (`cs-ticket`, on a `cs-candy` card): a six-digit code. Give it an `aria-label` with spaces between the digits, so it is read digit by digit. It stays left to right in every language.
- **Set-up beads** (`cs-steps`): two to four steps. Mark finished ones `is-done`, with the word for screen readers.

## Motion

Snow falls in 22 and 34 seconds, bulbs fade in 3.2. With reduced motion, or with `motion-paused` on the root element, the snow is gone and the bulbs stay lit. A page with snow needs a way to pause it.

## Words

Short, warm and plain. Speak to the parent on the page and leave the jokes to Pip on the phone. No em dashes, and no emoji.
