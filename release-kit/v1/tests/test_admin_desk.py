"""Fail-closed checks for the Play Console administrative draft only.

The desk intentionally does not collect personal identity details, submit legal
declarations, publish a privacy policy, access Play Console or run devices.
"""
import json
from pathlib import Path
import unittest

DESK = Path(__file__).resolve().parents[1] / "admin"


class PlayAdminDeskSafety(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DESK / "ACCOUNT_OWNER_INTAKE.template.json").read_text(
            encoding="utf-8"
        ))
        self.readme = (DESK / "README.md").read_text(encoding="utf-8")
        self.matrix = (DESK / "PLAY_CONSOLE_ADMIN_MATRIX_2026-12-04.md").read_text(
            encoding="utf-8"
        )

    def test_publisher_template_has_no_assumed_legal_classification(self):
        self.assertEqual(self.data["document_status"], "UNFILLED_TEMPLATE_DO_NOT_SUBMIT")
        self.assertIsNone(self.data["account"]["account_type"])
        self.assertIsNone(self.data["eea_uk_trader"]["classification"])
        self.assertIsNone(self.data["commercial"]["sale_of_paid_apps_planned"])
        self.assertIsNone(self.data["commercial"]["in_app_purchases_planned"])
        self.assertIsNone(self.data["market_and_content"]["account_created_after_2023_11_13"]
                          if "account_created_after_2023_11_13" in self.data["market_and_content"]
                          else self.data["account"]["account_created_after_2023_11_13"])

    def test_play_and_payment_states_are_never_preverified(self):
        self.assertEqual(self.data["account"]["identity_verification_status"],
                         "NOT_VERIFIED")
        self.assertEqual(self.data["eea_uk_trader"]["declaration_in_play_console"],
                         "NOT_VERIFIED")
        self.assertEqual(self.data["commercial"]["payment_profile_verified"],
                         "NOT_VERIFIED")
        self.assertEqual(self.data["commercial"]["payout_owner_identity_verified"],
                         "NOT_VERIFIED")
        self.assertIsNone(self.data["account"]["verified_console_evidence_ref"])
        self.assertIsNone(self.data["eea_uk_trader"]["evidence_ref"])

    def test_no_sensitive_values_shipped_in_public_template(self):
        payload = json.dumps(self.data, ensure_ascii=False)
        self.assertNotIn("@gmail.com", payload)
        self.assertNotIn("ca-app-pub-", payload)
        self.assertNotIn("BEGIN PRIVATE KEY", payload)
        self.assertTrue(self.data["security"]["no_personal_or_financial_documents_in_repository"])

    def test_portfolio_coverage_and_no_send_to_pc_edits(self):
        for app in ("Rotate 180", "Send to PC", "Battery Guard",
                    "Android Omni Cleaner", "TasteAI"):
            self.assertIn(app, self.matrix)
        self.assertIn("SOLO LETTURA", self.matrix)
        self.assertIn("ZERO dichiarazioni Play Console inviate", self.matrix)
        self.assertIn("NON", self.readme)
        self.assertIn("non", self.readme.lower())

    def _operating_rows(self):
        scope = self.matrix.split("### B.1 — Estensione operativa", 1)[1]
        scope = scope.split("### B.2", 1)[0]
        return [list(map(str.strip, line.strip("|").split("|")))
                for line in scope.splitlines()
                if line.startswith("| ") and line.split("|")[1].strip().isdigit()]

    def test_extended_operating_matrix_has_25_unique_unverified_apps(self):
        rows = self._operating_rows()
        self.assertEqual([int(row[0]) for row in rows], list(range(1, 26)))
        self.assertEqual(len({row[1] for row in rows}), 25)
        self.assertTrue(all(len(row) == 7 for row in rows))
        self.assertTrue(all(row[-1] == "NON_VERIFICATO_IN_CONSOLE" for row in rows))
        pinned = [row for row in rows if "/blob/" in row[2]]
        self.assertEqual(len(pinned), 24)
        for row in pinned:
            self.assertRegex(row[2], r"/blob/[0-9a-f]{40}/release-kit/manifest\.json")
            self.assertRegex(row[3], r"^[SN?] / [SN?] / [SN?] / [SN?]$")

    def test_candidate_historical_and_held_rows_remain_distinct(self):
        rows = {row[1]: row for row in self._operating_rows()}
        self.assertIn("pull/34", rows["CamperBoss"][2])
        self.assertIn("non su main", rows["CamperBoss"][2])
        self.assertIn("Storico", rows["Send to PC"][2])
        self.assertIn("SOLO LETTURA", rows["Send to PC"][5])
        for app, hold in (("GalleryDrift", "NO-GO"), ("Cooking Anime", "HOLD"),
                          ("Art Drift", "NO-GO #31"),
                          ("World Days", "OWNER_RELEASE_HOLD"),
                          ("Phone Guard", "Differita")):
            self.assertIn(hold, rows[app][5])

    def test_owner_handoff_preserves_qa_and_play_boundary(self):
        for phrase in ("upload key e Play App Signing",
                       "non è un AAB commerciale",
                       "12 tester opt-in per 14 giorni continui",
                       "inspect_artifact.py", "audit_android_surface.py"):
            self.assertIn(phrase, self.matrix)

    def test_deadline_and_authoritative_policy_sources_are_registered(self):
        self.assertEqual(self.data["eea_uk_trader"]["due_date"], "2027-02-01")
        for source in ("answer/17594752", "answer/9859455", "answer/10787469",
                       "answer/13849271", "answer/14738291",
                       "answer/13327111"):
            self.assertIn(source, self.readme)
        self.assertIn("release-kit/legal-portal/", self.readme)


if __name__ == "__main__":
    unittest.main()
