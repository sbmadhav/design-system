#!/usr/bin/env python3
"""Put the published site together in _site/. The one place that says which file is served at which URL.

    python3 scripts/publish.py                 write _site/ (what sbmadhav.com/design-system/ serves)
    python3 scripts/publish.py --compare REF   also compare with what git REF publishes
    python3 scripts/publish.py --live          also compare with the live site (needs the network)

Folders here are for people; URLs are for the pages that pin them (docs/adr/0004). MOUNTS maps one to the other, so a
folder can move without moving a URL. Files are copied, never rewritten. Run scripts/build.py to generate them first.

--compare fails when a URL that REF publishes is gone, or when a file in a published version (v/<version>/) or one that
published versions load (Kalvettu's fonts and motifs) was added to, changed or removed. It prints every other change.
--live fails when any live file differs from _site/. Standard library only."""
import concurrent.futures, pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
LIVE = "https://sbmadhav.com/design-system/"
# (folder in this repo, folder under /design-system/)
MOUNTS = [("themes/harbor/", ""), ("themes/kalvettu/", "kalvettu/"), ("themes/santa/", "santa/"),
          ("themes/vedic-math/", "vedic-math/"), ("core/", "core/")]
# Single files served away from their folder: each theme's map and its stylesheet for the core
THEME_FILES = {"theme.json": "core/themes/{}.json", "theme.css": "core/themes/{}.css"}
REPO_ONLY = ("build.py", "README.md", "patterns.html")  # at the top of a mounted folder
FROZEN = re.compile(r"^(?:[\w-]+/)?v/\d+\.\d+\.\d+/|^kalvettu/(?:fonts|motifs)/")


def url_of(path):
    """The URL (below /design-system/) of a file in this repo, or None when it is not published."""
    if any(part[0] in "._" for part in path.split("/")):
        return None
    if path.startswith("core/themes/"):
        return None  # Temporary copies of themes/*/theme.*, there while Pages still publishes the branch. Remove with them
    m = re.fullmatch(r"themes/([\w-]+)/([\w.-]+)", path)
    if m and m.group(2) in THEME_FILES:
        return THEME_FILES[m.group(2)].format(m.group(1))
    for folder, base in MOUNTS:
        if path.startswith(folder):
            rest = path[len(folder):]
            return None if rest in REPO_ONLY else base + rest
    return None


def source_of(url):
    """The file in this repo that is served at a URL below /design-system/."""
    m = re.fullmatch(r"core/themes/([\w-]+)\.(json|css)", url)
    if m:
        return ROOT / "themes" / m.group(1) / f"theme.{m.group(2)}"
    for folder, base in sorted(MOUNTS, key=lambda m: -len(m[1])):
        if url.startswith(base):
            return ROOT / folder / url[len(base):]


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if r.returncode:
        sys.exit(f"publish.py: git {' '.join(args)}: {r.stderr.decode().strip()}")
    return r.stdout


def published_here():
    """{url: file} for this checkout: tracked files, and new ones that are not ignored."""
    files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode().split("\0")
    out = {}
    for f in sorted(set(filter(None, files))):
        url = url_of(f)
        if url and (ROOT / f).is_file():
            if url in out:
                sys.exit(f"publish.py: {f} and {out[url]} are both served at {url}")
            out[url] = f
    return out


def published_at(ref):
    """{url: git blob id} that git REF publishes."""
    entries = [e.split("\t", 1) for e in git("ls-tree", "-r", "-z", ref).decode().split("\0") if e]
    blobs = {path: meta.split()[2] for meta, path in entries}
    if "_config.yml" not in blobs:
        return {url_of(p): b for p, b in blobs.items() if url_of(p)}
    # Before ADR 0004 Pages served the repo as it was, less the exclude list in _config.yml: a path was its URL
    config = git("show", f"{ref}:_config.yml").decode()
    skip = [x.strip() for x in re.findall(r"^  - (.+)$", config, re.M)]
    return {p: b for p, b in blobs.items()
            if not any(part[0] in "._" for part in p.split("/")) and not any(p == s or (s.endswith("/") and p.startswith(s)) for s in skip)}


def compare(ref, here):
    """Problems, and the ordinary changes, between what REF publishes and this checkout."""
    then = published_at(ref)
    now = dict(zip(here, git("hash-object", "--no-filters", *here.values()).decode().split()))
    problems = [f"{u} is published at {ref} and missing here: a URL that pages use never goes away" for u in sorted(then.keys() - now.keys())]
    changed = [u for u in sorted(then.keys() & now.keys()) if then[u] != now[u]]
    added = sorted(now.keys() - then.keys())
    problems += [f"{u} differs from {ref}: published versions never change, release a new one" for u in changed if FROZEN.match(u)]
    released = {m.group(0) for u in then if (m := re.match(r"(?:[\w-]+/)?v/[\d.]+/", u))}
    problems += [f"{u} was added to a published version: release a new one" for u in added if any(u.startswith(r) for r in released)]
    return problems, [f"changed {u}" for u in changed if not FROZEN.match(u)] + [f"added {u}" for u in added]


def live_differences(here):
    def one(url):
        path = re.sub(r"(^|/)index\.html$", r"\1", url)
        r = subprocess.run(["curl", "-fsSL", "--max-time", "30", "--retry", "2", f"{LIVE}{path}?publish-check"], capture_output=True)
        if r.returncode:
            return f"{url}: not served ({r.stderr.decode().strip()})"
        return None if r.stdout == (OUT / url).read_bytes() else f"{url}: the live file differs"
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return [d for d in pool.map(one, here) if d]


def main(args):
    here = published_here()
    shutil.rmtree(OUT, ignore_errors=True)
    for url, f in here.items():
        (OUT / url).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / f, OUT / url)
    (OUT / ".nojekyll").touch()
    print(f"publish: wrote {len(here)} files to _site/")
    problems = []
    if "--compare" in args:
        ref = args[args.index("--compare") + 1]
        problems, changes = compare(ref, here)
        print(f"publish: compared with {ref}: " + (f"{len(changes)} ordinary changes" if changes else "every file is the same"))
        print("".join(f"  {c}\n" for c in changes), end="")
    if "--live" in args:
        problems += live_differences(here)
        if not problems:
            print(f"publish: the live site serves the same {len(here)} files")
    if problems:
        print("publish.py: checks failed:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
