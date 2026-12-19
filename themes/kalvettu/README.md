# Kalvettu

Kalvettu (கல்வெட்டு, "stone inscription") is the design system for Thirukkural for kids of all ages: a 48-language reader of the 1,330 kurals for ages 2 to 12. It takes its colours, proportions and shapes from the places where the Kural physically lives: cut in granite, written on palm leaf, cast in bronze, read by lamplight.

It is one of the themes of the [headless core](../core/). The core's components take this look with `data-ds-theme="kalvettu"`. This page holds what is Kalvettu's own: its tokens, its fonts, its rules, and the patterns no other theme has, such as the Garland, the leaf tiles and the Slab. None of it applies to sbmadhav.com pages, which use Harbor.

It has two schemes: **Day** (palm leaf) is the default; **Night** (lamp) is for Listen mode and bedtime.

## Use it

```html
<html lang="en" dir="ltr" data-theme="day">
<link rel="stylesheet" href="https://sbmadhav.com/design-system/kalvettu/v/1.0.0/tokens.css">
<link rel="stylesheet" href="https://sbmadhav.com/design-system/kalvettu/v/1.0.0/components.css">
<body class="kv-root kv-ground">
```

- Pin a version. `/design-system/kalvettu/v/<version>/` never changes; the same files without `v/<version>/` are the latest.
- Set `data-theme="night"` on the root for the Night theme. Night does not follow the system setting: the app chooses it.
- Set `lang` and `dir` on the root from the chosen language. See Direction.
- Build tools can read `tokens.json` (same folder) and map it into their own theme, for example a Tailwind theme. Use the token names, never copies of the values.
- Fonts are self-hosted in `/design-system/kalvettu/fonts/`: Latin (with extended Latin and Vietnamese), Tamil and Arabic in 1.0.0. `tokens.css` declares them with `unicode-range`, so a page only downloads the scripts it shows. Other scripts use the reader's system fonts until their files are added here.
- An app that must work offline (a PWA, a packaged app) copies one version's `tokens.css` and `components.css`, plus `fonts/` and `motifs/`, into its own build and replaces the `/design-system/kalvettu/` path prefix in the two CSS files with its own. Change nothing else in them.

## Where it comes from

| Reference | What we take from it | Where it shows |
|---|---|---|
| Thiruvalluvar Statue, Kanyakumari | 133 feet for 133 chapters: a 38 foot pedestal (the Book of Virtue) under a 95 foot figure (Wealth and Love). Three raised fingers for the three books. A palm-leaf manuscript in the left hand. | `pedestal` and `figure` proportions on every full-screen layout. The three-stroke book mark. Palm leaf as the reading surface. |
| Valluvar Kottam, Chennai | All 1,330 couplets cut into granite. A stone temple chariot rising in tiers from a base carved with the 133 chapters. | The Slab. The three book blocks on the splash, sized 38 : 70 : 25. `karungal` granite for the app shell. |
| Chola temples and bronzes, Thanjavur | Inscriptions running along the moulded plinth. Paintings on lime plaster. Copper-alloy bronzes. | The plinth rule under bars and slabs. `venkalam`, `patina`, `kaavi` and `manjal`. |
| Palm-leaf manuscripts | Letters are cut with a stylus, then rubbed with lampblack so they show. Leaves are strung on a cord through punched holes. | The motion rule "incise, then ink". Leaf strips with cord holes. The Garland of beads on a cord. |
| The threshold of a Tamil home | A kolam drawn at the door each morning. Jasmine. Rain. | The ground: a kolam pattern, floating jasmine, and small things from the kural on screen. |
| Sangam landscapes (tinai) | Five lands: hills, forest, farmland, seashore, dry land. | Five `tinai-*` colours for illustration tags only. |

**Sketch, never photograph.** The ground may carry small line sketches of Thiruvalluvar's face, drawn by us in `venkalam` and never behind text. Do not trace the official portrait, and do not use photographs of the statue, the chariot or a temple as backgrounds.

