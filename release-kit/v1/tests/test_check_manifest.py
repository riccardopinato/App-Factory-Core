"""Focused release manifest tests. No network, Android runner or credentials."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[1] / "check_manifest.py"
BASE = (
    "privacy_public", "privacy_in_app", "data_safety", "permission_disclosures",
    "support_contact", "signed_release", "physical_qa", "store_listing",
    "store_assets", "play_console",
)
CONDITIONAL = ("account_deletion", "ads_consent", "billing_verification", "fgs_declaration")


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "release-kit").mkdir()
        (self.root / "docs").mkdir()
        for name in ("privacy.md", "data.md", "checklist.md", "listing.md"):
            (self.root / "docs" / name).write_text("test", encoding="utf-8")
        self.manifest = self.root / "release-kit" / "manifest.json"
        self.data = {
            "release_kit_version": 1,
            "app": {"name": "Demo", "repository": "example/demo", "platform": "android",
                    "framework": "kotlin", "application_id": "com.example.demo"},
            "capabilities": {"accounts": False, "ads": False, "in_app_purchases": False,
                             "cloud_sync": False, "foreground_service": False,
                             "sensitive_permissions": False},
            "links": {"privacy_policy": "https://example.org/privacy",
                      "support": "https://example.org/support", "account_deletion": None},
            "documents": {"privacy_in_app": "docs/privacy.md",
                          "data_inventory": "docs/data.md",
                          "release_checklist": "docs/checklist.md",
                          "store_listing": "docs/listing.md"},
            "gates": {key: {"status": "NOT_VERIFIED", "evidence": []} for key in BASE}
        }
        self.data["gates"].update({key: {"status": "NOT_APPLICABLE", "evidence": []}
                                   for key in CONDITIONAL})

    def run_check(self, *options):
        self.manifest.write_text(json.dumps(self.data), encoding="utf-8")
        return subprocess.run([sys.executable, str(CHECKER), str(self.manifest), *options],
                              capture_output=True, text=True, check=False)

    def test_incomplete_manifest_is_structurally_valid_not_certified(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("NOT READY", result.stdout)

    def test_ready_flag_fails_closed(self):
        result = self.run_check("--require-ready")
        self.assertEqual(result.returncode, 1)
        self.assertIn("NOT READY", result.stdout)

    def test_missing_gate_rejected(self):
        del self.data["gates"]["data_safety"]
        self.assertEqual(self.run_check().returncode, 2)

    def test_fraudulent_pass_without_evidence_rejected(self):
        self.data["gates"]["signed_release"]["status"] = "PASS"
        self.assertIn("requires evidence", self.run_check().stderr)

    def test_conditional_account_gate_cannot_be_skipped(self):
        self.data["capabilities"]["accounts"] = True
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("account_deletion", result.stderr)

    def test_inapplicable_gate_cannot_claim_pass(self):
        self.data["gates"]["ads_consent"] = {"status": "PASS", "evidence": ["https://example.org/proof"]}
        self.assertEqual(self.run_check().returncode, 2)

    def test_missing_document_rejected(self):
        self.data["documents"]["data_inventory"] = "docs/nonexistent.md"
        self.assertEqual(self.run_check().returncode, 2)

    def test_missing_nullable_account_deletion_key_rejected(self):
        del self.data["links"]["account_deletion"]
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("account_deletion must exist", result.stderr)

    def test_missing_evidence_in_inapplicable_gate_rejected(self):
        del self.data["gates"]["ads_consent"]["evidence"]
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("evidence required", result.stderr)

    def test_unknown_top_level_property_rejected(self):
        self.data["surprise"] = True
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unexpected manifest field", result.stderr)

    def test_unknown_nested_property_rejected(self):
        self.data["app"]["unreviewed"] = True
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unexpected app field", result.stderr)

    def test_array_gate_status_is_invalid_not_pending(self):
        self.data["gates"]["signed_release"]["status"] = ["PASS"]
        result = self.run_check("--require-ready")
        self.assertEqual(result.returncode, 2)
        self.assertIn("status invalid", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_array_framework_is_invalid_not_exception(self):
        self.data["app"]["framework"] = ["kotlin"]
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("app.framework", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_boolean_contract_version_rejected(self):
        self.data["release_kit_version"] = True
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("release_kit_version", result.stderr)

    def test_short_application_id_rejected(self):
        self.data["app"]["application_id"] = "x"
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("at least 3 characters", result.stderr)

    def test_malformed_https_url_rejected_not_crash(self):
        self.data["links"]["support"] = "https://["
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("HTTPS", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_explicit_missing_links_are_pending_not_fake(self):
        self.data["links"]["privacy_policy"] = None
        self.data["links"]["support"] = None
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("NOT READY", result.stdout)
        self.assertEqual(self.run_check("--require-ready").returncode, 1)

    def test_explicit_null_documents_pending(self):
        self.data["documents"]["privacy_in_app"] = None
        self.data["documents"]["store_listing"] = None
        self.assertEqual(self.run_check().returncode, 0)

    def test_pass_requires_privacy_url(self):
        self.data["links"]["privacy_policy"] = None
        self.data["gates"]["privacy_public"] = {
            "status": "PASS", "evidence": ["case-123"]
        }
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires links.privacy_policy", result.stderr)

    def test_pass_requires_in_app_source(self):
        self.data["documents"]["privacy_in_app"] = None
        self.data["gates"]["privacy_in_app"] = {
            "status": "PASS", "evidence": ["case-123"]
        }
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires documents.privacy_in_app", result.stderr)

    def test_conditional_account_deletion_missing_is_pending(self):
        self.data["capabilities"]["accounts"] = True
        self.data["links"]["account_deletion"] = None
        self.data["gates"]["account_deletion"]["status"] = "NOT_VERIFIED"
        result = self.run_check()
        self.assertEqual(result.returncode, 0)
        self.assertIn("account_deletion=NOT_VERIFIED", result.stdout)

    def test_missing_link_key_still_invalid(self):
        del self.data["links"]["support"]
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn("links.support must exist", result.stderr)


if __name__ == "__main__":
    unittest.main()
