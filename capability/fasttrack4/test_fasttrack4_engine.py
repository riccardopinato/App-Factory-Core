#!/usr/bin/env python3
"""Contract tests for source-only Fast Track 4.1 engine; no model/network/app writes."""
import json
from pathlib import Path
import tempfile
import time
import unittest

from fasttrack4_engine import Queue, VERSION, cohorts, inventory, plan, sha, stage


def record(oid="day_01"):
    return {"id": oid, "status": "RESEARCH_ONLY", "approvedForRuntime": False,
            "canonical": {"title": "Annual day", "date": "02-03"},
            "sources": [{"ref": "https://example.org/source"}],
            "sourceRevision": "sha-v1",
            "locales": {lang: f"Complete grounded narrative in {lang} about observances."
                        for lang in ("en", "it", "es", "fr", "de", "pt")}}


class DeltaTests(unittest.TestCase):
    def test_initial_exact_six_translations(self):
        inv = inventory([record()])
        self.assertEqual(inv["valid"], 1)
        self.assertEqual(inv["heldCount"], 0)
        diff = plan(None, inv)
        self.assertEqual(len(diff["affected"]), 6)
        self.assertEqual(diff["reused"], 0)
        self.assertFalse(diff["automaticPublicationAllowed"])

    def test_one_translation_only_rechecks_one(self):
        before = inventory([record()])
        after = record()
        after["locales"]["fr"] += " Extra French clause."
        diff = plan(before, inventory([after]))
        self.assertEqual([(x["id"], x["locale"]) for x in diff["affected"]],
                         [("day_01", "fr")])
        self.assertEqual(diff["reused"], 5)

    def test_fact_change_invalidates_all_six(self):
        before = inventory([record()])
        after = record()
        after["canonical"]["date"] = "04-05"
        diff = plan(before, inventory([after]))
        self.assertEqual(len(diff["affected"]), 6)
        self.assertEqual({x["reason"] for x in diff["affected"]},
                         {"FACTS_OR_PROVENANCE_CHANGED"})

    def test_new_source_evidence_invalidates_all_six(self):
        before = inventory([record()])
        after = record()
        after["sources"].append({"ref": "https://example.org/additional"})
        self.assertEqual(len(plan(before, inventory([after]))["affected"]), 6)

    def test_missing_language_and_placeholders_hold_not_publish(self):
        a = record()
        del a["locales"]["de"]
        b = record("day_02")
        b["locales"]["it"] = "TODO translate"
        inv = inventory([a, b])
        self.assertEqual(inv["valid"], 0)
        self.assertEqual(inv["heldCount"], 2)
        self.assertIn("LOCALE_COVERAGE", inv["held"][0]["issues"])
        self.assertIn("PLACEHOLDER:it", inv["held"][1]["issues"])


    def test_spanish_portuguese_todo_is_not_a_placeholder(self):
        r = record()
        r["locales"]["es"] = "Esto es todo lo que debes saber."
        r["locales"]["pt"] = "Todo o conteúdo está aqui."
        r["locales"]["en"] = "Todoroki inspired an original recipe."
        result = inventory([r])
        self.assertEqual(result["valid"], 1)
        self.assertEqual(result["heldCount"], 0)

    def test_uppercase_editorial_marker_still_holds(self):
        r = record()
        r["locales"]["fr"] = "TODO: à traduire"
        self.assertIn("PLACEHOLDER:fr", inventory([r])["held"][0]["issues"])

    def test_duplicate_id_goes_to_hold(self):
        inv = inventory([record(), record()])
        self.assertEqual(inv["valid"], 1)
        self.assertEqual(inv["heldCount"], 1)
        self.assertIn("DUPLICATE_ID", inv["held"][0]["issues"])

    def test_deletion_held_no_auto_delete(self):
        previous = inventory([record(), record("day_02")])
        now = inventory([record("day_02")])
        diff = plan(previous, now)
        self.assertEqual(diff["removedHeld"], ["day_01"])
        self.assertEqual(diff["affected"], [])
        self.assertEqual(diff["reused"], 6)

    def test_content_with_rights_revision_invalidates_all(self):
        previous = inventory([record()])
        now = record()
        now["rights"] = {"licence": "CC0", "evidence": "https://example.org/rights"}
        self.assertEqual(len(plan(previous, inventory([now]))["affected"]), 6)

    def test_unknown_approval_is_rejected(self):
        r = record()
        r["approvedForRuntime"] = True
        self.assertEqual(inventory([r])["heldCount"], 1)

    def test_100_id_batches_never_split_id(self):
        tasks = plan(None, inventory([record("d%03d" % i) for i in range(201)]))["affected"]
        groups = cohorts(tasks)
        self.assertEqual([len(g) for g in groups], [600, 600, 6])
        self.assertEqual([len({r["id"] for r in g}) for g in groups], [100, 100, 1])

    def test_staged_import_immutable_no_runtime_mutation(self):
        doc = plan(None, inventory([record(), record("day_02")]))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = stage(doc, root)
            second = stage(doc, root)
            self.assertEqual(first, second)
            receipt = json.loads((first / "manifest.json").read_text())
            self.assertFalse(receipt["automaticPublicationAllowed"])
            self.assertEqual(receipt["affected"], 12)
            self.assertEqual(len(list(root.glob(".*"))), 0)

    def test_previous_schema_change_fail_closed(self):
        before = inventory([record()])
        before["engineVersion"] = "old"
        with self.assertRaises(ValueError):
            plan(before, inventory([record()]))


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.q = Queue(Path(self.temp.name) / "q.sqlite3")
        self.addCleanup(self.q.close)

    def test_durable_enqueue_claim_ack(self):
        key = "day_01.fr"
        source = sha({"text": "first"})
        self.assertEqual(self.q.enqueue(key, source, {"locale": "fr"}), "ENQUEUED")
        self.assertEqual(self.q.enqueue(key, source, {"locale": "fr"}), "REUSED")
        task = self.q.claim("w1")
        self.assertEqual(task["payload"]["locale"], "fr")
        self.assertEqual(self.q.enqueue(key, sha("new"), {"locale": "en"}), "SUPERSEDED")
        self.assertFalse(self.q.finish(task, result_sha=sha("stale translation")))
        newer = self.q.claim("w2")
        self.assertEqual(newer["payload"]["locale"], "en")
        self.assertTrue(self.q.finish(newer, result_sha=sha("translated")))
        self.assertFalse(self.q.finish(newer, result_sha=sha("translated")))
        self.assertEqual(self.q.counts(), {"DONE": 1})
        self.assertEqual(self.q.enqueue(key, sha("new"), {"locale": "en"}), "REUSED")
        self.assertEqual(self.q.enqueue(key, sha("third"), {"locale": "de"}), "ENQUEUED")
        self.assertEqual(self.q.counts(), {"PENDING": 1})

    def test_failure_hold_is_individual(self):
        for i in range(3):
            self.q.enqueue(f"d{i}", sha(i), {"i": i})
        first = self.q.claim("a")
        self.assertTrue(self.q.finish(first, error="PROVENANCE_HOLD"))
        self.assertEqual(self.q.counts(), {"HOLD": 1, "PENDING": 2})
        next_task = self.q.claim("b")
        self.assertNotEqual(first["key"], next_task["key"])


    def test_same_source_new_prompt_supersedes_stale_lease(self):
        source=sha("unchanged historical source")
        self.q.enqueue("d01.it",source,{"prompt":"old wording"})
        original=self.q.claim("worker-old")
        self.assertEqual(self.q.enqueue("d01.it",source,{"prompt":"new wording"}),"SUPERSEDED")
        self.assertFalse(self.q.finish(original,result_sha=sha("old result")))
        revised=self.q.claim("worker-new")
        self.assertEqual(revised["payload"]["prompt"],"new wording")
        self.assertTrue(self.q.finish(revised,result_sha=sha("new result")))
        self.assertEqual(self.q.counts(),{"DONE":1})


    def test_same_worker_name_cannot_ack_superseded_prompt(self):
        source=sha("same source revision")
        self.q.enqueue("d01.fr",source,{"prompt":"old"})
        original=self.q.claim("fixed-worker")
        self.assertEqual(self.q.enqueue("d01.fr",source,{"prompt":"new"}),"SUPERSEDED")
        revised=self.q.claim("fixed-worker")
        self.assertNotEqual(original["attempt"],revised["attempt"])
        self.assertFalse(self.q.finish(original,result_sha=sha("old result")))
        self.assertTrue(self.q.finish(revised,result_sha=sha("new result")))

    def test_expired_lease_recovered_only_once(self):
        self.q.enqueue("d01", sha(1), {})
        first = self.q.claim("worker1", lease_seconds=60)
        self.q.db.execute("UPDATE jobs SET lease_until=? WHERE job_key='d01'",
                          (time.time() - 10,))
        second = self.q.claim("worker2")
        self.assertEqual(second["attempt"], 2)
        self.assertFalse(self.q.finish(first, result_sha=sha("stale")))
        self.assertTrue(self.q.finish(second, result_sha=sha("good")))

    def test_no_active_lease_stealing(self):
        self.q.enqueue("d01", sha(1), {})
        self.q.claim("worker1")
        self.assertIsNone(self.q.claim("worker2"))

    def test_persistence_after_connection_reopen(self):
        path = self.q.path
        self.q.enqueue("d01", sha(1), {})
        second = Queue(path)
        self.addCleanup(second.close)
        self.assertEqual(second.counts(), {"PENDING": 1})


if __name__ == "__main__":
    unittest.main()
