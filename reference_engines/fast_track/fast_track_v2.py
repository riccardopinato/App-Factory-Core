#!/usr/bin/env python3
"""Fast Track IA 2.0: real batch-worker execution, immutable IDs, per-ID staging.

This stdlib engine accepts PUBLIC_EDITORIAL datasets only. A worker is an
explicitly configured local executable, receives up to 100 input records via
stdin as JSON, and returns generated records via stdout. No worker => no fake
generation. The engine never publishes to an app, certifies meaning, calls an
AI API, downloads images or changes user-owned state.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

VERSION = "2.1.0"
# Worker payloads remain small; 500/1000-ID logical cohorts are planned separately.
MAX_WORKER_BATCH = 100
MAX_WORKERS = 16
READY = "STAGED_PENDING_DOMAIN_QA"
HELD = "HOLD"
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


def fingerprint(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def batches(items: list[dict], size: int = 100) -> list[list[dict]]:
    if size < 1 or size > MAX_WORKER_BATCH:
        raise ValueError("worker batch must contain 1..100 independent IDs")
    return [items[i:i + size] for i in range(0, len(items), size)]


def validate_input(data: dict) -> tuple[list[dict], list[str]]:
    if data.get("schemaVersion") != 1 or data.get("privacy") != "PUBLIC_EDITORIAL":
        raise ValueError("requires schemaVersion=1 and privacy=PUBLIC_EDITORIAL")
    locales = data.get("locales")
    if not isinstance(locales, list) or not locales or len(set(locales)) != len(locales):
        raise ValueError("locales must be unique nonempty list")
    if not all(isinstance(s, str) and re.fullmatch(r"[a-z]{2}(?:-[A-Z]{2})?", s) for s in locales):
        raise ValueError("invalid locale code")
    records = data.get("records")
    if not isinstance(records, list):
        raise ValueError("records must be a list")
    keys = set()
    for rec in records:
        if not isinstance(rec, dict) or not isinstance(rec.get("id"), str) or not ID_RE.fullmatch(rec["id"]):
            raise ValueError("invalid canonical ID")
        if rec["id"] in keys:
            raise ValueError("overlapping canonical ID " + rec["id"])
        keys.add(rec["id"])
        if not isinstance(rec.get("payload"), dict):
            raise ValueError("missing canonical payload for " + rec["id"])
    return sorted(records, key=lambda x: x["id"]), locales


def validate_output(row: dict, expected_id: str, locales: list[str]) -> dict:
    if not isinstance(row, dict) or row.get("id") != expected_id:
        raise ValueError("output ID changed or invalid")
    localized = row.get("locales")
    if not isinstance(localized, dict) or set(localized) != set(locales):
        raise ValueError("incomplete or unexpected locales")
    values = []
    for lang in locales:
        value = localized[lang]
        if not isinstance(value, str) or len(value.strip()) < 50:
            raise ValueError("incomplete locale: " + lang)
        values.append(value.strip().casefold())
    if len(set(values)) != len(values):
        raise ValueError("identical locale fallback")
    if row.get("humanCertified") is True or row.get("appIntegrated") is True:
        raise ValueError("worker cannot mint human certification or app integration")
    return row


def invoke_worker(batch: list[dict], locales: list[str], command: list[str],
                  timeout: int) -> list[dict]:
    request = {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL",
               "locales": locales, "records": batch}
    proc = subprocess.run(command, input=json.dumps(request, ensure_ascii=False),
                          text=True, capture_output=True, timeout=timeout,
                          check=False, env={
                              k: os.environ[k] for k in (
                                  "PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE",
                                  "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "WINDIR",
                                  "PYTHONPATH",
                              ) if k in os.environ
                          })
    if proc.returncode:
        raise ValueError("worker exited " + str(proc.returncode))
    try:
        decoded = json.loads(proc.stdout)
        output = decoded["records"]
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError("worker did not return records JSON") from exc
    if not isinstance(output, list) or len(output) != len(batch):
        raise ValueError("worker output cardinality mismatch")
    expected = {r["id"] for r in batch}
    got = [r.get("id") if isinstance(r, dict) else None for r in output]
    if set(got) != expected or len(set(got)) != len(got):
        raise ValueError("worker output must be exact input ID set")
    return [validate_output(row, row["id"], locales) for row in output]


def work_with_isolation(batch: list[dict], locales: list[str], command: list[str],
                        timeout: int) -> tuple[dict, dict, int]:
    """Bisect failed batches; a single poisoned item cannot block its peers."""
    try:
        rows = invoke_worker(batch, locales, command, timeout)
        return {r["id"]: r for r in rows}, {}, 1
    except (ValueError, subprocess.TimeoutExpired, OSError) as exc:
        if len(batch) == 1:
            return {}, {batch[0]["id"]: {"code": "HOLD_WORKER_OR_OUTPUT",
                                          "error": type(exc).__name__}}, 1
        half = len(batch) // 2
        a, ha, ca = work_with_isolation(batch[:half], locales, command, timeout)
        b, hb, cb = work_with_isolation(batch[half:], locales, command, timeout)
        return {**a, **b}, {**ha, **hb}, 1 + ca + cb


def worker_identity(command: list[str] | None) -> str:
    """Fingerprint exact executable args and local script bytes where readable."""
    rows = []
    for arg in command or []:
        source = Path(arg)
        if source.is_file() and source.stat().st_size <= 10_000_000:
            rows.append([arg, hashlib.sha256(source.read_bytes()).hexdigest()])
        else:
            rows.append([arg, None])
    return fingerprint(rows)


def run(data: dict, cache: dict, command: list[str] | None,
        worker_version: str, batch_size: int = 100, workers: int = 4,
        timeout: int = 120) -> tuple[dict, dict, list[dict]]:
    inputs, locales = validate_input(data)
    if workers < 1 or workers > MAX_WORKERS:
        raise ValueError("workers outside allowed 1..16")
    if timeout < 1:
        raise ValueError("timeout must be positive")
    cache = dict(cache)
    ready = {}
    holds = {}
    to_generate = []
    hits = 0
    actual_worker = worker_identity(command)
    for rec in inputs:
        key = fingerprint([VERSION, worker_version, actual_worker, locales, rec])
        current = cache.get(rec["id"])
        if (isinstance(current, dict) and current.get("fingerprint") == key
                and current.get("status") == READY):
            try:
                ready[rec["id"]] = validate_output(current["result"], rec["id"], locales)
                hits += 1
                continue
            except (KeyError, ValueError, TypeError):
                pass
        to_generate.append((rec, key))
    calls = 0
    if command and to_generate:
        lanes = batches([x[0] for x in to_generate], batch_size)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(work_with_isolation, lane, locales, command, timeout)
                       for lane in lanes]
            for future in as_completed(futures):
                new_ready, new_holds, n = future.result()
                ready.update(new_ready)
                holds.update(new_holds)
                calls += n
    else:
        for rec, _ in to_generate:
            holds[rec["id"]] = {"code": "NEEDS_EXPLICIT_GENERATION_WORKER"}
    for rec, key in to_generate:
        rid = rec["id"]
        if rid in ready:
            cache[rid] = {"fingerprint": key, "status": READY,
                          "result": ready[rid]}
    result = {
        "schemaVersion": 1, "engineVersion": VERSION,
        "privacy": "PUBLIC_EDITORIAL", "scope": "TECHNICAL_STAGING_NOT_APP_PUBLICATION",
        "canonical": len(inputs), "locales": locales, "batchSize": batch_size,
        "workers": workers, "cacheHits": hits, "workerCalls": calls,
        "newlyGenerated": len(ready) - hits,
        "staged": len(ready), "hold": len(holds),
        "stagedIds": sorted(ready), "holdById": dict(sorted(holds.items())),
        "appIntegrated": 0, "humanCertified": False,
        "semanticModelActuallyUsed": "NOT_VERIFIED_BY_ENGINE",
    }
    return result, cache, [ready[k] for k in sorted(ready)]


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                     dir=path.parent, delete=False) as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
        name = f.name
    os.replace(name, path)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--staging", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--worker-bin")
    p.add_argument("--worker-arg", action="append", default=[])
    p.add_argument("--worker-version", default="none")
    p.add_argument("--batch-size", type=int, default=100)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--timeout", type=int, default=120)
    a = p.parse_args()
    data = json.loads(a.input.read_text(encoding="utf-8"))
    cache = json.loads(a.cache.read_text(encoding="utf-8")) if a.cache.exists() else {}
    if not isinstance(cache, dict):
        raise ValueError("invalid cache JSON")
    command = [a.worker_bin, *a.worker_arg] if a.worker_bin else None
    report, updated, staged = run(data, cache, command, a.worker_version,
                                   a.batch_size, a.workers, a.timeout)
    write_json(a.report, report)
    write_json(a.cache, updated)
    write_json(a.staging, {"schemaVersion": 1, "reviewAuthority": "DOMAIN_REQUIRED",
                           "status": READY, "records": staged})
    print("FASTTRACK_V2_RESULT", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
