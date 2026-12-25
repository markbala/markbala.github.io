import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_public import build, public_paths


class TestPublic(unittest.TestCase):
    def test_clean_allowlisted_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "public"
            output.mkdir()
            (output / "stale.py").write_text("stale")
            build(ROOT, output)
            actual = {p.relative_to(output) for p in output.rglob("*") if p.is_file()}
            expected = {p.relative_to(ROOT) for p in public_paths(ROOT)}
            self.assertEqual(actual, expected)
            for name in ("_headers", "CNAME", "index.html", "favicon.svg",
                         "favicon-32.png", "favicon-180.png", "apple-touch-icon.png"):
                self.assertIn(Path(name), actual)
            for name in ("404.html", "feed.xml", "site.webmanifest"):
                self.assertIn(Path(name), actual)
            for folder in ("projects", "css", "js", "img", "videos"):
                self.assertTrue(any(p.parts[0] == folder for p in actual))
            for p in actual:
                self.assertNotIn(p.parts[0], {"tests", "tools", "jobs", "docs"})
                self.assertNotIn(p.name, {"README.md", "_config.yml"})
                self.assertNotEqual(p.suffix, ".py")
            for path in ROOT.glob("*.html"):
                self.assertIn(path.relative_to(ROOT), actual)
            for path in (ROOT / "projects").glob("*.html"):
                self.assertIn(path.relative_to(ROOT), actual)


    def test_private_inputs_never_copied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()
            output = Path(tmp) / "public"
            forbidden = ("tests/test_site.py", "tools/check-links.py", "jobs/BRIEF.md",
                         "docs/decisions.md", "README.md", "_config.yml",
                         "img/private.py", "unexpected.html", ".hidden.js")
            for name in ("index.html", "_headers", "img/photo.png", *forbidden):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)
            build(root, output)
            self.assertEqual({p.relative_to(output).as_posix()
                              for p in output.rglob("*") if p.is_file()},
                             {"index.html", "_headers", "img/photo.png"})
