#!/usr/bin/env python3
"""Headless core: generate core.css, themes/*.css, index.html, v/<version>/ and versions.json, then check them.

    python3 core/build.py [--check-immutable <git ref>]

The repo's scripts/build.py runs this after the themes' own builds have written their tokens.css, because theme stylesheets are
resolved from those files. Needs the markdown package (pip install markdown).

Sources: contract.json, structure.css, core.js, template.html, reference.js, README.md, and ../themes/*/theme.json. Paths
inside a theme.json, and in the comments of the files written here, are published ones (scripts/publish.py): both are
part of released files, so they keep their wording.
Checks: every theme fills every role, every {token} exists, contrast in every scheme, no raw colours in a theme map
or in structure.css, logical properties only, no unknown or unused role, published versions unchanged."""
import html, json, pathlib, re, shutil, subprocess, sys

import markdown

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "scripts"))
from publish import source_of  # noqa: E402

CONTRACT = json.loads((HERE / "contract.json").read_text(encoding="utf-8"))
VERSION = CONTRACT["version"]
ROLES = {r["name"]: r for g in CONTRACT["groups"] for r in g["roles"]}
SETTINGS = CONTRACT["settings"]  # a card and the app bar: places where some roles may differ from the page
SETTING_ROLES = [n for n, r in ROLES.items() if r.get("setting")]
OPTIONAL = {"default", "same"}
MAPS = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((REPO / "themes").glob("*/theme.json"))]
PUBLISHED = ["core.css", "core.js", "contract.json"] + [f"themes/{t['id']}.css" for t in MAPS]
RAW = re.compile(r"#[0-9A-Fa-f]{3,8}\b|\brgba?\(|\bhsla?\(")
PHYSICAL = re.compile(r"(?<![\w-])(?:margin|padding|border|inset)-(?:left|right)\b|(?<![\w-])(?:left|right)\s*:"
                      r"|text-align\s*:\s*(?:left|right)|(?<![\w-])float\s*:|border-(?:top|bottom)-(?:left|right)-radius")
LOCAL = {"gap", "column", "value"}  # set by the page on one element, not by a theme
problems = []

if not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
    sys.exit(f"core/build.py: contract.json version must be semver, got {VERSION!r}")


# ---------- themes: resolve each role to a plain value in each scheme ----------
def blocks(css):
    """Every top-level rule of a generated tokens.css as (selector, {name: value})."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(sel.strip(), dict(re.findall(r"--([\w-]+):\s*(.*?);\s*$", body, re.M)))
            for sel, body in re.findall(r"^([^\s@}][^{\n]*)\{\n(.*?)^\}", css, re.S | re.M)]


def resolve(text, tokens, where):
    def one(m):
        name = m.group(1) or m.group(2)
        if name not in tokens:
            problems.append(f"{where}: {name} is not one of the theme's tokens")
            return ""
        return resolve(tokens[name], tokens, where)
    return re.sub(r"\{([\w-]+)\}|var\(--([\w-]+)\)", one, text)


def sources(t):
    """The theme's tokens in each of its schemes, and its @font-face rules. Tokens come from a generated tokens.css,
    or are written in the map itself when the theme has no token files in this repo."""
    if isinstance(t["tokens"], dict):
        faces = re.findall(r"^@font-face .*$", source_of(t["fonts"]["from"]).read_text(encoding="utf-8"), re.M)
        return {s: t["tokens"] for s in t["schemes"]}, [f for f in faces if any(re.search(rf'font-family: "?{n}"?;', f) for n in t["fonts"]["families"])]
    css = source_of(t["tokens"]).read_text(encoding="utf-8")
    found, out, tokens = blocks(css), {}, {}
    for scheme, s in t["schemes"].items():  # dark adds to light, as it does in the page
        for wanted in s["selectors"]:
            hits = [d for sel, d in found if sel == wanted]
            if not hits:
                problems.append(f"themes/{t['id']}.json: {t['tokens']} has no block for {wanted}")
            for d in hits:
                tokens = {**tokens, **d}
        out[scheme] = tokens
    return out, re.findall(r"^@font-face .*$", css, re.M)


def load(t):
    """A theme map as {scheme: {variable: resolved value}}, with the theme's @font-face rules."""
    where, (tokens, faces), out = f"themes/{t['id']}.json", sources(t), {}
    for part in ("roles", *(s["name"] for s in SETTINGS)):
        for r, v in t.get(part, {}).items():
            if r not in ROLES or (part != "roles" and "setting" not in ROLES[r]):
                problems.append(f"{where}: {part}: {r} is not a role there")
            if RAW.search(v):
                problems.append(f"{where}: {part}: {r} has a raw colour, use a {{token}}")
    problems.extend(f"{where}: role {n} is missing" for n, r in ROLES.items() if n not in t["roles"] and not OPTIONAL & r.keys())
    for scheme in t["schemes"]:
        # Every role is written, defaults too, so a themed block never inherits a role from the page around it
        values = {}
        for n, r in ROLES.items():
            given = scheme if n == "scheme" else t["roles"].get(n, r.get("default", r.get("fallback")))
            values[n] = values[r["same"]] if "same" in r and n not in t["roles"] else resolve(given, tokens[scheme], f"{where}: {n}")
        for s in SETTINGS:
            for n in SETTING_ROLES:
                values[f"{s['name']}-{n}"] = resolve(t[s["name"]][n], tokens[scheme], f"{where}: {s['name']} {n}") if n in t.get(s["name"], {}) else values[n]
        out[scheme] = values
    return out, "\n".join(faces)


