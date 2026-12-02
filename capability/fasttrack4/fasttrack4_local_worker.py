#!/usr/bin/env python3
"""Explicit local-only bounded Qwen queue executor. NO daemon, network or auto-publish.

Queue persistence requires a persistent local filesystem. GitHub-hosted CI
runners are ephemeral; do not claim cross-run durability without external
approved durable state. Runner never launches by itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from uuid import uuid4

from fasttrack4_engine import Queue, SAFE_ID, sha
from fasttrack4_local_qwen import OfflineQwenBatch, PROMPT_REVISION


def _safe_key(key: str) -> str:
    if not SAFE_ID.fullmatch(key):
        raise ValueError("UNSAFE_JOB_KEY")
    return key


def atomic_receipt(path: Path, receipt: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                     dir=path.parent, prefix=".receipt-") as stream:
        temp = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()


def import_events(queue: Queue, events: list[dict]) -> dict:
    accepted = skipped = superseded = 0
    for event in events:
        key = _safe_key(event.get("key", ""))
        source_hash = event.get("sourceSha256")
        evidence = event.get("evidenceRefs")
        prompt = event.get("prompt")
        if (not isinstance(source_hash, str)
                or len(source_hash) != 64
                or not all(c in "0123456789abcdef" for c in source_hash)
                or not isinstance(evidence, list) or not evidence
                or not all(isinstance(e, str) and e.strip() for e in evidence)
                or not isinstance(prompt, str) or not prompt.strip()):
            raise ValueError("SOURCE_EVIDENCE_AND_PROMPT_REQUIRED")
        payload = {"prompt": prompt, "evidenceRefs": evidence}
        action = queue.enqueue(key, source_hash, payload)
        if action in ("ENQUEUED", "SUPERSEDED"):
            accepted += 1
            superseded += int(action == "SUPERSEDED")
        else:
            skipped += 1
    return {"enqueued": accepted, "supersededActiveLeases": superseded, "idempotentReused": skipped,
            "automaticPublicationAllowed": False}


def reconcile_model_epoch(queue: Queue, model: OfflineQwenBatch) -> dict:
    """On explicit model/config changes, requeue old DONE work atomically.

    A new GGUF model must never reuse accepted draft receipts from older
    weights. Stale leased workers cannot acknowledge a superseded epoch.
    """
    digest = model._model_sha256()
    if digest is None:
        return {"modelAvailable": False, "modelEpochChanged": False,
                "jobsRequeued": 0, "modelSha256": None, "modelEpoch": None}
    epoch = sha({"promptRevision": PROMPT_REVISION, "modelSha256": digest,
                "context": model.context, "maxTokens": model.max_tokens,
                "gpuLayers": model.gpu_layers, "temperature": 0.15,
                "topP": 0.85})
    queue.db.execute("CREATE TABLE IF NOT EXISTS worker_model_epoch "
                     "(name TEXT PRIMARY KEY, digest TEXT NOT NULL)")
    queue.db.execute("BEGIN IMMEDIATE")
    try:
        row=queue.db.execute(
            "SELECT digest FROM worker_model_epoch WHERE name='local-qwen'").fetchone()
        changed=(row is None or row[0] != epoch)
        requeued=0
        if changed:
            updated=queue.db.execute("""UPDATE jobs SET status='PENDING',
                lease_until=0,worker=NULL,attempt=attempt+1,
                result_sha=NULL,error=NULL,updated=?
                WHERE status IN ('DONE','LEASED')
                   OR (status='HOLD' AND error='HOLD_MODEL_ERROR')""",
                (time.time(),))
            requeued=updated.rowcount
            queue.db.execute("""INSERT INTO worker_model_epoch(name,digest)
                VALUES('local-qwen',?)
                ON CONFLICT(name) DO UPDATE SET digest=excluded.digest""",(epoch,))
        queue.db.execute("COMMIT")
        return {"modelAvailable": True, "modelEpochChanged": changed,
                "jobsRequeued": requeued, "modelSha256": digest, "modelEpoch": epoch}
    except BaseException:
        queue.db.execute("ROLLBACK")
        raise


def execute(queue: Queue, model: OfflineQwenBatch, destination: Path,
            limit: int = 100, worker: str | None = None) -> dict:
    if not 1 <= limit <= 100:
        raise ValueError("LIMIT_MUST_BE_1_TO_100")
    worker = worker or ("local-" + uuid4().hex)
    model_state = reconcile_model_epoch(queue, model)
    done = held = 0
    for _ in range(limit):
        task = queue.claim(worker=worker, lease_seconds=600)
        if task is None:
            break
        try:
            source = task["sourceSha256"]
            key = _safe_key(task["key"])
            evidence = task["payload"].get("evidenceRefs")
            prompt = task["payload"].get("prompt")
            if not isinstance(evidence, list) or not evidence or not isinstance(prompt, str):
                raise ValueError("UNBOUND_OR_UNVERIFIED_TASK")
            revision = sha({"prompt": prompt, "evidenceRefs": evidence,
                            "modelEpoch": model_state["modelEpoch"]})
            path = destination / (key + "-" + source + "-" + revision + ".json")
            old = None
            if path.exists():
                existing = json.loads(path.read_text(encoding="utf-8"))
                if existing.get("key") != key or existing.get("sourceSha256") != source:
                    raise ValueError("RECEIPT_IDENTITY_MISMATCH")
                old = {key: existing.get("draft", {})}
            outcome = model.process([{"key": key, "sourceSha256": source,
                                      "prompt": prompt}], existing=old)
            draft = outcome["records"][key]
            receipt = {"schemaVersion": 1, "key": key, "sourceSha256": source,
                       "modelEpoch": model_state["modelEpoch"],
                       "evidenceRefs": evidence, "draft": draft,
                       "automaticPublicationAllowed": False,
                       "imageRightsCertified": False,
                       "domainQaCompleted": False}
            if draft["status"] != "DRAFT_REQUIRES_DOMAIN_QA":
                if queue.finish(task, error=draft["status"]):
                    held += 1
                continue
            atomic_receipt(path, receipt)
            result_sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if queue.finish(task, result_sha=result_sha):
                done += 1
        except Exception as exc:
            if queue.finish(task, error=type(exc).__name__):
                held += 1
    return {"mode": "EXPLICIT_USER_LOCAL_ONLY", "done": done, "held": held,
            "queueStates": queue.counts(), "modelEpoch": model_state,
            "modelLoads": model.model_loads,
            "modelDrafts": model.executed, "cachedDrafts": model.reused,
            "runtimePublished": False, "automatedCertification": False}


def main():
    parser = argparse.ArgumentParser(description="Explicit local-only Qwen queue and receipts")
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--events", type=Path,
                        help="JSON array of source-authorized prompt events")
    parser.add_argument("--model", type=Path,
                        help="Local GGUF path, required when processing")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--gpu-layers", type=int, default=0)
    args = parser.parse_args()
    q = Queue(args.db)
    try:
        added = None
        if args.events:
            payload = json.loads(args.events.read_text(encoding="utf-8"))
            if not isinstance(payload, list):
                raise ValueError("EVENTS_INPUT_NOT_ARRAY")
            added = import_events(q, payload)
        if args.model:
            model = OfflineQwenBatch(args.model, gpu_layers=args.gpu_layers)
            summary = execute(q, model, args.out, args.limit)
        else:
            summary = {"mode": "ENQUEUE_ONLY_NO_INFERENCE", "queueStates": q.counts(),
                       "runtimePublished": False}
        summary["events"] = added
        print("FASTTRACK4_LOCAL_QUEUE", json.dumps(summary, ensure_ascii=False, sort_keys=True))
    finally:
        q.close()


if __name__ == "__main__":
    main()
