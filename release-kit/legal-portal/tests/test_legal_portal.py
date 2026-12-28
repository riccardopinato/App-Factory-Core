"""Fail-closed tests for the eleven staging drafts and inert preview generator."""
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

    def test_exact_eleven_drafts_check(self):
        response = self.run_build("--check")
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertIn("eleven source-scoped drafts", response.stdout)
        self.assertIn("PUBLICATION BLOCKED", response.stdout)

    def test_preview_explicit_and_noindex(self):
        output = self.root / "render"
        response = self.run_build("--preview", "--out", str(output))
        self.assertEqual(response.returncode, 0, response.stderr)
        pages = list(output.glob("*.html"))
        self.assertEqual(len(pages), 12)
        for page in pages:
            txt = page.read_text(encoding="utf-8")
            self.assertIn("noindex,nofollow,noarchive", txt)
            self.assertIn("BOZZA INTERNA", txt)
            self.assertNotIn("<script", txt)
        self.assertEqual((output / "robots.txt").read_text(encoding="utf-8"),
                         "User-agent: *\nDisallow: /\n")

    def test_pdf_unifier_is_rendered_but_not_publishable(self):
        pdf = [app for app in self.data["apps"] if app["slug"] == "pdf-unifier"]
        self.assertEqual(len(pdf), 1)
        self.assertEqual(pdf[0]["repository"], "riccardopinato/PDF-Unifier")
        self.assertEqual(pdf[0]["source"], "release-kit/PRIVACY_DATA_SAFETY_DRAFT.md")
        self.assertEqual(pdf[0]["state"], "DRAFT_NOT_PUBLISHABLE")
        for field in ("legal_operator", "privacy_contact", "effective_date",
                      "review_reference", "publication_url"):
            self.assertIsNone(pdf[0][field])
        out = self.root / "preview"
        self.assertEqual(self.run_build("--preview", "--out", str(out)).returncode, 0)
        rendered = (out / "pdf-unifier.html").read_text(encoding="utf-8")
        self.assertIn("com.aistudio.pdfunifier.bkmwzq", rendered)
        self.assertIn("noindex,nofollow,noarchive", rendered)
        self.assertIn(pdf[0]["commit"], rendered)
        self.assertNotIn("blogspot.com", rendered)
        self.data["apps"].remove(pdf[0])
        self.assertEqual(self.run_build("--check", modified=True).returncode, 2)

    def test_first_wave_candidates_are_source_scoped_and_required(self):
        expected = {
            "tabletop-motion-alarm": ("riccardopinato/Tabletop-Motion-Alarm",
                "com.riccardopinato.tabletopalarm", "release-kit/PRIVACY_POLICY_DRAFT.md"),
            "framelab": ("riccardopinato/FrameLab-Google-AI-Studio",
                "com.riccardopinato.framelab", "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "gallerydrift": ("riccardopinato/GalleryDrift",
                "com.riccardopinato.gallerydrift", "README.md"),
        }
        original = self.data["apps"][:]
        out = self.root / "first-wave-preview"
        self.assertEqual(self.run_build("--preview", "--out", str(out)).returncode, 0)
        for slug, (repository, package_id, source) in expected.items():
            with self.subTest(slug=slug):
                matches = [app for app in original if app["slug"] == slug]
                self.assertEqual(len(matches), 1)
                app = matches[0]
                self.assertEqual((app["repository"], app["package_id"], app["source"]),
                                 (repository, package_id, source))
                self.assertEqual(app["state"], "DRAFT_NOT_PUBLISHABLE")
                for field in ("legal_operator", "privacy_contact", "effective_date",
                              "review_reference", "publication_url"):
                    self.assertIsNone(app[field])
                rendered = (out / f"{slug}.html").read_text(encoding="utf-8")
                self.assertIn(package_id, rendered)
                self.assertIn(app["commit"], rendered)
                if slug == "framelab":
                    # Retain the distinct historical QA identity without promoting it.
                    self.assertIn("com.framelab.framelab", rendered)
                    self.assertIn("3d671dc00a9662e454c31e05592a18464280a88e", rendered)
                self.assertIn("noindex,nofollow,noarchive", rendered)
                self.data["apps"] = [row for row in original if row["slug"] != slug]
                self.assertEqual(self.run_build("--check", modified=True).returncode, 2)
        self.data["apps"] = original

    def test_second_wave_candidates_are_source_scoped_and_required(self):
        expected = {
            "cooking-anime": (
                "riccardopinato/CookingAnime", "com.riccardopinato.animekitchen",
                "b8390d03e7882121b2932cddcb59aa02d38c69e6",
                "release-kit/privacy-policy-draft.md",
                ("162 ricette", "SharedPreferences", "#107", "#44", "Google Fonts")),
            "world-days": (
                "riccardopinato/World-Days", "com.riccardopinato.world_days",
                "b6415f8b525c499841f9580a1d66787fdd465e1f",
                "docs/DATA_SAFETY_INPUTS.md",
                ("POST_NOTIFICATIONS", "RECEIVE_BOOT_COMPLETED", "OWNER_RELEASE_HOLD",
                 "world_days_remove_ads_lifetime", "Google Mobile Ads", "UMP",
                 "Google Play Billing")),
        }
        original = self.data["apps"][:]
        out = self.root / "second-wave-preview"
        self.assertEqual(self.run_build("--preview", "--out", str(out)).returncode, 0)
        index = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn("Undici bozze", index)
        for slug, (repository, package_id, commit, source, markers) in expected.items():
            with self.subTest(slug=slug):
                matches = [app for app in original if app["slug"] == slug]
                self.assertEqual(len(matches), 1)
                app = matches[0]
                self.assertEqual((app["repository"], app["package_id"], app["commit"],
                                  app["source"]), (repository, package_id, commit, source))
                self.assertEqual(app["state"], "DRAFT_NOT_PUBLISHABLE")
                for field in ("legal_operator", "privacy_contact", "effective_date",
                              "review_reference", "publication_url"):
                    self.assertIsNone(app[field])
                rendered = (out / f"{slug}.html").read_text(encoding="utf-8")
                self.assertIn(package_id, rendered)
                self.assertIn(f"https://github.com/{repository}/blob/{commit}/{source}",
                              rendered)
                self.assertIn("noindex,nofollow,noarchive", rendered)
                self.assertIn("BOZZA INTERNA", rendered)
                self.assertIn(f'href="{slug}.html"', index)
                for marker in markers:
                    self.assertIn(marker, rendered)
                self.data["apps"] = [row for row in original if row["slug"] != slug]
                self.assertEqual(self.run_build("--check", modified=True).returncode, 2)
        self.data["apps"] = original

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