## Principles

1. **The verse is the monument.** The kural is the largest, most formal thing on the screen. Everything else is plinth.
2. **Seven words on two lines.** Every kural keeps its two lines in every layout and every language. Take the line break from the data; never re-break a kural.
3. **Stone holds, leaf carries.** Granite (`karungal`) is for things that stay put: app bar, stage, slab. Palm leaf (`olai`, `sangu`) is for things you read and touch.
4. **Virtue is the base.** Full-screen layouts split 38 to 95: a pedestal that carries the controls, a figure that carries the picture or the verse.
5. **Every script is first class.** Nothing in this system depends on Latin letters, capital letters or left-to-right reading.
6. **Alive, not busy.** The ground moves gently; the content never does. Nothing animates behind text a child is reading.

## Colour

- Page ground is `olai`. Cards and tiles are `sangu`. Text is `mai`, secondary text `mai-soft`.
- `karungal` is the shell. On it use `on-karungal`, `on-karungal-soft` and `karungal-line` only.
- `manjal` means "do this" or "selected". It is always a fill with `on-manjal` text and, on a light ground, a 2px `mai` edge so the control reads at 3:1.
- `kaavi` means "you are here": the current bead, the current tab, links, record. It also edges a wrong answer, always with words.
- `manjal-wash` marks the sentence being read and a correct answer.
- `venkalam` is ornament: moulding strokes, the cord, the kolam, the book mark, small labels. `patina` is information.
- `tinai-*` never carry meaning alone. Pair each with a text label.
- Colours that must be told apart differ in lightness. Right and wrong answers also differ in words.
- Never write a raw colour in a page or a component. `build.py` checks every text pairing above at 4.5:1 and every control edge at 3:1 in both themes.

## Type

| Role | Family | Notes |
|---|---|---|
| Kural (always Tamil) | Tiro Tamil | A literary book face. Regular weight, never bold, never letter-spaced. |
| Display, Latin | Castoro | The Latin companion to the Tiro faces. Regular weight: set `font-weight: 400` on headings. |
| Display, other scripts | Tiro Tamil, Tiro Devanagari Hindi, Amiri (Arabic, 700 for headings), Frank Ruhl Libre (Hebrew), Noto Nastaliq Urdu | Each language gets the book face of its own tradition. |
| Text and controls | Noto Sans with its script siblings | One voice across all 48 languages. |

- No all caps and no letter-spacing: most of our scripts have no capitals, and tracking breaks Tamil, Devanagari and Arabic.
- Smallest size is 13px. Story text is 17px.
- Line height by script: Latin 1.5 to 1.65, Tamil and Devanagari 1.6 to 1.7, Arabic and Hebrew 1.8 to 1.9, Nastaliq 2.2.
- Raise Arabic, Urdu and Hebrew sizes by about 10% to match the visual size of Latin.
- Labels grow up to 40% in translation. Buttons size to their text and wrap; never truncate.
- **Tamil never overflows.** A Tamil word is never broken and never clipped. Containers size to the word and wrap to another row when a line is full.
- Use the type tokens: `font: var(--text-title)`, or the classes `kv-text-title` and so on.

## Shape and motif

- **Leaf strip** (`kv-leaf`): a wide, low rectangle in `olai-deep`, `radius-leaf`, with one cord hole near each end. Holds the kural's words.
- **Slab** (`kv-slab`): a `karungal` panel, `radius-leaf`, `incise` shadow, sitting on a plinth rule.
- **Plinth rule** (`kv-plinth`): three stacked bands under bars and slabs: a hairline, a rounded 6px bar, a hairline. `venkalam` on leaf; on granite `karungal-line` hairlines with a `manjal` bar (`kv-plinth--stone`).
- **Bead** (`kv-bead`): a circle on a 2px cord. Ten beads are one chapter.
- **Book mark**: three upright strokes on a base line. The strokes are the three books.

