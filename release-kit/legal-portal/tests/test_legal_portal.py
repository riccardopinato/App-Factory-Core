"""Fail-closed tests for the five private drafts and inert preview generator."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "build.py"
CATALOG = ROOT / "catalog.json"

class LegalPortalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = json.loads(CATALOG.read_text(encoding="utf-8"))
        self.copy = self.root / "catalog.json"

    def run_build(self, *args, modified=False):
        if modified:
            self.copy.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        cmd = [sys.executable, str(SCRIPT), *args]
        if modified:
            cmd += ["--catalog", str(self.copy)]
        return subprocess.run(cmd, capture_output=True, text=True, check=False)

    def test_exact_five_drafts_check(self):
        response = self.run_build("--check")
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertIn("PUBLICATION BLOCKED", response.stdout)

    def test_preview_explicit_and_noindex(self):
        output = self.root / "render"
        response = self.run_build("--preview", "--out", str(output))
        self.assertEqual(response.returncode, 0, response.stderr)
        pages = list(output.glob("*.html"))
        self.assertEqual(len(pages), 6)
        for page in pages:
            txt = page.read_text(encoding="utf-8")
            self.assertIn("noindex,nofollow,noarchive", txt)
            self.assertIn("BOZZA INTERNA", txt)
            self.assertNotIn("<script", txt)
        self.assertEqual((output / "robots.txt").read_text(encoding="utf-8"),
                         "User-agent: *\nDisallow: /\n")

    def test_never_publish_even_if_requested(self):
        output = self.root / "public"
        r = self.run_build("--publish", "--out", str(output))
        self.assertEqual(r.returncode, 3)
        self.assertFalse(output.exists())

    def test_no_default_output(self):
        self.assertNotEqual(self.run_build("--preview").returncode, 0)

    def test_disallow_output_inside_source_tree(self):
        output = ROOT / "do-not-create-public"
        r = self.run_build("--preview", "--out", str(output))
        self.assertEqual(r.returncode, 3)
        self.assertFalse(output.exists())

    def test_reject_duplicate_product(self):
        self.data["apps"][1]["slug"] = "rotate-180"
        self.assertEqual(self.run_build("--check", modified=True).returncode, 2)

    def test_reject_false_approved_status(self):
        self.data["apps"][2]["state"] = "APPROVED"
        self.assertEqual(self.run_build("--check", modified=True).returncode, 2)

    def test_reject_fabricated_legal_fields(self):
        self.data["apps"][0]["legal_operator"] = "Example Publisher"
        self.assertEqual(self.run_build("--check", modified=True).returncode, 2)

    def test_reject_invalid_sha(self):
        self.data["apps"][4]["commit"] = "main"
        self.assertEqual(self.run_build("--check", modified=True).returncode, 2)

    def test_html_escaped(self):
        self.data["apps"][0]["sections"][0]["paragraphs"][0] = '<script>alert("x")</script>'
        output = self.root / "escaped"
        result = self.run_build("--preview", "--out", str(output), modified=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = (output / "rotate-180.html").read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)

if __name__ == "__main__":
    unittest.main()
