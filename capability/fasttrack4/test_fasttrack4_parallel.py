#!/usr/bin/env python3
"""Fast Track 4.2 bounded parallelism and full source-only artifact comparison."""
import copy
from pathlib import Path
import tempfile
import threading
import time
import unittest

from fasttrack4_incremental import FastTrack42
from fasttrack4_parallel import run_parallel
from test_fasttrack4_incremental import fixture, qa, compile_artifact


class ParallelTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name)
        self.store=FastTrack42(root/"parallel.sqlite",root/"parallel-cache")
        self.addCleanup(self.store.close)
        self.serial=FastTrack42(root/"serial.sqlite",root/"serial-cache")
        self.addCleanup(self.serial.close)
        self.rows=[fixture(1),fixture(2)]
        self.store.bootstrap(self.rows,source_revision="trusted-A")
        self.serial.bootstrap(self.rows,source_revision="trusted-A")

    def test_parallel_exact_bytewise_equivalence_to_full_serial(self):
        concurrent=run_parallel(self.store,qa=qa,compile_artifact=compile_artifact,
                                workers=4,limit=100)
        baseline=self.serial.run_pending(qa=qa,compile_artifact=compile_artifact)
        self.assertEqual(concurrent["compiled"],12)
        self.assertEqual(baseline["compiled"],12)
        self.assertFalse(concurrent["runtimePublished"])
        for row in self.rows:
            for locale in row["locales"]:
                self.assertEqual(self.store.artifact(row["id"],locale),
                                 self.serial.artifact(row["id"],locale))

    def test_independent_tasks_run_concurrently(self):
        mutex=threading.Lock()
        active=0
        peak=0
        def measurable_qa(row,lang):
            nonlocal active,peak
            with mutex:
                active+=1
                peak=max(active,peak)
            time.sleep(.025)
            with mutex:
                active-=1
            return qa(row,lang)
        r=run_parallel(self.store,qa=measurable_qa,
                       compile_artifact=compile_artifact,workers=4)
        self.assertEqual(r["compiled"],12)
        self.assertGreaterEqual(peak,2)
        self.assertLessEqual(peak,4)

    def test_one_locale_failure_only_holds_independent_items(self):
        def partially_invalid(row,lang):
            if lang=="fr" and row["id"]=="day_00001":
                raise ValueError("unapproved source revision")
            return qa(row,lang)
        r=run_parallel(self.store,qa=partially_invalid,
                       compile_artifact=compile_artifact,workers=3)
        self.assertEqual(r["held"],1)
        self.assertEqual(r["compiled"],11)
        self.assertEqual(self.store.stats()["pending"],{"HOLD":1})
        self.assertEqual(self.store.artifact("day_00002","fr"),
                         compile_artifact(self.rows[1],"fr",qa(self.rows[1],"fr")))

    def test_revert_hits_both_stages_and_skips_callbacks(self):
        self.store.run_pending(qa=qa,compile_artifact=compile_artifact)
        original=self.rows[0]["locales"]["it"]
        changed=original+" New Italian."
        self.store.apply_batch(event_id="v2",expected_revision=1,source_revision="v2",
                               changes=[{"op":"locale","id":"day_00001","locale":"it",
                                         "expectedLocaleSha256":
                                             self.store.locale_hash("day_00001","it"),
                                         "value":changed}])
        run_parallel(self.store,qa=qa,compile_artifact=compile_artifact,workers=4)
        self.store.apply_batch(event_id="v3",expected_revision=2,source_revision="v3",
                               changes=[{"op":"locale","id":"day_00001","locale":"it",
                                         "expectedLocaleSha256":
                                             self.store.locale_hash("day_00001","it"),
                                         "value":original}])
        def should_not_run(*args):
            raise AssertionError("cache was incorrectly bypassed")
        r=run_parallel(self.store,qa=should_not_run,
                       compile_artifact=should_not_run,workers=4)
        self.assertEqual(r["compiled"],1)
        self.assertEqual(r["qaCacheHits"],1)
        self.assertEqual(r["artifactCacheHits"],1)
        self.assertEqual(r["qaComputed"],0)
        self.assertEqual(r["artifactsComputed"],0)

    def test_bounded_cohorts_complete_without_duplication(self):
        root=Path(self.temp.name)
        with FastTrack42(root/"big.sqlite",root/"big-cache") as store:
            rows=[fixture(i) for i in range(30)]
            store.bootstrap(rows,source_revision="trusted-big-A")
            first=run_parallel(store,qa=qa,compile_artifact=compile_artifact,
                               workers=4,limit=100)
            second=run_parallel(store,qa=qa,compile_artifact=compile_artifact,
                                workers=4,limit=100)
            self.assertEqual(first["compiled"],100)
            self.assertEqual(first["remainingPending"],80)
            self.assertEqual(second["compiled"],80)
            self.assertEqual(store.stats()["stagedArtifacts"],180)
            self.assertFalse(store.stats()["pending"])

    def test_bad_worker_configuration_fails_closed(self):
        with self.assertRaises(ValueError):
            run_parallel(self.store,qa=qa,compile_artifact=compile_artifact,
                         workers=5)
        with self.assertRaises(ValueError):
            run_parallel(self.store,qa=qa,compile_artifact=compile_artifact,
                         workers=0)


if __name__=="__main__":
    unittest.main()