def declare(values, scheme, pad="  "):
    return "\n".join([f"{pad}--ds-{n}: {v};" for n, v in values.items()] + [f"{pad}color-scheme: {scheme};"])


VALUES = {}
for t in MAPS:
    values, faces = load(t)
    VALUES[t["id"]] = values
    (first_id, base), *others = t["schemes"].items()
    me = f'[data-ds-theme="{t["id"]}"]'
    source = f"themes/{t['id']}.json" + ("" if isinstance(t["tokens"], dict) else f" and {t['tokens']}")
    css = (f"/* {t['name']}, a theme for the headless core, version {VERSION}. GENERATED by core/build.py from\n"
           f"   {source}; edit that, not this. Load after core.css and set data-ds-theme=\"{t['id']}\". */\n\n{faces}\n\n"
           f"/* {base['name']} */\n{me} {{\n{declare(values[first_id], first_id)}\n}}\n")
    for scheme, s in others:
        if t["followsSystem"]:
            css += (f"\n/* {s['name']}, when the system is {scheme} and the page has not asked for {base['name']} */\n@media (prefers-color-scheme: {scheme}) {{\n"
                    f"  {me}:not([data-theme=\"{base['value']}\"]) {{\n{declare(values[scheme], scheme, '    ')}\n  }}\n}}\n")
        css += f"\n/* {s['name']} */\n{me}[data-theme=\"{s['value']}\"] {{\n{declare(values[scheme], scheme)}\n}}\n"
    source_of(f"core/themes/{t['id']}.css").write_text(css, encoding="utf-8")

# ---------- core.css ----------
STRUCTURE = (HERE / "structure.css").read_text(encoding="utf-8")
unthemed_value = lambda r: "var(--ds-" + r["same"] + ")" if "same" in r else r.get("default", r.get("fallback"))
unthemed = "\n".join([f"  --ds-{n}: {unthemed_value(r)};" for n, r in ROLES.items()]
                     + [f"  --ds-{s['name']}-{n}: var(--ds-{n});" for s in SETTINGS for n in SETTING_ROLES])
settings = "\n".join(f"{s['selector']} {{ " + " ".join(f"--ds-{n}: var(--ds-{s['name']}-{n});" for n in SETTING_ROLES) + " color-scheme: var(--ds-scheme); }" for s in SETTINGS)
(HERE / "core.css").write_text(f"""/* Headless core, version {VERSION}. GENERATED by core/build.py from contract.json and structure.css; edit those, not this.
   Structure, states and accessibility for the ds- components. No look of its own: load a theme after it.
   Pin a version: /design-system/core/v/{VERSION}/core.css never changes; /design-system/core/core.css is the latest. */

/* Without a theme: the reader's system colours and fonts. Zero specificity, so any theme wins. */
:where(:root) {{
{unthemed}
  color-scheme: light dark;
}}

/* Inside a card, a dialog or the app bar, that setting's roles stand in for the page's */
{settings}

{STRUCTURE}""", encoding="utf-8")

