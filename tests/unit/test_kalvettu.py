"""Kalvettu (kalvettu/): the rules its tokens, components and published versions must keep.
Kalvettu and Harbor are two themes of the headless core; these tests also check that their patterns stay apart.
The immutability tests build a throwaway copy in a temporary git repository. Needs the markdown package.
    python3 -m unittest discover -s tests/unit"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
HARBOR = ROOT / "themes/harbor"
K = ROOT / "themes/kalvettu"
TOKENS = json.loads((K / "tokens.json").read_text(encoding="utf-8"))
CSS = (K / "tokens.css").read_text(encoding="utf-8")
COMPONENTS = (K / "components.css").read_text(encoding="utf-8")
PAGE = (K / "index.html").read_text(encoding="utf-8")
VERSION = TOKENS["version"]

# Git hooks export GIT_DIR, GIT_INDEX_FILE and friends: remove them so git acts on the throwaway repository.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV["GIT_CEILING_DIRECTORIES"] = tempfile.gettempdir()
GIT = ["git", "-c", "user.email=test@example.com", "-c", "user.name=test", "-c", "commit.gpgsign=false"]


def rule(selector):
    """The declarations of the first rule whose selector is exactly SELECTOR."""
    m = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", COMPONENTS)
    assert m, f"components.css has no rule for {selector}"
    return m.group(1)


def block(selector):
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", CSS)
    assert m, f"tokens.css has no block for {selector}"
    return m.group(1)


class Tokens(unittest.TestCase):
    def test_every_colour_is_set_in_both_themes(self):
        day, night = block(':root, [data-theme="day"]'), block('[data-theme="night"]')
        for t in TOKENS["color"]["tokens"]:
            self.assertRegex(day, rf"--{t['name']}:\s*#[0-9a-f]{{6}};", f"{t['name']} is missing from Day")
            self.assertRegex(night, rf"--{t['name']}:\s*#[0-9a-f]{{6}};", f"{t['name']} is missing from Night")

    def test_night_is_asked_for_and_never_follows_the_system_setting(self):
        self.assertNotIn("prefers-color-scheme", CSS + COMPONENTS)

    def test_fonts_are_self_hosted_at_absolute_paths(self):
        urls = re.findall(r"url\(([^)]+)\)", CSS)
        self.assertTrue(urls)
        for u in urls:
            self.assertTrue(u.strip("'\"").startswith("/design-system/kalvettu/fonts/"), u)
        for f in TOKENS["type"]["fonts"]:
            self.assertTrue((K / f["file"]).is_file(), f["file"])
            self.assertIn("unicode-range", CSS)

    def test_the_statue_proportion_is_38_to_95(self):
        self.assertRegex(CSS, r"--pedestal:\s*28\.6%")
        self.assertRegex(CSS, r"--figure:\s*71\.4%")


class Components(unittest.TestCase):
    def test_every_class_is_prefixed(self):
        for name in set(re.findall(r"(?<![\w-])\.([a-zA-Z][\w-]*)", re.sub(r"/\*.*?\*/|url\([^)]*\)", "", COMPONENTS, flags=re.S))):
            self.assertTrue(name.startswith("kv-") or name.startswith("is-"), f".{name} needs the kv- prefix")

    def test_no_physical_properties_so_right_to_left_mirrors(self):
        code = re.sub(r"/\*.*?\*/", "", COMPONENTS, flags=re.S)
        for bad in (r"(?<![\w-])(?:margin|padding|border|inset)-(?:left|right)\b", r"(?<![\w-])(?:left|right)\s*:",
                    r"text-align\s*:\s*(?:left|right)", r"(?<![\w-])float\s*:"):
            self.assertIsNone(re.search(bad, code), bad)

    def test_no_raw_colours(self):
        code = re.sub(r"/\*.*?\*/", "", COMPONENTS, flags=re.S)
        self.assertIsNone(re.search(r"#[0-9A-Fa-f]{3,8}\b|\brgba?\(|\bhsla?\(", code))

    def test_the_only_left_to_right_islands_are_the_kural_and_time_readouts(self):
        islands = set(re.findall(r"(?m)^(\.[\w-]+)[^{\n]*\{[^}]*direction:\s*ltr", COMPONENTS))
        self.assertEqual(islands, {".kv-leaf", ".kv-verse", ".kv-time"})

    def test_the_player_and_garland_mirror(self):
        for sel in (".kv-player", ".kv-track", ".kv-parts", ".kv-garland"):
            self.assertNotRegex(rule(sel), r"(?<![\w-])direction\s*:", f"{sel} must follow the page direction")

    def test_tamil_words_are_never_clipped_or_broken(self):
        self.assertIn("white-space: nowrap", rule(".kv-word__ta"))
        self.assertIn("flex-wrap: wrap", rule(".kv-leaf"))
        self.assertIn("flex: 1 1 auto", rule(".kv-word"))
        for sel in (".kv-word", ".kv-word__ta", ".kv-leaf", ".kv-verse"):
            self.assertNotRegex(rule(sel), r"overflow\s*:\s*hidden|text-overflow|word-break|letter-spacing", sel)

    def test_no_all_caps(self):
        self.assertNotIn("text-transform", COMPONENTS)

    def test_motion_stops_for_reduced_motion(self):
        m = re.search(r"@media \(prefers-reduced-motion: reduce\)\s*\{(.*?)\n\}", COMPONENTS, re.S)
        self.assertTrue(m, "components.css needs a reduced-motion block")
        for cls in (".kv-float", ".kv-drip", ".kv-sketch", ".kv-parallax"):
            self.assertIn(cls, m.group(1), f"{cls} must stop for reduced motion")

    def test_pointing_icons_flip(self):
        self.assertRegex(COMPONENTS, r'\[dir="rtl"\] \.kv-points\s*\{\s*transform:\s*scaleX\(-1\)')


class Published(unittest.TestCase):
    def test_the_current_version_is_published_and_matches(self):
        versions = json.loads((K / "versions.json").read_text(encoding="utf-8"))
        self.assertEqual(versions["latest"], VERSION)
        self.assertIn(VERSION, versions["versions"])
        for f in versions["files"]:
            self.assertEqual((K / "v" / VERSION / f).read_bytes(), (K / f).read_bytes(), f)

    def test_the_page_loads_nothing_from_another_host(self):
        self.assertIn("Content-Security-Policy", PAGE)
        for url in re.findall(r'(?:src|href)="([^"]+)"', re.sub(r"<pre.*?</pre>", "", PAGE, flags=re.S)):
            if re.match(r"https?:", url):
                self.assertIn(f'<a href="{url}"', PAGE, f"{url} is loaded from another host")

    def test_no_em_dashes(self):
        for f in ("README.md", "index.html", "components.css", "tokens.json"):
            self.assertNotIn("\u2014", (K / f).read_text(encoding="utf-8"), f)

    def test_the_font_licences_are_published_beside_the_fonts(self):
        licences = (K / "fonts" / "LICENSES.txt").read_text(encoding="utf-8")
        self.assertIn("SIL OPEN FONT LICENSE Version 1.1", licences)
        for f in TOKENS["type"]["fonts"]:
            self.assertIn(pathlib.Path(f["file"]).name, licences, f"{f['file']} is not listed in fonts/LICENSES.txt")


class Apart(unittest.TestCase):
    """Harbor and Kalvettu meet only in the headless core: neither loads the other's files."""

    def test_harbor_does_not_load_kalvettu(self):
        for f in ("tokens.css", "components.css", "template.html", "header.html", "header.js"):
            self.assertNotIn("kalvettu", (HARBOR / f).read_text(encoding="utf-8").lower(), f)
        page = (HARBOR / "index.html").read_text(encoding="utf-8")  # its guide may link to Kalvettu
        # Its theme band draws a card in each theme through the core, so only the core's stylesheet for Kalvettu may load
        page = page.replace('<link rel="stylesheet" href="core/themes/kalvettu.css">', "")
        self.assertNotRegex(page, r'<(?:link|script|img)\b[^>]*kalvettu')

    def test_kalvettu_does_not_load_harbor(self):
        for text in (CSS, COMPONENTS, re.sub(r'<a href="/design-system/"[^>]*>.*?</a>', "", PAGE, flags=re.S)):
            for other in ("/design-system/tokens.css", "/design-system/components.css", "/design-system/header.js", "kidmode", "/assets/explore.js"):
                self.assertNotIn(other, text)


