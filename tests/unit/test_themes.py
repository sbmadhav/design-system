"""The data-only themes (scripts/themes.py): Call Santa and Learn Vedic Math. Their values, pages and releases.
    python3 -m unittest discover -s tests/unit"""
import json, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import themes  # noqa: E402

OWN = ("santa", "vedic-math")
MAPS = {t["id"]: t for t in themes.maps()}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Extends(unittest.TestCase):
    def test_learn_vedic_math_differs_from_harbor_only_where_it_says(self):
        harbor, vedic = MAPS["harbor"], MAPS["vedic-math"]
        self.assertEqual({r for r in harbor["roles"] if harbor["roles"][r] != vedic["roles"][r]}, {"link"})
        self.assertEqual(vedic["schemes"], harbor["schemes"])
        self.assertEqual(vedic["tokens"], ["tokens.css", "vedic-math/tokens.css"])

    def test_the_focus_ring_follows_its_blue(self):
        css = read("themes/vedic-math/theme.css")
        self.assertIn("--ds-focus: #1D5DB5;", css)
        self.assertIn("--ds-focus: #9DC4F7;", css)

    def test_its_tokens_are_the_ones_the_site_may_override(self):
        own = {"--" + t["name"] for t in json.loads(read("themes/vedic-math/tokens.json"))["tokens"]}
        site = next(s for s in json.loads(read("scripts/sites.json"))["sites"] if "learnvedicmath" in s["url"])
        self.assertEqual(own, set(site["overrides"]["/theme/learnvedicmath.css"]))


class Releases(unittest.TestCase):
    def test_call_santa_looks_as_it_did_in_core_1_0_0(self):
        rules = lambda f: read(f).split("*/", 1)[1]
        self.assertEqual(rules("core/v/1.0.0/themes/santa.css"), rules("core/v/1.1.0/themes/santa.css"))

    def test_the_current_release_matches(self):
        for t in OWN:
            latest = json.loads(read(f"themes/{t}/versions.json"))["latest"]
            for f in themes.PUBLISHED:
                self.assertEqual(read(f"themes/{t}/{f}"), read(f"themes/{t}/v/{latest}/{f}"), f"{t}/{f}")

    def test_the_guides_pin_the_current_versions(self):
        core = json.loads(read("core/contract.json"))["version"]
        for t in OWN:
            guide, own = read(f"themes/{t}/README.md"), json.loads(read(f"themes/{t}/tokens.json"))["version"]
            self.assertEqual(set(re.findall(r"/core/v/([\d.]+)/", guide)), {core})
            self.assertEqual(set(re.findall(rf"/{t}/v/([\d.]+)/", guide)), {own})


class Checks(unittest.TestCase):
    """The build fails on a mistake. Each runs on a throwaway copy."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        shutil.copytree(ROOT / "themes", self.d / "themes", ignore=shutil.ignore_patterns("fonts", "v"))
        for f in ("scripts/themes.py", "core/contract.json"):
            (self.d / f).parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / f, self.d / f)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, path, old, new):
        text = (self.d / path).read_text(encoding="utf-8")
        self.assertIn(old, text)
        (self.d / path).write_text(text.replace(old, new), encoding="utf-8")

    def build(self):
        return subprocess.run([sys.executable, "scripts/themes.py"], cwd=self.d, capture_output=True, text=True)

    def fails(self, words):
        r = self.build()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(words, r.stderr)

    def test_unchanged_passes(self):
        self.assertEqual(self.build().returncode, 0, self.build().stderr)

    def test_low_contrast_fails(self):
        self.edit("themes/vedic-math/tokens.json", "#1D5DB5", "#9DC4F7")
        self.fails("sky-strong on bg is")

    def test_a_raw_colour_fails(self):
        self.edit("themes/santa/components.css", "var(--gold-deep)", "#d9a53c")
        self.fails("raw colour")

    def test_a_physical_property_fails(self):
        self.edit("themes/vedic-math/components.css", "padding-inline-start: 1.3em", "padding-left: 1.3em")
        self.fails("physical property")

    def test_an_unknown_token_fails(self):
        self.edit("themes/santa/components.css", "var(--gold-deep)", "var(--salmon)")
        self.fails("var(--salmon) is not a token")

    def test_a_pattern_without_an_example_fails(self):
        self.edit("themes/santa/patterns.html", "<!-- block: beads -->", "<!-- block: bead -->")
        self.fails("patterns.html has no block for beads")


if __name__ == "__main__":
    unittest.main()