# ---------- template.html: its pinned version ----------
template = HERE / "template.html"
template.write_text(re.sub(r"/core/v/\d+\.\d+\.\d+/", f"/core/v/{VERSION}/", template.read_text(encoding="utf-8")), encoding="utf-8")

# ---------- index.html: the reference page ----------
e = html.escape
X = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>'
ARROW = '<svg class="ds-points" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'

COMPONENTS = [
    ("Button", f'<button class="ds-btn ds-btn--primary" type="button">Begin{ARROW}</button>\n<button class="ds-btn" type="button">Not now</button>\n'
     f'<button class="ds-btn ds-btn--quiet" type="button">Why we ask</button>\n<button class="ds-icon-btn" type="button" aria-label="Close">{X}</button>\n<button class="ds-btn" type="button" disabled>Not ready</button>'),
    ("Chip and tag", '<span class="ds-tag">Section label</span>\n<button class="ds-chip" type="button" data-ds-toggle aria-pressed="true">Stories</button>\n<button class="ds-chip" type="button" data-ds-toggle aria-pressed="false">Games</button>'),
    ("Segmented control", '<div class="ds-seg" role="group" aria-label="Period" data-ds-choice>\n<button type="button" value="day" aria-pressed="true">Today</button>\n<button type="button" value="week" aria-pressed="false">This week</button>\n</div>'),
    ("Switch", '<button class="ds-switch" type="button" role="switch" aria-checked="true" data-ds-toggle>Sound<span class="ds-switch__track"></span></button>'),
    ("Field", '<div class="ds-field"><label class="ds-label" for="nick">Nickname</label>\n<input class="ds-input" id="nick" placeholder="Swift Otter" aria-describedby="nick-hint">\n<span class="ds-caption" id="nick-hint">Only you see this name.</span></div>\n'
     '<div class="ds-field"><label class="ds-label" for="age">Age</label>\n<input class="ds-input" id="age" value="two hundred" aria-invalid="true" aria-describedby="age-hint">\n<span class="ds-caption" id="age-hint">Write your age as a number.</span></div>'),
    ("Card, highlight and progress", '<article class="ds-card ds-stack"><h4 class="ds-title">Rain on the porch</h4>\n<p class="ds-caption">Right before her eyes, <mark class="ds-mark">the buds popped open</mark>.</p>\n'
     '<div class="ds-progress" role="progressbar" aria-label="Story progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="60"><span style="--ds-value: 60%"></span></div>\n<a class="ds-link" href="#components">Read the story</a></article>'),
    ("Dialog", f'<button class="ds-btn" type="button" data-ds-open="hello">Open a dialog</button>\n<dialog class="ds-dialog" id="hello" aria-labelledby="hello-title"><div class="ds-stack">\n<h4 class="ds-heading" id="hello-title">Start again?</h4>\n'
     '<p class="ds-caption">Your place in the story is kept.</p>\n<div class="ds-row"><button class="ds-btn ds-btn--primary" type="button" data-ds-close>Start again</button><button class="ds-btn" type="button" data-ds-close>Keep going</button></div>\n</div></dialog>'),
    ("App bar", '<div class="ds-bar"><span class="ds-bar__brand">Site name</span>\n<nav class="ds-nav" aria-label="Example"><a href="#components" aria-current="page">Read</a><a href="#components">Listen</a></nav>\n<button class="ds-btn" type="button">Library</button></div>'),
]


def demo(title, markup):
    return (f'<section class="ds-stack"><h3 class="ds-title">{title}</h3><div class="ref-demo ds-row">\n{markup}\n</div>'
            f'<details class="ds-caption"><summary>Markup</summary><pre tabindex="0" role="region" aria-label="Markup: {title}"><code>{e(markup)}</code></pre></details></section>')


