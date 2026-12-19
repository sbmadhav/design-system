#!/usr/bin/env python3
"""The theme maps, and the reference page, tokens.css and releases of each theme that is data only.

    python3 scripts/themes.py        (scripts/build.py runs it before core/build.py, which reads the tokens.css files)

A theme with a patterns.html (Call Santa, Learn Vedic Math) has no build script of its own. Its sources:
  theme.json       its map for the core: schemes, roles, patterns. "extends" names a theme it starts from
  tokens.json      its own tokens with their use, its fonts, its contrast pairings, and the version of its releases
  components.css   its patterns, hand-written on tokens and --ds- roles
  patterns.html    the live examples: one block for each pattern, and optional "ground", "bar" and "cover" blocks
  README.md        its guidelines
Generated (never edit): tokens.css, index.html, v/<version>/, versions.json. Harbor and Kalvettu have their own build.
Checks: contrast, no raw colours or physical properties in hand-written files, every var() defined, every pattern has an
example, no id used twice, no em dashes. scripts/publish.py --compare keeps releases unchanged.
Needs the markdown package (pip install markdown)."""
import html, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLISHED = ["tokens.css", "tokens.json", "components.css"]
RAW = re.compile(r"#[0-9A-Fa-f]{3,8}\b|\brgba?\(|\bhsla?\(")
PHYSICAL = re.compile(r"(?<![\w-])(?:margin|padding|border|inset)-(?:left|right)\b|(?<![\w-])(?:left|right)\s*:"
                      r"|text-align\s*:\s*(?:left|right)|(?<![\w-])float\s*:|border-(?:top|bottom)-(?:left|right)-radius")
e = html.escape


# ---------- theme maps ----------
def maps():
    """Every theme.json, by folder name. One that extends another starts from its schemes and roles, and "tokens" becomes
    the list of token stylesheets to load, the base theme's first."""
    found = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "themes").glob("*/theme.json"))}

    def whole(t):
        if "extends" not in t:
            return {**t, "tokens": [t["tokens"]]}
        base = whole(found[t["extends"]])
        merged = {part: {**base.get(part, {}), **t.get(part, {})} for part in ("roles", "card", "shell") if part in base or part in t}
        return {**base, **t, **merged, "tokens": [*base["tokens"], t["tokens"]]}
    return [whole(t) for t in found.values()]


def blocks(css):
    """Every top-level rule of a generated tokens.css as (selector, {name: value})."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(sel.strip(), dict(re.findall(r"--([\w-]+):\s*(.*?);\s*$", body, re.M)))
            for sel, body in re.findall(r"^([^\s@}][^{\n]*)\{\n(.*?)^\}", css, re.S | re.M)]


# ---------- contrast ----------
def rgb(value, over):
    """A resolved colour as sRGB 0..1; rgba() is laid over OVER. None for anything else."""
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        return [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    m = re.fullmatch(r"rgba\(([^)]+)\)", value)
    if m and over:
        *channels, a = [float(x) for x in m.group(1).split(",")]
        return [a * c / 255 + (1 - a) * o for c, o in zip(channels, over)]


def contrast(a, b):
    def lum(c):
        r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# ---------- pieces of a reference page, shared with core/build.py ----------
PAGE_CSS = """
  .ref-demo { padding: var(--ds-space-l); border: 1px dashed var(--ds-edge); border-radius: var(--ds-radius-surface); }
  .ref-demo > :is(.ds-card, .ds-bar, .ds-field) { flex: 1 1 260px; }
  .ref-panel { box-sizing: border-box; padding: var(--ds-space-l); border: 1px solid var(--ds-edge); border-radius: var(--ds-radius-surface); background: var(--ds-page); }
  .ref-list { display: flex; flex-direction: column; gap: var(--ds-space-s); margin: 0; padding: 0; list-style: none; }
  .ref-body p { margin: 0; }
  .ref-body code { font-family: ui-monospace, monospace; font-size: .875em; overflow-wrap: anywhere; }
  .ref-body pre { margin: var(--ds-space-s) 0 0; padding: var(--ds-space-m); overflow-x: auto; border: 1px solid var(--ds-line); border-radius: var(--ds-radius-field); background: var(--ds-control); color: var(--ds-text); direction: ltr; text-align: start; }
  .ref-body summary { inline-size: fit-content; min-block-size: 24px; cursor: pointer; }
  .ref-table { overflow-x: auto; }
  .ref-table table { border-collapse: collapse; inline-size: 100%; font: var(--ds-text-caption); }
  .ref-table :is(th, td) { padding: var(--ds-space-s); border-block-end: 1px solid var(--ds-line); text-align: start; vertical-align: top; }
  .ref-guide > :is(p, ul, ol) { max-inline-size: var(--ds-measure); }
  .ref-guide > :is(ul, ol) { margin: 0; padding-inline-start: var(--ds-space-l); }
  .ref-guide > h2 { margin-block-start: var(--ds-space-l); }
