"""Fail-closed tests for the twenty-five staging drafts and inert preview generator."""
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

    def test_exact_twenty_five_drafts_check(self):
        response = self.run_build("--check")
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertIn("twenty-five source-scoped drafts", response.stdout)
        self.assertIn("PUBLICATION BLOCKED", response.stdout)

    def test_preview_explicit_and_noindex(self):
        output = self.root / "render"
        response = self.run_build("--preview", "--out", str(output))
        self.assertEqual(response.returncode, 0, response.stderr)
        pages = list(output.glob("*.html"))
        self.assertEqual(len(pages), 26)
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
        self.assertIn("Venticinque bozze", index)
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

    def test_remaining_fourteen_drafts_are_source_scoped_and_required(self):
        expected = {
            "trailpath": (
                "riccardopinato/TrailPath", "com.riccardopinato.trail_path",
                "21f3fc6e1f36d5448046aacb0b6db4fde5e6f93b",
                "docs/PLAY_DATA_SAFETY_INPUTS.md"),
            "adaptive-landscape-android": (
                "riccardopinato/Adaptive-Landscape-Android", "it.riccardopinato.adaptive_landscape",
                "b5693197e3e6643fae963df57f00998080a1752d",
                "docs/PRIVACY_IT.md"),
            "parentsai": (
                "riccardopinato/ParentsAI", "com.aistudio.genitoriai.vpxmbq",
                "838e79191a3a6a35cd23d79c26eafab5dc3b3fa5",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "focussense": (
                "riccardopinato/FocuSense", "com.utilitylab.focussense",
                "c5a8896d07447b62b9ec13a47bc86e50aa8e68cf",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "notification-control": (
                "riccardopinato/Notification-Control", "com.riccardopinato.notificationcontrol",
                "379d521ebef59b2a83d03abd232885037dc74e9f",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "notes-ecosistema": (
                "riccardopinato/Notes-Ecosistema", "it.notes.ecosystem.lymlyc",
                "0e201bd7ddbd36bfd13af9f23734dff5d2046370",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "corpo-umano": (
                "riccardopinato/App-corpo-umano", "com.riccardopinato.edu_01",
                "a26b5194148ac972c3715f21530f633c00d18d5e",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "pocket-guard": (
                "riccardopinato/Pocket-Guard", "com.riccardopinato.pocketguard",
                "f14e638bc5f3891e881f83e18e5ee10d3c7d26ea",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "phone-guard": (
                "riccardopinato/Phone-Guard", "com.riccardopinato.phoneguard",
                "70e50f829b22fd828db109002444730a79964c1e",
                "PRIVACY_POLICY_DRAFT_0_9_7.md"),
            "cashmate-ai": (
                "riccardopinato/CashMateAI", "com.aistudio.cashmate.aqzwlx",
                "af32524df48e7ed5c95438dd913f92259f1cd35b",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
            "camperboss": (
                "riccardopinato/CamperBoss", "com.camperboss.camperboss",
                "fe3b10d435e120cc952a90cd6bc06c66b6b2521a",
                "docs/privacy/data-inventory.md"),
            "art-drift": (
                "riccardopinato/ArtDrift-Infinite-Art-Gallery", "com.riccardopinato.artdrift",
                "11e22a884e25fe8fbb4e73355acc321870ca10f9",
                "docs/PLAY_DATA_SAFETY_SOURCE_DRAFT.md"),
            "annas-diary": (
                "riccardopinato/Agenda-per-Anna", "com.riccardopinato.agenda_per_anna",
                "633a75e077c1091ac45a328a3b04b2d4951531c1",
                "docs/PLAY_STORE_DATA_SAFETY.md"),
            "wonderlog": (
                "riccardopinato/Wonderlog", "com.aistudio.wanderlogmemories.pqrzmx",
                "d84b2685b42935042183cc70937dc981001fdb16",
                "release-kit/DATA_SAFETY_SOURCE_MATRIX.md"),
        }
        original = self.data["apps"][:]
        out = self.root / "portfolio-preview"
        self.assertEqual(self.run_build("--preview", "--out", str(out)).returncode, 0)
        index = (out / "index.html").read_text(encoding="utf-8")
        for slug, (repository, package_id, commit, source) in expected.items():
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
                    app[field] = "not approved"
                    self.assertEqual(self.run_build("--check", modified=True).returncode, 2)
                    app[field] = None
                rendered = (out / f"{slug}.html").read_text(encoding="utf-8")
                self.assertIn(package_id, rendered)
                self.assertIn(f"https://github.com/{repository}/blob/{commit}/{source}", rendered)
                self.assertIn("noindex,nofollow,noarchive", rendered)
                self.assertIn("BOZZA INTERNA", rendered)
                self.assertIn(f'href="{slug}.html"', index)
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
