#!/usr/bin/env python3
"""Fast Track IA 4.3: a REAL single-entrypoint, offline Core-only executor.

Given one complete trusted normalized source snapshot, it reconciles the
persistent index, constructs an exact atomic delta, invokes versioned source-
only QA/compilers in bounded serial/parallel batches and writes a report.

This is not a consumer-app compiler, automatic translation/model runner,
source provenance certification, or publisher. It intentionally scans the
complete input once on every invocation to detect missed upstream changes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Callable

from fasttrack4_engine import LOCALES, canonical, sha
from fasttrack4_incremental import (FastTrack42, checked_row, facts_of,
                                    ConflictError, CacheIntegrityError)
from fasttrack4_delta_benchmark import structural_qa, isolated_compile
from fasttrack4_parallel import run_parallel

ACTIVATION_VERSION = "app-factory-fasttrack4-activation-v1"
# Bind the default isolated handlers to their actual file bytes. A code
# change cannot silently reuse old default QA/compiler cache entries.
_HANDLER_SHA = hashlib.sha256(Path(__file__).with_name(
    "fasttrack4_delta_benchmark.py").read_bytes()).hexdigest()[:20]
DEFAULT_QA_VERSION = "fasttrack43-structural-qa-v1-" + _HANDLER_SHA
DEFAULT_COMPILER_VERSION = "fasttrack43-source-only-compiler-v1-" + _HANDLER_SHA
MAX_INPUT_ROWS = 20000


def _snapshot(rows: list[dict]) -> dict[str, dict]:
    """Full trusted snapshot verification: never trust cached or partial source."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_INPUT_ROWS:
        raise ConflictError("INVALID_FULL_SOURCE_ROW_COUNT")
    result = {}
    for row in rows:
        rid = checked_row(row)
        if rid in result:
            raise ConflictError("DUPLICATE_SOURCE_ID:" + rid)
        result[rid] = row
    return result


