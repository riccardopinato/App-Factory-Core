#!/usr/bin/env python3
"""Read-only pilot adapter contracts: source identity, 6 languages, no publication."""
import copy
from pathlib import Path
import tempfile
import unittest

from fasttrack4_engine import LOCALES, inventory, plan
from fasttrack43_real_source_pilot import (
    ART_COUNT, DAYS_COUNT, normalized_art_walters,
    normalized_world_days, from_real_sources,
)

ART_COMMIT="1c5d178992db99df59715461cae994cdd30b15df"
DAYS_COMMIT="0f343468d99d5f37f8741d9ee839d82189922769"


def art_raw():
    return {"schemaVersion":1,"reviewMode":"CURATED_AI",
            "records":[{
                "sourceKey":f"walters:{10000+i}",
                "sourceFingerprint":f"{i+1:064x}",
                "sourceFacts":{"title":f"Original artwork {i}","museum":"Walters"},
                "status":"APPROVED",
                "locales":{lang:{"short":f"Artwork {i} {lang}",
                                 "detail":f"Detailed source note {i} {lang}"}
                           for lang in LOCALES}
            } for i in range(ART_COUNT)]}


def days_raw():
    return {"schemaVersion":1,"batchId":"source-cohort-41",
            "publicationAuthorized":False,
            "records":[{
                "id":f"source-observance-{i}",
                "sourceUrl":f"https://example.org/source/{i}",
                "primaryOriginatorHost":"example.org",
                "canonicalTitleEn":f"Authoritative Source Day {i}",
                "recurrenceRules":[{"kind":"FIXED_DATE","month":4,"day":10}],
                "publicationAuthorized":False,
                "localizedTitles":{lang:f"Day {i} {lang}" for lang in LOCALES},
                "editorialDrafts":{lang:f"Source-grounded explanation {i} in {lang}."
                                   for lang in LOCALES},
            } for i in range(DAYS_COUNT)]}


class PilotSourceTests(unittest.TestCase):
    def test_exact_domain_record_counts_and_languages(self):
        rows=normalized_art_walters(art_raw(),source_commit=ART_COMMIT)
        days=normalized_world_days(days_raw(),source_commit=DAYS_COMMIT)
        self.assertEqual(len(rows),100)
        self.assertEqual(len(days),41)
        self.assertEqual(inventory(rows+days)["valid"],141)
        self.assertEqual(inventory(rows+days)["heldCount"],0)
        self.assertEqual(len((rows+days))*len(LOCALES),846)

    def test_original_external_approval_not_carried_into_core(self):
        row=normalized_art_walters(art_raw(),source_commit=ART_COMMIT)[0]
        self.assertEqual(row["status"],"RESEARCH_ONLY")
        self.assertFalse(row["approvedForRuntime"])
        self.assertEqual(row["canonical"]["originalEditorialStatus"],"APPROVED")
        self.assertFalse(row["rights"]["imageRightsCertifiedByCore"])

    def test_source_data_never_mutated_by_normalization(self):
        source=art_raw()
        before=copy.deepcopy(source)
        normalized_art_walters(source,source_commit=ART_COMMIT)
        self.assertEqual(source,before)
        source_days=days_raw()
        before=copy.deepcopy(source_days)
        normalized_world_days(source_days,source_commit=DAYS_COMMIT)
        self.assertEqual(source_days,before)

    def test_exact_one_art_language_changed_not_all_six(self):
        original=normalized_art_walters(art_raw(),source_commit=ART_COMMIT)
        changed=copy.deepcopy(original)
        changed[0]["locales"]["it"]["short"]+=" localized edit"
        delta=plan(inventory(original),inventory(changed))
        self.assertEqual(len(delta["affected"]),1)
        self.assertEqual(delta["affected"][0]["locale"],"it")
        self.assertEqual(delta["reused"],599)

    def test_factual_source_change_fans_out_all_six(self):
        original=normalized_world_days(days_raw(),source_commit=DAYS_COMMIT)
        changed=copy.deepcopy(original)
        changed[0]["canonical"]["recurrenceRules"][0]["day"]=11
        delta=plan(inventory(original),inventory(changed))
        self.assertEqual(len(delta["affected"]),6)
        self.assertEqual(delta["reused"],240)

    def test_invalid_fingerprint_or_missing_lang_is_hold(self):
        bad=art_raw()
        bad["records"][0]["sourceFingerprint"]="unverified"
        with self.assertRaises(ValueError):
            normalized_art_walters(bad,source_commit=ART_COMMIT)
        incomplete=days_raw()
        incomplete["records"][0]["editorialDrafts"].pop("it")
        with self.assertRaises(ValueError):
            normalized_world_days(incomplete,source_commit=DAYS_COMMIT)

    def test_non_pinned_input_commit_fails_closed(self):
        with self.assertRaises(ValueError):
            normalized_art_walters(art_raw(),source_commit="main")
        with self.assertRaises(ValueError):
            normalized_world_days(days_raw(),source_commit="latest")

    def test_changed_source_counts_require_review(self):
        source=art_raw()
        source["records"].pop()
        with self.assertRaises(ValueError):
            normalized_art_walters(source,source_commit=ART_COMMIT)
        days=days_raw()
        days["records"].pop()
        with self.assertRaises(ValueError):
            normalized_world_days(days,source_commit=DAYS_COMMIT)


if __name__=="__main__":
    unittest.main()
