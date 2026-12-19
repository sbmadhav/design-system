"""check_sites.py: what it reports for a site, its exit codes, and the rules sites.json must keep. No network: pages
come from a dictionary, and the published files from v/ in this checkout.
    python3 -m unittest discover -s tests"""
import contextlib, io, json, pathlib, sys, unittest
from unittest import mock
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import check_sites  # noqa: E402

DS = "https://sbmadhav.com/design-system/"
LATEST = json.loads((ROOT / "versions.json").read_text())["latest"]
OLD = "2.1.0"
PAGE = "https://example.test/"


def release(version, name="tokens.css"):
    return (ROOT / "v" / version / name).read_bytes()


def link(*hrefs):
    return "".join(f'<link rel="stylesheet" href="{h}">' for h in hrefs)


def web(files):
    """A fetch that serves this dictionary. An exception as the value is raised; anything else missing is a 404."""
    def fetch(url):
        body = files.get(url)
        if body is None:
            raise check_sites.HttpError("HTTP 404")
        if isinstance(body, Exception):
            raise body
        return url, body.encode() if isinstance(body, str) else body
    return fetch


def linked(**more):
    return {"url": PAGE, "theme": "harbor", "loads": "linked", **more}


def hosted(**more):
    return {"url": PAGE, "theme": "harbor", "loads": "self-hosted", "path": "/ds/{version}/tokens.css", **more}


def check(site, files):
    return check_sites.check_site(site, web(files))


PINNED = f"{DS}v/{LATEST}/tokens.css"
GOOD = {PAGE: link(PINNED), PINNED: release(LATEST)}


class Linked(unittest.TestCase):
    def test_the_latest_release_is_ok(self):
        r = check(linked(), GOOD)
        self.assertEqual((r.problems, r.unfetched, r.older), ([], [], False))
        self.assertEqual(r.line().split(), ["OK", PAGE, "Harbor", f"{LATEST},", "linked"])

    def test_an_older_release_is_a_warning(self):
        url = f"{DS}v/{OLD}/tokens.css"
        r = check(linked(), {PAGE: link(url), url: release(OLD)})
        self.assertEqual((r.problems, r.older), ([], True))
        self.assertTrue(r.line().startswith("OLDER"))
        self.assertIn(f"{LATEST} is out", r.line())

    def test_the_unversioned_address_is_recognised_by_its_content(self):
        url = DS + "tokens.css"
        r = check(linked(), {PAGE: link(url), url: release(LATEST)})
        self.assertIn(f"Harbor {LATEST}, linked, not pinned", r.line())
        self.assertEqual(r.problems, [])

    def test_a_page_without_the_tokens_is_a_problem(self):
        r = check(linked(), {PAGE: "<style>:root { --coral: red }</style>"})
        self.assertEqual(len(r.problems), 1)
        self.assertIn("loads no Harbor tokens", r.problems[0])

    def test_another_themes_tokens_do_not_count(self):
        r = check(linked(theme="santa"), GOOD)
        self.assertIn("loads no Call Santa tokens", r.problems[0])

    def test_a_core_theme_counts(self):
        version = json.loads((ROOT / "core/versions.json").read_text())["latest"]
        base = f"{DS}core/v/{version}/"
        files = {base + f: (ROOT / "core/v" / version / f).read_bytes() for f in ("core.css", "themes/santa.css")}
        r = check(linked(theme="santa"), {PAGE: link(*files), **files})
        self.assertEqual(r.problems, [])
        self.assertIn(f"Call Santa {version}, linked", r.line())

    def test_a_version_that_was_never_released_is_a_problem(self):
        url = DS + "v/99.0.0/tokens.css"
        r = check(linked(), {PAGE: link(url), url: release(LATEST)})
        self.assertIn("99.0.0 is not a release", r.problems[0])

    def test_tokens_reached_through_an_import_count(self):
        css = PAGE + "css/site.css"
        r = check(linked(), {PAGE: link("css/site.css"), css: f'@import url("{PINNED}");', PINNED: release(LATEST)})
        self.assertEqual(r.problems, [])
        self.assertIn(f"Harbor {LATEST}", r.line())

    def test_links_in_html_comments_and_alternate_stylesheets_do_not_count(self):
        html = f'<!-- {link(PINNED)} --><link rel="alternate stylesheet" href="{PINNED}">'
        self.assertIn("loads no Harbor tokens", check(linked(), {**GOOD, PAGE: html}).problems[0])


