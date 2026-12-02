"""Contract tests for the three source-pinned, read-only consumer pilots."""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
import tempfile
import unittest

from consumer_pilot import (
    CONSUMERS, _git_blob, _localized_complete, normalize_semantic,
    normalize_art, run_pilot,
)


def semantic_export(app="world_days", translations=None, records=None):
    cfg = CONSUMERS[app]
    src = {"heading": "Annual day", "summary": "Documented history"} if app == "world_days" \
        else {"title": "Original title", "steps": {"1": "Cook for 3 minutes"}}
    trans = translations if translations is not None else {
        k: src for k in cfg["locales"] if k != cfg["sourceLocale"]
    }
    return {
        "schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL",
        "sourceLocale": cfg["sourceLocale"],
        "targetLocales": [k for k in cfg["locales"] if k != cfg["sourceLocale"]],
        "records": records if records is not None else [
            {"id": "test-001", "source": src, "translations": trans,
             "protectedTerms": [], "context": {}, "sourceRefs": []}],
    }


class ConsumerPilotTests(unittest.TestCase):
    def test_pilot_rejects_unpinned_consumer_checkout(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "exact pinned source"):
                run_pilot("world_days", Path(d), require_pinned_source=True)

    def test_world_days_all_structural_locales(self):
        data = normalize_semantic("world_days", semantic_export())
        self.assertEqual(len(data["records"][0]["existingLocales"]), 6)
        self.assertNotIn("hold", data["records"][0])

    def test_cooking_source_and_all_target_locales(self):
        data = normalize_semantic("cooking_anime", semantic_export("cooking_anime"))
        self.assertEqual(set(data["records"][0]["existingLocales"]),
                         set(CONSUMERS["cooking_anime"]["locales"]))

    def test_missing_field_does_not_count_as_complete_locale(self):
        item = semantic_export()
        item["records"][0]["translations"]["fr"] = {"heading": "Jour"}
        got = normalize_semantic("world_days", item)["records"][0]["existingLocales"]
        self.assertNotIn("fr", got)
        self.assertIn("it", got)

    def test_missing_localization_never_uses_source_fallback(self):
        item = semantic_export()
        item["records"][0]["translations"].pop("de")
        got = normalize_semantic("world_days", item)["records"][0]["existingLocales"]
        self.assertNotIn("de", got)

    def test_duplicate_export_is_hard_failure(self):
        item = semantic_export()
        item["records"].append(dict(item["records"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            normalize_semantic("world_days", item)

    def test_conflicting_published_dossiers_are_hold(self):
        item = semantic_export()
        item["sourceWarnings"] = {
            "conflictingDuplicateDossiers": [{"id": "test-001"}]}
        got = normalize_semantic("world_days", item)
        self.assertEqual(got["records"][0]["hold"],
                         "CONFLICTING_PUBLISHED_DOSSIERS_REVIEW")

    def test_schema_source_locale_mismatch_fails_closed(self):
        item = semantic_export()
        item["sourceLocale"] = "it"
        with self.assertRaisesRegex(ValueError, "contract mismatch"):
            normalize_semantic("world_days", item)

    def test_partial_nested_translation_detected(self):
        self.assertFalse(_localized_complete(
            {"steps": {"1": "Cook 3 min", "2": "Serve"}},
            {"steps": {"1": "Cuire 3 min"}}))
        self.assertTrue(_localized_complete(
            {"title": "Sample", "optional": ""},
            {"title": "Campione", "optional": ""}))

    def test_true_offline_qa_and_warm_cache_on_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "tool").mkdir()
            (root / "tool/semantic_qa_adapter.py").write_text(
                "import json\nfrom pathlib import Path\n"
                "def collect(root):\n"
                "    return json.loads((root/'sample.json').read_text())\n",
                encoding="utf-8")
            (root / "sample.json").write_text(json.dumps(semantic_export()),
                                              encoding="utf-8")
            report = run_pilot("world_days", root, batch_size=100, workers=2)
            self.assertEqual(report["QA"]["comparisonCount"], 5)
            self.assertEqual(report["QA"]["warmCachedComparisons"], 5)
            self.assertEqual(report["plan"]["pendingCount"], 0)
            self.assertEqual(report["integration"]["newlyIntegratedByPilot"], 0)

    def test_pinned_art_catalog_and_media_100_source_ids(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sources = ["aic", "cleveland", "met", "nga", "rijks", "smithsonian"]
            catalogs = {"assets/gallery/catalog.json": [],
                        "assets/museums/catalog.json": []}
            artworks = []
            for n in range(100):
                museum = sources[n % 6]
                rel = ("assets/gallery/catalog.json" if museum == "aic"
                       else "assets/museums/catalog.json")
                asset = f"assets/gallery/thumbs/{n}.webp"
                source = {"id": n + 1, "title": f"Work {n}", "artist_title": "A",
                          "date_display": "1888", "museum_source": museum,
                          "artwork_type_title": "Painting", "medium_display": "Oil",
                          "bootstrap_asset": asset, "is_public_domain": True}
                catalogs[rel].append(source)
                file = root / asset
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b"webp")
                artworks.append({"source_key": f"{museum}:{n+1}",
                                 "source_catalog": rel, "source_record": source})
            hashes = {}
            for rel, rows in catalogs.items():
                file = root / rel
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(json.dumps(rows), encoding="utf-8")
                hashes[rel] = _git_blob(file)
            (root / "data/qwen_pilot").mkdir(parents=True)
            pilot = {
                "schema_version": "artdrift.qwen.editorial.pilot.v1",
                "source_catalog_blobs": hashes,
                "locales": list(CONSUMERS["art_drift"]["locales"]),
                "artworks": artworks,
            }
            (root / "data/qwen_pilot/pilot_100.json").write_text(
                json.dumps(pilot), encoding="utf-8")
            data, context = normalize_art(root)
            self.assertEqual(len(data["records"]), 100)
            self.assertEqual(context["museumCount"], 6)
            self.assertEqual(context["missingBundledMedia"], [])
            report = run_pilot("art_drift", root)
            self.assertEqual(report["inventory"]["counts"]["MISSING"], 100)
            self.assertEqual(report["plan"]["batchSizes"], [100])
            self.assertEqual(report["QA"]["mode"], "NOT_PERFORMED")
            (root / "pubspec.yaml").write_text(
                "flutter:\n  assets:\n    - assets/gallery/editorial_approved.json\n",
                encoding="utf-8")
            approved = []
            for item in artworks:
                source = item["source_record"]
                fingerprint = hashlib.sha256(json.dumps(
                    source, ensure_ascii=False, sort_keys=True,
                    separators=(",", ":")).encode("utf-8")).hexdigest()
                approved.append({
                    "sourceKey": item["source_key"], "status": "APPROVED",
                    "sourceFingerprint": fingerprint,
                    "sourceFactChecked": True, "translationReviewed": True,
                    "editorialReviewApproved": True, "reviewMethod": "AI_SOURCE_BOUND",
                    "reviewEvidence": "docs/source-review.md",
                    "locales": {
                        locale: {"short": f"Title {source['title']}",
                                 "detail": f"Attributed to {source['artist_title']}"}
                        for locale in CONSUMERS["art_drift"]["locales"]
                    }
                })
            pack_path = root / "assets/gallery/editorial_approved.json"
            pack_path.write_text(json.dumps({
                "schemaVersion": 1, "reviewMode": "CURATED_AI",
                "records": approved
            }), encoding="utf-8")
            bundled = run_pilot("art_drift", root, batch_size=500)
            self.assertEqual(bundled["context"]["bundledApproved"], 100)
            self.assertEqual(bundled["plan"]["pendingCount"], 0)
            self.assertEqual(
                bundled["inventory"]["counts"]["STRUCTURALLY_COMPLETE_UNVERIFIED"], 100)
            self.assertEqual(bundled["integration"]["newlyIntegratedByPilot"], 0)
            approved[0]["sourceFingerprint"] = "0" * 64
            pack_path.write_text(json.dumps({
                "schemaVersion": 1, "reviewMode": "CURATED_AI",
                "records": approved
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "fingerprint drift"):
                normalize_art(root)
            pack_path.unlink()
            (root / "assets/gallery/catalog.json").write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "drifted"):
                normalize_art(root)


if __name__ == "__main__":
    unittest.main()
