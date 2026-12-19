#!/usr/bin/env python3
"""Check that each site in sites.json uses this repo's design tokens.

    python3 scripts/check_sites.py            one line per site
    python3 scripts/check_sites.py --latest   also exit 4 when a site uses an older release than the latest

Exit codes, the same as scripts/check-tokens.py in sbmadhav.github.io: 0 fine, 1 a real problem, 3 a fetch failed
so a site could not be fully checked, 4 an older release (--latest only). 2 means sites.json or the command is
wrong. A real problem wins over a failed fetch, and a failed fetch over an older release.

Needs the network and the standard library only. For each site it fetches the page, the stylesheets the page links
and the ones those @import, and compares them with the releases in this checkout (v/<version>/). Real problems:
  not-loaded       the page loads no token stylesheet of its theme
  unknown-release  it loads a version that versions.json does not list
  differs          its token stylesheet is not the published one
  redefined        its own CSS defines a design token, or a name in a family the tokens own (--space-, --text-...)
  http-error       the server answered, but with an error such as 404
An older release is only a warning, because pages pin a version on purpose (docs/adr/0001). A timeout, a DNS or TLS
failure, or an answer that can pass (408, 429, 5xx) is a failed fetch, not a problem with the site.

sites.json, for each site:
  url        a public page
  theme      harbor, kalvettu or santa
  loads      "linked" from sbmadhav.com, or "self-hosted"
  path       self-hosted only: where the copy lives, such as /ds/{version}/tokens.css
  ownFonts   self-hosted only: true when the site took the @font-face rules out of its copy and declares the fonts
             itself. Comments and @font-face rules are then left out of the comparison; every token must still match.
  overrides  the tokens a site may redefine, by the path of the file that does it (the page's own path for its
             <style> blocks and style attributes)
  known      known gaps, problem name to reason. They are printed on every run and do not fail it.

It reads the HTML and CSS the server sends, so it does not see tokens that a script sets in the browser.
"""
import argparse, functools, html.parser, http.client, json, pathlib, re, ssl, subprocess, sys, tempfile, time
import urllib.error, urllib.request
from typing import NamedTuple
from urllib.parse import urljoin, urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from publish import source_of  # noqa: E402
LIVE = "https://sbmadhav.com/design-system/"
PROBLEMS = ("not-loaded", "unknown-release", "differs", "redefined", "http-error")
TEMPORARY = (408, 429)  # and every 5xx


class Source(NamedTuple):
    """A token stylesheet this repo publishes: <prefix><file>, and <prefix>v/<version>/<file> for each release."""
    prefix: str
    file: str
    families: tuple = ()  # names that start like this belong to the tokens even when no release defines them

    def versions(self):
        return json.loads(source_of(self.prefix + "versions.json").read_text(encoding="utf-8"))

    def release(self, version):
        path = source_of(f"{self.prefix}v/{version}/{self.file}")
        return path.read_bytes() if path.exists() else b""  # an early release can lack a theme added later


THEMES = {
    "harbor": ("Harbor", [Source("", "tokens.css", ("text-", "space-", "radius-", "shadow-", "cat-", "bolt-")),
                          Source("core/", "themes/harbor.css")]),
    "kalvettu": ("Kalvettu", [Source("kalvettu/", "tokens.css"), Source("core/", "themes/kalvettu.css")]),
    "santa": ("Call Santa", [Source("core/", "themes/santa.css")]),
}


# Fetching

class FetchFailed(Exception):
    """No usable answer: the site could not be checked."""


class HttpError(Exception):
    """The server answered with an error: a real problem."""


def answered(code):
    if code in TEMPORARY or code >= 500:
        raise FetchFailed(f"HTTP {code}")
    if code >= 400:
        raise HttpError(f"HTTP {code}")


def curl(url):
    # python.org builds on macOS often lack CA certificates; curl uses the system store
    with tempfile.NamedTemporaryFile() as out:
        r = subprocess.run(["curl", "-sSL", "--proto", "=http,https", "--max-time", "20", "-o", out.name,
                            "-w", "%{http_code} %{url_effective}", "--", url], capture_output=True, text=True)
        if r.returncode != 0:
            raise FetchFailed(r.stderr.strip() or f"curl exit {r.returncode}")
        code, final = r.stdout.split(" ", 1)
        answered(int(code))
        return final, pathlib.Path(out.name).read_bytes()


def fetch_once(url):
    request = urllib.request.Request(url, headers={"User-Agent": "design-token-check"})
    try:
        with urllib.request.urlopen(request, timeout=20) as r:
            return r.geturl(), r.read()
    except urllib.error.HTTPError as e:
        answered(e.code)
        raise FetchFailed(f"HTTP {e.code}")
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLCertVerificationError):
            return curl(url)
        raise FetchFailed(str(e.reason))
    except (OSError, http.client.HTTPException, ValueError) as e:
        raise FetchFailed(str(e) or type(e).__name__)