"""
CSP = "; ".join(["default-src 'self'", "script-src 'self'", "style-src 'self' 'unsafe-inline'", "img-src 'self' data:", "font-src 'self'",
                 "connect-src 'none'", "frame-src 'none'", "object-src 'none'", "base-uri 'self'", "form-action 'none'"])


def demo(title, markup, note=""):
    return (f'<section class="ds-stack"><h3 class="ds-title">{title}</h3>{note}<div class="ref-demo ds-row">\n{markup}\n</div>'
            f'<details class="ds-caption"><summary>Markup</summary><pre tabindex="0" role="region" aria-label="Markup: {title}"><code>{e(markup)}</code></pre></details></section>')


def table(label, head, rows):
    line = lambda tag, row: "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in row) + "</tr>"
    return (f'<div class="ref-table" tabindex="0" role="region" aria-label="{label}"><table><thead>{line("th", head)}</thead>'
            f'<tbody>{"".join(line("td", r) for r in rows)}</tbody></table></div>')


def guidelines(folder):
    """The introduction and the guide of a README.md, as HTML. What follows its repo-only marker is left out."""
    import markdown
    readme = (folder / "README.md").read_text(encoding="utf-8").split("<!-- repo-only -->")[0].split("\n", 1)[1]
    intro, guide = readme.split("\n## ", 1)
    guide = markdown.markdown("## " + guide, extensions=["tables", "fenced_code"])
    guide = guide.replace("<h2>", '<h2 class="ds-heading">').replace("<a href", '<a class="ds-link" href')
    guide = guide.replace("<pre>", '<pre tabindex="0" role="region" aria-label="Code sample">')
    tables = iter(range(1, 99))
    guide = re.sub(r"<table>", lambda m: f'<div class="ref-table" tabindex="0" role="region" aria-label="Guide table {next(tables)}"><table>', guide).replace("</table>", "</table></div>")
    intro = markdown.markdown(intro).replace("<p>", '<p class="ds-lede">').replace("<a href", '<a class="ds-link" href')
    return intro, guide


# ---------- a data-only theme ----------
THEME_CSS = """
  .ref-bar { position: relative; z-index: 2; }
  .ref-body main { position: relative; z-index: 1; }
  .ref-body main > section { scroll-margin-block-start: var(--ds-space-l); }
  .ref-cover { display: grid; gap: var(--ds-space-xl); align-items: center; }
  @media (min-width: 900px) { .ref-cover:has(> :nth-child(2)) { grid-template-columns: minmax(0, 1.1fr) minmax(0, .9fr); } }
  .ref-swatch { display: flex; gap: var(--ds-space-m); align-items: flex-start; }
  .ref-chips { flex: none; display: flex; overflow: hidden; border: 1px solid var(--ds-edge); border-radius: var(--ds-radius-field); }
  .ref-chips span { inline-size: 36px; block-size: 56px; }
  .ref-chips span:only-child { inline-size: 56px; }
  .ref-spec { padding-block-end: var(--ds-space-m); border-block-end: 1px solid var(--ds-line); overflow-wrap: anywhere; }
  .ref-demo > :is(div, ul, ol, figure) { flex: 1 1 100%; min-inline-size: 0; }