### The ground

The page ground is built in layers, back to front (`kv-ground`):

1. `olai` with **leaf grain**: a faint horizontal line every 7px, 5% `venkalam`.
2. A **kolam** (`kv-kolam`): a looping line around a dot, tiled every 56px in `venkalam` at 16%.
3. **Floating things** in the page margins only, 4 to 8 per screen: jasmine flowers that bob (`kv-float`), and one small thing from the kural on screen, for example raindrops for the chapter on rain (`kv-drip`). The kural chooses the thing; default to jasmine alone.
4. **Sketches** (`kv-sketch`): two or three small line sketches of Thiruvalluvar's face that draw themselves, stay, then fade.

Layers 3 and 4 move at three depths as the page scrolls (`kv-parallax`). The whole ground is decoration: `aria-hidden="true"`, `pointer-events: none`, never under body text, and still with Reduce Motion on.

## Direction

This is the rule set that matters most. The app runs in 48 languages; Arabic, Hebrew and Urdu read right to left.

1. Set `lang` and `dir` on the root element from the chosen language. Nothing else switches direction.
2. Lay out with flex, grid and logical properties only: `margin-inline`, `padding-inline`, `inset-inline-start`, `border-start-start-radius`, `text-align: start`. No `left`, `right`, `ml-*`, `pr-*` or `text-left` in layout code. `build.py` fails on a physical property in `components.css`.
3. In a right-to-left language **everything mirrors**: brand to the right, controls to the left, columns swap sides, the Garland counts from the right, back and next arrows flip, sheets and drawers open from the other edge, and **the audio player mirrors too**: play on the right, parts and progress running right to left.
4. **Two things never mirror**, each inside its own `dir="ltr"` island:
   - The kural. Tamil reads left to right in every language, so the first word is always the left tile and the ink sweep on the verse runs left to right.
   - Time readouts and numbers inside them (`kv-time`). Format numbers with `Intl.NumberFormat` for the language; do not hard-code digits.
5. Wrap any run of another script inside a sentence in `<bdi>` (a Tamil word, a Latin name inside Arabic).
6. Icons that point (chevron, arrow, back, send, the play triangle) flip: give them `kv-points`. Icons that do not point (pause, star, lock, speaker, lamp) stay.
7. Translate the chrome, not only the content: every label, title and `aria-label`.
8. Test every screen in English, Tamil, Arabic and Urdu before it ships.

## Motion

One idea for content: **incise, then ink**. Content appears faint, as if cut by a stylus (`kv-cut`), then a dark sweep passes from the reading start and it turns to `mai` (`kv-ink`).

- Durations 400 to 900ms, ease-out. No bounce, no spin.
- Beads slide along the cord. Blocks rise from the plinth (`kv-rise`). Leaves grow from their start edge (`kv-leaf-in`).
- The splash runs once, in five beats: leaves, incise, ink, the three books rise, closing line. About 4.5 seconds. The title and Begin are visible from the first frame and a tap skips it.
- The ground floats slowly (7 to 10 seconds a cycle) and drifts on scroll at three depths.
- With Reduce Motion on, show the final state at once and stop the ground.

## Components

Live examples with their markup are on the reference page. The rules:

