"""Source-only registry tests; no network, publishing, or Console changes."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "play_preflight.py"
spec = importlib.util.spec_from_file_location("play_preflight", MODULE)
pf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pf)

SHA = "a" * 40
MATRIX_FIXTURE = f"""### B.1 — Estensione operativa
| 1 | Example | [sha](https://github.com/riccardopinato/Example/blob/{SHA}/release-kit/manifest.json) | N / N / N / N | draft.md | no claims | NON_VERIFICATO_IN_CONSOLE |
| 2 | Send to PC | Storico sopra (04/12) | S / N / N / ? | draft.md | SOLO LETTURA | NON_VERIFICATO_IN_CONSOLE |
| 3 | Held | [sha](https://github.com/riccardopinato/Held/blob/{SHA}/release-kit/manifest.json) | N / N / N / N | draft.md | OWNER_RELEASE_HOLD; verify | NON_VERIFICATO_IN_CONSOLE |
### B.2
"""


class PlayPreflight(unittest.TestCase):
    def setUp(self):
        self.portfolio = pf.matrix_rows(MATRIX_FIXTURE)
        declarations = {name: {"state": "OWNER_DECISION" if name in pf.OWNER_ONLY else "NOT_VERIFIED",
                               "answer": None, "evidence": []}
                        for name in pf.DECLARATIONS}
        declarations["health"] = {"state": "DRAFT_SOURCE", "answer": "No health features.",
                                  "evidence": [{"path": "app/AndroidManifest.xml", "sha": SHA}]}
        declarations["export_cryptography"] = {"state": "DRAFT_SOURCE", "answer": "Source uses platform cryptography; legal classification unresolved.",
                                               "evidence": [{"path": "app/crypto.kt", "sha": SHA}]}
        self.record = {"repository": "riccardopinato/Example", "package_id": "com.example.app",
                       "source_sha": SHA, "scope": "SOURCE_ONLY",
                       "manifest_path": "app/AndroidManifest.xml", "declarations": declarations}
        self.payload = {"schema_version": 1, "state": pf.STATE,
                        "factory_baseline": SHA, "apps": [self.record]}

    def assertInvalid(self, text):
        self.assertTrue(any(text in e for e in pf.validate(self.payload, self.portfolio)))

    def test_valid_and_report_preserves_unknown_backlog(self):
        self.assertEqual(pf.validate(self.payload, self.portfolio), [])
        before = copy.deepcopy(self.payload)
        report = pf.report(self.payload, self.portfolio)
        self.assertEqual(report, pf.report(self.payload, self.portfolio))
        self.assertEqual(self.payload, before)
        self.assertEqual((report["portfolio_count"], report["record_count"], report["backlog_count"]), (3, 1, 2))
        self.assertIsNone(report["apps"][1]["declaration_states"])
        self.assertIn("OWNER_RELEASE_HOLD", report["apps"][2]["matrix_disposition"])

    def test_duplicate_repo_in_registry_casefold(self):
        clone = copy.deepcopy(self.record)
        clone["repository"] = "RiccardoPinato/example"
        self.payload["apps"].append(clone)
        self.assertInvalid("duplicate repo")

    def test_duplicate_matrix_rows_and_unknown_console_state(self):
        with self.assertRaises(ValueError):
            pf.matrix_rows(MATRIX_FIXTURE.replace("riccardopinato/Held", "riccardopinato/example"))
        with self.assertRaises(ValueError):
            pf.matrix_rows(MATRIX_FIXTURE.replace("NON_VERIFICATO_IN_CONSOLE", "PASS"))

    def test_missing_export_field(self):
        del self.record["declarations"]["export_cryptography"]
        self.assertInvalid("invalid declaration keys")

    def test_no_pass_or_submitted(self):
        self.record["declarations"]["health"]["state"] = "PASS"
        self.payload["state"] = "SUBMITTED"
        self.assertInvalid("invalid declaration state")
        self.assertInvalid("staging-only")

    def test_source_reference_required_for_draft(self):
        self.record["declarations"]["health"]["evidence"][0]["sha"] = "b" * 40
        self.assertInvalid("requires source-SHA evidence")

    def test_invalid_evidence_path_and_sha(self):
        ref = self.record["declarations"]["health"]["evidence"][0]
        for path in ["../other", "https://example.com/doc", "/tmp/file", "a\\b", "a//b", "a/./b"]:
            ref["path"] = path
            self.assertInvalid("invalid evidence reference")
        ref["path"] = "legit/file"
        ref["sha"] = "main"
        self.assertInvalid("invalid evidence reference")

    def test_no_inferred_iarc_or_audience(self):
        self.record["declarations"]["iarc"] = copy.deepcopy(self.record["declarations"]["health"])
        self.assertInvalid("owner decision required")

    def test_unresolved_answer_is_null(self):
        self.record["declarations"]["data_safety"]["answer"] = "No data."
        self.assertInvalid("unresolved answers")

    def test_no_sensitive_values(self):
        self.record["declarations"]["health"]["answer"] = "Private email example@example.org"
        self.assertInvalid("prohibited sensitive value")

    def test_hold_cannot_be_invented_or_lost(self):
        self.record["hold"] = "invented"
        self.assertInvalid("invented hold")
        del self.record["hold"]
        self.record["repository"] = "riccardopinato/Held"
        self.assertInvalid("preserve exact matrix hold")
        self.record["hold"] = "OWNER_RELEASE_HOLD; verify"
        self.assertEqual(pf.validate(self.payload, self.portfolio), [])

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "d.json"
            p.write_text('{"schema_version":1,"schema_version":2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                pf.read_json(p)

    def test_registry_unknown_field_fail_closed(self):
        self.record["private_email"] = "not-allowed"
        self.assertInvalid("unexpected/missing record fields")

    def test_actual_registry_when_available(self):
        if not pf.DEFAULT_MATRIX.exists() or not pf.DEFAULT_REGISTRY.exists():
            self.skipTest("canonical inputs absent in isolated fixture directory")
        matrix = pf.matrix_rows(pf.DEFAULT_MATRIX.read_text(encoding="utf-8"))
        payload = pf.read_json(pf.DEFAULT_REGISTRY)
        self.assertEqual(pf.validate(payload, matrix), [])
        result = pf.report(payload, matrix)
        self.assertEqual(result["record_count"] + result["backlog_count"], len(matrix))
        self.assertEqual(result["state"], pf.STATE)
        self.assertGreater(result["record_count"], 0)

    def test_actual_matrix_scope_when_available(self):
        if not pf.DEFAULT_MATRIX.exists():
            self.skipTest("canonical matrix absent in isolated fixture directory")
        rows = pf.matrix_rows(pf.DEFAULT_MATRIX.read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 25)
        self.assertTrue(rows["riccardopinato/send-to-pc"]["historical_matrix"])
        self.assertIsNotNone(rows["riccardopinato/world-days"]["matrix_hold"])


if __name__ == "__main__":
    unittest.main()
