"""Play 2027 APK/AAB inspector is read-only and never certifies compliance."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "product-quality-2027" / "inspect_artifact.py"
SPEC = importlib.util.spec_from_file_location("inspect_artifact_2027", SCRIPT)
INSPECT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSPECT)


class ArtifactInspectorTests(unittest.TestCase):
    def test_numeric_threshold_triggers_only_above_and_per_category(self):
        self.assertEqual(INSPECT.classify_local_dex_bytes(10_000_000), "LOCAL_ESTIMATE_AT_OR_BELOW")
        self.assertEqual(INSPECT.classify_local_dex_bytes(10_000_001), "LOCAL_ESTIMATE_ABOVE")
        self.assertEqual(INSPECT.classify_local_dex_bytes(10_000_001, kind="game"),
                         "LOCAL_ESTIMATE_AT_OR_BELOW")
        self.assertEqual(INSPECT.classify_local_dex_bytes(50_000_001, kind="game"),
                         "LOCAL_ESTIMATE_ABOVE")
        with self.assertRaises(ValueError):
            INSPECT.classify_local_dex_bytes(-1)

    def test_local_zip_metadata_never_promotes_store_authority(self):
        with tempfile.TemporaryDirectory() as work:
            artifact = Path(work) / "candidate.aab"
            with zipfile.ZipFile(artifact, "w") as archive:
                archive.writestr("base/dex/classes.dex", b"x" * 10)
                archive.writestr("feature/dex/classes2.dex", b"y" * 21)
                archive.writestr("assets/fake.dex", b"z" * 200)
            result = INSPECT.inspect_artifact(artifact)
            self.assertEqual(result["dex_uncompressed_bytes_local"], 31)
            self.assertEqual(len(result["dex_entries"]), 2)
            self.assertEqual(result["compliance_status"], "NOT_VERIFIED")
            self.assertEqual(result["android_vitals_memory_p90"], "NOT_VERIFIED")
            self.assertEqual(result["play_bundle_explorer_dex_and_r8_percentages"],
                             "NOT_VERIFIED")
            self.assertEqual(len(result["artifact_sha256"]), 64)
            self.assertNotIn("PASS", json.dumps(result))

    def test_invalid_archive_or_no_dex_fails_closed(self):
        with tempfile.TemporaryDirectory() as work:
            invalid = Path(work) / "bad.aab"
            invalid.write_bytes(b"not an archive")
            with self.assertRaises(ValueError):
                INSPECT.inspect_artifact(invalid)
            empty = Path(work) / "empty.apk"
            with zipfile.ZipFile(empty, "w") as archive:
                archive.writestr("assets/anything.txt", b"hello")
            with self.assertRaises(ValueError):
                INSPECT.inspect_artifact(empty)
            with self.assertRaises(ValueError):
                INSPECT.inspect_artifact(Path(work) / "not_here.aab")


if __name__ == "__main__":
    unittest.main()
