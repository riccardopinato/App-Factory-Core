#!/usr/bin/env python3
"""No real inference, network, GPU server or app publication."""
import json
from pathlib import Path
import tempfile
import unittest

from fasttrack4_engine import Queue, sha
from fasttrack4_local_qwen import OfflineQwenBatch
from fasttrack4_local_worker import execute, import_events, reconcile_model_epoch


class FakeLlama:
    def __init__(self, **kwargs):
        self.calls=0
    def create_chat_completion(self, **kwargs):
        self.calls+=1
        return {"choices":[{"message":{"content":"Only an offline draft"}}]}


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
        self.db=Queue(self.root/"state.sqlite3")
        self.addCleanup(self.db.close)
        self.gguf=self.root/"test.gguf"
        self.gguf.write_bytes(b"fake-model")
        self.loads=0

    def factory(self,**kwargs):
        self.loads+=1
        return FakeLlama(**kwargs)

    def model(self):
        return OfflineQwenBatch(self.gguf,loader=self.factory)

    def events(self):
        return [{"key":"item01.it","sourceSha256":sha("source-1"),
                 "prompt":"Create Italian draft from facts", "evidenceRefs":["source://1"]},
                {"key":"item02.fr","sourceSha256":sha("source-2"),
                 "prompt":"Create French draft from facts", "evidenceRefs":["source://2"]}]

    def test_enqueue_and_process_two_then_resume_no_duplicate(self):
        self.assertEqual(import_events(self.db,self.events())["enqueued"],2)
        self.assertEqual(import_events(self.db,self.events())["enqueued"],0)
        model=self.model()
        out=execute(self.db,model,self.root/"drafts",limit=1)
        self.assertEqual(out["done"],1)
        self.assertEqual(out["queueStates"],{"DONE":1,"PENDING":1})
        out=execute(self.db,model,self.root/"drafts",limit=1)
        self.assertEqual(out["done"],1)
        self.assertEqual(model.model_loads,1)
        self.assertEqual(self.db.counts(),{"DONE":2})
        self.assertEqual(len(list((self.root/"drafts").glob("*.json"))),2)
        for p in (self.root/"drafts").glob("*.json"):
            r=json.loads(p.read_text())
            self.assertFalse(r["automaticPublicationAllowed"])
            self.assertFalse(r["imageRightsCertified"])
            self.assertFalse(r["domainQaCompleted"])

    def test_superseding_sha_is_new_work_not_wrong_old(self):
        import_events(self.db,self.events())
        model=self.model()
        execute(self.db,model,self.root/"drafts",limit=2)
        changed=[dict(self.events()[0],sourceSha256=sha("source-3"))]
        self.assertEqual(import_events(self.db,changed)["enqueued"],1)
        self.assertEqual(execute(self.db,model,self.root/"drafts")["done"],1)
        self.assertEqual(len(list((self.root/"drafts").glob("item01.it*.json"))),2)


    def test_same_source_new_prompt_receipts_are_revision_isolated(self):
        original=[self.events()[0]]
        import_events(self.db,original)
        model=self.model()
        execute(self.db,model,self.root/"drafts")
        changed=[dict(original[0],prompt="New author-approved wording")]
        self.assertEqual(import_events(self.db,changed)["enqueued"],1)
        self.assertEqual(execute(self.db,model,self.root/"drafts")["done"],1)
        files=list((self.root/"drafts").glob("item01.it*.json"))
        self.assertEqual(len(files),2)
        self.assertNotEqual(files[0].name,files[1].name)
        self.assertEqual(self.db.counts(),{"DONE":1})


    def test_new_model_revision_requeues_done_and_keeps_both_drafts(self):
        import_events(self.db,self.events())
        first=execute(self.db,self.model(),self.root/"drafts")
        self.assertEqual(first["done"],2)
        self.assertTrue(first["modelEpoch"]["modelEpochChanged"])
        self.gguf.write_bytes(b"second genuinely different model fixture")
        second=execute(self.db,self.model(),self.root/"drafts")
        self.assertEqual(second["done"],2)
        self.assertEqual(second["modelEpoch"]["jobsRequeued"],2)
        self.assertEqual(len(list((self.root/"drafts").glob("*.json"))),4)
        self.assertEqual(self.db.counts(),{"DONE":2})

    def test_identical_model_epoch_does_not_requeue_completed_work(self):
        import_events(self.db,self.events())
        execute(self.db,self.model(),self.root/"drafts")
        again=execute(self.db,self.model(),self.root/"drafts")
        self.assertEqual(again["done"],0)
        self.assertFalse(again["modelEpoch"]["modelEpochChanged"])
        self.assertEqual(again["modelEpoch"]["jobsRequeued"],0)

    def test_model_config_change_triggers_safe_reprocessing(self):
        import_events(self.db,self.events())
        execute(self.db,self.model(),self.root/"drafts")
        revised=OfflineQwenBatch(self.gguf,loader=self.factory,context=2048)
        report=execute(self.db,revised,self.root/"drafts")
        self.assertEqual(report["done"],2)
        self.assertEqual(report["modelEpoch"]["jobsRequeued"],2)
        self.assertEqual(len(list((self.root/"drafts").glob("*.json"))),4)

    def test_previous_missing_model_hold_recovers_when_model_supplied(self):
        import_events(self.db,self.events())
        gone=OfflineQwenBatch(self.root/"missing.gguf",loader=self.factory)
        first=execute(self.db,gone,self.root/"drafts")
        self.assertEqual(first["held"],2)
        self.assertFalse(first["modelEpoch"]["modelAvailable"])
        second=execute(self.db,self.model(),self.root/"drafts")
        self.assertEqual(second["done"],2)
        self.assertEqual(second["modelEpoch"]["jobsRequeued"],2)


    def test_inflight_old_model_worker_ack_is_invalidated_by_new_epoch(self):
        import_events(self.db,[self.events()[0]])
        current=self.model()
        reconcile_model_epoch(self.db,current)
        old_claim=self.db.claim("old-worker")
        self.gguf.write_bytes(b"new local GGUF fixture after old lease")
        new_model=self.model()
        migrated=reconcile_model_epoch(self.db,new_model)
        self.assertEqual(migrated["jobsRequeued"],1)
        self.assertFalse(self.db.finish(old_claim,result_sha=sha("obsolete output")))
        new_claim=self.db.claim("new-worker")
        self.assertEqual(new_claim["key"],old_claim["key"])
        self.assertTrue(self.db.finish(new_claim,result_sha=sha("new model output")))

    def test_missing_evidence_blocked_before_queue(self):
        event=self.events()[0]
        event["evidenceRefs"]=[]
        with self.assertRaises(ValueError):
            import_events(self.db,[event])
        self.assertEqual(self.db.counts(),{})


if __name__=="__main__":
    unittest.main()
