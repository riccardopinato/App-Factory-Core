"""Fast Track Massivo: deterministic inventory, recovery and conflict tests."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parent))
from massive_orchestrator import (claim, connect, execute, finish, inventory,
                                  plan, seed, restore_checkpoint, logical_batches)

LOCALES = ["en", "it", "es", "fr", "de", "pt"]


def corpus(n: int) -> dict:
    return {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL", "locales": LOCALES,
            "records": [{"id": f"item-{i:04d}", "payload": {"title": f"Title {i}"}}
                        for i in range(n)]}


def worker(path: Path, failure: bool = False) -> list[str]:
    path.write_text(
        "import json,sys\n"
        "d=json.load(sys.stdin)\n"
        + ("if any(r['id']=='item-0001' for r in d['records']): sys.exit(7)\n"
           if failure else "")
        + "json.dump({'records':[{'id':r['id'],'locales':{l:l+' '+r['id']*15 "
          "for l in d['locales']}} for r in d['records']]},sys.stdout)\n",
        encoding="utf-8")
    return [sys.executable, str(path)]


class MassiveTest(unittest.TestCase):
    def test_inventory_states_and_no_mutation(self):
        data = corpus(5)
        data["records"][0]["existingLocales"] = {l: "valid text" for l in LOCALES}
        data["records"][1]["existingLocales"] = {"it": "una traduzione"}
        data["records"][2]["hold"] = "source unresolved"
        data["records"][3]["excluded"] = True
        original = json.dumps(data, sort_keys=True)
        report, _ = inventory(data)
        self.assertEqual(original, json.dumps(data, sort_keys=True))
        self.assertEqual(report["counts"]["STRUCTURALLY_COMPLETE_UNVERIFIED"], 1)
        self.assertEqual(report["counts"]["PARTIAL"], 1)
        self.assertEqual(report["counts"]["HOLD"], 1)
        self.assertEqual(report["counts"]["EXCLUDED"], 1)
        self.assertEqual(report["counts"]["MISSING"], 1)
        self.assertEqual(report["snapshot"]["evidence"], "NO_INTEGRATION_SNAPSHOT")
        self.assertEqual(plan(data, None, 100)[0]["pendingCount"], 2)

    def test_plan_disjoint_deterministic(self):
        data = corpus(205)
        first, groups = plan(data, None, 100)
        self.assertEqual([len(g) for g in groups], [100, 100, 5])
        self.assertEqual(len(set(x["id"] for group in groups for x in group)), 205)
        data["records"].reverse()
        self.assertEqual(first["batches"], plan(data, None, 100)[0]["batches"])
        with self.assertRaises(ValueError):
            plan(data, None, 1001)

    def test_logical_campaign_10000_and_small_model_batches(self):
        planned, shards = plan(corpus(2500), None, 500)
        self.assertEqual([len(x) for x in shards], [500] * 5)
        self.assertEqual(len({r["id"] for batch in shards for r in batch}), 2500)
        self.assertEqual([len(x) for x in logical_batches(corpus(1001)["records"], 1000)],
                         [1000, 1])
        with self.assertRaisesRegex(ValueError, "10000"):
            plan(corpus(10001), None, 500)
        with self.assertRaisesRegex(ValueError, "1..1000"):
            plan(corpus(30), None, 1001)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cmd = worker(root / "worker.py")
            result, _ = execute(corpus(51), None, root / "state.db",
                                cmd, "v1", 500, 8, 10)
            self.assertEqual(result["workerCallsThisRun"], 3)
            self.assertEqual(result["modelMicrobatchCap"], 25)
            self.assertEqual(result["logicalBatchSize"], 500)

    def test_portable_checkpoint_exact_digest_and_invalid_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cmd = worker(root / "worker.py")
            data = corpus(54)
            snapshot = root / "portable.json"
            first, _ = execute(data, None, root / "first.db", cmd, "v1", 500, 4,
                               10, checkpoint_out=snapshot)
            self.assertEqual(first["portableCheckpointRecords"], 54)
            self.assertEqual(first["workerCallsThisRun"], 3)
            restored, _ = execute(data, None, root / "second.db", cmd, "v1",
                                  500, 4, 10, checkpoint_in=snapshot)
            self.assertEqual(restored["restoredCheckpoint"]["restored"], 54)
            self.assertEqual(restored["workerCallsThisRun"], 0)
            changed = corpus(54)
            changed["records"][0]["payload"]["title"] = "Changed source"
            partial, _ = execute(changed, None, root / "third.db", cmd, "v1",
                                 500, 4, 10, checkpoint_in=snapshot)
            self.assertEqual(partial["restoredCheckpoint"]["restored"], 53)
            self.assertEqual(partial["restoredCheckpoint"]["ignored"], 1)
            self.assertEqual(partial["workerCallsThisRun"], 1)
            bad = json.loads(snapshot.read_text())
            bad["records"].append(dict(bad["records"][0]))
            snapshot.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                execute(data, None, root / "fourth.db", cmd, "v1",
                        500, 4, 10, checkpoint_in=snapshot)


    def test_duplicates_fail_closed(self):
        data = corpus(2)
        data["records"][1]["id"] = data["records"][0]["id"]
        self.assertEqual(inventory(data)[0]["duplicateIds"], ["item-0000"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            plan(data, None, 10)

    def test_snapshot_is_declaration_not_proof(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "snapshot.json"
            path.write_text(json.dumps({"repository": "owner/repo", "commitSha": "a"*40,
                                        "ids": ["item-0000"]}), encoding="utf-8")
            report, _ = inventory(corpus(2), path)
            self.assertEqual(report["counts"]["DECLARED_INTEGRATED"], 1)
            self.assertIn("NOT_REMOTE_VERIFIED", report["snapshot"]["evidence"])
            self.assertEqual(plan(corpus(2), path, 100)[0]["pendingCount"], 1)
            path.write_text(json.dumps({"repository": "owner/repo", "commitSha": "a"*40,
                                        "ids": ["unknown"]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown IDs"):
                inventory(corpus(2), path)

    def test_execute_resume_and_change_only_dirty_id(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            command = worker(root / "worker.py")
            state = root / "checkpoint.sqlite"
            data = corpus(120)
            first, staging = execute(data, None, state, command, "v1", 100, 3, 10)
            self.assertEqual(first["stateCounts"]["STAGED_PENDING_DOMAIN_QA"], 120)
            self.assertEqual(len(staging["records"]), 120)
            self.assertEqual(first["workerCallsThisRun"], 5)
            rerun, _ = execute(data, None, state, command, "v1", 100, 3, 10)
            self.assertEqual(rerun["workerCallsThisRun"], 0)
            data["records"][0]["payload"]["title"] = "different title"
            changed, _ = execute(data, None, state, command, "v1", 100, 3, 10)
            self.assertEqual(changed["workerCallsThisRun"], 1)
            self.assertEqual(changed["stateCounts"]["STAGED_PENDING_DOMAIN_QA"], 120)
            self.assertEqual(changed["appIntegratedByOrchestrator"], 0)
            self.assertFalse(changed["releasable"])

    def test_portable_restore_retry_hold_stays_retryable(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            command = worker(root / "worker.py", failure=True)
            data = corpus(2)
            exported = root / "hold.json"
            initial, _ = execute(data, None, root / "before.db", command, "v1",
                                 100, 2, 10, checkpoint_out=exported)
            self.assertEqual(initial["stateCounts"]["HOLD"], 1)
            resumed, _ = execute(data, None, root / "after.db", command, "v1",
                                 100, 2, 10, retry_hold=True,
                                 checkpoint_in=exported)
            self.assertEqual(resumed["restoredCheckpoint"]["restored"], 1)
            self.assertEqual(resumed["restoredCheckpoint"]["ignored"], 1)
            self.assertGreaterEqual(resumed["workerCallsThisRun"], 1)
            self.assertEqual(resumed["stateCounts"]["HOLD"], 1)

    def test_failed_record_held_without_blocking_neighbors(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cmd = worker(root / "worker.py", failure=True)
            db = root / "state.sqlite"
            first, staging = execute(corpus(5), None, db, cmd, "v1", 5, 2, 10)
            self.assertEqual(first["stateCounts"]["HOLD"], 1)
            self.assertEqual(len(staging["records"]), 4)
            self.assertEqual(set(first["holdById"]), {"item-0001"})
            again, _ = execute(corpus(5), None, db, cmd, "v1", 5, 2, 10)
            self.assertEqual(again["workerCallsThisRun"], 0)
            retried, _ = execute(corpus(5), None, db, cmd, "v1", 5, 2, 10,
                                 retry_hold=True)
            self.assertGreater(retried["workerCallsThisRun"], 0)

    def test_atomic_claim_and_fencing(self):
        with tempfile.TemporaryDirectory() as d:
            conn = connect(Path(d) / "jobs.sqlite")
            rows = corpus(1)["records"]
            digests = seed(conn, rows, LOCALES, ["worker"], "v", False)
            self.assertEqual(len(claim(conn, rows, digests, "owner-a")), 1)
            self.assertEqual(claim(conn, rows, digests, "owner-b"), [])
            conn.execute("UPDATE jobs SET lease_until=0 WHERE id=?", (rows[0]["id"],))
            self.assertEqual(len(claim(conn, rows, digests, "owner-b")), 1)
            self.assertEqual(finish(conn, rows, "owner-a", [], {rows[0]["id"]: {"code": "hold"}}), 0)
            self.assertEqual(finish(conn, rows, "owner-b", [], {rows[0]["id"]: {"code": "hold"}}), 1)
            self.assertEqual(conn.execute("SELECT state FROM jobs").fetchone()[0], "HOLD")
            conn.close()

    def test_no_worker_no_state_change(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "jobs.sqlite"
            with self.assertRaisesRegex(ValueError, "explicit local worker"):
                execute(corpus(1), None, db, [], "v1", 100, 1, 10)
            self.assertFalse(db.exists())


if __name__ == "__main__":
    unittest.main()
