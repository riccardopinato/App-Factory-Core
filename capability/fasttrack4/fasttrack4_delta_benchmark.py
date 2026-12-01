#!/usr/bin/env python3
"""Fast Track 4.2 actual SQLite event-delta vs legacy full-rehash benchmark.

Synthetic input is identical for both paths; each edited locale is reconciled
against a fresh full inventory OUTSIDE the measured event-only interval.
No GPU/model/App consumer, publishing, or claimed end-to-end app speedup.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import statistics
import tempfile
import time
import tracemalloc

from fasttrack4_benchmark import synthetic
from fasttrack4_engine import canonical, inventory, plan, sha
from fasttrack4_incremental import FastTrack42


def structural_qa(row: dict, lang: str) -> dict:
    return {"status": "PASS", "domainQaCertified": False,
            "sourceOnlyStructural": True, "language": lang}


def isolated_compile(row: dict, lang: str, qa: dict) -> bytes:
    return canonical({"schemaVersion": 1, "id": row["id"], "locale": lang,
                      "source": row["canonical"], "text": row["locales"][lang],
                      "sourceOnlyQa": qa, "runtimePublished": False}) + b"\n"


def run_benchmark(n: int = 1000, samples: int = 5) -> dict:
    if n < 1 or n > 10_000 or samples < 2 or samples > 20:
        raise ValueError("BOUNDED_BENCHMARK_LIMIT")
    rows = synthetic(n)
    with tempfile.TemporaryDirectory(prefix="fasttrack42-bench-") as root:
        base = Path(root)
        with FastTrack42(base/"index.sqlite", base/"cas") as store:
            store.bootstrap(rows, source_revision="trusted-synthetic-1",
                            schedule_initial=False)
            old_inventory = inventory(rows)
            full_ms, event_ms, build_ms = [], [], []
            for run in range(samples):
                updated = rows.copy()
                changed = copy.deepcopy(rows[-1])
                lang = ["it","fr","es","pt","de","en"][run % 6]
                changed["locales"][lang] += f" Single distinct edit {run}."
                updated[-1] = changed
                start = time.perf_counter_ns()
                fresh = inventory(updated)
                previous_delta = plan(old_inventory, fresh)
                full_ms.append((time.perf_counter_ns()-start)/1e6)
                if len(previous_delta["affected"]) != 1:
                    raise ValueError("INVALID_FULL_REBUILD_COMPARISON")
                event = {"op": "locale", "id": changed["id"], "locale": lang,
                         "expectedLocaleSha256": store.locale_hash(changed["id"],lang),
                         "value": changed["locales"][lang]}
                start = time.perf_counter_ns()
                result = store.apply_batch(event_id=f"bench_{run:03d}",
                                           expected_revision=run+1,
                                           source_revision=f"trusted-synthetic-{run+2}",
                                           changes=[event])
                event_ms.append((time.perf_counter_ns()-start)/1e6)
                if (result["affectedLocales"] != 1 or result["localeValuesHashed"] != 1
                        or result["untouchedLocaleSlots"] != n*6-1):
                    raise ValueError("INCREMENTAL_PATH_IS_NOT_SELECTIVE")
                start = time.perf_counter_ns()
                built = store.run_pending(qa=structural_qa,
                                          compile_artifact=isolated_compile,
                                          limit=100)
                build_ms.append((time.perf_counter_ns()-start)/1e6)
                if (built["artifactsComputed"] != 1 or built["qaComputed"] != 1
                        or built["compiled"] != 1 or built["held"]):
                    raise ValueError("INCREMENTAL_COMPILATION_IS_NOT_SELECTIVE")
                # Complete independent full-source witness AFTER timing:
                if store.export_inventory() != fresh:
                    raise ValueError("INCREMENTAL_INVENTORY_DRIFT")
                store.verify_full(updated)
                rows = updated
                old_inventory = fresh
            full_med = statistics.median(full_ms)
            event_med = statistics.median(event_ms)
            return {"schemaVersion":1, "benchmark":"SYNTHETIC_1000_ID_EVENT_DELTA_VS_FULL",
                    "sourceRows":n, "localeSlots":n*6,
                    "sampleCount":samples, "eachEditAffected":1,
                    "eachEditUnchanged":n*6-1,
                    "perEditLocaleHashesRecomputed":1,
                    "fullInventoryAndDeltaMedianMs":round(full_med,3),
                    "eventOnlyApplyMedianMs":round(event_med,3),
                    "eventPlusOneArtifactMedianMs":round(event_med+statistics.median(build_ms),3),
                    "relativeSpeedupForSourceDetectionOnly":round(full_med/event_med,2),
                    "fullSnapshotsIndependentlyVerified":samples,
                    "stagedArtifactsGenerated":samples,
                    "domainQaCertified":False, "runtimePublished":False,
                    "modelInferencePerformed":False,
                    "fullAppBuildClaimed":False}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--records",type=int,default=1000)
    parser.add_argument("--samples",type=int,default=5)
    parser.add_argument("--out",type=Path,default=Path("build/fasttrack4_event_benchmark.json"))
    args=parser.parse_args()
    tracemalloc.start()
    report=run_benchmark(args.records,args.samples)
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    report["peakTracedPythonBytes"]=peak
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("FASTTRACK42_EVENT_BENCHMARK",json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
