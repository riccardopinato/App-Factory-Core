"""Offline regression tests for read-only permission origin mapping."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "attribute_manifest_permissions.py"
spec = importlib.util.spec_from_file_location("attribute_manifest_permissions", TOOL)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AttributionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dump = self.root / "permissions.txt"
        self.dump.write_text(
            "package: com.example\n"
            "uses-permission: name='android.permission.INTERNET'\n"
            "uses-permission: name='android.permission.READ_BASIC_PHONE_STATE'\n",
            encoding="utf-8")
        self.merger = self.root / "manifest-merger-slim-report.txt"
        self.merger.write_text(
            "uses-permission#android.permission.INTERNET\n"
            "ADDED from app/src/main/AndroidManifest.xml:1:1-80\n"
            "uses-permission#android.permission.READ_BASIC_PHONE_STATE\n"
            "ADDED from [com.example:dependency:1.2] AndroidManifest.xml:2:1-80\n"
            "activity#com.example.Main\n"
            "ADDED from should-not-be-attributed\n", encoding="utf-8")

    def test_scoped_report_origins_and_not_data_safety(self):
        report = mod.create_report(self.dump.read_text(), self.merger.read_text(), variant="slim")
        self.assertEqual(report["evidence_level"], "AAPT2_TEXT_ONLY")
        self.assertEqual(report["data_safety_assessment"], "NOT_VERIFIED")
        self.assertEqual(report["permission_entries"][1]["origin_candidates"], [
            {"action": "ADDED", "origin": "[com.example:dependency:1.2] AndroidManifest.xml:2:1-80"}])
        self.assertEqual(report["artifact_verification"], "NOT_VERIFIED_TEXT_ONLY")

    def test_unknown_origin_must_not_infer(self):
        report = mod.create_report(self.dump.read_text(), "manifest#app\nADDED from a-library", variant="slim")
        self.assertTrue(all(x["attribution"] == "UNRESOLVED" for x in report["permission_entries"]))

    def test_text_only_with_missing_report(self):
        result = subprocess.run([sys.executable, str(TOOL), "--permissions-dump", str(self.dump)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        parsed = json.loads(result.stdout)
        self.assertIsNone(parsed["artifact_sha256"])
        self.assertIsNone(parsed["merger_report_sha256"])

    def test_reject_ambiguous_dump(self):
        with self.assertRaises(ValueError):
            mod.permissions_from_aapt2("hello world")

    def test_real_apk_path_uses_external_aapt2_and_hash(self):
        apk = self.root / "fake.apk"
        apk.write_bytes(b"mock apk fixture")
        exe = self.root / "aapt2"
        exe.write_text("#!/bin/sh\necho \"package: com.example\"\n"
                       "echo \"uses-permission: name='android.permission.INTERNET'\"\n")
        exe.chmod(0o755)
        result = subprocess.run([sys.executable, str(TOOL), "--apk", str(apk),
                                 "--aapt2", str(exe), "--merger-report", str(self.merger)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["evidence_level"], "APK_AAPT2_AND_AGP_REPORT")
        self.assertEqual(len(payload["artifact_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