def _read_rows(path: Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw.get("records") if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        raise ConflictError("SOURCE_RECORDS_NOT_ARRAY")
    return rows


def _atomic_report(path: Path, data: dict) -> None:
    import tempfile
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".fasttrack43-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(canonical(data) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def _memory_budget_bytes() -> int:
    """Bound to cgroup v2 where available; never assume physical host == runner."""
    budgets = []
    try:
        raw = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        current = int(Path("/sys/fs/cgroup/memory.current").read_text().strip())
        if raw.isdigit():
            budgets.append(max(0, int(raw) - current))
    except (OSError, ValueError):
        pass
    try:
        with Path("/proc/meminfo").open() as stream:
            for line in stream:
                if line.startswith("MemAvailable:"):
                    budgets.append(int(line.split()[1]) * 1024)
                    break
    except (OSError, ValueError, IndexError):
        pass
    return min(budgets) if budgets else 512 * 1024 * 1024


def choose_workers(pending: int, *, cpu_available: int | None = None,
                   memory_available: int | None = None,
                   requested: int | str = "auto") -> int:
    if isinstance(requested, str) and requested != "auto":
        try:
            requested = int(requested)
        except ValueError as exc:
            raise ValueError("WORKERS_MUST_BE_AUTO_OR_1_TO_4") from exc
    if requested != "auto":
        if not isinstance(requested, int) or not 1 <= requested <= 4:
            raise ValueError("WORKERS_MUST_BE_AUTO_OR_1_TO_4")
        return requested
    if pending < 12:
        return 1
    if cpu_available is None:
        try:
            cpu_available = len(os.sched_getaffinity(0))
        except (AttributeError, OSError):
            cpu_available = os.cpu_count() or 1
    if memory_available is None:
        memory_available = _memory_budget_bytes()
    # Pure Python thread callbacks can be GIL-limited: this is a safe upper
    # bound, not a promise of CPU scaling. Avoid oversubscription on CI.
    resource_cap = min(4, max(1, cpu_available),
                       max(1, int(memory_available // (256 * 1024 * 1024))))
    if pending < 48:
        return min(2, resource_cap)
    return resource_cap


def derive_events(store: FastTrack42, current: dict[str, dict]) -> list[dict]:
    """Full source vs index comparison with no hidden/unknown field shortcut."""
    existing = {rid: (hash_value, bool(active))
                for rid, hash_value, active in store.db.execute(
                    "SELECT id,content_sha,active FROM records")}
    changes: list[dict] = []
    for rid in sorted(current):
        incoming = current[rid]
        if rid not in existing:
            changes.append({"op":"upsert","id":rid,"record":incoming})
            continue
        old_hash, active = existing[rid]
        if active and sha(incoming) == old_hash:
            continue
        previous, _, _, _ = store._get_record(rid)
        if not active or facts_of(previous) != facts_of(incoming):
            changes.append({"op":"upsert","id":rid,
                            "expectedContentSha256":old_hash,"record":incoming})
            continue
        # The dependency DAG sees only the indexed canonical/source/rights
        # and per-locale values. Any other changes MUST fail closed.
        extra_old = {key:value for key,value in previous.items()
                     if key != "locales" and key not in facts_of(previous)}
        extra_new = {key:value for key,value in incoming.items()
                     if key != "locales" and key not in facts_of(incoming)}
        if extra_old != extra_new:
            raise ConflictError("UNTRACKED_RECORD_METADATA_CHANGED:" + rid)
        for lang in LOCALES:
            if previous["locales"][lang] != incoming["locales"][lang]:
                changes.append({"op":"locale","id":rid,"locale":lang,
                                "expectedLocaleSha256":store.locale_hash(rid,lang),
                                "value":incoming["locales"][lang]})
    for rid in sorted(existing):
        if rid not in current and existing[rid][1]:
            changes.append({"op":"remove","id":rid,
                            "expectedContentSha256":existing[rid][0]})
    return changes


def reconcile(store: FastTrack42, rows: list[dict],
              source_revision: str) -> dict:
    """Either bootstrap or prove and atomically apply the full-snapshot delta."""
    if not isinstance(source_revision,str) or not source_revision.strip():
        raise ConflictError("TRUSTED_SOURCE_REVISION_REQUIRED")
    current = _snapshot(rows)
    if store.revision == 0:
        outcome = store.bootstrap(list(current.values()),
                                  source_revision=source_revision)
        verified = store.verify_full(rows)
        return {"mode":"BOOTSTRAP_COMPLETE_SOURCE",
                "affectedLocaleSlots":len(current)*len(LOCALES),
                "sourceEvents":len(current),"removedHeld":[],
                "revision":store.revision, "reconciliation":verified,
                "sourceUnchanged":False,"eventFastPathUsed":False}
    events = derive_events(store,current)
    old_source_revision = store._meta("sourceRevision")
    if old_source_revision == source_revision and events:
        raise ConflictError("SOURCE_REVISION_REUSED_FOR_CHANGED_CONTENT")
    if events or old_source_revision != source_revision:
        # Even a new source revision with bytewise-identical records is an
        # explicit no-op policy event to preserve the trusted revision chain.
        if not events:
            events = [{"op":"policy","scope":"qa",
                       "expectedVersion":store._meta("qaVersion"),
                       "version":store._meta("qaVersion")}]
        event_id = sha({"sourceRevision":source_revision,"expected":store.revision,
                       "changes":events})
        result = store.apply_batch(event_id=event_id,
                                   expected_revision=store.revision,
                                   source_revision=source_revision,
                                   changes=events)
        affected = result["affectedLocales"]
        removed = result["removedHeld"]
    else:
        affected, removed = 0, []
    verified = store.verify_full(rows)
    return {"mode":"FULL_SNAPSHOT_INCREMENTAL_RECONCILIATION",
            "sourceEvents":len(events) if (events or old_source_revision != source_revision) else 0,
            "affectedLocaleSlots":affected,"removedHeld":removed,
            "sourceUnchanged":not bool(affected or removed),
            "revision":store.revision,"reconciliation":verified,
            "eventFastPathUsed":False}


def _ensure_handler_versions(store: FastTrack42,
                             qa_version: str,
                             compiler_version: str) -> dict:
    """Advance cache policy versions even when source content is unchanged."""
    if not qa_version or not compiler_version:
        raise ConflictError("EXPLICIT_STAGE_VERSIONS_REQUIRED")
    changes = []
    for scope, wanted, key in [
            ("qa",qa_version,"qaVersion"),("compiler",compiler_version,"compilerVersion")]:
        prior = store._meta(key)
        if prior != wanted:
            changes.append({"op":"policy","scope":scope,
                            "expectedVersion":prior,"version":wanted})
    if not changes:
        return {"updated":False,"invalidatedLocales":0}
    event_id = sha({"stagePolicies":changes,"sourceRevision":store._meta("sourceRevision"),
                   "expected":store.revision})
    result = store.apply_batch(event_id=event_id,
                               expected_revision=store.revision,
                               source_revision=store._meta("sourceRevision"),
                               changes=changes)
    return {"updated":True,"invalidatedLocales":result["affectedLocales"]}


def activate(state_dir: Path, rows: list[dict], *,
             source_revision: str,
             qa: Callable = structural_qa,
             compile_artifact: Callable = isolated_compile,
             qa_version: str = DEFAULT_QA_VERSION,
             compiler_version: str = DEFAULT_COMPILER_VERSION,
             workers: str | int = "auto", batch_size: int = 100,
             max_batches: int | None = None) -> dict:
    """End-to-end source-only activation with real pending artifact execution.

    max_batches allows intentionally interrupted work; next call resumes it.
    Model calls, file publication and domain-certified QA are not enabled.
    """
    if not isinstance(batch_size,int) or not 1 <= batch_size <= 1000:
        raise ValueError("BATCH_SIZE_MUST_BE_1_TO_1000")
    if max_batches is not None and (not isinstance(max_batches,int)
                                     or not 0 <= max_batches <= 100000):
        raise ValueError("INVALID_MAX_BATCHES")
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter_ns()
    metrics = {"compiled":0,"held":0,"qaComputed":0,
               "qaCacheHits":0,"artifactsComputed":0,"artifactCacheHits":0,
               "submittedLocales":0,"failures":[]}
    with FastTrack42(state_dir/"index.sqlite3",state_dir/"cas") as store:
        snap = reconcile(store, rows, source_revision)
        policy = _ensure_handler_versions(store,qa_version,compiler_version)
        # Policy events do not change source facts. Source completeness was
        # checked against the exact normalized snapshot above.
        scan_ms = (time.perf_counter_ns()-start)/1e6
        work = store.db.execute(
            "SELECT COUNT(*) FROM pending WHERE state='PENDING'").fetchone()[0]
        effective_workers = choose_workers(work,requested=workers)
        batches = 0
        while work and (max_batches is None or batches < max_batches):
            began = time.perf_counter_ns()
            if effective_workers == 1:
                result = store.run_pending(qa=qa,compile_artifact=compile_artifact,
                                           limit=batch_size)
            else:
                result = run_parallel(store,qa=qa,compile_artifact=compile_artifact,
                                      workers=effective_workers,limit=batch_size)
            for key in ("compiled","held","qaComputed","qaCacheHits",
                        "artifactsComputed","artifactCacheHits"):
                metrics[key] += result[key]
            metrics["submittedLocales"] += (result.get("submittedLocales")
                                             or result["compiled"]+result["held"])
            metrics["failures"].extend(result["failures"])
            batches += 1
            if result["compiled"] == 0 and result["held"] == 0:
                raise ConflictError("NO_PROGRESS_IN_SOURCE_ONLY_COMPILER")
            work = store.db.execute(
                "SELECT COUNT(*) FROM pending WHERE state='PENDING'").fetchone()[0]
        snapshot = store.stats()
        held_total = snapshot["pending"].get("HOLD",0)
        t=(time.perf_counter_ns()-start)/1e6
        # Distinguish unchanged source slots from verified stage cache hits.
        total_slots = snapshot["localeSlots"]
        return {"schemaVersion":1,"activationVersion":ACTIVATION_VERSION,
                "sourceMode":snap["mode"],
                "sourceReconciliationPassed":True,
                "sourceRevision":source_revision,
                "sourceEvents":snap["sourceEvents"],
                "changedLocaleSlots":snap["affectedLocaleSlots"],
                "unchangedSourceSlots":max(0,total_slots-snap["affectedLocaleSlots"]),
                "removedHeld":snap["removedHeld"],
                "policyInvalidatedLocales":policy["invalidatedLocales"],
                "policyUpdated":policy["updated"],
                "indexRevision":snapshot["revision"],
                "activeRecords":snapshot["activeIds"],
                "localeSlots":total_slots,
                "effectiveWorkers":effective_workers,
                "batchesExecuted":batches,
                "stage":metrics,
                "stageCacheHitsActual":metrics["qaCacheHits"]+metrics["artifactCacheHits"],
                "stagedArtifacts":snapshot["stagedArtifacts"],
                "pendingAfter":work,
                "heldAfter":held_total,
                "allTasksTerminal":work==0,
                "stageQaIsStructuralOnly":True,
                "domainQaCertified":False,
                "modelInferencePerformed":False,
                "runtimePublished":False,
                "timingsMs":{"sourceScanAndPolicy":round(scan_ms,3),
                             "allStages":round(max(0,t-scan_ms),3),
                             "total":round(t,3)}}


def main(argv: list[str] | None = None) -> dict:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir",type=Path,required=True)
    parser.add_argument("--records",type=Path,required=True,
                        help="Complete trusted normalized source snapshot")
    parser.add_argument("--source-revision",required=True)
    parser.add_argument("--workers",default="auto")
    parser.add_argument("--batch-size",type=int,default=100)
    parser.add_argument("--max-batches",type=int)
    parser.add_argument("--report",type=Path)
    args=parser.parse_args(argv)
    report=activate(args.state_dir,_read_rows(args.records),
                    source_revision=args.source_revision,
                    workers=args.workers,batch_size=args.batch_size,
                    max_batches=args.max_batches)
    if args.report:
        _atomic_report(args.report,report)
    print("FASTTRACK43_ACTIVATION",json.dumps(report,ensure_ascii=False,sort_keys=True))
    if report["heldAfter"]:
        raise SystemExit(2)
    return report


if __name__=="__main__":
    main()
