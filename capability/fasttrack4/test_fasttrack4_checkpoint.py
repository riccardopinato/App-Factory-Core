#!/usr/bin/env python3
"""Fast Track 4.3 checkpoint: portable cross-process resume and fail closed."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from fasttrack4_activate import activate
from fasttrack4_checkpoint import pack, restore
from fasttrack4_incremental import CacheIntegrityError, FastTrack42
from test_fasttrack4_incremental import fixture, qa, compile_artifact


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.state=self.root/"source-state"
        self.restored=self.root/"restored-state"
        self.bundle=self.root/"checkpoint.zip"
        self.rows=[fixture(i) for i in range(1,11)]

    def begin(self, *,batch_count=None):
        return activate(self.state,self.rows,source_revision="trusted-snapshot-v1",
                        qa=qa,compile_artifact=compile_artifact,
                        qa_version="test-qa-v1",compiler_version="test-compiler-v1",
                        workers=2,batch_size=20,max_batches=batch_count)

    def test_exact_restore_and_remaining_work_from_different_state_dir(self):
        before=self.begin(batch_count=1)
        self.assertEqual(before["stage"]["compiled"],20)
        self.assertEqual(before["pendingAfter"],40)
        receipt=pack(self.state,self.bundle,namespace="trusted-local-core")
        recovered=restore(self.bundle,self.restored,namespace="trusted-local-core",
                          expected_sha256=receipt["bundleSha256"])
        # Content-addressed outputs deduplicate identical QA result bytes.
        self.assertEqual(recovered["verifiedCachedObjects"],receipt["cachedObjects"])
        self.assertGreater(recovered["verifiedCachedObjects"],0)
        self.assertLessEqual(recovered["verifiedCachedObjects"],40)
        after=activate(self.restored,self.rows,source_revision="trusted-snapshot-v1",
                       qa=qa,compile_artifact=compile_artifact,
                       qa_version="test-qa-v1",compiler_version="test-compiler-v1",
                       workers=2,batch_size=20)
        self.assertEqual(after["stage"]["compiled"],40)
        self.assertEqual(after["stagedArtifacts"],60)
        self.assertEqual(after["sourceEvents"],0)
        self.assertTrue(after["sourceReconciliationPassed"])
        with FastTrack42(self.restored/"index.sqlite3",self.restored/"cas") as store:
            self.assertEqual(store.artifact("day_00001","it"),
                             compile_artifact(self.rows[0],"it",qa(self.rows[0],"it")))

    def test_modified_bytes_rejected_without_state_creation(self):
        self.begin(batch_count=1)
        info=pack(self.state,self.bundle,namespace="trusted-core")
        with self.bundle.open("ab") as file:
            file.write(b"\nATTACKER_EDIT")
        with self.assertRaises(CacheIntegrityError):
            restore(self.bundle,self.restored,namespace="trusted-core",
                    expected_sha256=info["bundleSha256"])
        self.assertFalse(self.restored.exists())

    def test_cross_namespace_restore_rejected(self):
        self.begin(batch_count=1)
        info=pack(self.state,self.bundle,namespace="trusted-core")
        with self.assertRaises(CacheIntegrityError):
            restore(self.bundle,self.restored,namespace="another-project",
                    expected_sha256=info["bundleSha256"])
        self.assertFalse(self.restored.exists())

    def test_missing_trusted_hash_never_accepted(self):
        self.begin(batch_count=1)
        pack(self.state,self.bundle,namespace="trusted-core")
        with self.assertRaises(ValueError):
            restore(self.bundle,self.restored,namespace="trusted-core",
                    expected_sha256="")
        self.assertFalse(self.restored.exists())

    def test_immutable_restore_never_overwrites_current_state(self):
        self.begin(batch_count=1)
        info=pack(self.state,self.bundle,namespace="trusted-core")
        self.restored.mkdir()
        (self.restored/"private.txt").write_text("do not touch",encoding="utf-8")
        with self.assertRaises(FileExistsError):
            restore(self.bundle,self.restored,namespace="trusted-core",
                    expected_sha256=info["bundleSha256"])
        self.assertEqual((self.restored/"private.txt").read_text(),"do not touch")

    def test_corrupted_cache_fails_at_pack_time(self):
        self.begin(batch_count=1)
        with FastTrack42(self.state/"index.sqlite3",self.state/"cas") as store:
            digest=store.db.execute(
                "SELECT output_sha FROM stage_cache LIMIT 1").fetchone()[0]
            store._cas_path(digest).write_bytes(b"tampered-cas")
        with self.assertRaises(CacheIntegrityError):
            pack(self.state,self.bundle,namespace="trusted-core")
        self.assertFalse(self.bundle.exists())

    def test_archive_has_exact_allowlisted_members_and_manifest(self):
        self.begin(batch_count=1)
        info=pack(self.state,self.bundle,namespace="trusted-core")
        with zipfile.ZipFile(self.bundle) as z:
            names=z.namelist()
            self.assertIn("manifest.json",names)
            self.assertIn("state/index.sqlite3",names)
            self.assertTrue(all(x in ("manifest.json","state/index.sqlite3")
                                or x.startswith("cas/") for x in names))
            manifest=json.loads(z.read("manifest.json"))
            self.assertEqual(manifest["indexRevision"],info["indexRevision"])
            self.assertFalse(manifest["runtimePublished"])
        self.assertEqual(hashlib.sha256(self.bundle.read_bytes()).hexdigest(),
                         info["bundleSha256"])

    def test_no_checkpoint_for_empty_uninitialized_engine(self):
        with self.assertRaises(ValueError):
            pack(self.state,self.bundle,namespace="trusted-core")
        self.assertFalse(self.bundle.exists())


if __name__=="__main__":
    unittest.main()