"""
SPECIMENS = [("display", "Hero headline"), ("heading", "Section heading"), ("title", "Card title"), ("lede", "Opening paragraph"),
             ("body", "Running text"), ("label", "Buttons, chips and labels"), ("caption", "Captions and hints")]
CORE_DEMOS = [
    ("Buttons and chips", '<button class="ds-btn ds-btn--primary" type="button">Begin</button>\n<button class="ds-btn" type="button">Not now</button>\n'
     '<button class="ds-btn ds-btn--quiet" type="button">Why we ask</button>\n<button class="ds-chip" type="button" data-ds-toggle aria-pressed="true">Stories</button>\n<span class="ds-tag">Section label</span>'),
    ("Card, field and progress", '<article class="ds-card ds-stack"><h4 class="ds-title">A card</h4>\n<p class="ds-caption">Text, controls and focus rings take the card\'s own roles.</p>\n'
     '<div class="ds-field"><label class="ds-label" for="nick">Nickname</label>\n<input class="ds-input" id="nick" placeholder="Swift Otter"></div>\n'
     '<div class="ds-progress" role="progressbar" aria-label="Progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="60"><span style="--ds-value: 60%"></span></div>\n'
     '<button class="ds-switch" type="button" role="switch" aria-checked="true" data-ds-toggle>Sound<span class="ds-switch__track"></span></button></article>'),
]


def build(t):
    here = ROOT / "themes" / t["id"]
    name, T, problems = t["name"], json.loads((here / "tokens.json").read_text(encoding="utf-8")), []
    version, tokens, schemes = T["version"], T["tokens"], t["schemes"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        return [f"tokens.json version must be semver, got {version!r}"]
    value = lambda tok, scheme: tok["value"] if isinstance(tok["value"], str) else tok["value"][scheme]

    # tokens.css
    def declare(scheme, pad="  "):
        return "\n".join([f"{pad}--{tok['name']}: {value(tok, scheme)};" for tok in tokens] + [f"{pad}color-scheme: {scheme};"])
    quoted = lambda family: f'"{family}"' if " " in family else family
    faces = "\n".join(f'@font-face {{ font-family: {quoted(f["family"])}; font-style: normal; font-weight: {f["weight"]}; font-display: swap; '
                      f'src: url({f["file"]}) format("{f["format"]}"); }}' for f in T.get("fonts", []))
    (first, base), *others = schemes.items()
    after = f" Load after {t['tokens'][0]} of {t['extends'].title()}, which it extends." if "extends" in t else ""
    css = (f"/* {name} tokens, version {version}. GENERATED by scripts/themes.py from tokens.json; edit that, not this.{after}\n"
           f"   Pin a version: /design-system/{t['id']}/v/{version}/tokens.css never changes. */\n\n" + (faces + "\n\n" if faces else "")
           + f"/* {base['name']} */\n{base['selectors'][0]} {{\n{declare(first)}\n}}\n")
    for scheme, s in others:
        if t["followsSystem"]:
            css += (f"\n/* {s['name']}, when the system is {scheme} and the page has not asked for {base['name']} */\n@media (prefers-color-scheme: {scheme}) {{\n"
                    f"  :root:not([data-theme=\"{base['value']}\"]) {{\n{declare(scheme, '    ')}\n  }}\n}}\n")
        css += f"\n/* {s['name']} */\n{s['selectors'][0]} {{\n{declare(scheme)}\n}}\n"
    (here / "tokens.css").write_text(css, encoding="utf-8")

    # patterns.html: "<!-- block: id -->" starts each block
    parts = re.split(r"<!-- block: ([\w-]+) -->\n", (here / "patterns.html").read_text(encoding="utf-8"))
    examples = {i: m.strip() for i, m in zip(parts[1::2], parts[2::2])}
    page_url = f"/design-system/{t['id']}/"
    ids = {p["href"].removeprefix(page_url + "#"): p for p in t["patterns"]}
    problems += [f"theme.json has no pattern for the block {i}" for i in examples if i not in ids and i not in ("ground", "bar", "cover")]
    problems += [f"patterns.html has no block for {i}" for i in ids if i not in examples]

    # index.html
    def swatch(tok):
        chips = "".join(f'<span style="background: {value(tok, s)}"></span>' for s in schemes)
        values = ", ".join(f"{s['name']} {value(tok, i)}" if others else value(tok, i) for i, s in schemes.items())
        return (f'<div class="ref-swatch"><span class="ref-chips" aria-hidden="true">{chips}</span><div><code>--{tok["name"]}</code>'
                f'<p>{e(tok["usage"])}</p><p class="ds-caption">{values}</p></div></div>')
    intro, guide = guidelines(here)
    note = lambda p: f'<p class="ds-caption">{e(p["summary"])}. <code>{e(p["classes"])}</code></p>'
    pattern_html = "\n".join(f'<div id="{i}">{demo(e(p["name"]), examples.get(i, ""), note(p))}</div>'
                             for i, p in ids.items())
    specimens = "\n".join(f'<div class="ref-spec"><p style="font: var(--ds-text-{n})">{e(T["sample"])}</p><p class="ds-caption"><code>--ds-text-{n}</code> {use}</p></div>' for n, use in SPECIMENS)
    sheets = ["../core/core.css", f"../core/themes/{t['id']}.css", *(f"/design-system/{f}" for f in t["tokens"][:-1]), "tokens.css", "components.css"]
    scheme_button = f'<button class="ds-btn" type="button" data-ds-scheme="{" ".join(s["value"] for s in schemes.values())}">Light or dark</button>' if others else ""
    page = f"""<!doctype html>
