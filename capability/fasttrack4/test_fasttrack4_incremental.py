#!/usr/bin/env python3
"""Fast Track 4.2 real SQLite/CAS contracts; no network, API or model."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from fasttrack4_engine import LOCALES, canonical, inventory
from fasttrack4_incremental import CacheIntegrityError, ConflictError, FastTrack42


def fixture(number: int) -> dict:
    rid = f"day_{number:05d}"
    return {"id": rid, "status": "RESEARCH_ONLY",
            "approvedForRuntime": False,
            "canonical": {"event": number, "date": "2026-03-20"},
            "sources": [{"ref": f"https://example.org/{number}"}],
            "rights": {"primaryRightsVerified": False},
            "sourceRevision": "verified-fixture-v1",
            "locales": {lang: f"Complete test observance {number} in {lang}."
                        for lang in LOCALES}}


def qa(row, lang):
    return {"status": "PASS", "domainQaCertified": False,
            "localTextLength": len(row["locales"][lang])}


def compile_artifact(row, lang, qa_result):
    return canonical({"source": row["canonical"], "id": row["id"],
                      "language": lang, "value": row["locales"][lang],
                      "qa": qa_result, "publicationAuthorized": False}) + b"\n"


class FastTrack42Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.store = FastTrack42(root / "state.sqlite", root / "cache")
        self.addCleanup(self.store.close)
        self.rows = [fixture(1), fixture(2)]

    def bootstrap(self, queue=True):
        return self.store.bootstrap(self.rows, source_revision="trusted-snapshot-A",
                                    schedule_initial=queue)

    def test_bootstrap_exact_equivalence_with_existing_inventory(self):
        result = self.bootstrap()
        self.assertEqual(result["records"], 2)
        self.assertEqual(self.store.export_inventory(), inventory(self.rows))
        self.assertEqual(self.store.stats()["pending"], {"PENDING": 12})

    def test_localized_event_hashes_exactly_one_and_produces_one_artifact(self):
        self.bootstrap()
        cold = self.store.run_pending(qa=qa, compile_artifact=compile_artifact)
        self.assertEqual((cold["qaComputed"], cold["artifactsComputed"]), (12,12))
        untouched = self.store.artifact("day_00002", "de")
        previous = self.store.artifact("day_00001", "it")
        changed = copy.deepcopy(self.rows)
        changed[0]["locales"]["it"] += " Solo un’aggiunta italiana."
        event = {"op": "locale", "id": "day_00001", "locale": "it",
                 "expectedLocaleSha256": self.store.locale_hash("day_00001", "it"),
                 "value": changed[0]["locales"]["it"]}
        plan = self.store.apply_batch(event_id="batch_2", expected_revision=1,
                                      source_revision="trusted-snapshot-B",
                                      changes=[event])
        self.assertEqual(plan["affected"], [{"id": "day_00001", "locale": "it"}])
        self.assertEqual(plan["localeValuesHashed"], 1)
        self.assertEqual(plan["untouchedLocaleSlots"], 11)
        self.assertEqual(self.store.export_inventory(), inventory(changed))
        self.assertRaises(CacheIntegrityError, self.store.artifact, "day_00001", "it")
        rebuilt = self.store.run_pending(qa=qa, compile_artifact=compile_artifact)
        self.assertEqual((rebuilt["qaComputed"], rebuilt["artifactsComputed"]), (1,1))
        self.assertEqual(self.store.artifact("day_00002", "de"), untouched)
        self.assertNotEqual(self.store.artifact("day_00001", "it"), previous)
        self.assertEqual(self.store.artifact("day_00001", "it"),
                         compile_artifact(changed[0], "it", qa(changed[0], "it")))

    def test_reverted_locale_reuses_both_cached_stage_outputs(self):
        self.bootstrap()
        self.store.run_pending(qa=qa, compile_artifact=compile_artifact)
        first = self.store.artifact("day_00001", "it")
        changed = fixture(1)
        changed["locales"]["it"] += " Nuova modifica."
        self.store.apply_batch(event_id="batch_2", expected_revision=1,
                               source_revision="rev-2",
                               changes=[{"op":"locale","id":"day_00001","locale":"it",
                                         "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
                                         "value":changed["locales"]["it"]}])
        self.store.run_pending(qa=qa, compile_artifact=compile_artifact)
        original_text = fixture(1)["locales"]["it"]
        self.store.apply_batch(event_id="batch_3", expected_revision=2,
                               source_revision="rev-3",
                               changes=[{"op":"locale","id":"day_00001","locale":"it",
                                         "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
                                         "value":original_text}])
        r=self.store.run_pending(qa=qa, compile_artifact=compile_artifact)
        self.assertEqual((r["qaComputed"],r["artifactsComputed"]), (0,0))
        self.assertEqual((r["qaCacheHits"],r["artifactCacheHits"]), (1,1))
        self.assertEqual(self.store.artifact("day_00001","it"), first)

    def test_factual_event_fans_out_all_six(self):
        self.bootstrap(queue=False)
        revised = {"event":1,"date":"2026-04-15"}
        result = self.store.apply_batch(event_id="facts_v2", expected_revision=1,
                                        source_revision="rev2",
                                        changes=[{"op":"facts","id":"day_00001",
                                                  "expectedCanonicalSha256":
                                                      self.store.export_inventory()["items"]["day_00001"]["canonicalSha256"],
                                                  "fields":{"canonical":revised}}])
        self.assertEqual(result["affectedLocales"],6)
        self.assertEqual(result["localeValuesHashed"],0)
        self.assertEqual(self.store.stats()["pending"],{"PENDING":6})
        updated=copy.deepcopy(self.rows)
        updated[0]["canonical"]=revised
        self.assertEqual(self.store.export_inventory(),inventory(updated))

    def test_one_policy_revision_fans_out_and_cache_keys_change(self):
        self.bootstrap()
        self.store.run_pending(qa=qa,compile_artifact=compile_artifact)
        p=self.store.apply_batch(event_id="policy_v2",expected_revision=1,
                                 source_revision="policy-snapshot-v2",
                                 changes=[{"op":"policy","scope":"compiler",
                                           "expectedVersion":"compiler-v1",
                                           "version":"compiler-v2"}])
        self.assertEqual(p["affectedLocales"],12)
        r=self.store.run_pending(qa=qa,compile_artifact=compile_artifact)
        self.assertEqual(r["qaCacheHits"],12)
        self.assertEqual(r["artifactsComputed"],12)

    def test_duplicate_event_is_replay_only_at_exact_head(self):
        self.bootstrap(queue=False)
        ev={"op":"locale","id":"day_00001","locale":"it",
            "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
            "value":"Un altro testo."}
        a=self.store.apply_batch(event_id="once",expected_revision=1,
                                 source_revision="rev2",changes=[ev])
        b=self.store.apply_batch(event_id="once",expected_revision=1,
                                 source_revision="rev2",changes=[ev])
        self.assertEqual((a["revision"],b["revision"]),(2,2))
        self.assertTrue(b["replayed"])
        self.assertEqual(self.store.revision,2)
        with self.assertRaises(ConflictError):
            self.store.apply_batch(event_id="once",expected_revision=1,
                                   source_revision="rev2",changes=[dict(ev,value="changed")])

    def test_wrong_cas_rolls_back_whole_batch(self):
        self.bootstrap(queue=False)
        before=self.store.export_inventory()
        e1={"op":"locale","id":"day_00001","locale":"it",
            "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
            "value":"Una nuova versione italiana."}
        e2={"op":"locale","id":"day_00002","locale":"de",
            "expectedLocaleSha256":"0"*64,
            "value":"German version invalid due to CAS"}
        with self.assertRaises(ConflictError):
            self.store.apply_batch(event_id="bad",expected_revision=1,
                                   source_revision="rev2",changes=[e1,e2])
        self.assertEqual(self.store.revision,1)
        self.assertEqual(self.store.export_inventory(),before)

    def test_delete_is_tombstone_and_never_automatically_published(self):
        self.bootstrap()
        self.store.run_pending(qa=qa,compile_artifact=compile_artifact)
        a=self.store.export_inventory()["items"]["day_00001"]["contentSha256"]
        result=self.store.apply_batch(event_id="removed",expected_revision=1,
                                      source_revision="rev2",
                                      changes=[{"op":"remove","id":"day_00001",
                                                "expectedContentSha256":a}])
        self.assertEqual(result["removedHeld"],["day_00001"])
        self.assertFalse(result["runtimePublished"])
        self.assertEqual(self.store.stats()["activeIds"],1)
        self.assertRaises(CacheIntegrityError,self.store.artifact,"day_00001","en")

    def test_qacheck_hold_does_not_make_artifact(self):
        self.bootstrap(queue=False)
        self.store.apply_batch(event_id="one",expected_revision=1,source_revision="rev2",
                               changes=[{"op":"locale","id":"day_00001","locale":"fr",
                                         "expectedLocaleSha256":self.store.locale_hash("day_00001","fr"),
                                         "value":"Review pending."}])
        r=self.store.run_pending(qa=lambda row,lang:{"status":"HOLD"},
                                 compile_artifact=compile_artifact)
        self.assertEqual(r["compiled"],0)
        self.assertEqual(r["held"],1)
        self.assertEqual(self.store.stats()["pending"],{"HOLD":1})
        r=self.store.run_pending(qa=qa,compile_artifact=compile_artifact)
        self.assertEqual(r["compiled"],0)

    def test_cache_integrity_checked_on_artifact_read(self):
        self.bootstrap()
        self.store.run_pending(qa=qa,compile_artifact=compile_artifact)
        row=self.store.db.execute(
            "SELECT output_sha FROM outputs WHERE id='day_00001' AND lang='it'").fetchone()
        path=self.store._cas_path(row[0])
        path.write_bytes(b"tampered")
        with self.assertRaises(CacheIntegrityError):
            self.store.artifact("day_00001","it")

    def test_bootstrap_duplicate_ids_is_fully_atomic(self):
        with self.assertRaises(ConflictError):
            self.store.bootstrap([fixture(1),fixture(1)],
                                 source_revision="bad")
        self.assertEqual(self.store.revision,0)
        self.assertEqual(self.store.stats()["activeIds"],0)

    def test_source_full_upsert_requires_cas(self):
        self.bootstrap(queue=False)
        changed=copy.deepcopy(self.rows[0])
        changed["locales"]["de"]+=" Änderung."
        with self.assertRaises(ConflictError):
            self.store.apply_batch(event_id="upsert",expected_revision=1,
                                   source_revision="rev2",
                                   changes=[{"op":"upsert","id":"day_00001","record":changed}])
        cas=self.store.export_inventory()["items"]["day_00001"]["contentSha256"]
        result=self.store.apply_batch(event_id="upsert",expected_revision=1,
                                      source_revision="rev2",
                                      changes=[{"op":"upsert","id":"day_00001",
                                                "expectedContentSha256":cas,"record":changed}])
        self.assertEqual(result["affected"],[{"id":"day_00001","locale":"de"}])


    def test_two_locales_same_id_in_one_atomic_batch(self):
        self.bootstrap(queue=False)
        events=[]
        for lang in ("it","fr"):
            events.append({"op":"locale","id":"day_00001","locale":lang,
                           "expectedLocaleSha256":self.store.locale_hash("day_00001",lang),
                           "value":f"New {lang} source text."})
        result=self.store.apply_batch(event_id="two_langs",expected_revision=1,
                                      source_revision="trusted-snapshot-v2",
                                      changes=events)
        self.assertEqual(result["affectedLocales"],2)
        self.assertEqual(result["localeValuesHashed"],2)
        self.assertEqual([(x["id"],x["locale"]) for x in result["affected"]],
                         [("day_00001","fr"),("day_00001","it")])

    def test_conflicting_double_edit_is_atomic_hold(self):
        self.bootstrap(queue=False)
        original=self.store.export_inventory()
        lang="it"
        expected=self.store.locale_hash("day_00001",lang)
        duplicated=[{"op":"locale","id":"day_00001","locale":lang,
                     "expectedLocaleSha256":expected,"value":"First"},
                    {"op":"locale","id":"day_00001","locale":lang,
                     "expectedLocaleSha256":expected,"value":"Second"}]
        with self.assertRaises(ConflictError):
            self.store.apply_batch(event_id="ambiguous",expected_revision=1,
                                   source_revision="untrusted-revision",changes=duplicated)
        self.assertEqual(self.store.revision,1)
        self.assertEqual(self.store.export_inventory(),original)

    def test_authoritative_full_reconciliation_detects_unreported_change(self):
        self.bootstrap(queue=False)
        report=self.store.verify_full(self.rows)
        self.assertEqual(report["verifiedIds"],2)
        hidden=copy.deepcopy(self.rows)
        hidden[0]["locales"]["it"]+=" Silent upstream change."
        with self.assertRaises(CacheIntegrityError):
            self.store.verify_full(hidden)
        self.assertEqual(self.store.revision,1)
        self.assertEqual(self.store.verify_full(self.rows)["verifiedIds"],2)

    def test_reconciled_full_snapshot_after_event_matches_exact_source(self):
        self.bootstrap(queue=False)
        updated=copy.deepcopy(self.rows)
        updated[0]["locales"]["it"]+=" Approved event."
        self.store.apply_batch(event_id="not-silent",expected_revision=1,
                               source_revision="snapshot2",changes=[{
                                   "op":"locale","id":"day_00001","locale":"it",
                                   "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
                                   "value":updated[0]["locales"]["it"]}])
        self.assertEqual(self.store.verify_full(updated)["verifiedLocaleSlots"],12)


    def test_persistent_index_and_partial_compilation_resume_after_reopen(self):
        self.bootstrap()
        partial=self.store.run_pending(qa=qa,compile_artifact=compile_artifact,limit=4)
        self.assertEqual(partial["compiled"],4)
        db_path,cas_path=self.store.database,self.store.cache_dir
        self.store.close()
        with FastTrack42(db_path,cas_path) as reopened:
            self.assertEqual(reopened.stats()["pending"],{"PENDING":8})
            resumed=reopened.run_pending(qa=qa,compile_artifact=compile_artifact,
                                         limit=100)
            self.assertEqual(resumed["compiled"],8)
            self.assertEqual(reopened.stats()["stagedArtifacts"],12)
            self.assertEqual(reopened.export_inventory(),inventory(self.rows))

    def test_new_id_explicit_upsert_rebuilds_all_six(self):
        self.bootstrap(queue=False)
        new_record=fixture(3)
        response=self.store.apply_batch(event_id="new_addition",expected_revision=1,
                                        source_revision="trusted-source-new",
                                        changes=[{"op":"upsert","id":"day_00003",
                                                  "record":new_record}])
        self.assertEqual(response["affectedLocales"],6)
        self.assertEqual(response["localeValuesHashed"],6)
        self.assertEqual(self.store.stats()["activeIds"],3)
        self.assertEqual(self.store.verify_full(self.rows+[new_record])["verifiedIds"],3)

    def test_old_event_replay_cannot_override_newer_head(self):
        self.bootstrap(queue=False)
        a={"op":"locale","id":"day_00001","locale":"it",
           "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
           "value":"Rev2"}
        self.store.apply_batch(event_id="rev2",expected_revision=1,
                               source_revision="source-rev2",changes=[a])
        b={"op":"locale","id":"day_00001","locale":"it",
           "expectedLocaleSha256":self.store.locale_hash("day_00001","it"),
           "value":"Rev3"}
        self.store.apply_batch(event_id="rev3",expected_revision=2,
                               source_revision="source-rev3",changes=[b])
        with self.assertRaises(ConflictError):
            self.store.apply_batch(event_id="rev2",expected_revision=1,
                                   source_revision="source-rev2",changes=[a])
        self.assertEqual(self.store.revision,3)

    def test_1000_record_source_event_avoids_rehashing_other_5999(self):
        large=[fixture(i) for i in range(1000)]
        self.store.bootstrap(large,source_revision="large-trusted-A",schedule_initial=False)
        previous=self.store.export_inventory()
        delta=self.store.apply_batch(event_id="one_of_1000",expected_revision=1,
                                      source_revision="large-trusted-B",
                                      changes=[{"op":"locale","id":"day_00999",
                                                "locale":"pt",
                                                "expectedLocaleSha256":
                                                    previous["items"]["day_00999"]["localeSha256"]["pt"],
                                                "value":"Updated Portuguese content."}])
        self.assertEqual(delta["affectedLocales"],1)
        self.assertEqual(delta["untouchedLocaleSlots"],5999)
        self.assertEqual(delta["localeValuesHashed"],1)
        self.assertEqual(self.store.stats()["pending"],{"PENDING":1})


if __name__=="__main__":
    unittest.main()
