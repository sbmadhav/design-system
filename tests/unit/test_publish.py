"""scripts/publish.py: which file is served at which URL, what never reaches the site, and the comparison with a git ref.
    python3 -m unittest discover -s tests/unit"""
import os, pathlib, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import publish  # noqa: E402

ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV["GIT_CEILING_DIRECTORIES"] = tempfile.gettempdir()
GIT = ["git", "-c", "user.email=test@example.com", "-c", "user.name=test", "-c", "commit.gpgsign=false"]

# URLs that pages on several sites load today. Never remove a line here.
PINNED = {
    "tokens.css": "themes/harbor/tokens.css",
    "components.css": "themes/harbor/components.css",
    "compose.py": "themes/harbor/compose.py",
    "v/2.1.0/tokens.css": "themes/harbor/v/2.1.0/tokens.css",
    "v/2.2.0/header.js": "themes/harbor/v/2.2.0/header.js",
    "icons/bolt.svg": "themes/harbor/icons/bolt.svg",
    "kalvettu/tokens.css": "themes/kalvettu/tokens.css",
    "kalvettu/v/1.0.0/components.css": "themes/kalvettu/v/1.0.0/components.css",
    "kalvettu/fonts/castoro-latin-400-normal.woff2": "themes/kalvettu/fonts/castoro-latin-400-normal.woff2",
    "kalvettu/motifs/kolam.svg": "themes/kalvettu/motifs/kolam.svg",
    "santa/tokens.css": "themes/santa/tokens.css",
    "santa/v/1.0.0/components.css": "themes/santa/v/1.0.0/components.css",
    "vedic-math/index.html": "themes/vedic-math/index.html",
    "vedic-math/v/1.0.0/tokens.css": "themes/vedic-math/v/1.0.0/tokens.css",
    "core/core.css": "core/core.css",
    "core/themes/santa.css": "themes/santa/theme.css",
    "core/themes/harbor.json": "themes/harbor/theme.json",
    "core/v/1.0.0/themes/kalvettu.css": "core/v/1.0.0/themes/kalvettu.css",
}


class Urls(unittest.TestCase):
    def test_pinned_urls_are_served_from_their_files(self):
        here = publish.published_here()
        for url, path in PINNED.items():
            self.assertEqual(here.get(url), path)
            self.assertEqual(publish.source_of(url), ROOT / path)

    def test_every_published_file_maps_both_ways(self):
        for url, path in publish.published_here().items():
            self.assertEqual(publish.source_of(url), ROOT / path)

    def test_repo_only_files_have_no_url(self):
        for path in ("README.md", "CLAUDE.md", "LICENSE", ".gitignore", "scripts/build.py", "scripts/sites.json", "docs/adr/0004-themes-folders.md",
                     "tests/unit/test_publish.py", "tests/e2e/package.json", ".github/SECURITY.md", "core/build.py", "core/README.md",
                     "themes/harbor/build.py", "themes/harbor/README.md", "themes/kalvettu/build.py", "themes/kalvettu/README.md",
                     "themes/santa/README.md", "themes/santa/patterns.html", "themes/vedic-math/patterns.html"):
            self.assertIsNone(publish.url_of(path), path)


class Compare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = pathlib.Path(self.tmp.name)
        (self.d / "scripts").mkdir()
        shutil.copyfile(ROOT / "scripts/publish.py", self.d / "scripts/publish.py")

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, files):
        for path, body in files.items():
            p = self.d / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)

    def commit(self):
        for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
            subprocess.run(GIT + cmd, cwd=self.d, env=ENV, check=True, capture_output=True)

    def run_it(self):
        return subprocess.run([sys.executable, "scripts/publish.py", "--compare", "HEAD"], cwd=self.d, env=ENV, capture_output=True, text=True)

    NEW = {"themes/harbor/tokens.css": "a", "themes/harbor/v/1.0.0/tokens.css": "a", "themes/kalvettu/fonts/f.woff2": "f", "core/core.css": "c"}

    def test_moving_from_the_old_layout_changes_nothing(self):
        self.put({"_config.yml": "exclude:\n  - README.md\n  - scripts/\n", "README.md": "r", "tokens.css": "a", "v/1.0.0/tokens.css": "a", "kalvettu/fonts/f.woff2": "f", "core/core.css": "c"})
        self.commit()
        for f in ("_config.yml", "tokens.css", "v", "kalvettu", "core"):
            p = self.d / f
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        self.put(self.NEW)
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("every file is the same", r.stdout)
        self.assertEqual((self.d / "_site/v/1.0.0/tokens.css").read_text(), "a")
        self.assertFalse((self.d / "_site/README.md").exists())

    def broken(self, words):
        r = self.run_it()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(words, r.stderr)

    def test_a_lost_url_fails(self):
        self.put(self.NEW); self.commit()
        (self.d / "core/core.css").unlink()
        self.broken("core/core.css is published at HEAD and missing here")

    def test_a_changed_release_fails(self):
        self.put(self.NEW); self.commit()
        self.put({"themes/harbor/v/1.0.0/tokens.css": "b"})
        self.broken("v/1.0.0/tokens.css differs from HEAD")

    def test_a_file_added_to_a_release_fails(self):
        self.put(self.NEW); self.commit()
        self.put({"themes/harbor/v/1.0.0/extra.css": "b"})
        self.broken("v/1.0.0/extra.css was added to a published version")

    def test_a_new_release_and_a_changed_latest_pass(self):
        self.put(self.NEW); self.commit()
        self.put({"themes/harbor/v/1.1.0/tokens.css": "b", "themes/harbor/tokens.css": "b"})
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("changed tokens.css", r.stdout)


if __name__ == "__main__":
    unittest.main()