def fetch(url):
    """(the URL after redirects, the body). Tries twice before it gives up on a failed fetch."""
    if urlsplit(url).scheme not in ("http", "https"):
        raise FetchFailed("not an http(s) address")
    try:
        return fetch_once(url)
    except FetchFailed:
        time.sleep(3)
        return fetch_once(url)


# Reading HTML and CSS

class Page(html.parser.HTMLParser):
    """The stylesheets a page links, and the CSS it carries itself."""

    def __init__(self, text):
        super().__init__()
        self.base, self.links, self.css, self.in_style = None, [], [], False
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "base" and self.base is None and a.get("href"):
            self.base = a["href"]
        if tag == "link" and a.get("href"):
            rel = a.get("rel", "").lower().split()
            if "stylesheet" in rel and "alternate" not in rel and "disabled" not in a:
                self.links.append(a["href"].strip())
        if tag == "style":
            self.in_style = True
            self.css.append("")
        if a.get("style"):
            self.css.append(a["style"])

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.css[-1] += data


def without_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def defined(css):
    """The custom properties a stylesheet declares. A declaration starts the text or follows { } or ;, so a selector
    such as .tile--sun :is(a) is not one."""
    return set(re.findall(r"(?:^|[{};])\s*--([\w-]+)\s*:", without_comments(css)))


def imports(css):
    return [a or b for a, b in re.findall(
        r"""@import\s+(?:url\(\s*)?(?:["']([^"']+)["']|([^"'\s;)]+))""", without_comments(css), re.I)]


def tokens_only(css):
    """A token stylesheet without its comments, @font-face rules and spacing."""
    return " ".join(re.sub(r"@font-face\s*\{[^}]*\}", "", without_comments(css)).split())


def text(body):
    return body.decode("utf-8", "replace")


@functools.lru_cache(maxsize=None)
def own_files():
    """Every stylesheet this repo has published: never a site's own CSS, wherever the copy is served from."""
    return {p.read_bytes() for d in ("v", "kalvettu/v", "core/v") for p in source_of(d).rglob("*.css")}


# Checking one site

class Result:
    def __init__(self, site):
        self.site, self.uses, self.notes = site, [], []
        self.problems, self.known, self.unfetched, self.older = [], [], [], False

    def problem(self, kind, message):
        reason = self.site.get("known", {}).get(kind)
        if reason:
            self.known.append((kind, f"{message}: {reason}"))
        else:
            self.problems.append(message)

    def line(self):
        status = ("FAIL" if self.problems else "UNCHECKED" if self.unfetched else "KNOWN" if self.known
                  else "OLDER" if self.older else "OK")
        details = self.problems + self.unfetched + [f"known gap, {m}" for _, m in self.known] + self.uses + self.notes
        return f"{status:<9}  {self.site['url']}  {'; '.join(details)}"


def token_sheet(url, site, page_url):
    """(source, version or None, how it is loaded) when url is a token stylesheet of the site's theme."""
    parts = urlsplit(url)
    address = f"{parts.scheme}://{parts.netloc}{parts.path}"
    for source in THEMES[site["theme"]][1]:
        m = re.fullmatch(re.escape(LIVE + source.prefix) + r"(?:v/([^/]+)/)?" + re.escape(source.file), address)
        if m:
            return source, m.group(1), "linked"
        path = site.get("path", "")
        if path.endswith("/" + source.file) and parts.netloc == urlsplit(page_url).netloc:
            m = re.fullmatch(re.escape(path).replace(re.escape("{version}"), "([^/]+)"), parts.path)
            if m:
                return source, m.group(1) if m.groups() else None, "self-hosted"
    return None


def check_tokens(result, source, version, how, url, body):
    """Check one token stylesheet (body is None when it could not be read). Returns the token names it stands for."""
    site, theme = result.site, THEMES[result.site["theme"]][0]
    listed = source.versions()
    path = urlsplit(url).path
    if version and version not in listed["versions"]:
        result.problem("unknown-release", f"loads {path}, but {version} is not a release in versions.json")
        return defined(text(body or source.release(listed["latest"])))
    if body is not None:
        own_fonts = how == "self-hosted" and site.get("ownFonts")

        def same(v):
            published = source.release(v)
            return published and (
                body == published or (own_fonts and tokens_only(text(body)) == tokens_only(text(published))))

        # Without a version in the address, the content says which release it is
        match = next((v for v in ([version] if version else reversed(listed["versions"])) if same(v)), None)
        if match is None:
            wanted = f"{source.prefix}v/{version}/{source.file}" if version else f"any release of {source.prefix}{source.file}"
            result.problem("differs", f"{path} differs from {wanted}")
        else:
            use = f"{theme} {match}, {how}" + ("" if version else ", not pinned")
            if body != source.release(match):
                use += ", own font rules"
            result.uses.append(use)
        version = version or match
    if how != site["loads"]:
        result.notes.append(f"sites.json says {site['loads']}: update it")
    if version and version != listed["latest"]:
        result.older = True
        result.notes.append(f"{listed['latest']} is out")
    return defined(text(source.release(version or listed["latest"])))


