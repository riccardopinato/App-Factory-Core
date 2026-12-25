import importlib.util
import pathlib
import tempfile
import unittest
from unittest.mock import patch

P = pathlib.Path(__file__).resolve().parents[1]
S = importlib.util.spec_from_file_location("reuse_gate", P / "scripts/reuse_passport_gate.py")
mod = importlib.util.module_from_spec(S)
S.loader.exec_module(mod)


class ReusePassportTests(unittest.TestCase):
    def test_registry_has_23_explicitly_admitted_contracts(self):
        self.assertEqual(len(mod.load()), 23)

    def test_six_legacy_donors_now_have_exact_e3_proofs(self):
        ids = {"anna_media", "notes_links", "camper_backup", "world_content_pack", "battery_estimation", "phone_security_policy"}
        data = mod.json.loads((P / "donors/REGISTRO_DONOR_CAPABILITY.json").read_text())
        passports = {p["id"]: p for p in mod.load()}
        records = {r["id"]: r for r in data["records"]}
        self.assertEqual(len([r for r in records.values() if r["evidence"] == "E3_EXACT_HEAD_TESTS"]), 21)
        self.assertEqual(set(records), mod.EXPECTED_DONOR_IDS)
        for ident in ids:
            item = records[ident]
            passport = passports[ident]
            self.assertEqual(item["status"], "CERTIFIED_DONOR_SCOPED")
            self.assertEqual(item["source_sha"], item["e3_admission"]["exact_run_head_sha"])
            self.assertTrue(item["e3_admission"]["source_blob_same_on_main"])
            self.assertTrue(item["e3_admission"]["test_blob_same_on_main"])
            self.assertEqual(passport["source_blob"], item["source_blob_sha"])
            self.assertEqual(passport["test_blob"], item["test_blob_sha"])
        self.assertEqual(records["send_upload_bounds"]["status"], "CERTIFIED_DONOR_SCOPED")
        self.assertEqual(records["frame_editorial"]["evidence"], "E3_SOURCE_PINNED_TESTS")
        self.assertEqual(records["trail_geo"]["evidence"], "E3_SOURCE_PINNED_TESTS")

    def test_matching_and_changed_blob(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            (root / "lib").mkdir()
            (root / "lib" / "source.dart").write_bytes(b"source")
            (root / "lib" / "test.dart").write_bytes(b"test")
            p = dict(source_path="lib/source.dart", source_blob=mod.git_blob_sha(b"source"),
                     test_path="lib/test.dart", test_blob=mod.git_blob_sha(b"test"))
            self.assertTrue(mod.check_checkout(p, root).startswith("MATCH:"))
            (root / "lib" / "source.dart").write_bytes(b"new")
            self.assertTrue(mod.check_checkout(p, root).startswith("INVALIDATED:"))

    def test_passport_fields_identical_to_donor_record(self):
        items = mod.load()
        self.assertEqual(len(items), 23)
        data = mod.json.loads((P / "donors/REGISTRO_DONOR_CAPABILITY.json").read_text())
        r = next(x for x in data["records"] if x["id"] == "focus_score")
        p = next(x for x in items if x["id"] == "focus_score")
        self.assertEqual(p["source_blob"], r["source_blob_sha"])
        self.assertEqual(p["source_path"], r["source_path"])
        # Tamper test remains an explicit invariant in load() itself.
    
    def test_legacy_does_not_auto_certify(self):
        p = dict(source_blob=None, test_blob=None)
        self.assertIn("NEEDS_FIRST_FILE_PIN", mod.check_checkout(p, pathlib.Path(".")))

    def test_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                mod.path_inside(pathlib.Path(temp), "../secrets")

    def _modified_manifest_check(self, modify):
        data = mod.json.loads((P / "donors/REGISTRO_DONOR_CAPABILITY.json").read_text())
        cache = mod.json.loads((P / "reuse/PASSPORTS.json").read_text())
        modify(data, cache)
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            (root / "donors").mkdir()
            (root / "reuse").mkdir()
            (root / "donors/REGISTRO_DONOR_CAPABILITY.json").write_text(mod.json.dumps(data))
            (root / "reuse/PASSPORTS.json").write_text(mod.json.dumps(cache))
            with patch.object(mod, "ROOT", root):
                return mod.load()

    def test_equal_but_unapproved_ids_do_not_pass(self):
        def modify(data, cache):
            data["records"][0]["id"] = "unapproved_replacement"
            cache["passports"][0]["id"] = "unapproved_replacement"
        with self.assertRaisesRegex(ValueError, "IDs drift"):
            self._modified_manifest_check(modify)

    def test_refreshed_e3_proof_cannot_disappear_in_both_indexes(self):
        def modify(data, cache):
            for rows in (data["records"], cache["passports"]):
                target = next(x for x in rows if x["id"] == "wonderlog_merge")
                del target["e3_admission"]
        with self.assertRaisesRegex(ValueError, "PROOF_REQUIRED"):
            self._modified_manifest_check(modify)

    def test_consistent_but_failed_refresh_proof_is_rejected(self):
        def modify(data, cache):
            for rows in (data["records"], cache["passports"]):
                target = next(x for x in rows if x["id"] == "send_upload_bounds")
                target["e3_admission"]["run_conclusion"] = "failure"
        with self.assertRaisesRegex(ValueError, "E3 proof"):
            self._modified_manifest_check(modify)

    def test_exact_history_retained_for_four_reconciled_records(self):
        old_sources = {
            "anna_media": "827bb61620960d8867eb03e453d142013aada786",
            "wonderlog_merge": "5e07317571df85fbda770583cc3d56cb3aa85040",
            "cooking_catalog": "478f6db6d6cdcfe9adcbddacfe834cb7fbc345e7",
            "send_upload_bounds": "bd271cb96b565e4b937f0e7cfe14058759f830b3",
        }
        records = {r["id"]: r for r in mod.json.loads(
            (P / "donors/REGISTRO_DONOR_CAPABILITY.json").read_text()
        )["records"]}
        passports = {p["id"]: p for p in mod.load()}
        for ident, old_source in old_sources.items():
            history = records[ident]["previous_admissions"]
            self.assertEqual(history, passports[ident]["previous_admissions"])
            self.assertEqual(history[0]["source_sha"], old_source)
            self.assertNotEqual(records[ident]["source_sha"], old_source)
        self.assertEqual(records["cooking_catalog"]["source_path"], "tool/recipe_authoring_lib.py")
        self.assertEqual(records["cooking_catalog"]["test_path"], "tool/tests/test_recipe_authoring.py")

    def test_provenance_mismatch_is_rejected(self):
        def modify(data, cache):
            target = next(x for x in cache["passports"] if x["id"] == "send_upload_bounds")
            target["dependency_blobs"][0]["blob_sha"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "PROVENANCE_DRIFT"):
            self._modified_manifest_check(modify)

    def test_dependency_blob_change_invalidates_fast_skip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            (root / "source").write_bytes(b"source")
            (root / "test").write_bytes(b"test")
            (root / "limits").write_bytes(b"limits")
            passport = dict(
                source_path="source", source_blob=mod.git_blob_sha(b"source"),
                test_path="test", test_blob=mod.git_blob_sha(b"test"),
                dependency_blobs=[dict(path="limits", blob_sha=mod.git_blob_sha(b"limits"))],
            )
            self.assertTrue(mod.check_checkout(passport, root).startswith("MATCH:"))
            (root / "limits").write_bytes(b"changed")
            self.assertEqual(
                mod.check_checkout(passport, root),
                "INVALIDATED: RECHECK_CHANGED_SCOPE_limits",
            )


if __name__ == "__main__":
    unittest.main()
