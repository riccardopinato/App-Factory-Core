#!/usr/bin/env python3
"""Fast Track 4.3 safe physical cache size limits and live output protection."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from fasttrack4_activate import activate
from fasttrack4_cache_maintenance import compact
from fasttrack4_incremental import CacheIntegrityError, ConflictError, FastTrack42
from test_fasttrack4_incremental import fixture, qa, compile_artifact


class CacheMaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.state=self.root/"state"
        self.rows=[fixture(i) for i in range(1,9)]
        self.activate(self.rows,"rev1")

    def activate(self,rows,revision):
        return activate(self.state,rows,source_revision=revision,qa=qa,
                        compile_artifact=compile_artifact,workers=4,
                        qa_version="test-qa-v1",compiler_version="test-compiler-v1")

    def test_dry_run_never_removes_stale_reversion_cache(self):
        changed=copy.deepcopy(self.rows)
        changed[0]["locales"]["it"]+=" Edit for cache pruning."
        self.activate(changed,"rev2")
        before=self.activate(self.rows,"rev3")
        self.assertEqual(before["stage"]["artifactCacheHits"],1)
        plan=compact(self.state,max_bytes=0,apply=False)
        self.assertEqual(plan["mode"],"DRY_RUN")
        self.assertFalse(plan["budgetSatisfied"])
        self.assertGreater(plan["physicalBytesBefore"],0)
        after=self.activate(changed,"rev4")
        self.assertEqual(after["stage"]["qaCacheHits"],1)
        self.assertEqual(after["stage"]["artifactCacheHits"],1)

    def test_apply_never_evicts_current_live_artifacts(self):
        changed=copy.deepcopy(self.rows)
        changed[0]["locales"]["it"]+=" Edited, older version remains in CAS."
        self.activate(changed,"rev2")
        # First get the exact protected floor with a harmless dry-run.
        floor=compact(self.state,max_bytes=0,apply=False)["liveProtectedBytes"]
        outcome=compact(self.state,max_bytes=floor,apply=True)
        self.assertTrue(outcome["budgetSatisfied"])
        self.assertGreater(outcome["stageCacheEntriesRemoved"],0)
        self.assertGreater(outcome["physicalBytesBefore"],
                           outcome["projectedBytesAfter"])
        with FastTrack42(self.state/"index.sqlite3",self.state/"cas") as store:
            for row in changed:
                for lang in row["locales"]:
                    self.assertEqual(store.artifact(row["id"],lang),
                                     compile_artifact(row,lang,qa(row,lang)))

    def test_too_small_budget_rejects_all_deletions(self):
        floor=compact(self.state,max_bytes=0,apply=False)["liveProtectedBytes"]
        with self.assertRaises(ConflictError):
            compact(self.state,max_bytes=max(0,floor-1),apply=True)
        with FastTrack42(self.state/"index.sqlite3",self.state/"cas") as store:
            self.assertEqual(store.stats()["stagedArtifacts"],48)
            self.assertTrue(store.artifact("day_00001","it"))

    def test_untracked_orphan_is_removed_but_live_data_remains(self):
        cas=self.state/"cas"
        payload=b"stray interrupted CAS temporary output"
        digest=hashlib.sha256(payload).hexdigest()
        path=cas/digest[:2]/digest
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(payload)
        floor=compact(self.state,max_bytes=10**9,apply=False)
        self.assertEqual(floor["objectsRemoved"],1)
        self.assertTrue(path.exists())
        cleaned=compact(self.state,max_bytes=10**9,apply=True)
        self.assertEqual(cleaned["objectsRemoved"],1)
        self.assertFalse(path.exists())
        with FastTrack42(self.state/"index.sqlite3",self.state/"cas") as store:
            self.assertTrue(store.artifact("day_00001","it"))

    def test_tampered_cas_object_refuses_gc(self):
        with FastTrack42(self.state/"index.sqlite3",self.state/"cas") as store:
            digest=store.db.execute(
                "SELECT output_sha FROM stage_cache LIMIT 1").fetchone()[0]
            store._cas_path(digest).write_bytes(b"tampered")
        with self.assertRaises(CacheIntegrityError):
            compact(self.state,max_bytes=10**9,apply=True)


if __name__=="__main__":
    unittest.main()
