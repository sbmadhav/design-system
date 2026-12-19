# Learn Vedic Math

Learn Vedic Math is the look of [learnvedicmath.com](https://learnvedicmath.com/), a mental math game for ages 4 to adult. It is [Harbor](/design-system/) with a blue and a purple of its own, because the game needs five accents that can be told apart.

It extends Harbor: four tokens and the link colour are written here, and everything else is Harbor's. A change to Harbor reaches this theme in the next core release.

## Use it

```html
<html lang="en" data-ds-theme="vedic-math">
<link rel="stylesheet" href="/design-system/core/v/1.1.0/core.css">
<link rel="stylesheet" href="/design-system/core/v/1.1.0/themes/vedic-math.css">
<link rel="stylesheet" href="/design-system/v/2.2.0/tokens.css">
<link rel="stylesheet" href="/design-system/vedic-math/v/1.0.0/tokens.css">
<link rel="stylesheet" href="/design-system/vedic-math/v/1.0.0/components.css">
<body class="ds-root ds-page">
```

- The first two files are enough for a page without patterns. The patterns also need Harbor's tokens and then this theme's, in that order.
- A page built on Harbor's `md-` components needs only Harbor's files and this theme's `tokens.css` after them. That is how the site works today.
- Pin a version. `/design-system/vedic-math/v/<version>/` never changes; the same files without `v/<version>/` are the latest.
- The schemes are Harbor's: Daybreak and Deep Space. They follow the system setting until `data-theme="light"` or `"dark"` is set.

## What each colour means

| Colour | Meaning |
|---|---|
| `coral` | The brand, and the main action |
| `sun` | Explorer, about 4 to 7 |
| `sky` | Challenger, about 8 to 12 |
| `plum` | Pro, 13 to adult, and everything about a sutra |
| `sky-strong` | Links and the focus ring |
| `plum-strong` | A sutra's name, and the working it adds to a sum |

- A Mode always shows its name and its icon with its colour.
- Text on an accent is `on-accent`, never white. Text in an accent's colour takes its `-strong` shade.
- Things that only need telling apart, such as belts, use Harbor's category colours and not these.

## Principles

1. **One line of work.** The page is as short as the method. Say it once, show the sum, stop.
2. **Plain English first.** A trick leads with what it does. Its Sanskrit name comes under it, in purple, with its meaning.
3. **Show both ways.** The sutra way only looks quick beside the school way, so show the same sum twice.
4. **Nothing hurries you.** Movement never carries information and never counts down.

## Type

Fredoka for headings by day and Space Grotesk at night, Nunito Sans for text: Harbor's faces. Line up digits with `font-variant-numeric: tabular-nums`.

## Patterns

- **Dawn sky** (`lv-sky`): fixed behind the page. Give the content `position: relative` and a `z-index`.
- **Start button** (`lv-play`): one on a page, for starting the game. Every other action is `ds-btn`.
- **Mode cards** (`lv-modes`, `lv-mode`): always in the order Explorer, Challenger, Pro. The whole card is one link, so put no other control in it.
- **Two ways** (`lv-ways`, `lv-way`): the school way first. The board is a picture of the steps, so it is `aria-hidden` and the steps are also written out.
- **Sutra card** (`lv-sutras`, `lv-sutra`): the trick, the Sanskrit name, the meaning, one example, one link.
- Sanskrit names take `lang="sa-Latn"`. Sums and boards take `dir="ltr"`: numbers do not mirror.
- The Nikhilam Family, the site's mascots, belong to the site. They are not in this repo or under its licence.

## Motion

Only the ring around the start button repeats, every four seconds. It stops with reduced motion, or with `motion-paused` on the root element.

## Words

Short sentences that a child can read aloud. Say where the sutras come from: Bharati Krishna Tirtha's book, published in 1965. They are not found in the Vedas, so never say that they are. No em dashes, and no emoji.