def check_site(site, fetch=fetch):
    result = Result(site)
    theme, sources = THEMES[site["theme"]]
    try:
        page_url, body = fetch(site["url"])
    except HttpError as e:
        result.problem("http-error", f"the page returned {e}")
        return result
    except FetchFailed as e:
        result.unfetched.append(f"could not fetch the page: {e}")
        return result

    page = Page(text(body))
    base = urljoin(page_url, page.base or "")
    own_css = [(urlsplit(page_url).path or "/", css) for css in page.css]
    queue = [urljoin(base, u) for u in page.links + [u for css in page.css for u in imports(css)]]
    names, families, found, seen = set(), (), False, set()
    while queue:
        url = queue.pop(0).split("#")[0]
        if url in seen:
            continue
        seen.add(url)
        sheet = token_sheet(url, site, page_url)
        final, body = url, None
        try:
            final, body = fetch(url)
        except HttpError as e:
            result.problem("http-error", f"{url} returned {e}")
        except FetchFailed as e:
            result.unfetched.append(f"could not fetch {url}: {e}")
        if sheet:
            found = True
            names |= check_tokens(result, *sheet, url, body)
            families += sheet[0].families
        elif body is not None and not url.startswith(LIVE) and body not in own_files():
            own_css.append((urlsplit(url).path, text(body)))
        if body is not None:
            queue += [urljoin(final, u) for u in imports(text(body))]

    if not found:
        # A stylesheet that did not arrive could have been, or imported, the tokens
        if not result.unfetched:
            files = " or ".join(source.prefix + source.file for source in sources)
            result.problem("not-loaded", f"loads no {theme} tokens ({files})")
    else:
        redefined = {}
        for path, css in own_css:
            allowed = {n.removeprefix("--") for n in site.get("overrides", {}).get(path, [])}
            taken = {n for n in defined(css) if n in names or (families and n.startswith(families))}
            redefined.setdefault(path, set()).update(taken - allowed)
        for path, taken in redefined.items():
            if taken:
                result.problem("redefined", f"{path} redefines {', '.join('--' + n for n in sorted(taken))}")

    if not result.unfetched:
        met = {kind for kind, _ in result.known}
        result.notes += [f"known gap {kind} is closed: remove it from sites.json"
                         for kind in site.get("known", {}) if kind not in met]
    return result


# The list and the command

def list_errors(sites):
    """What is wrong with the list itself."""
    errors = []
    for site in sites:
        url = site.get("url", "(no url)")
        unknown = set(site) - {"url", "theme", "loads", "path", "ownFonts", "overrides", "known"}
        checks = [
            (url.startswith("https://"), "url must start with https://"),
            (site.get("theme") in THEMES, f"theme must be one of {', '.join(THEMES)}"),
            (site.get("loads") in ("linked", "self-hosted"), "loads must be linked or self-hosted"),
            (("path" in site) == (site.get("loads") == "self-hosted"), "path goes with self-hosted, and only with it"),
            (not site.get("ownFonts") or site.get("loads") == "self-hosted", "ownFonts goes with self-hosted only"),
            (set(site.get("known", {})) <= set(PROBLEMS), f"known gaps must be among {', '.join(PROBLEMS)}"),
            (all(site.get("known", {}).values()), "each known gap needs a reason"),
            (not unknown, f"unknown keys: {', '.join(sorted(unknown))}"),
        ]
        errors += [f"{url}: {message}" for ok, message in checks if not ok]
    return errors


def main(argv=None, sites=None, fetch=fetch):
    parser = argparse.ArgumentParser(description="Check that each site in sites.json uses this repo's design tokens.")
    parser.add_argument("--latest", action="store_true", help="exit 4 when a site uses an older release than the latest")
    args = parser.parse_args(argv)
    if sites is None:
        sites = json.loads((ROOT / "scripts/sites.json").read_text(encoding="utf-8"))["sites"]
    errors = list_errors(sites)
    if errors:
        print("check_sites: sites.json is wrong\n  " + "\n  ".join(errors), file=sys.stderr)
        return 2

    cached = functools.lru_cache(maxsize=None)(fetch)  # sites share stylesheets
    results = []
    for site in sites:
        results.append(check_site(site, cached))
        print(results[-1].line(), flush=True)
    if any(r.problems for r in results):
        return 1
    if any(r.unfetched for r in results):
        return 3
    if args.latest and any(r.older for r in results):
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
