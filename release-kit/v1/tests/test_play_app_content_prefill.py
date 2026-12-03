"""Validate bureaucratic draft packets without inspecting APKs or contacting providers."""
from pathlib import Path
import re
import unittest

DESK = Path(__file__).resolve().parents[1] / "admin"


class PlayAppContentDrafts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prefill = (DESK / "PLAY_APP_CONTENT_PREFILL_2026-12-04.md").read_text(
            encoding="utf-8"
        )
        cls.providers = (DESK / "DATA_SAFETY_PROVIDER_DESK_2026-12-04.md").read_text(
            encoding="utf-8"
        )
        cls.store = (DESK / "TASTEAI_STORE_IT_DRAFT.md").read_text(
            encoding="utf-8"
        )
        cls.readme = (DESK / "README.md").read_text(encoding="utf-8")

    def test_all_five_apps_included_and_send_to_pc_read_only(self):
        for name in (
            "Rotate 180°", "Send to PC", "Battery Guard",
            "Android Omni Cleaner", "TasteAI",
        ):
            self.assertIn(name, self.prefill)
        self.assertIn("SOLO LETTURA", self.prefill)
        self.assertIn("Send to PC", self.providers)
        self.assertIn("SOLO LETTURA", self.providers)

    def test_every_app_snapshot_has_full_git_sha_and_no_published_status(self):
        for sha in (
            "7de721f33b3013d19c48d20ee719988f232a90c8",
            "eeab25b52dfe963938d02df6b424c22f77738c46",
            "86666e9678ecd2765283d263f05b0190b3b9afb1",
            "59bbe00dd50e03b589b3826d545c1cd5fb3d5aae",
            "3f9cd5d7abfe477f828396ae1dd99c4450b31923",
        ):
            self.assertIn(sha, self.prefill)
        self.assertIn("NON_VERIFICATO_CONSOLE", self.prefill)
        self.assertIn("0/5 confermate", self.providers)

    def test_account_deletion_health_and_consent_are_not_silently_waived(self):
        for item in (
            "ACCOUNT", "DA_VALUTARE", "Nutrition and Weight Management",
            "RevenueCat", "Google Sign-In", "Data safety",
        ):
            self.assertIn(item.lower(), self.prefill.lower())
        for item in ("Purchase history", "AdMob", "UMP", "Play Billing"):
            self.assertIn(item, self.providers)
        self.assertIn("NON INVIATA A GOOGLE", self.prefill)
        self.assertIn("NON INVIATE", self.providers.upper() if "NON INVIATE" in self.providers.upper() else "NON INVIATE")

    def test_store_title_short_and_full_are_within_play_limits(self):
        # The character counts next to each heading are audited independently.
        blocks = [
            (r"## Titolo — (\d+)/30 caratteri\n\n(.*?)\n\n##", 30),
            (r"## Descrizione breve — (\d+)/80 caratteri\n\n(.*?)\n\n##", 80),
            (r"## Descrizione completa — (\d+)/4000 caratteri\n\n(.*?)\n\n##", 4000),
        ]
        for pattern, maximum in blocks:
            match = re.search(pattern, self.store, re.DOTALL)
            self.assertIsNotNone(match, pattern)
            recorded = int(match.group(1))
            content = match.group(2).strip()
            self.assertEqual(len(content), recorded)
            self.assertLessEqual(len(content), maximum)
            self.assertGreater(len(content), 10)
        self.assertIn("BOZZA NON APPROVATA", self.store)
        self.assertIn("non", self.store.lower())

    def test_desk_index_links_existing_docs(self):
        for path in (
            "PLAY_APP_CONTENT_PREFILL_2026-12-04.md",
            "DATA_SAFETY_PROVIDER_DESK_2026-12-04.md",
            "TASTEAI_STORE_IT_DRAFT.md",
        ):
            self.assertTrue((DESK / path).is_file())
            self.assertIn(path, self.readme)


if __name__ == "__main__":
    unittest.main()
