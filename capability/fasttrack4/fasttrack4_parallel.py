#!/usr/bin/env python3
"""Fast Track 4.2 bounded parallel pure-stage executor.

SQLite and content-addressed writes remain serialized on the caller thread;
only independent, pure, caller-supplied QA/compile functions run concurrently.
No network, daemon, cloud API, GPU reservation or automatic app publication.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from typing import Callable

from fasttrack4_engine import canonical, sha
from fasttrack4_incremental import FastTrack42, ENGINE_REVISION, ConflictError


def _parallel_results(work: list[dict], fn: Callable, workers: int) -> dict:
    if not work:
        return {}
    results = {}
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="fasttrack42") as pool:
        future_map = {pool.submit(fn, task): (task["id"], task["lang"])
                      for task in work}
        for fut in as_completed(future_map):
            key = future_map[fut]
            try:
                results[key] = (fut.result(), None)
            except Exception as exc:
                results[key] = (None, type(exc).__name__)
    return results


def run_parallel(store: FastTrack42, *,
                 qa: Callable[[dict, str], dict],
                 compile_artifact: Callable[[dict, str, dict], bytes],
                 workers: int = 4,
                 limit: int = 100) -> dict:
    """Process up to limit individual locale slots with bounded concurrency.

    Caller attests QA/compiler are deterministic and thread-safe. Cache integrity
    and versioned pending-row CAS remain mandatory. No retries on HOLD.
    """
    if not 1 <= workers <= 4 or not 1 <= limit <= 1000:
        raise ValueError("BOUNDED_WORKER_AND_BATCH_LIMITS")
    if not callable(qa) or not callable(compile_artifact):
        raise ValueError("EXPLICIT_STAGE_HANDLERS_REQUIRED")
    pending = store.db.execute("""SELECT id,lang,revision FROM pending
        WHERE state='PENDING' ORDER BY revision,id,lang LIMIT ?""",
        (limit,)).fetchall()
    staged = {}
    qa_misses = []
    failed: list[dict] = []
    qa_hits = compiled_hits = qa_computed = compiled_computed = 0
    completed = held = 0

    def hold(job: dict, reason: str) -> None:
        nonlocal held
        row = store.db.execute("UPDATE pending SET state='HOLD',reason=? "
                               "WHERE id=? AND lang=? AND revision=? AND state='PENDING'",
                               (reason, job["id"], job["lang"], job["revision"]))
        if row.rowcount:
            held += 1
            failed.append({"id": job["id"], "locale": job["lang"],
                           "errorType": reason})

    for rid, lang, rev in pending:
        task = {"id": rid, "lang": lang, "revision": rev}
        try:
            record, facts_hash, _, active = store._get_record(rid)
            if not active:
                raise ConflictError("INACTIVE_SOURCE")
            text_hash = store.locale_hash(rid, lang)
            qa_key = sha({"engine": ENGINE_REVISION, "stage": "qa",
                          "version": store._meta("qaVersion"),
                          "facts": facts_hash, "locale": text_hash,
                          "id": rid, "lang": lang})
            task.update(record=record, facts=facts_hash, localeHash=text_hash,
                        qaKey=qa_key)
            cached = store._get_cached("qa", qa_key)
            if cached is None:
                qa_misses.append(task)
            else:
                task["qaBytes"] = cached
                qa_hits += 1
            staged[(rid, lang)] = task
        except Exception as exc:
            hold(task, type(exc).__name__)

    def invoke_qa(task):
        result = qa(task["record"], task["lang"])
        if not isinstance(result, dict) or "status" not in result:
            raise ValueError("INVALID_QA_HANDLER_RESULT")
        return canonical(result)

    evaluated = _parallel_results(qa_misses, invoke_qa, workers)
    for task in qa_misses:
        payload, error = evaluated[(task["id"], task["lang"])]
        if error:
            hold(task, error)
            staged.pop((task["id"], task["lang"]), None)
            continue
        try:
            store._cache_put("qa", task["qaKey"], payload)
            task["qaBytes"] = payload
            qa_computed += 1
        except Exception as exc:
            hold(task, type(exc).__name__)
            staged.pop((task["id"], task["lang"]), None)

    compile_misses = []
    for key in sorted(staged):
        task = staged[key]
        if "qaBytes" not in task:
            continue
        try:
            result = json.loads(task["qaBytes"])
            if result.get("status") != "PASS":
                hold(task, "DOMAIN_QA_HOLD")
                continue
            task["qaResult"] = result
            artifact_key = sha({"engine": ENGINE_REVISION, "stage": "compiler",
                                "version": store._meta("compilerVersion"),
                                "qa": hashlib.sha256(task["qaBytes"]).hexdigest(),
                                "facts": task["facts"],
                                "locale": task["localeHash"],
                                "id": task["id"], "lang": task["lang"]})
            task["artifactKey"] = artifact_key
            cached = store._get_cached("compiler", artifact_key)
            if cached is None:
                compile_misses.append(task)
            else:
                task["outputBytes"] = cached
                compiled_hits += 1
        except Exception as exc:
            hold(task, type(exc).__name__)

    def invoke_compile(task):
        return compile_artifact(task["record"], task["lang"], task["qaResult"])

    results = _parallel_results(compile_misses, invoke_compile, workers)
    for task in compile_misses:
        payload, error = results[(task["id"], task["lang"])]
        if error:
            hold(task, error)
            continue
        try:
            store._cache_put("compiler", task["artifactKey"], payload)
            task["outputBytes"] = payload
            compiled_computed += 1
        except Exception as exc:
            hold(task, type(exc).__name__)

    for key in sorted(staged):
        task = staged[key]
        if "outputBytes" not in task:
            continue
        digest = hashlib.sha256(task["outputBytes"]).hexdigest()
        try:
            store.db.execute("BEGIN IMMEDIATE")
            row = store.db.execute(
                "SELECT revision,state FROM pending WHERE id=? AND lang=?",
                (task["id"], task["lang"])).fetchone()
            if row != (task["revision"], "PENDING"):
                raise ConflictError("SOURCE_CHANGED_DURING_PARALLEL_COMPILATION")
            store.db.execute("""INSERT INTO outputs(id,lang,stage_sha,output_sha,revision)
                VALUES(?,?,?,?,?) ON CONFLICT(id,lang) DO UPDATE SET
                stage_sha=excluded.stage_sha,output_sha=excluded.output_sha,
                revision=excluded.revision""",
                (task["id"], task["lang"], task["artifactKey"],
                 digest, task["revision"]))
            store.db.execute("DELETE FROM pending WHERE id=? AND lang=?",
                             (task["id"], task["lang"]))
            store.db.execute("COMMIT")
            completed += 1
        except Exception as exc:
            store.db.execute("ROLLBACK")
            hold(task, type(exc).__name__)

    return {"engineRevision": ENGINE_REVISION, "maxWorkers": workers,
            "submittedLocales": len(pending), "compiled": completed,
            "held": held, "qaComputed": qa_computed, "qaCacheHits": qa_hits,
            "artifactsComputed": compiled_computed, "artifactCacheHits": compiled_hits,
            "failures": failed,
            "remainingPending": store.db.execute(
                "SELECT COUNT(*) FROM pending WHERE state='PENDING'").fetchone()[0],
            "domainQaCertifiedByEngine": False, "runtimePublished": False}