<html lang="en" dir="ltr" data-ds-theme="{t['id']}">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}: a theme of the Madhav design system</title>
<meta name="description" content="{e(t['summary'])}">
<link rel="icon" href="data:,">
{chr(10).join(f'<link rel="stylesheet" href="{s}">' for s in sheets)}
<style>{PAGE_CSS}{THEME_CSS}</style>
</head>
<body class="ds-root ds-page ref-body">
<a class="ds-skip" href="#main">Skip to content</a>
{examples.get("ground", "")}
<header class="ds-bar ref-bar">
<a class="ds-bar__brand" href="#main">{name}</a>
<div class="ds-seg" role="group" aria-label="Reading direction" data-ds-choice data-set="dir"><button type="button" value="ltr" aria-pressed="true">Left to right</button><button type="button" value="rtl" aria-pressed="false">Right to left</button></div>
<button class="ds-switch" type="button" role="switch" aria-checked="true" data-ds-toggle data-set="motion">Motion<span class="ds-switch__track"></span></button>
{scheme_button}
<a class="ds-btn" href="/design-system/core/">All themes</a>
{examples.get("bar", "")}
</header>
<main id="main" tabindex="-1">
<section class="ds-section"><div class="ds-wrap ref-cover">
<div class="ds-stack">
<span class="ds-tag">Version {version}</span>
<h1 class="ds-display">{name}</h1>
{intro}
<div class="ds-row"><a class="ds-btn ds-btn--primary" href="#patterns">See the patterns</a><a class="ds-btn" href="{t['site']}">Visit the site</a></div>
<nav class="ds-nav" aria-label="Sections"><a href="#colour">Colour</a><a href="#type">Type</a><a href="#components">Components</a><a href="#patterns">Patterns</a><a href="#guide">Guide</a></nav>
</div>
{examples.get("cover", "")}
</div></section>
<section class="ds-section" id="colour"><div class="ds-wrap ds-stack">
<h2 class="ds-heading">Colour</h2>
<p class="ds-lede">{e(T["about"])}</p>
<div class="ds-grid" style="--ds-column: 300px; --ds-gap: var(--ds-space-l)">
{chr(10).join(swatch(tok) for tok in tokens if RAW.match(value(tok, first)))}
</div></div></section>
<section class="ds-section" id="type"><div class="ds-wrap ds-stack">
<h2 class="ds-heading">Type</h2>
{specimens}
</div></section>
<section class="ds-section" id="components"><div class="ds-wrap ds-stack ds-stack--wide">
<div class="ds-stack"><h2 class="ds-heading">Components</h2><p class="ds-lede">These come from the <a class="ds-link" href="/design-system/core/#components">headless core</a>, which lists them all. Nothing here is written for this theme.</p></div>
{chr(10).join(demo(*c) for c in CORE_DEMOS)}
</div></section>
<section class="ds-section" id="patterns"><div class="ds-wrap ds-stack ds-stack--wide">
<div class="ds-stack"><h2 class="ds-heading">Patterns</h2><p class="ds-lede">Only this theme has these. They need its own stylesheets: see the guide below.</p></div>
{pattern_html}
</div></section>
<section class="ds-section" id="guide"><div class="ds-wrap ds-stack ref-guide">
{guide}
</div></section>
</main>
<script src="../core/core.js" defer></script>
<script src="../core/theme-page.js" defer></script>
</body>
</html>
"""
    (here / "index.html").write_text(page, encoding="utf-8")

    # v/<version>/ and versions.json
    release = here / "v" / version
    release.mkdir(parents=True, exist_ok=True)
    for f in PUBLISHED:
        shutil.copyfile(here / f, release / f)
    versions = sorted((p.name for p in (here / "v").iterdir()), key=lambda v: tuple(map(int, v.split("."))))
    (here / "versions.json").write_text(json.dumps({"latest": version, "versions": versions, "files": PUBLISHED}, indent=2) + "\n", encoding="utf-8")

    # checks
    known, colours = set(), {}
    for scheme, s in schemes.items():
        for f in t["tokens"]:
            text = css if f == t["tokens"][-1] else (ROOT / "themes" / t["extends"] / "tokens.css").read_text(encoding="utf-8")
            for sel, found in blocks(text):
                if sel in s["selectors"]:
                    colours.update(found)
        known |= colours.keys()
        for level in T["contrast"]:
            for fg, grounds in level["pairs"].items():
                for bg in grounds:
                    under = rgb(colours[level["over"]], None) if "over" in level else None
                    a, b = rgb(colours[fg], under), rgb(colours[bg], under)
                    if not a or not b:
                        problems.append(f"contrast: cannot measure {fg} on {bg} in {s['name']}")
                    elif contrast(a, b) < level["min"]:
                        problems.append(f"contrast: {fg} on {bg} is {contrast(a, b):.2f}:1 in {s['name']}, needs {level['min']}:1")
    known |= set(re.findall(r"--([\w-]+):", (here / "components.css").read_text(encoding="utf-8")))
    roles = {r["name"] for g in json.loads((ROOT / "core/contract.json").read_text(encoding="utf-8"))["groups"] for r in g["roles"]}
    for f in ("components.css", "patterns.html"):
        for i, line in enumerate((here / f).read_text(encoding="utf-8").splitlines(), 1):
            code = re.sub(r"/\*.*?\*/|&#?\w+;|href=\"[^\"]*\"", "", line)
            if RAW.search(code):
                problems.append(f"{f}:{i}: raw colour, use a token")
            if PHYSICAL.search(code):
                problems.append(f"{f}:{i}: physical property, use a logical one so right-to-left mirrors")
            problems += [f"{f}:{i}: var(--{v}) is not a token or a role" for v in re.findall(r"var\(--([\w-]+)", code)
                         if v not in known and v.removeprefix("ds-") not in roles]
    used = re.findall(r'\sid="([^"]+)"', page)
    problems += [f'index.html: id "{i}" is used {used.count(i)} times' for i in sorted(set(used)) if used.count(i) > 1]
    problems += [f"{f}: has an em dash; use a period, comma or colon" for f in ("README.md", "index.html", "components.css", "tokens.json")
                 if "\u2014" in (here / f).read_text(encoding="utf-8")]
    if not problems:
        print(f"{t['id']}: wrote tokens.css, index.html, v/{version}/ and versions.json; checks passed")
    return problems


if __name__ == "__main__":
    failed = [f"themes/{t['id']}: {p}" for t in maps() if (ROOT / "themes" / t["id"] / "patterns.html").exists() for p in build(t)]
    if failed:
        sys.exit("scripts/themes.py: checks failed:\n  " + "\n  ".join(failed))
