#!/usr/bin/env python3
"""Fast Track 4.1 -- offline editorial delta, transactional staging and durable queue.

Pure Python standard library. No network, model calls, filesystem scanning of
private media, paid API, runtime install, publication or implicit certification.
Consumers adapt their existing catalog contract to this *planning* interface.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import time
from typing import Any

VERSION = "app-factory-fasttrack4-v1"
LOCALES = ("en", "it", "es", "fr", "de", "pt")
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\Z")
PLACEHOLDER = re.compile(r"\b(?:TODO|TBD)\b|\blorem\s+ipsum\b|\[(?:TRANSLATE|PLACEHOLDER)\]")
ALLOWED = frozenset({"RESEARCH_ONLY", "DRAFT", "REVIEWED", "PUBLISHED", "HOLD"})
MAX_TEXT_CHARS = 100_000


def canonical(obj: object) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def sha(obj: object) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


def validate(row: dict, locales: tuple[str, ...] = LOCALES) -> list[str]:
    """Structural QA only. Never certifies truth, translation, culinary or rights."""
    issues = []
    if not isinstance(row, dict):
        return ["ROW_NOT_OBJECT"]
    rid = row.get("id")
    if not isinstance(rid, str) or not SAFE_ID.fullmatch(rid):
        issues.append("INVALID_ID")
    if row.get("status") not in ALLOWED:
        issues.append("INVALID_STATUS")
    if row.get("approvedForRuntime") is not False:
        issues.append("RUNTIME_APPROVAL_NOT_ALLOWED")
    facts = row.get("canonical")
    if not isinstance(facts, dict) or not facts:
        issues.append("MISSING_CANONICAL_FACTS")
    sources = row.get("sources")
    if not isinstance(sources, list) or not sources:
        issues.append("MISSING_PROVENANCE")
    else:
        for index, source in enumerate(sources):
            if (not isinstance(source, dict) or not isinstance(source.get("ref"), str)
                    or not source.get("ref", "").strip()):
                issues.append("INVALID_SOURCE_REF:" + str(index))
    translations = row.get("locales")
    if not isinstance(translations, dict) or set(translations) != set(locales):
        issues.append("LOCALE_COVERAGE")
    else:
        for locale in locales:
            value = translations[locale]
            if isinstance(value, dict):
                if not value or not any(isinstance(v, str) and v.strip() for v in value.values()):
                    issues.append("EMPTY_LOCALE:" + locale)
                raw = canonical(value).decode("utf-8")
            elif isinstance(value, str) and value.strip():
                raw = value
            else:
                issues.append("EMPTY_LOCALE:" + locale)
                continue
            if len(raw) > MAX_TEXT_CHARS:
                issues.append("LOCALE_TOO_LARGE:" + locale)
            if PLACEHOLDER.search(raw):
                issues.append("PLACEHOLDER:" + locale)
    return sorted(set(issues))


def inventory(rows: list[dict], locales: tuple[str, ...] = LOCALES) -> dict:
    by_id: dict[str, dict] = {}
    holds: list[dict] = []
    for row in rows:
        rid = row.get("id", "") if isinstance(row, dict) else ""
        issues = validate(row, locales)
        if rid in by_id:
            holds.append({"id": rid, "issues": ["DUPLICATE_ID"]})
            continue
        if issues:
            holds.append({"id": rid, "issues": issues})
            continue
        locale_data = row["locales"]
        facts = {"canonical": row["canonical"], "sources": row["sources"],
                 "status": row["status"], "rights": row.get("rights"),
                 "sourceRevision": row.get("sourceRevision")}
        facts_sha = sha(facts)
        # Each text digest is separate from facts dependency.
        local_sha = {lang: sha({"format": VERSION, "id": rid, "locale": lang,
                               "value": locale_data[lang]}) for lang in locales}
        by_id[rid] = {"canonicalSha256": facts_sha, "localeSha256": local_sha,
                      "derivedSha256": {lang: sha({"canonical": facts_sha,
                                                   "locale": local_sha[lang]})
                                        for lang in locales},
                      "contentSha256": sha(row)}
    return {"schemaVersion": 1, "engineVersion": VERSION,
            "requiredLocales": list(locales), "items": dict(sorted(by_id.items())),
            "held": sorted(holds, key=lambda x: str(x["id"])),
            "valid": len(by_id), "heldCount": len(holds),
            "semanticallyCertified": False, "runtimePublished": False}


def plan(previous: dict | None, current: dict) -> dict:
    """Changed source facts -> revalidate every locale. Deleted IDs -> HOLD only."""
    if current.get("engineVersion") != VERSION or current.get("schemaVersion") != 1:
        raise ValueError("CURRENT_INVENTORY_INVALID")
    if previous is not None and (
        previous.get("engineVersion") != VERSION or
        previous.get("requiredLocales") != current.get("requiredLocales") or
        previous.get("schemaVersion") != 1
    ):
        raise ValueError("PREVIOUS_INVENTORY_INCOMPATIBLE")
    old = previous["items"] if previous else {}
    new = current["items"]
    affected: list[dict] = []
    reused = 0
    for rid in sorted(new):
        now = new[rid]
        before = old.get(rid)
        for locale in current["requiredLocales"]:
            if before is None:
                cause = "NEW_ID"
            elif now["canonicalSha256"] != before["canonicalSha256"]:
                cause = "FACTS_OR_PROVENANCE_CHANGED"
            elif now["localeSha256"][locale] != before["localeSha256"][locale]:
                cause = "LOCALIZED_TEXT_CHANGED"
            else:
                reused += 1
                continue
            affected.append({"id": rid, "locale": locale,
                             "sha256": now["derivedSha256"][locale], "reason": cause,
                             "needsSemanticQA": True})
    removed = sorted(set(old) - set(new))
    return {"schemaVersion": 1, "engineVersion": VERSION,
            "affected": affected, "reused": reused,
            "removedHeld": removed,
            "held": current.get("held", []),
            "total": len(new) * len(current["requiredLocales"]),
            "automaticPublicationAllowed": False,
            "previousApprovalReused": False}


def cohorts(affected: list[dict], batch_size: int = 100) -> list[list[dict]]:
    if batch_size < 1 or batch_size > 1000:
        raise ValueError("INVALID_BATCH_SIZE")
    # Keep one ID together; split on ID boundaries, not independent translations.
    by_id = {}
    for task in affected:
        by_id.setdefault(task["id"], []).append(task)
    ordered = [by_id[rid] for rid in sorted(by_id)]
    return [sum(ordered[i:i + batch_size], []) for i in range(0, len(ordered), batch_size)]


def stage(plan_doc: dict, out_root: Path) -> Path:
    """Atomically materialize an *unpublished* immutable JSON task cohort.

    Never touches app assets. Atomic rename ensures partial batches aren't read.
    """
    if plan_doc.get("automaticPublicationAllowed") is not False:
        raise ValueError("UNSAFE_PUBLICATION_FLAG")
    out_root = Path(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    identity = sha(plan_doc)
    dest = out_root / identity
    if dest.exists():
        existing = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
        if existing["planSha256"] != identity:
            raise ValueError("STAGED_PLAN_IDENTITY_COLLISION")
        return dest
    tmp = Path(tempfile.mkdtemp(prefix=".fasttrack4-", dir=out_root))
    try:
        for number, group in enumerate(cohorts(plan_doc["affected"]), 1):
            (tmp / ("cohort_%04d.json" % number)).write_bytes(
                canonical({"schemaVersion": 1, "tasks": group,
                           "automaticPublicationAllowed": False}) + b"\n")
        receipt = {"schemaVersion": 1, "planSha256": identity,
                   "affected": len(plan_doc["affected"]), "cohorts": len(cohorts(plan_doc["affected"])),
                   "removedHeld": plan_doc["removedHeld"],
                   "automaticPublicationAllowed": False}
        (tmp / "manifest.json").write_bytes(canonical(receipt) + b"\n")
        try:
            os.rename(tmp, dest)
        except FileExistsError:
            # Competing writer may have published same immutable identity.
            shutil.rmtree(tmp)
            if json.loads((dest / "manifest.json").read_text())["planSha256"] != identity:
                raise ValueError("CONCURRENT_STAGING_CONFLICT")
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return dest


class Queue:
    """Durable SQLite task leases. No internal worker, scheduler or cloud service."""
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), isolation_level=None, timeout=15)
        self.db.execute("PRAGMA busy_timeout=15000")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""
          CREATE TABLE IF NOT EXISTS jobs(
            job_key TEXT PRIMARY KEY, source_sha TEXT NOT NULL, payload TEXT NOT NULL,
            status TEXT NOT NULL, lease_until REAL NOT NULL DEFAULT 0,
            worker TEXT, attempt INTEGER NOT NULL DEFAULT 0,
            result_sha TEXT, error TEXT, updated REAL NOT NULL)""")

    def close(self):
        self.db.close()

    def enqueue(self, key: str, source_hash: str, payload: dict) -> str:
        if not SAFE_ID.fullmatch(key) or not re.fullmatch(r"[a-f0-9]{64}", source_hash):
            raise ValueError("INVALID_JOB_IDENTITY")
        now = time.time()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            payload_bytes = canonical(payload).decode("utf-8")
            old = self.db.execute(
                "SELECT source_sha,status,lease_until,payload FROM jobs WHERE job_key=?", (key,)
            ).fetchone()
            if old and old[0] == source_hash and old[3] == payload_bytes:
                action = "REUSED"
            else:
                # A changed prompt/evidence revision supersedes a live lease.
                # Old worker ACK is rejected; the new intent is durable PENDING,
                # not silently lost due to an in-progress original invocation.
                superseded = bool(old and old[1] == "LEASED" and old[2] > now)
                self.db.execute("""INSERT INTO jobs(job_key,source_sha,payload,status,updated)
                  VALUES(?,?,?,'PENDING',?) ON CONFLICT(job_key) DO UPDATE SET
                  source_sha=excluded.source_sha,payload=excluded.payload,status='PENDING',
                  lease_until=0,worker=NULL,attempt=jobs.attempt+1,result_sha=NULL,error=NULL,
                  updated=excluded.updated""", (key, source_hash, payload_bytes, now))
                action = "SUPERSEDED" if superseded else "ENQUEUED"
            self.db.execute("COMMIT")
            return action
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def claim(self, worker: str, lease_seconds: int = 60) -> dict | None:
        if not worker or lease_seconds < 1 or lease_seconds > 3600:
            raise ValueError("INVALID_LEASE")
        now = time.time()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("""SELECT job_key,source_sha,payload,attempt FROM jobs
              WHERE status='PENDING' OR (status='LEASED' AND lease_until<?)
              ORDER BY updated,job_key LIMIT 1""", (now,)).fetchone()
            if row is None:
                self.db.execute("COMMIT")
                return None
            self.db.execute("""UPDATE jobs SET status='LEASED',lease_until=?,worker=?,
              attempt=attempt+1,updated=? WHERE job_key=?""",
                (now + lease_seconds, worker, now, row[0]))
            self.db.execute("COMMIT")
            return {"key": row[0], "sourceSha256": row[1],
                    "payload": json.loads(row[2]), "attempt": row[3] + 1,
                    "worker": worker}
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def finish(self, task: dict, result_sha: str | None = None,
               error: str | None = None) -> bool:
        if result_sha is not None and not re.fullmatch(r"[a-f0-9]{64}", result_sha):
            raise ValueError("INVALID_RESULT_HASH")
        if result_sha is None and not error:
            raise ValueError("SUCCESS_REQUIRES_OUTPUT_HASH_OR_HOLD_REASON")
        status = "HOLD" if error else "DONE"
        row = self.db.execute("""UPDATE jobs SET status=?,result_sha=?,error=?,
          lease_until=0,worker=NULL,updated=?
          WHERE job_key=? AND source_sha=? AND status='LEASED'
          AND worker=? AND attempt=? AND lease_until>?""",
          (status, result_sha, error, time.time(), task["key"], task["sourceSha256"],
           task["worker"], task["attempt"], time.time()))
        return row.rowcount == 1

    def counts(self) -> dict:
        return dict(self.db.execute("SELECT status,COUNT(*) FROM jobs GROUP BY status"))


def cli() -> None:
    parser = argparse.ArgumentParser(description="Offline, non-publishing editorial delta planning")
    parser.add_argument("--records", type=Path, required=True,
                        help="JSON array of normalized records from a per-app adapter")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    raw = json.loads(args.records.read_text(encoding="utf-8"))
    rows = raw["records"] if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        raise SystemExit("INPUT_RECORDS_NOT_ARRAY")
    current = inventory(rows)
    previous = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous else None
    diff = plan(previous, current)
    report = {"inventory": current, "plan": diff}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(canonical(report) + b"\n")
    if args.stage:
        stage(diff, args.stage)
    print("FASTTRACK4_INVENTORY", json.dumps({
        "valid": current["valid"], "hold": current["heldCount"],
        "affectedLocales": len(diff["affected"]), "reused": diff["reused"],
        "removedHeld": len(diff["removedHeld"]), "runtimePublished": False}))
    if current["heldCount"]:
        raise SystemExit(2)


if __name__ == "__main__":
    cli()