- **Button** (`kv-btn`): a pill that sizes to its label and wraps. `--primary` (`manjal`, one per screen), plain (outline), `--mark` (`kaavi`, record), `--quiet` (underlined link). 48px tall on phones, 44px minimum elsewhere.
- **Garland** (`kv-garland`, `kv-bead`): the chapter's ten kurals as beads on a cord. It is the only pager. Current bead `aria-current="page"`, done beads `is-done`. Wraps to two rows of five on phones; never scrolls sideways.
- **Leaf and word tiles** (`kv-leaf`, `kv-word`): the kural as tappable words on two leaf strips, one strip per line of the kural. Each tile holds the Tamil word and a syllable guide in the reader's script. Tiles size to their word and wrap. The selected tile is `aria-pressed="true"`.
- **Slab** (`kv-slab`, `kv-verse`): a kural as an inscription on granite, for kurals with no picture, the splash and share cards. One per screen, on a plinth rule.
- **Player** (`kv-player`): one play button and a track cut into the narration's parts (Story, Kural, Meaning), each sized by its real duration and tappable. No rewind, forward, loop or mute. With no narration, do not render it: show "Read this one together".
- **App bar and mode switch** (`kv-bar`, `kv-switch`): granite, with a plinth rule along its lower edge. Brand, the Listen, Read, Make switch, language, garland count, Library, Grown-ups.
- **Card and highlight** (`kv-card`, `kv-mark`): `sangu` surfaces for story and questions; `manjal-wash` for the sentence being read.

## Icons

2px rounded stroke, 24px grid, drawn in `currentColor`. No emoji anywhere: they render differently on every device and read differently across cultures.

## Words

Sentence case. Short sentences a seven-year-old can read aloud. Name things by what the child does: Listen, Read, Make, Your turn. Tamil terms appear with their meaning the first time: "amizhtham, the nectar of our world". No em dashes.

## Sources

- Thiruvalluvar Statue: https://en.wikipedia.org/wiki/Thiruvalluvar_Statue
- The palm-leaf manuscript in the statue's hand: https://www.hinduismtoday.com/magazine/december-1993/1993-12-stunning-statue-coming-to-cape-comorin/
- Valluvar Kottam: https://en.wikipedia.org/wiki/Valluvar_Kottam and https://chennai.nic.in/tourist-place/valluvarkottam/
- Inscriptions along the base of the Brihadisvara temple: https://mcid.mcah.columbia.edu/node/233499
- Chola materials: https://www.thehistoryofart.org/global/cultures/chola-art/

<!-- repo-only -->
<!-- Everything below this line is left out of the reference page by build.py. -->

## About this folder

Published by GitHub Pages at https://sbmadhav.com/design-system/kalvettu/. It is a theme of the headless core in `core/`, which reads `tokens.css` here through `theme.json`. A colour change here therefore also needs a new `version` in `core/contract.json`.

| File | What |
|---|---|
| `tokens.json` | Source of truth: colours in two themes, fonts, type, spacing, radius, shadow, proportion, and the `version`. |
| `theme.json` | Source. Maps the core's roles to these tokens. `theme.css` is generated from it by `core/build.py`. |
| `README.md` | Source of the guidelines on the reference page (everything above the repo-only marker). |
| `components.css` | Hand-written. Tokens only, logical properties only, classes prefixed `kv-`. |
| `reference.js`, `motifs/` | Hand-written. The reference page's theme and direction switches; the kolam tile. |
| `fonts/` | Self-hosted font files and their licences. Like `motifs/`, files here are added but never changed or removed, because every published version loads them by absolute path. |
| `tokens.css`, `index.html`, `v/<version>/`, `versions.json` | Generated by `build.py`. Never edit by hand. |

- Build: `python3 scripts/build.py` at the repo root builds everything, or `python3 themes/kalvettu/build.py` for this one. Commit what it generates.
- Versions: every release is also published at `v/<version>/` (`tokens.css`, `tokens.json`, `components.css`) and never changes once it is on `main`. A change to one of those files needs a new `version` in `tokens.json`.
- Checks in `build.py`: contrast in both themes, every colour in both themes, tokens only, logical properties only, every `var()` defined, fonts present, no em dashes, published versions unchanged. Unit tests are in `tests/unit/test_kalvettu.py`, end-to-end tests in `tests/e2e/specs/kalvettu.spec.ts`.
- License: code MIT, guidelines CC BY 4.0, fonts SIL Open Font License 1.1 (see `fonts/LICENSES.txt`, which is published beside the font files).