def panel(t, scheme):
    s, key = t["schemes"][scheme], f"{t['id']}-{scheme}"
    return f"""<div class="ref-panel ds-root ds-stack" data-ds-theme="{t['id']}" data-theme="{s['value']}" id="panel-{key}">
<div class="ds-stack" style="--ds-gap: var(--ds-space-s)"><span class="ds-tag">{t['name']}: {s['name']}</span><h3 class="ds-heading">Every raindrop is a gift</h3><p class="ds-caption">The same markup in every panel.</p></div>
<div class="ds-row"><button class="ds-btn ds-btn--primary" type="button">Begin</button><button class="ds-btn" type="button">Not now</button><button class="ds-chip" type="button" data-ds-toggle aria-pressed="true">Stories</button></div>
<article class="ds-card ds-stack"><h4 class="ds-title">Rain on the porch</h4><p class="ds-caption">She saw <mark class="ds-mark">the buds pop open</mark>.</p>
<div class="ds-progress" role="progressbar" aria-label="Progress, {t['name']} {s['name']}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="60"><span style="--ds-value: 60%"></span></div>
<button class="ds-switch" type="button" role="switch" aria-checked="true" data-ds-toggle>Sound<span class="ds-switch__track"></span></button></article>
</div>"""


def patterns(t):
    name = lambda p: f'<a class="ds-link" href="{p["href"]}">{e(p["name"])}</a>' if "href" in p else f'<strong>{e(p["name"])}</strong>'
    items = "".join(f'<li>{name(p)} <code>{e(p["classes"])}</code><p class="ds-caption">{e(p["summary"])}</p></li>' for p in t["patterns"])
    return (f'<article class="ds-card ds-stack" id="theme-{t["id"]}"><h3 class="ds-heading">{t["name"]}</h3><p>{e(t["summary"])}</p>'
            f'<p class="ds-caption">Schemes: {" and ".join(s["name"] for s in t["schemes"].values())}</p><h4 class="ds-title">Patterns</h4><ul class="ref-list">{items}</ul>'
            f'<a class="ds-btn" href="{t["reference"]}">{t["referenceLabel"]}</a></article>')


def table(label, head, rows):
    line = lambda tag, row: "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in row) + "</tr>"
    return (f'<div class="ref-table" tabindex="0" role="region" aria-label="{label}"><table><thead>{line("th", head)}</thead>'
            f'<tbody>{"".join(line("td", r) for r in rows)}</tbody></table></div>')


def contract_table(g):
    def cell(t, n):
        given = [("", t["roles"].get(n))] + [(s["name"] + ": ", t.get(s["name"], {}).get(n)) for s in SETTINGS]
        return "<br>".join(f"{where}<code>{e(v)}</code>" for where, v in given if v) or "default"
    rows = [[f"<code>--ds-{r['name']}</code>", e(r["usage"]) + (" (optional)" if OPTIONAL & r.keys() else "")] + [cell(t, r["name"]) for t in MAPS] for r in g["roles"]]
    return f'<h3 class="ds-title">{g["name"]}</h3>' + table(f"Roles: {g['name']}", ["Role", "Use", *(t["name"] for t in MAPS)], rows)


