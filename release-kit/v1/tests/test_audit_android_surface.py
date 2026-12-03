"""Tests for Phase 3 source/artifact inventory; no Android SDK or network required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "audit_android_surface.py"


class AndroidInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "release-kit").mkdir()
        (self.root / "app/src/main").mkdir(parents=True)
        (self.root / "app").joinpath("build.gradle.kts").write_text(
            'dependencies { implementation("com.google.android.gms:play-services-ads:25.5.0") }',
            encoding="utf-8")
        (self.root / "release-kit/manifest.json").write_text(json.dumps({
            "app": {"name": "Demo", "repository": "example/demo",
                    "framework": "kotlin", "application_id": "org.example.demo"},
            "capabilities": {"ads": True}
        }), encoding="utf-8")
        (self.root / "app/src/main/AndroidManifest.xml").write_text(
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
            '<uses-permission android:name="android.permission.INTERNET"/>'
            '</manifest>', encoding="utf-8")

    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(TOOL), str(self.root), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_source_only_never_certifies(self):
        result = self.run_tool()
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["evidence_level"], "SOURCE_ONLY")
        self.assertEqual(payload["data_safety_assessment"], "NOT_VERIFIED")
        self.assertIsNone(payload["artifact"])
        self.assertIn("advertising", payload["sdk_review_areas"])
        self.assertEqual(payload["permissions_source"], ["android.permission.INTERNET"])

    def test_require_artifact_fails_closed(self):
        result = self.run_tool("--require-artifact")
        self.assertEqual(result.returncode, 1)
        self.assertIn("NOT VERIFIED", result.stderr)

    def test_artifact_permission_delta_with_fake_aapt2(self):
        artifact = self.root / "release.apk"
        artifact.write_bytes(b"fixture bytes")
        aapt = self.root / "fake-aapt2"
        aapt.write_text(
            "#!/bin/sh\necho \"package: org.example.demo\"\n"
            "echo \"uses-permission: name='android.permission.INTERNET'\"\n"
            "echo \"uses-permission: name='android.permission.ACCESS_NETWORK_STATE'\"\n",
            encoding="utf-8")
        aapt.chmod(0o755)
        result = self.run_tool("--apk", artifact, "--aapt2", aapt, "--require-artifact")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["evidence_level"], "ARTIFACT_PERMISSIONS_EXTRACTED")
        self.assertEqual(payload["artifact"]["permission_additions"],
                         ["android.permission.ACCESS_NETWORK_STATE"])
        self.assertEqual(payload["data_safety_assessment"], "NOT_VERIFIED")

    def test_flutter_dependency_inventory(self):
        (self.root / "release-kit/manifest.json").write_text(json.dumps({
            "app": {"name": "Demo Flutter", "repository": "example/flutter",
                    "framework": "flutter", "application_id": "org.example.flutter"},
            "capabilities": {"ads": False}
        }), encoding="utf-8")
        (self.root / "android/app/src/main").mkdir(parents=True)
        (self.root / "android/app/src/main/AndroidManifest.xml").write_text(
            "<manifest/>", encoding="utf-8")
        (self.root / "pubspec.yaml").write_text(
            "name: example\ndependencies:\n  flutter:\n    sdk: flutter\n"
            "  purchases_flutter: ^10.13.2\n  http: ^1.2.2\n"
            "dev_dependencies:\n  flutter_test:\n    sdk: flutter\n",
            encoding="utf-8")
        result = self.run_tool()
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("purchases_flutter", payload["sdk_direct_declared"])
        self.assertIn("purchases", payload["sdk_review_areas"])
        self.assertEqual(payload["permissions_source"], [])

    def test_missing_manifest_is_explicit_error(self):
        (self.root / "app/src/main/AndroidManifest.xml").unlink()
        result = self.run_tool()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not found", result.stderr)


if __name__ == "__main__":
    unittest.main()
