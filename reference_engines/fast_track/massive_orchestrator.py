#!/usr/bin/env python3
"""Fast Track Massivo: read-only inventory/planning and durable batch execution.

Orchestrates fast_track_v2. Does not verify meaning, sources, rights or publish.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
import uuid

from fast_track_v2 import (VERSION as ENGINE_VERSION, batches, fingerprint, run,
                           validate_output,
                           validate_input, worker_identity, write_json)

SHA_RE = re.compile(r"[0-9a-f]{40}\Z")
LEASE_SECONDS = 120
MAX_LOGICAL_BATCH = 1000
MAX_COORDINATOR_WORKERS = 8
MAX_MODEL_MICROBATCH = 25
MAX_CAMPAIGN_IDS = 10000


def load_snapshot(path: Path | None, ids: set[str]) -> dict:
    if path is None:
        return {"ids": [], "repository": None, "commitSha": None,
                "evidence": "NO_INTEGRATION_SNAPSHOT"}
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or not isinstance(data.get("repository"), str)
            or not data["repository"].strip() or not isinstance(data.get("commitSha"), str)
            or not SHA_RE.fullmatch(data["commitSha"]) or not isinstance(data.get("ids"), list)
            or not all(isinstance(x, str) for x in data["ids"])
            or len(set(data["ids"])) != len(data["ids"])):
        raise ValueError("snapshot requires repository, 40-char commitSha and unique ids")
    unknown = set(data["ids"]) - ids
    if unknown:
        raise ValueError("snapshot contains unknown IDs: " + ", ".join(sorted(unknown)[:5]))
    return {"ids": sorted(data["ids"]), "repository": data["repository"],
            "commitSha": data["commitSha"],
            "evidence": "USER_SUPPLIED_SNAPSHOT_NOT_REMOTE_VERIFIED"}


def inventory(data: dict, snapshot_path: Path | None = None) -> tuple[dict, list[dict]]:
    """Read-only structural inventory; never changes catalog or checkpoint."""
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("expected records array")
    seen, duplicates = set(), set()
    for rec in data["records"]:
        rid = rec.get("id") if isinstance(rec, dict) else None
        if isinstance(rid, str):
            if rid in seen:
                duplicates.add(rid)
            seen.add(rid)
    if duplicates:
        return {"schemaVersion": 1, "valid": False, "duplicateIds": sorted(duplicates),
                "records": len(data["records"]), "authority": "STRUCTURAL_ONLY"}, []
    records, locales = validate_input(data)
    snapshot = load_snapshot(snapshot_path, {r["id"] for r in records})
    integrated = set(snapshot["ids"])
    rows = []
    for r in records:
        rid = r["id"]
        existing = r.get("existingLocales", {})
        if not isinstance(existing, dict) or any(k not in locales for k in existing):
            raise ValueError("invalid existingLocales for " + rid)
        present = sorted(k for k in locales if isinstance(existing.get(k), str)
                         and bool(existing[k].strip()))
        excluded = r.get("excluded", False)
        if type(excluded) is not bool:
            raise ValueError("excluded must be boolean for " + rid)
        hold = r.get("hold")
        if hold is not None and (not isinstance(hold, str) or not hold.strip()):
            raise ValueError("hold must be a non-empty reason for " + rid)
        if rid in integrated:
            status = "DECLARED_INTEGRATED"
        elif excluded:
            status = "EXCLUDED"
        elif hold:
            status = "HOLD"
        elif len(present) == len(locales):
            status = "STRUCTURALLY_COMPLETE_UNVERIFIED"
        elif present:
            status = "PARTIAL"
        else:
            status = "MISSING"
        rows.append({"id": rid, "status": status, "presentLocales": present,
                     "missingLocales": sorted(set(locales) - set(present)),
                     "fingerprint": fingerprint([locales, r]), "holdReason": hold})
    counts = {s: sum(x["status"] == s for x in rows) for s in (
        "DECLARED_INTEGRATED", "EXCLUDED", "HOLD", "STRUCTURALLY_COMPLETE_UNVERIFIED",
        "PARTIAL", "MISSING")}
    return {"schemaVersion": 1, "valid": True, "privacy": data["privacy"],
            "authority": "STRUCTURAL_ONLY_NOT_SEMANTIC_QA", "recordCount": len(rows),
            "requiredLocales": locales, "duplicateIds": [], "counts": counts,
            "snapshot": snapshot, "rows": rows}, records


def logical_batches(items: list[dict], size: int = 500) -> list[list[dict]]:
    """Plan big disjoint cohorts; *never* pass these whole cohorts to an LLM."""
    if type(size) is not int or not 1 <= size <= MAX_LOGICAL_BATCH:
        raise ValueError("logical batch must be 1..1000 independent IDs")
    return [items[i:i + size] for i in range(0, len(items), size)]


def plan(data: dict, snapshot_path: Path | None, batch_size: int) -> tuple[dict, list[list[dict]]]:
    report, records = inventory(data, snapshot_path)
    if not report["valid"]:
        raise ValueError("duplicate canonical IDs; resolve before planning")
    pending_ids = {row["id"] for row in report["rows"]
                   if row["status"] in ("MISSING", "PARTIAL")}
    if len(records) > MAX_CAMPAIGN_IDS:
        raise ValueError("campaign exceeds 10000 records; partition at source")
    work = logical_batches([r for r in records if r["id"] in pending_ids], batch_size)
    return {"schemaVersion": 1, "scope": "PLANNING_ONLY",
            "sourceCount": len(records), "pendingCount": len(pending_ids),
            "batchSize": batch_size,
            "batches": [{"batchId": i + 1, "ids": [r["id"] for r in b]}
                        for i, b in enumerate(work)],
            "counts": report["counts"], "snapshot": report["snapshot"],
            "authority": report["authority"]}, work


def connect(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db), timeout=30, isolation_level=None)
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, digest TEXT NOT NULL, "
                 "state TEXT NOT NULL, owner TEXT, lease_until REAL, attempts INTEGER NOT NULL "
                 "DEFAULT 0, result TEXT, hold TEXT)")
    return conn


def seed(conn: sqlite3.Connection, records: list[dict], locales: list[str],
         command: list[str], worker_version: str, retry_hold: bool) -> dict[str, str]:
    identity = worker_identity(command)
    digests = {r["id"]: fingerprint([ENGINE_VERSION, worker_version, identity, locales, r])
               for r in records}
    conn.execute("BEGIN IMMEDIATE")
    try:
        for rid, digest in digests.items():
            conn.execute("INSERT INTO jobs(id,digest,state) VALUES(?,?,'PENDING') "
                         "ON CONFLICT(id) DO UPDATE SET digest=excluded.digest, state='PENDING', "
                         "owner=NULL, lease_until=NULL, result=NULL, hold=NULL "
                         "WHERE jobs.digest <> excluded.digest", (rid, digest))
            if retry_hold:
                conn.execute("UPDATE jobs SET state='PENDING',hold=NULL WHERE id=? AND "
                             "digest=? AND state='HOLD'", (rid, digest))
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return digests


def claim(conn: sqlite3.Connection, candidates: list[dict], digests: dict[str, str],
          owner: str) -> list[dict]:
    now = time.time()
    conn.execute("BEGIN IMMEDIATE")
    try:
        accepted = []
        for row in candidates:
            rid = row["id"]
            cur = conn.execute(
                "UPDATE jobs SET state='RUNNING',owner=?,lease_until=?,attempts=attempts+1 "
                "WHERE id=? AND digest=? AND (state='PENDING' OR "
                "(state='RUNNING' AND lease_until < ?))",
                (owner, now + LEASE_SECONDS, rid, digests[rid], now))
            if cur.rowcount:
                accepted.append(row)
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return accepted


def finish(conn: sqlite3.Connection, rows: list[dict], owner: str, staged: list[dict],
           holds: dict) -> int:
    by_id = {r["id"]: r for r in staged}
    now = time.time()
    conn.execute("BEGIN IMMEDIATE")
    saved = 0
    try:
        for row in rows:
            rid = row["id"]
            if rid in by_id:
                state, result, hold = ("STAGED_PENDING_DOMAIN_QA",
                                       json.dumps(by_id[rid], ensure_ascii=False), None)
            else:
                state, result, hold = ("HOLD", None, json.dumps(
                    holds.get(rid, {"code": "UNKNOWN_WORKER_FAILURE"})))
            cur = conn.execute(
                "UPDATE jobs SET state=?,result=?,hold=?,owner=NULL,lease_until=NULL "
                "WHERE id=? AND owner=? AND state='RUNNING' AND lease_until>=?",
                (state, result, hold, rid, owner, now))
            saved += cur.rowcount
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return saved


def execute_batch(db: Path, batch: list[dict], digests: dict[str, str],
                  locales: list[str], command: list[str], version: str,
                  timeout: int) -> dict:
    owner = uuid.uuid4().hex
    conn = connect(db)
    try:
        claimed = claim(conn, batch, digests, owner)
    finally:
        conn.close()
    if not claimed:
        return {"claimed": 0, "saved": 0, "workerCalls": 0}
    stop = threading.Event()

    def heartbeat() -> None:
        while not stop.wait(10):
            c = connect(db)
            try:
                c.execute("UPDATE jobs SET lease_until=? WHERE owner=? AND state='RUNNING'",
                          (time.time() + LEASE_SECONDS, owner))
            finally:
                c.close()

    thread = threading.Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        request = {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL",
                   "locales": locales, "records": claimed}
        result, _, staged = run(request, {}, command, version,
                                batch_size=min(MAX_MODEL_MICROBATCH, len(claimed)),
                                workers=1, timeout=timeout)
        c = connect(db)
        try:
            saved = finish(c, claimed, owner, staged, result["holdById"])
        finally:
            c.close()
        return {"claimed": len(claimed), "saved": saved,
                "workerCalls": result["workerCalls"]}
    finally:
        stop.set()
        thread.join(timeout=15)


def export_checkpoint(db: Path, digests: dict[str, str], out: Path) -> int:
    """Portable evidence-only checkpoint for ephemeral runners. No app publication."""
    conn = connect(db)
    try:
        entries = []
        for rid, digest in sorted(digests.items()):
            row = conn.execute("SELECT digest,state,result,hold FROM jobs WHERE id=?",
                               (rid,)).fetchone()
            if row is None or row[0] != digest or row[1] not in (
                    "STAGED_PENDING_DOMAIN_QA", "HOLD"):
                continue
            entries.append({"id": rid, "digest": digest, "state": row[1],
                            "result": json.loads(row[2]) if row[2] else None,
                            "hold": json.loads(row[3]) if row[3] else None})
    finally:
        conn.close()
    write_json(out, {"schemaVersion": 1,
                     "scope": "TECHNICAL_STAGING_CHECKPOINT_NOT_APP_PUBLICATION",
                     "engineVersion": ENGINE_VERSION, "records": entries,
                     "appIntegrated": False, "semanticQa": "NOT_PERFORMED"})
    return len(entries)


def restore_checkpoint(conn: sqlite3.Connection, path: Path,
                       digests: dict[str, str], locales: list[str],
                       retry_hold: bool = False) -> dict:
    """Restore only exact-digest staged/HOLD rows, never RUNNING or integrated.

    Individual corrupt/mismatched rows are discarded, not used as success.
    Duplicate/unknown IDs, malformed metadata and incorrect provenance fail
    the whole snapshot closed before any database mutation.
    """
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if (snapshot.get("schemaVersion") != 1 or
            snapshot.get("engineVersion") != ENGINE_VERSION or
            snapshot.get("scope") != "TECHNICAL_STAGING_CHECKPOINT_NOT_APP_PUBLICATION"
            or snapshot.get("appIntegrated") is not False or
            snapshot.get("semanticQa") != "NOT_PERFORMED"
            or not isinstance(snapshot.get("records"), list)):
        raise ValueError("invalid or untrusted checkpoint scope/version")
    rows = snapshot["records"]
    ids = [r.get("id") if isinstance(r, dict) else None for r in rows]
    if (not all(isinstance(rid, str) and rid in digests for rid in ids)
            or len(ids) != len(set(ids))):
        raise ValueError("duplicate or unknown checkpoint canonical IDs")
    accepted, skipped = [], 0
    for row in rows:
        rid = row["id"]
        if row.get("digest") != digests[rid]:
            skipped += 1
            continue
        if row.get("state") == "STAGED_PENDING_DOMAIN_QA":
            result = row.get("result")
            try:
                validate_output(result, rid, locales)
            except (ValueError, KeyError, TypeError):
                skipped += 1
                continue
            accepted.append((rid, "STAGED_PENDING_DOMAIN_QA",
                             json.dumps(result, ensure_ascii=False), None))
        elif row.get("state") == "HOLD" and retry_hold:
            # Never resurrect a deliberate retry as terminal HOLD.
            skipped += 1
        elif row.get("state") == "HOLD" and isinstance(row.get("hold"), dict):
            accepted.append((rid, "HOLD", None,
                             json.dumps(row["hold"], ensure_ascii=False)))
        else:
            skipped += 1
    conn.execute("BEGIN IMMEDIATE")
    saved = 0
    try:
        for rid, state, result, hold in accepted:
            cur = conn.execute(
                "UPDATE jobs SET state=?,result=?,hold=?,owner=NULL,lease_until=NULL "
                "WHERE id=? AND digest=? AND state='PENDING'",
                (state, result, hold, rid, digests[rid]))
            saved += cur.rowcount
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return {"restored": saved, "ignored": skipped + len(accepted) - saved}


def execute(data: dict, snapshot_path: Path | None, db: Path,
            command: list[str] | None, version: str, batch_size: int,
            workers: int, timeout: int, retry_hold: bool = False,
            checkpoint_in: Path | None = None,
            checkpoint_out: Path | None = None) -> tuple[dict, dict]:
    if not command or not command[0]:
        raise ValueError("explicit local worker required; no generation attempted")
    if workers < 1 or workers > MAX_COORDINATOR_WORKERS or timeout < 1:
        raise ValueError("workers must be 1..8 and timeout must be positive")
    plan_data, groups = plan(data, snapshot_path, batch_size)
    _, locales = validate_input(data)
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db)
    try:
        eligible = [r for group in groups for r in group]
        digests = seed(conn, eligible, locales, command, version, retry_hold)
        restoration = (restore_checkpoint(conn, checkpoint_in, digests, locales,
                                          retry_hold=retry_hold)
                       if checkpoint_in else {"restored": 0, "ignored": 0})
    finally:
        conn.close()
    calls = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(execute_batch, db, group, digests, locales, command,
                               version, timeout) for group in groups]
        for future in as_completed(futures):
            calls += future.result()["workerCalls"]
    conn = connect(db)
    try:
        states, staged, holds = {}, [], {}
        for rid, digest in sorted(digests.items()):
            row = conn.execute("SELECT state,result,hold FROM jobs WHERE id=? AND digest=?",
                               (rid, digest)).fetchone()
            if row is None:
                raise RuntimeError("missing claimed ID " + rid)
            state, result, hold = row
            states[state] = states.get(state, 0) + 1
            if state == "STAGED_PENDING_DOMAIN_QA":
                staged.append(json.loads(result))
            if state == "HOLD":
                holds[rid] = json.loads(hold)
    finally:
        conn.close()
    saved_checkpoint = export_checkpoint(db, digests, checkpoint_out) if checkpoint_out else None
    report = {"schemaVersion": 1, "scope": "TECHNICAL_STAGING_NOT_APP_PUBLICATION",
              "sourceCount": plan_data["sourceCount"],
              "pendingInputCount": len(digests), "batchCount": len(groups),
              "logicalBatchSize": batch_size, "modelMicrobatchCap": MAX_MODEL_MICROBATCH,
              "workerCallsThisRun": calls, "restoredCheckpoint": restoration,
              "portableCheckpointRecords": saved_checkpoint, "stateCounts": states,
              "holdById": holds, "inventoryCounts": plan_data["counts"],
              "integrationSnapshot": plan_data["snapshot"],
              "appIntegratedByOrchestrator": 0,
              "semanticQa": "NOT_PERFORMED", "releasable": False}
    return report, {"schemaVersion": 1, "records": staged}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("inventory", "plan", "run"))
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--integrated-snapshot", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--batch-size", type=int, default=500)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--state", type=Path)
    p.add_argument("--staging", type=Path)
    p.add_argument("--worker-bin")
    p.add_argument("--worker-arg", action="append", default=[])
    p.add_argument("--worker-version", default="none")
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("--retry-hold", action="store_true")
    p.add_argument("--checkpoint-in", type=Path)
    p.add_argument("--checkpoint-out", type=Path)
    args = p.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    if args.mode == "inventory":
        result, _ = inventory(data, args.integrated_snapshot)
        if not result["valid"]:
            if args.output:
                write_json(args.output, result)
            raise SystemExit("duplicate canonical IDs: " + ", ".join(result["duplicateIds"]))
    elif args.mode == "plan":
        result, _ = plan(data, args.integrated_snapshot, args.batch_size)
    else:
        if not args.state or not args.staging or not args.output:
            p.error("run requires --state --staging --output")
        command = [args.worker_bin, *args.worker_arg] if args.worker_bin else None
        result, staged = execute(data, args.integrated_snapshot, args.state, command,
                                 args.worker_version, args.batch_size, args.workers,
                                 args.timeout, args.retry_hold)
        write_json(args.staging, staged)
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