readme = (HERE / "README.md").read_text(encoding="utf-8").split("<!-- repo-only -->")[0].split("\n", 1)[1]
intro, guide = readme.split("\n## ", 1)
guide = markdown.markdown("## " + guide, extensions=["tables", "fenced_code"])
guide = guide.replace("<h2>", '<h2 class="ds-heading">').replace("<a href", '<a class="ds-link" href')
guide = guide.replace("<pre>", '<pre tabindex="0" role="region" aria-label="Code sample">')
tables = iter(range(1, 99))
guide = re.sub(r"<table>", lambda m: f'<div class="ref-table" tabindex="0" role="region" aria-label="Guide table {next(tables)}"><table>', guide).replace("</table>", "</table></div>")
intro = markdown.markdown(intro).replace("<p>", '<p class="ds-lede">')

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
words = lambda t: " ".join(s["value"] for s in t["schemes"].values())
first = MAPS[0]
picker = "".join(f'<button type="button" value="{t["id"]}" data-words="{words(t)}" aria-pressed="{"true" if t is first else "false"}">{t["name"]}</button>' for t in MAPS)
page = f"""<!doctype html>
<html lang="en" dir="ltr" data-ds-theme="{first['id']}">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Headless core and themes</title>
<meta name="description" content="The design system without a look: structure, states and accessibility, with Harbor, Kalvettu and Call Santa as themes.">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="core.css">
{chr(10).join(f'<link rel="stylesheet" href="themes/{t["id"]}.css">' for t in MAPS)}
<style>{PAGE_CSS}</style>
</head>
<body class="ds-root ds-page ref-body">
<a class="ds-skip" href="#main">Skip to content</a>
<header class="ds-bar">
<a class="ds-bar__brand" href="/design-system/">Design system</a>
<div class="ds-seg" role="group" aria-label="Theme" data-ds-choice data-set="theme">{picker}</div>
<div class="ds-seg" role="group" aria-label="Reading direction" data-ds-choice data-set="dir"><button type="button" value="ltr" aria-pressed="true">Left to right</button><button type="button" value="rtl" aria-pressed="false">Right to left</button></div>
<button class="ds-btn" type="button" data-ds-scheme="{words(first)}">Light or dark</button>
</header>
<main id="main" tabindex="-1">
<section class="ds-section"><div class="ds-wrap ds-stack">
<span class="ds-tag">Version {VERSION}</span>
<h1 class="ds-display">Headless core and themes</h1>
{intro}
<nav class="ds-nav" aria-label="Sections"><a href="#themes">Themes</a><a href="#components">Components</a><a href="#patterns">Patterns</a><a href="#contract">Contract</a><a href="#guide">Guide</a></nav>
</div></section>
<section class="ds-section" id="themes"><div class="ds-wrap ds-stack">
<h2 class="ds-heading">One markup, every theme</h2>
<p class="ds-lede">These panels differ in two attributes, the theme and the scheme. Nothing else.</p>
<div class="ds-grid" style="--ds-column: 420px">
{chr(10).join(panel(t, s) for t in MAPS for s in t["schemes"])}
</div></div></section>
<section class="ds-section" id="components"><div class="ds-wrap ds-stack ds-stack--wide">
<div class="ds-stack"><h2 class="ds-heading">Components</h2><p class="ds-lede">Live in the theme picked at the top of this page.</p></div>
{chr(10).join(demo(*c) for c in COMPONENTS)}
</div></section>
<section class="ds-section" id="patterns"><div class="ds-wrap ds-stack">
<h2 class="ds-heading">Themes and their patterns</h2>
<p class="ds-lede">A pattern belongs to one theme. It carries that theme's story, so it does not change with the theme.</p>
<div class="ds-grid" style="--ds-column: 420px">{"".join(patterns(t) for t in MAPS)}</div>
</div></section>
<section class="ds-section" id="contract"><div class="ds-wrap ds-stack">
<h2 class="ds-heading">The contract</h2>
<p class="ds-lede">Every role a theme fills, and the token each theme fills it with.</p>
{chr(10).join(contract_table(g) for g in CONTRACT["groups"])}
</div></section>
<section class="ds-section" id="guide"><div class="ds-wrap ds-stack ref-guide">
{guide}
</div></section>
</main>
<script src="core.js" defer></script>
<script src="reference.js" defer></script>
</body>
</html>
"""
(HERE / "index.html").write_text(page, encoding="utf-8")

# ---------- versioned copy ----------
vdir = HERE / "v" / VERSION
for f in PUBLISHED:
    (vdir / f).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_of(f"core/{f}"), vdir / f)
