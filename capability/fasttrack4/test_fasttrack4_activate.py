#!/usr/bin/env python3
"""Fast Track 4.3 activation: source diffs, end-to-end actual stages, restart."""
import copy
from pathlib import Path
import tempfile
import threading
import unittest

from fasttrack4_activate import activate, choose_workers, derive_events
from fasttrack4_engine import LOCALES
from fasttrack4_incremental import FastTrack42, ConflictError
from test_fasttrack4_incremental import fixture, qa, compile_artifact


class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.rows=[fixture(i) for i in range(1,31)]
        self.first="trusted-commit-v1"

    def run_it(self, rows=None, *, source=None, **options):
        return activate(self.root/"working", rows or self.rows,
                        source_revision=source or self.first,
                        qa=qa,compile_artifact=compile_artifact,
                        qa_version="test-qa-v1",compiler_version="test-compiler-v1",
                        **options)

    def test_single_command_truly_compiles_all_source_language_slots(self):
        result=self.run_it(workers=4)
        self.assertEqual(result["sourceMode"],"BOOTSTRAP_COMPLETE_SOURCE")
        self.assertEqual(result["localeSlots"],180)
        self.assertEqual(result["stage"]["compiled"],180)
        self.assertEqual(result["stagedArtifacts"],180)
        self.assertEqual(result["pendingAfter"],0)
        self.assertTrue(result["allTasksTerminal"])
        self.assertFalse(result["runtimePublished"])
        self.assertFalse(result["modelInferencePerformed"])
        self.assertTrue(result["sourceReconciliationPassed"])
        with FastTrack42(self.root/"working/index.sqlite3",self.root/"working/cas") as store:
            self.assertEqual(store.artifact("day_00001","it"),
                             compile_artifact(self.rows[0],"it",qa(self.rows[0],"it")))

    def test_later_run_is_real_noop_not_6000_fake_cache_hits(self):
        first=self.run_it(workers=4)
        second=self.run_it(workers=4)
        self.assertEqual(second["sourceEvents"],0)
        self.assertEqual(second["changedLocaleSlots"],0)
        self.assertEqual(second["unchangedSourceSlots"],180)
        self.assertEqual(second["stage"]["compiled"],0)
        self.assertEqual(second["stageCacheHitsActual"],0)
        self.assertEqual(second["indexRevision"],first["indexRevision"])

    def test_one_locale_only_recompiled_and_verified(self):
        self.run_it()
        rows=copy.deepcopy(self.rows)
        rows[1]["locales"]["fr"]+=" French spelling correction."
        report=self.run_it(rows,source="trusted-commit-v2",workers="auto")
        self.assertEqual(report["sourceEvents"],1)
        self.assertEqual(report["changedLocaleSlots"],1)
        self.assertEqual(report["unchangedSourceSlots"],179)
        self.assertEqual(report["stage"]["compiled"],1)
        self.assertEqual(report["stage"]["qaComputed"],1)
        self.assertEqual(report["stage"]["artifactsComputed"],1)
        self.assertEqual(report["effectiveWorkers"],1)

    def test_multiple_locales_same_record_changed_atomic(self):
        self.run_it(workers=2)
        revised=copy.deepcopy(self.rows)
        revised[0]["locales"]["en"]+=" Modified English."
        revised[0]["locales"]["it"]+=" Modified Italian."
        result=self.run_it(revised,source="trusted-commit-v2",workers=2)
        self.assertEqual(result["changedLocaleSlots"],2)
        self.assertEqual(result["sourceEvents"],2)
        self.assertEqual(result["stage"]["compiled"],2)

    def test_factual_correction_invalidates_six(self):
        self.run_it()
        revised=copy.deepcopy(self.rows)
        revised[0]["canonical"]["date"]="2026-03-21"
        report=self.run_it(revised,source="trusted-commit-v2")
        self.assertEqual(report["changedLocaleSlots"],6)
        self.assertEqual(report["stage"]["compiled"],6)

    def test_delete_held_and_new_id_built(self):
        self.run_it()
        revised=copy.deepcopy(self.rows[1:])+[fixture(31)]
        report=self.run_it(revised,source="trusted-commit-v2")
        self.assertEqual(report["removedHeld"],["day_00001"])
        self.assertEqual(report["changedLocaleSlots"],6)
        self.assertEqual(report["stage"]["compiled"],6)
        self.assertEqual(report["activeRecords"],30)

    def test_partial_run_is_resumed_after_restart_without_duplicates(self):
        partial=self.run_it(workers=4,batch_size=40,max_batches=2)
        self.assertEqual(partial["stage"]["compiled"],80)
        self.assertEqual(partial["pendingAfter"],100)
        self.assertFalse(partial["allTasksTerminal"])
        remaining=self.run_it(workers=4,batch_size=40)
        self.assertEqual(remaining["stage"]["compiled"],100)
        self.assertEqual(remaining["stagedArtifacts"],180)
        self.assertTrue(remaining["allTasksTerminal"])
        self.assertEqual(remaining["sourceEvents"],0)
        self.assertEqual(self.run_it()["stage"]["compiled"],0)

    def test_identical_source_new_revision_is_explicit_noop(self):
        self.run_it()
        fresh=self.run_it(source="trusted-commit-v2")
        self.assertEqual(fresh["stage"]["compiled"],0)
        self.assertEqual(fresh["changedLocaleSlots"],0)
        self.assertEqual(fresh["sourceEvents"],1)
        self.assertEqual(self.run_it(source="trusted-commit-v2")["sourceEvents"],0)

    def test_change_with_reused_source_revision_fails_closed(self):
        self.run_it()
        rows=copy.deepcopy(self.rows)
        rows[0]["locales"]["it"]+=" Unreported new source bytes."
        with self.assertRaises(ConflictError):
            self.run_it(rows)
        self.assertEqual(self.run_it()["stage"]["compiled"],0)

    def test_untracked_metadata_never_ignored(self):
        self.run_it()
        rows=copy.deepcopy(self.rows)
        rows[0]["untrackedAuxMetadata"]={"mustBeDetected":True}
        with self.assertRaises(ConflictError):
            self.run_it(rows,source="trusted-commit-v2")

    def test_bad_source_snapshot_rejected_before_mutating_current_index(self):
        self.run_it()
        dup=self.rows+[copy.deepcopy(self.rows[0])]
        with self.assertRaises(ConflictError):
            self.run_it(dup,source="bad-commit")
        self.assertEqual(self.run_it()["stage"]["compiled"],0)

    def test_policy_changes_without_misrepresenting_source_revision(self):
        base=self.run_it()
        changed=activate(self.root/"working",self.rows,
                         source_revision=self.first,qa=qa,
                         compile_artifact=compile_artifact,
                         qa_version="test-qa-v2",compiler_version="test-compiler-v1",
                         workers=4)
        self.assertTrue(changed["policyUpdated"])
        self.assertEqual(changed["policyInvalidatedLocales"],180)
        self.assertEqual(changed["stage"]["compiled"],180)
        self.assertEqual(changed["sourceEvents"],0)
        self.assertEqual(changed["sourceRevision"],self.first)
        self.assertEqual(changed["indexRevision"],base["indexRevision"]+1)

    def test_reverted_content_reuses_real_cached_stage_results(self):
        self.run_it()
        changed=copy.deepcopy(self.rows)
        changed[0]["locales"]["it"]+=" Distinctive altered text."
        self.run_it(changed,source="trusted-commit-v2")
        restored=self.run_it(self.rows,source="trusted-commit-v3")
        self.assertEqual(restored["changedLocaleSlots"],1)
        self.assertEqual(restored["stage"]["compiled"],1)
        self.assertEqual(restored["stage"]["qaCacheHits"],1)
        self.assertEqual(restored["stage"]["artifactCacheHits"],1)
        self.assertEqual(restored["stage"]["qaComputed"],0)
        self.assertEqual(restored["stage"]["artifactsComputed"],0)

    def test_one_failed_locale_is_held_without_automatic_publication(self):
        def review(row,lang):
            if row["id"]=="day_00001" and lang=="it":
                return {"status":"HOLD","reason":"needs expert review"}
            return qa(row,lang)
        r=activate(self.root/"working",self.rows,
                   source_revision=self.first,qa=review,
                   compile_artifact=compile_artifact,workers=4,
                   qa_version="source-domain-hold-revision-v1")
        self.assertEqual(r["heldAfter"],1)
        self.assertEqual(r["stage"]["compiled"],179)
        self.assertEqual(r["stage"]["held"],1)
        self.assertFalse(r["runtimePublished"])

    def test_worker_auto_respects_cpu_cgroup_memory_and_queue_length(self):
        self.assertEqual(choose_workers(2,cpu_available=16,memory_available=10**10),1)
        self.assertEqual(choose_workers(24,cpu_available=16,memory_available=10**10),2)
        self.assertEqual(choose_workers(180,cpu_available=8,memory_available=2*1024**3),4)
        self.assertEqual(choose_workers(180,cpu_available=2,memory_available=2*1024**3),2)
        self.assertEqual(choose_workers(180,cpu_available=8,memory_available=128*1024**2),1)
        with self.assertRaises(ValueError):
            choose_workers(10,requested=5)


if __name__=="__main__":
    unittest.main()
