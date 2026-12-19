"""The headless core (core/): it has no look of its own, every theme fills the whole contract, and published versions
never change. The build tests run on a throwaway copy in a temporary git repository. Needs the markdown package.
    python3 -m unittest discover -s tests/unit"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
C = ROOT / "core"
sys.path.insert(0, str(ROOT / "scripts"))
from publish import source_of  # noqa: E402
CONTRACT = json.loads((C / "contract.json").read_text(encoding="utf-8"))
ROLES = {r["name"]: r for g in CONTRACT["groups"] for r in g["roles"]}
THEMES = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "themes").glob("*/theme.json")}
STRUCTURE = re.sub(r"/\*.*?\*/", "", (C / "structure.css").read_text(encoding="utf-8"), flags=re.S)
CORE = (C / "core.css").read_text(encoding="utf-8")

# Git hooks export GIT_DIR, GIT_INDEX_FILE and friends: remove them so git acts on the throwaway repository.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV["GIT_CEILING_DIRECTORIES"] = tempfile.gettempdir()
GIT = ["git", "-c", "user.email=test@example.com", "-c", "user.name=test", "-c", "commit.gpgsign=false"]


def css(theme):
    return (ROOT / "themes" / theme / "theme.css").read_text(encoding="utf-8")


class Headless(unittest.TestCase):
    def test_the_core_has_no_colour_font_or_theme_of_its_own(self):
        self.assertIsNone(re.search(r"#[0-9A-Fa-f]{3,8}\b|\brgba?\(|\bhsla?\(|font-family|@font-face", STRUCTURE))
        for name in THEMES:
            self.assertNotIn(name, CORE.lower())
        self.assertNotIn("data-ds-theme", STRUCTURE)

    def test_every_class_is_prefixed(self):
        for name in set(re.findall(r"(?<![\w-])\.([a-zA-Z][\w-]*)", STRUCTURE)):
            self.assertTrue(name.startswith("ds-") or name == "motion-paused", f".{name} needs the ds- prefix")

    def test_without_a_theme_every_role_has_a_system_fallback(self):
        block = re.search(r":where\(:root\) \{(.*?)\n\}", CORE, re.S).group(1)
        for n in ROLES:
            self.assertIn(f"--ds-{n}:", block)
        self.assertNotRegex(block, r"#[0-9A-Fa-f]{6}|rgba")


class Themes(unittest.TestCase):
    def test_the_four_themes_ship(self):
        self.assertEqual(set(THEMES), {"harbor", "kalvettu", "santa", "vedic-math"})

    def test_a_theme_sets_every_role_in_every_block_so_a_nested_theme_inherits_nothing(self):
        settings = [f"{s['name']}-{n}" for s in CONTRACT["settings"] for n, r in ROLES.items() if r.get("setting")]
        for name in THEMES:
            found = re.findall(r"\{\n((?:\s+--ds-[^\n]+\n)+)", css(name))
            self.assertTrue(found)
            for block in found:
                self.assertEqual(set(re.findall(r"--ds-([\w-]+):", block)), set(ROLES) | set(settings), name)

    def test_theme_stylesheets_hold_plain_values_and_one_selector(self):
        for name in THEMES:
            text = re.sub(r"/\*.*?\*/", "", css(name), flags=re.S)
            self.assertNotIn("var(", text)
            for sel in re.findall(r"^\s*([^\s@}-][^{;\n]*)\{", text, re.M):
                self.assertTrue(sel.startswith(f'[data-ds-theme="{name}"]'), sel)

    def test_only_harbor_and_the_theme_that_extends_it_follow_the_system_scheme(self):
        self.assertEqual({n for n in THEMES if "prefers-color-scheme" in css(n)}, {"harbor", "vedic-math"})

    def test_values_come_from_the_themes_own_tokens(self):
        harbor = {t["name"]: t["value"]["daybreak"] for t in json.loads((ROOT / "themes/harbor/tokens.json").read_text())["color"]["tokens"]}
        kalvettu = {t["name"]: t["value"]["day"] for t in json.loads((ROOT / "themes/kalvettu/tokens.json").read_text())["color"]["tokens"]}
        self.assertIn(f"--ds-primary: {harbor['coral']};", css("harbor"))
        self.assertIn(f"--ds-primary: {kalvettu['manjal']};", css("kalvettu"))

    def test_links_to_patterns_have_targets(self):
        pages = {"/design-system/": ROOT / "themes/harbor/index.html", "/design-system/kalvettu/": ROOT / "themes/kalvettu/index.html",
                 "/design-system/santa/": ROOT / "themes/santa/index.html", "/design-system/vedic-math/": ROOT / "themes/vedic-math/index.html"}
        for t in THEMES.values():
            for p in t["patterns"]:
                if "href" in p:
                    page, anchor = p["href"].split("#")
                    self.assertIn(f'id="{anchor}"', pages[page].read_text(encoding="utf-8"), p["href"])


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        shutil.copytree(C, self.d / "core", ignore=shutil.ignore_patterns("__pycache__"))
        for f in ("scripts/publish.py", "scripts/themes.py", *(f"themes/{t}/{f}" for t in THEMES for f in ("theme.json", "tokens.css"))):
            (self.d / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / f, self.d / f)
        for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "published"]):
            subprocess.run(GIT + cmd, cwd=self.d, env=ENV, check=True, capture_output=True)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self):
        return subprocess.run([sys.executable, "core/build.py", "--check-immutable", "HEAD"], cwd=self.d, env=ENV, capture_output=True, text=True)

    def edit(self, path, change):
        p = self.d / path
        data = json.loads(p.read_text(encoding="utf-8"))
        change(data)
        p.write_text(json.dumps(data), encoding="utf-8")

    def fails(self, words):
        r = self.build()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(words, r.stderr)

    def test_unchanged_passes(self):
        self.assertEqual(self.build().returncode, 0, self.build().stderr)

    def test_a_missing_role_fails(self):
        self.edit("themes/kalvettu/theme.json", lambda t: t["roles"].pop("primary"))
        self.fails("role primary is missing")

    def test_an_unknown_token_fails(self):
        self.edit("themes/harbor/theme.json", lambda t: t["roles"].update(primary="{salmon}"))
        self.fails("salmon is not one of the theme's tokens")

    def test_a_raw_colour_in_a_map_fails(self):
        self.edit("themes/harbor/theme.json", lambda t: t["roles"].update(primary="#ff0000"))
        self.fails("has a raw colour")

    def test_low_contrast_inside_a_card_fails(self):
        self.edit("themes/santa/theme.json", lambda t: t["card"].pop("text"))  # snow text on a cream card
        self.fails("card-text on card is")

    def change_a_harbor_token(self):
        p = self.d / "themes/harbor/tokens.css"
        p.write_text(p.read_text(encoding="utf-8").replace("--radius-lg: 22px", "--radius-lg: 23px"), encoding="utf-8")

    def test_changing_a_theme_token_without_a_new_core_version_fails(self):
        self.change_a_harbor_token()
        self.fails(f"core/v/{CONTRACT['version']}/themes/harbor.css differs from HEAD")

    def test_changing_a_theme_token_with_a_new_core_version_passes(self):
        self.change_a_harbor_token()
        self.edit("core/contract.json", lambda c: c.update(version="99.0.0"))
        self.assertEqual(self.build().returncode, 0, self.build().stderr)


class Published(unittest.TestCase):
    def test_the_current_version_is_published_and_matches(self):
        versions = json.loads((C / "versions.json").read_text(encoding="utf-8"))
        self.assertEqual(versions["latest"], CONTRACT["version"])
        for f in versions["files"]:
            self.assertEqual((C / "v" / versions["latest"] / f).read_bytes(), source_of(f"core/{f}").read_bytes(), f)
        self.assertIn(f"/core/v/{CONTRACT['version']}/core.css", (C / "template.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
