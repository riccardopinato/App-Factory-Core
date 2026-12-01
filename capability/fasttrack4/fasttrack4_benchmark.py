#!/usr/bin/env python3
"""Fast Track 4.1 microbenchmark; synthetic data, not model or full CI timing."""
import argparse
import copy
import json
from pathlib import Path
import statistics
import time
import tracemalloc

from fasttrack4_engine import LOCALES, inventory, plan, sha


def synthetic(n=1000):
    return [{"id": f"entry_{i:05d}", "status": "RESEARCH_ONLY",
             "approvedForRuntime": False,
             "canonical": {"event": i, "sourceRevision": "fixture-v1"},
             "sources": [{"ref": f"https://example.org/{i}"}],
             "locales": {lang: f"Source-grounded fixture {i} for {lang}; "
                                "it is not a verified historical or food claim."
                         for lang in LOCALES}} for i in range(n)]


def measure(rows, samples=3):
    baselines=[]
    for _ in range(samples):
        t=time.perf_counter()
        original=inventory(rows)
        baselines.append(round((time.perf_counter()-t)*1000,3))
    changed=copy.deepcopy(rows)
    changed[-1]["locales"]["it"]+=" An additional phrase."
    scan=[]
    affected=[]
    for _ in range(samples):
        t=time.perf_counter()
        current=inventory(changed)
        diff=plan(original,current)
        scan.append(round((time.perf_counter()-t)*1000,3))
        affected.append(len(diff["affected"]))
    if set(affected)!={1} or diff["reused"]!=len(rows)*len(LOCALES)-1:
        raise ValueError("DELTA_BENCHMARK_INVALID")
    return {"schemaVersion":1,"benchmark":"SYNTHETIC_OFFLINE_SIX_LOCALES",
            "sourceRows":len(rows),"localeSlots":len(rows)*len(LOCALES),
            "singleLocaleEditAffected":1,"singleLocaleEditReused":diff["reused"],
            "coldInventoryMedianMs":statistics.median(baselines),
            "incrementalInventoryAndPlanMedianMs":statistics.median(scan),
            "sampleCount":samples, "runtimePublished":False,
            "modelInferencePerformed":False,
            "modelSpeedGainClaimed":False}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--records", type=int, default=1000)
    parser.add_argument("--out",type=Path, default=Path("build/fasttrack4_benchmark.json"))
    args=parser.parse_args()
    if args.records<1 or args.records>10000:
        raise SystemExit("UNSAFE_BENCHMARK_VOLUME")
    tracemalloc.start()
    result=measure(synthetic(args.records))
    current, peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result["peakPythonTracedBytes"]=peak
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("FASTTRACK4_BENCHMARK",json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
