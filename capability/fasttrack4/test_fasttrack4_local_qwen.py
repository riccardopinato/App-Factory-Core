#!/usr/bin/env python3
"""Offline model harness tests using a fake in-process model, no inference."""
from pathlib import Path
import tempfile
import unittest

from fasttrack4_local_qwen import OfflineQwenBatch


class DummyModel:
    def __init__(self, **kwargs):
        self.calls=0
    def create_chat_completion(self, **kwargs):
        self.calls+=1
        return {"choices":[{"message":{"content":"Mocked draft requiring domain QA"}}]}


class LocalModelTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.model=Path(temp.name)/"local.gguf"
        self.model.write_bytes(b"fixture only, never real inference")
        self.factories=0

    def load(self, **kwargs):
        self.factories+=1
        return DummyModel(**kwargs)

    def tasks(self):
        return [{"key":"day.01.it","sourceSha256":"a"*64,"prompt":"Source first Italian draft"},
                {"key":"day.02.fr","sourceSha256":"b"*64,"prompt":"Source first French draft"}]

    def test_one_model_load_for_two_disjoint_tasks(self):
        runner=OfflineQwenBatch(self.model, loader=self.load)
        result=runner.process(self.tasks())
        self.assertEqual(self.factories,1)
        self.assertEqual(result["inferred"],2)
        self.assertEqual(result["modelLoads"],1)
        self.assertFalse(result["remoteApiCalled"])
        self.assertTrue(all(not r["publicationAuthorized"]
                            for r in result["records"].values()))

    def test_exact_fingerprint_skips_model_entirely(self):
        first=OfflineQwenBatch(self.model, loader=self.load).process(self.tasks())
        runner=OfflineQwenBatch(self.model, loader=self.load)
        second=runner.process(self.tasks(),existing=first["records"])
        self.assertEqual(second["inferred"],0)
        self.assertEqual(second["reused"],2)
        self.assertEqual(second["modelLoads"],0)

    def test_source_supersession_retriggers_single_task(self):
        previous=OfflineQwenBatch(self.model, loader=self.load).process(self.tasks())
        changed=self.tasks()
        changed[0]["sourceSha256"]="c"*64
        rerun=OfflineQwenBatch(self.model, loader=self.load).process(
            changed, existing=previous["records"])
        self.assertEqual(rerun["inferred"],1)
        self.assertEqual(rerun["reused"],1)

    def test_no_model_missing_is_hold_not_false_success(self):
        missing=self.model.parent/"missing.gguf"
        runner=OfflineQwenBatch(missing, loader=self.load)
        result=runner.process(self.tasks())
        self.assertEqual(result["held"],2)
        self.assertEqual(result["inferred"],0)
        self.assertEqual(self.factories,0)

    def test_overbudget_batch_rejected_before_load(self):
        runner=OfflineQwenBatch(self.model, loader=self.load)
        with self.assertRaises(ValueError):
            runner.process(self.tasks(),limit=1)
        self.assertEqual(self.factories,0)


    def test_changed_model_bytes_cannot_reuse_old_drafts(self):
        old=OfflineQwenBatch(self.model,loader=self.load).process(self.tasks())
        self.model.write_bytes(b"fixture model bytes changed after first run")
        fresh=OfflineQwenBatch(self.model,loader=self.load).process(
            self.tasks(),existing=old["records"])
        self.assertEqual(fresh["inferred"],2)
        self.assertEqual(fresh["reused"],0)

    def test_changed_inference_context_invalidates_drafts(self):
        old=OfflineQwenBatch(self.model,loader=self.load,
                             context=4096).process(self.tasks())
        fresh=OfflineQwenBatch(self.model,loader=self.load,
                               context=2048).process(self.tasks(),existing=old["records"])
        self.assertEqual(fresh["inferred"],2)
        self.assertEqual(fresh["reused"],0)

    def test_same_live_model_session_blocks_mutated_file(self):
        runner=OfflineQwenBatch(self.model,loader=self.load)
        runner.process(self.tasks())
        self.model.write_bytes(b"mutated mid-session")
        with self.assertRaises(ValueError):
            runner.process(self.tasks())

    def test_malformed_source_fingerprint_rejected(self):
        tasks=self.tasks()
        tasks[0]["sourceSha256"]="x"*64
        with self.assertRaises(ValueError):
            OfflineQwenBatch(self.model,loader=self.load).process(tasks)

    def test_missing_model_never_claims_old_cache_hit(self):
        old=OfflineQwenBatch(self.model,loader=self.load).process(self.tasks())
        missing=OfflineQwenBatch(self.model.parent/"gone.gguf",loader=self.load)
        report=missing.process(self.tasks(),existing=old["records"])
        self.assertEqual(report["reused"],0)
        self.assertEqual(report["held"],2)

    def test_bad_context_rejected(self):
        with self.assertRaises(ValueError):
            OfflineQwenBatch(self.model,loader=self.load,context=90000)


if __name__=="__main__":
    unittest.main()
