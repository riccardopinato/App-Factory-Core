"""Structural invariants for the advisory 100-control catalog."""
import json
from collections import Counter
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "store-readiness" / "controls.json"

class StoreReadinessControls(unittest.TestCase):
    def test_catalog_structure_and_unique_ids(self):
        obj = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertEqual(obj["schema_version"], 1)
        self.assertEqual(obj["authority"], "ADVISORY_CHECKLIST_ONLY")
        controls = obj["controls"]
        self.assertEqual(len(controls), 100)
        self.assertEqual(len({c["id"] for c in controls}), 100)
        self.assertEqual(len(obj["groups"]), 10)
        counts = Counter(c["group"] for c in controls)
        self.assertEqual(set(counts.values()), {10})
        self.assertEqual(set(counts), {g["id"] for g in obj["groups"]})
        for item in controls:
            self.assertTrue(item["title"])
            self.assertRegex(item["id"], r"^[A-Z]{3}-\d{2}$")
        mapped = [c["manifest_gate"] for c in controls if "manifest_gate" in c]
        self.assertEqual(len(mapped), 14)
        self.assertEqual(len(set(mapped)), 14)
        self.assertEqual(set(mapped), {
            "privacy_public", "privacy_in_app", "data_safety",
            "permission_disclosures", "support_contact", "signed_release",
            "physical_qa", "store_listing", "store_assets", "play_console",
            "account_deletion", "ads_consent", "billing_verification",
            "fgs_declaration",
        })


    def test_play_2027_controls_are_stable_and_evidence_bound(self):
        obj = json.loads(DATA.read_text(encoding="utf-8"))
        by_id = {c["id"]: c for c in obj["controls"]}
        self.assertIn("P90", by_id["PER-03"]["title"])
        self.assertIn("Android vitals", by_id["PER-03"]["title"])
        self.assertIn("DEX", by_id["PER-08"]["title"])
        self.assertEqual(len(obj["controls"]), 100)
        self.assertEqual(sum("manifest_gate" in c for c in obj["controls"]), 14)

if __name__ == "__main__":
    unittest.main()