class SelfHosted(unittest.TestCase):
    URL = f"{PAGE}ds/{LATEST}/tokens.css"

    def site(self, body, **more):
        return check(hosted(**more), {PAGE: link(f"/ds/{LATEST}/tokens.css?v=1"), self.URL + "?v=1": body})

    def test_an_identical_copy_is_ok(self):
        r = self.site(release(LATEST))
        self.assertEqual(r.problems, [])
        self.assertIn(f"Harbor {LATEST}, self-hosted", r.line())

    def test_a_changed_copy_is_a_problem(self):
        changed = release(LATEST).replace(b"--space-4: 16px", b"--space-4: 17px")
        self.assertNotEqual(changed, release(LATEST))
        for own in (False, True):
            self.assertIn("differs from v/" + LATEST, self.site(changed, ownFonts=own).problems[0])

    def test_a_copy_without_the_font_rules_needs_ownFonts(self):
        css = "\n".join(l for l in release(LATEST).decode().splitlines() if not l.startswith("@font-face"))
        self.assertIn("differs", self.site(css).problems[0])
        r = self.site(css, ownFonts=True)
        self.assertEqual(r.problems, [])
        self.assertIn("own font rules", r.line())

    def test_a_copy_on_another_host_does_not_count(self):
        url = f"https://other.test/ds/{LATEST}/tokens.css"
        r = check(hosted(), {PAGE: link(url), url: release(LATEST)})
        self.assertIn("loads no Harbor tokens", r.problems[0])

    def test_a_site_that_moved_to_linking_is_ok_with_a_note(self):
        r = check(hosted(), GOOD)
        self.assertEqual(r.problems, [])
        self.assertIn("sites.json says self-hosted: update it", r.line())


class Redefined(unittest.TestCase):
    def own(self, css, **more):
        url = PAGE + "theme/site.css"
        return check(linked(**more), {PAGE: link(PINNED, "/theme/site.css"), PINNED: release(LATEST), url: css})

    def test_a_token_in_the_sites_stylesheet(self):
        self.assertEqual(self.own(":root { --coral: red; --mine: 1 }").problems, ["/theme/site.css redefines --coral"])

    def test_a_token_in_a_style_block_or_attribute(self):
        html = link(PINNED) + '<style>a{color:red;--ink:#000}</style><p style="--teal: red">'
        self.assertEqual(check(linked(), {**GOOD, PAGE: html}).problems, ["/ redefines --ink, --teal"])

    def test_a_made_up_name_in_a_token_family(self):
        self.assertEqual(self.own("a { --space-99: 1px }").problems, ["/theme/site.css redefines --space-99"])

    def test_use_comments_and_selectors_are_not_definitions(self):
        css = "/* --coral: red; */ .tile--sun :is(a) { color: var(--coral) }\n.x--sky :hover { top: 0 }"
        self.assertEqual(self.own(css).problems, [])

    def test_an_allowed_override_is_allowed_in_its_own_file_only(self):
        css = ":root { --sky: blue; --plum: purple }"
        allow = lambda path, *names: self.own(css, overrides={path: list(names)}).problems
        self.assertEqual(allow("/theme/site.css", "--sky", "--plum"), [])
        self.assertEqual(allow("/theme/site.css", "--sky"), ["/theme/site.css redefines --plum"])
        self.assertEqual(allow("/other.css", "--sky", "--plum"), ["/theme/site.css redefines --plum, --sky"])


class KnownGaps(unittest.TestCase):
    KNOWN = {"not-loaded": "moves later"}

    def test_a_known_gap_is_shown_and_is_not_a_problem(self):
        r = check(linked(known=self.KNOWN), {PAGE: "<p>"})
        self.assertEqual(r.problems, [])
        self.assertTrue(r.line().startswith("KNOWN"))
        self.assertIn("moves later", r.line())

    def test_another_problem_still_counts(self):
        self.assertEqual(len(check(linked(known=self.KNOWN), {}).problems), 1)

    def test_a_closed_gap_asks_to_be_removed(self):
        self.assertIn("known gap not-loaded is closed", check(linked(known=self.KNOWN), GOOD).line())