class Immutable(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        shutil.copytree(K, self.d / "themes/kalvettu")
        self.k = self.d / "themes/kalvettu"
        self.run_ok([sys.executable, "themes/kalvettu/build.py"])
        self.run_ok(GIT + ["init", "-q"])
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=self.d, env=ENV, capture_output=True, text=True).stdout.strip()
        assert pathlib.Path(top).resolve() == self.d.resolve(), f"refusing to run: git resolves to {top}, not the temp repo"
        self.run_ok(GIT + ["add", "-A"])
        self.run_ok(GIT + ["commit", "-qm", "published"])

    def tearDown(self):
        self.tmp.cleanup()

    def run_ok(self, cmd):
        r = subprocess.run(cmd, cwd=self.d, env=ENV, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def check(self):
        return subprocess.run([sys.executable, "themes/kalvettu/build.py", "--check-immutable", "HEAD"], cwd=self.d, env=ENV, capture_output=True, text=True)

    def bump(self):
        t = json.loads((self.k / "tokens.json").read_text(encoding="utf-8"))
        major, minor, patch = map(int, t["version"].split("."))
        t["version"] = f"{major}.{minor}.{patch + 1}"
        (self.k / "tokens.json").write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def test_unchanged_passes(self):
        self.assertEqual(self.check().returncode, 0, self.check().stderr)

    def test_a_new_version_beside_the_published_one_passes(self):
        self.bump()
        self.assertEqual(self.check().returncode, 0, self.check().stderr)

    def test_changing_a_published_file_without_a_new_version_fails(self):
        with (self.k / "components.css").open("a", encoding="utf-8") as f:
            f.write("\n.kv-new { display: block; }\n")
        r = self.check()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(f"themes/kalvettu/v/{VERSION}/components.css differs from HEAD", r.stderr)

    def test_adding_a_file_to_an_older_version_fails(self):
        self.bump()
        (self.k / "v" / VERSION / "extra.js").write_text("alert(1)")
        r = self.check()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(f"themes/kalvettu/v/{VERSION}/extra.js was added", r.stderr)

    def test_deleting_an_older_version_fails(self):
        self.bump()
        shutil.rmtree(self.k / "v" / VERSION)
        r = self.check()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("was deleted from published version", r.stderr)

    def test_changing_a_font_or_motif_that_published_versions_load_fails(self):
        (self.k / "motifs" / "kolam.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
        r = self.check()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("themes/kalvettu/motifs/kolam.svg differs from HEAD", r.stderr)


if __name__ == "__main__":
    unittest.main()
