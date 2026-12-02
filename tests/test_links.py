import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / 'tools/check-links.py'


def run_check(root):
    return subprocess.run([sys.executable, str(CHECK), str(root)],
                          capture_output=True, text=True)


class TestLinkChecker(unittest.TestCase):
    def test_site(self):
        result = run_check(ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_local_and_external_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'nested').mkdir()
            (root / 'nested/index.html').write_text('<a name="old"></a><p id="a b"></p>')
            (root / 'picture one.png').touch()
            (root / 'index.html').write_text('''
                <link href="/picture%20one.png?version=2" rel="preload">
                <a href="nested/#a%20b">local</a>
                <a href="https://mark.balakrishnan.sg/nested/#old">absolute</a>
                <a href="//mark.balakrishnan.sg/nested/">same host</a>
                <img src="picture%20one.png">
                <video poster="picture%20one.png"></video>
                <a href="https://example.com/not-local#missing">external</a>
                <a href="mailto:someone@example.com">email</a>
            ''')
            result = run_check(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('2 HTML files, 6 local references, 0 broken', result.stdout)

    def test_broken_references_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'asset.png').touch()
            (root / 'index.html').write_text('''
                <link href="missing.css" rel="stylesheet">
                <img src="Asset.png">
                <a href="#missing">anchor</a>
                <video poster="missing.png"></video>
            ''')
            result = run_check(root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            for reference in ('missing.css', 'Asset.png', '#missing', 'missing.png'):
                self.assertIn(reference, result.stdout)
            self.assertIn('4 broken', result.stdout)

    def test_trailing_slash_after_file_is_broken(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'asset.png').touch()
            (root / 'index.html').write_text('''
                <img src="asset.png/">
                <a href="index.html/">broken page</a>
            ''')
            result = run_check(root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("src='asset.png/': missing file", result.stdout)
            self.assertIn("href='index.html/': missing file", result.stdout)
            self.assertIn('2 broken', result.stdout)