class FailedFetches(unittest.TestCase):
    DOWN = check_sites.FetchFailed("timed out")

    def test_a_failed_fetch_is_not_a_problem(self):
        for files in ({PAGE: self.DOWN}, {**GOOD, PINNED: self.DOWN}, {PAGE: link("/a.css"), PAGE + "a.css": self.DOWN}):
            r = check(linked(), files)
            self.assertEqual(r.problems, [])
            self.assertEqual(len(r.unfetched), 1)
            self.assertTrue(r.line().startswith("UNCHECKED"))

    def test_a_redefinition_is_still_found_when_the_token_file_did_not_arrive(self):
        r = check(linked(), {PAGE: link(PINNED) + "<style>a{--coral:red}</style>", PINNED: self.DOWN})
        self.assertEqual((len(r.problems), len(r.unfetched)), (1, 1))

    def test_an_error_answer_is_a_problem(self):
        self.assertIn("HTTP 404", check(linked(), {}).problems[0])
        self.assertIn("HTTP 404", check(linked(), {PAGE: link(PINNED)}).problems[0])

    def test_answers_that_can_pass_are_failed_fetches(self):
        for code in (408, 429, 500, 503):
            self.assertRaises(check_sites.FetchFailed, check_sites.answered, code)
        for code in (403, 404, 410):
            self.assertRaises(check_sites.HttpError, check_sites.answered, code)
        check_sites.answered(200)

    def test_fetch_tries_twice_and_only_http_addresses(self):
        with mock.patch.object(check_sites, "fetch_once", side_effect=[self.DOWN, (PAGE, b"")]) as once, \
                mock.patch.object(check_sites.time, "sleep"):
            self.assertEqual(check_sites.fetch(PAGE), (PAGE, b""))
            self.assertEqual(once.call_count, 2)
            self.assertRaises(check_sites.FetchFailed, check_sites.fetch, "file:///etc/hosts")
            self.assertEqual(once.call_count, 2)


class ExitCodes(unittest.TestCase):
    OLD_URL = f"{DS}v/{OLD}/tokens.css"
    FILES = {**GOOD, "https://old.test/": link(OLD_URL), OLD_URL: release(OLD),
             "https://down.test/": check_sites.FetchFailed("timed out"), "https://bare.test/": "<p>"}

    def run_main(self, *names, args=()):
        sites = [linked(url=f"https://{n}.test/") for n in names]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_sites.main(list(args), sites, web(self.FILES))
        self.assertEqual(len(out.getvalue().splitlines()), len(sites), "one line per site")
        return code

    def test_exit_codes(self):
        self.assertEqual(self.run_main("example", "old"), 0)
        self.assertEqual(self.run_main("example", "down", "bare"), 1)
        self.assertEqual(self.run_main("example", "down", "old", args=["--latest"]), 3)
        self.assertEqual(self.run_main("example", "old", args=["--latest"]), 4)
        self.assertEqual(self.run_main("example", args=["--latest"]), 0)

    def test_a_wrong_list_is_2(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(check_sites.main([], [linked(theme="nope")], web({})), 2)
        self.assertIn("theme must be one of", err.getvalue())


class TheList(unittest.TestCase):
    SITES = json.loads((ROOT / "sites.json").read_text())["sites"]

    def test_sites_json_is_valid(self):
        self.assertEqual(check_sites.list_errors(self.SITES), [])
        urls = [s["url"] for s in self.SITES]
        self.assertEqual(len(urls), len(set(urls)), "a site is listed twice")

    def test_it_lists_public_addresses_only(self):
        for site in self.SITES:
            parts = urlsplit(site["url"])
            self.assertNotIn("@", parts.netloc)
            self.assertEqual(parts.query, "")
            self.assertNotIn("github.com", parts.netloc, "list the site, not its repo")

    def test_the_allowed_overrides_are_tokens(self):
        tokens = check_sites.defined(release(LATEST).decode())
        for site in self.SITES:
            if site["theme"] == "harbor":
                for names in site.get("overrides", {}).values():
                    self.assertLessEqual({n.removeprefix("--") for n in names}, tokens)

    def test_the_check_stays_out_of_the_published_site(self):
        excluded = (ROOT / "_config.yml").read_text().splitlines()
        for name in ("check_sites.py", "sites.json"):
            self.assertIn(f"  - {name}", excluded)


if __name__ == "__main__":
    unittest.main()