extra = sorted(p.relative_to(vdir).as_posix() for p in vdir.rglob("*") if p.is_file() and p.relative_to(vdir).as_posix() not in PUBLISHED)
problems += [f"v/{VERSION}/{f} is not a published file: remove it" for f in extra]
versions = sorted((p.name for p in (HERE / "v").iterdir() if re.fullmatch(r"\d+\.\d+\.\d+", p.name)), key=lambda v: tuple(map(int, v.split("."))))
(HERE / "versions.json").write_text(json.dumps({"latest": VERSION, "versions": versions, "files": PUBLISHED}, indent=2) + "\n", encoding="utf-8")


# ---------- checks ----------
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


def measure(label, values, fg, bg, under, least):
    """One pairing. UNDER is the colour a see-through value is laid over."""
    a, b = rgb(values[fg], under), rgb(values[bg], under)
    if not a or not b:
        problems.append(f"{label}: cannot measure {fg} on {bg} ({values[fg]} on {values[bg]}): map both to plain colours")
    elif contrast(a, b) < least:
        problems.append(f"{label}: {fg} on {bg} is {contrast(a, b):.2f}:1, needs {least}:1")


for theme, schemes in VALUES.items():
    for scheme, values in schemes.items():
        ground = rgb(values["ground"], None)
        for level in CONTRACT["contrast"]:
            for fg, backs in level["pairs"].items():
                for bg in backs:
                    measure(f"{theme} {scheme}", values, fg, bg, ground, level["min"])
            for prefix, back in [("", "ground"), *((s["name"] + "-", s["background"]) for s in SETTINGS)]:
                under = rgb(values[back], ground)
                for fg, backs in level["settings"].items():
                    for bg in backs:
                        measure(f"{theme} {scheme}", values, prefix + fg, back if bg == "background" else prefix + bg, under, level["min"])

used = {"scheme"}  # in the rules core.css writes for each setting
for i, line in enumerate(STRUCTURE.splitlines(), 1):
    code = re.sub(r"/\*.*?\*/", "", line)
    if RAW.search(code):
        problems.append(f"structure.css:{i}: raw colour, use a role")
    if PHYSICAL.search(code):
        problems.append(f"structure.css:{i}: physical property, use a logical one so right-to-left mirrors")
    for name in re.findall(r"var\(--([\w-]+)", code):
        used.add(name[3:])
        if not name.startswith("ds-") or name[3:] not in ROLES.keys() | LOCAL:
            problems.append(f"structure.css:{i}: var(--{name}) is not a role in contract.json")
problems += [f"contract.json: no component uses the role {n}" for n in ROLES if n not in used]
for f in ("README.md", "index.html", "structure.css", "template.html"):
    if "\u2014" in (HERE / f).read_text(encoding="utf-8"):
        problems.append(f"{f}: has an em dash; use a period, comma or colon")


def immutable_problems(ref):
    """Every core/v/<version>/ in git REF must hold the same files and bytes here."""
    prefix = HERE.relative_to(REPO).as_posix() + "/v/"
    listed = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, prefix], cwd=REPO, capture_output=True, text=True)
    if listed.returncode:
        return [f"--check-immutable: cannot list {prefix} at {ref}: {listed.stderr.strip()}"]
    old = set(listed.stdout.splitlines())
    released = {p[len(prefix):].split("/")[0] for p in old}
    now = {p.relative_to(REPO).as_posix() for v in released for p in (HERE / "v" / v).rglob("*") if p.is_file()}
    fix = 'published versions never change, so bump "version" in core/contract.json instead'
    out = [f"{p} was {'added' if p in now else 'deleted'}: {fix}" for p in sorted(now ^ old)]
    for p in sorted(now & old):
        if (REPO / p).read_bytes() != subprocess.run(["git", "show", f"{ref}:{p}"], cwd=REPO, capture_output=True).stdout:
            out.append(f"{p} differs from {ref}: {fix}")
    return out


if "--check-immutable" in sys.argv:
    problems += immutable_problems(sys.argv[sys.argv.index("--check-immutable") + 1])
if problems:
    print("core/build.py: checks failed:\n  " + "\n  ".join(dict.fromkeys(problems)), file=sys.stderr)
    sys.exit(1)
print(f"core: wrote core.css, {len(MAPS)} themes, index.html, v/{VERSION}/ and versions.json; checks passed")
