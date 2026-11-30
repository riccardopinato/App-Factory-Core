#!/usr/bin/env python3
"""Fast Track IA: reusable, source-bounded offline drafting engine.

Input is app-owned, canonical JSON:
{"records":[{"id":"...","sourceLocale":"it","task":"...","evidence":[{"url":"https://...","text":"..."}]}]}
No network searches, source invention, publication, or translation certification.
An adapter in each app must create and validate that inventory.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def atomic_save(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)

def validate_inputs(document):
    rows = document.get("records")
    if not isinstance(rows, list):
        raise ValueError("records must be a list")
    ids = set()
    for r in rows:
        oid = r.get("id")
        if not isinstance(oid, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{1,120}", oid) or oid in ids:
            raise ValueError("invalid or duplicate canonical ID")
        ids.add(oid)
        if not isinstance(r.get("sourceLocale"), str) or not re.fullmatch(r"[a-z]{2}(?:-[A-Z]{2})?", r["sourceLocale"]):
            raise ValueError(f"{oid}: invalid source locale")
        if not isinstance(r.get("task"), str) or len(r["task"]) < 20:
            raise ValueError(f"{oid}: missing task")
        sources = r.get("evidence")
        if not isinstance(sources, list) or not sources:
            raise ValueError(f"{oid}: missing evidence")
        for e in sources:
            if not isinstance(e.get("url"), str) or not e["url"].startswith("https://"):
                raise ValueError(f"{oid}: missing HTTPS provenance")
            if not isinstance(e.get("text"), str) or len(e["text"].strip()) < 50:
                raise ValueError(f"{oid}: missing extracted evidence")
    return rows

def fingerprint(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()

def prompt(row):
    items = "\n\n".join(f"SOURCE {n+1}: {x['url']}\n{x['text'][:3200]}" for n,x in enumerate(row["evidence"][:5]))
    return [
        {"role":"system","content":
         "You are a factual editorial writer. Use ONLY given evidence. "
         "Write in the specified source language. Do not invent dates, names, citations, "
         "ingredients, instructions, original authorities or official status. "
         "If evidence is insufficient, reply exactly INSUFFICIENT_EVIDENCE. "
         "Produce original natural prose, without copying the sources verbatim."},
        {"role":"user","content":f"Locale: {row['sourceLocale']}\nTask: {row['task']}\n{items}"}
    ]

def generate(rows, previous, model, batch):
    records = list(previous.get("records", []))
    by_id = {r["id"]: r for r in records}
    if len(by_id) != len(records):
        raise ValueError("duplicate output IDs")
    processed = 0
    for row in rows:
        if processed >= batch:
            break
        oid = row["id"]
        digest = fingerprint(row)
        if oid in by_id:
            if by_id[oid]["sourceFingerprint"] != digest:
                raise ValueError(f"{oid}: source changed; reconcile instead of overwriting")
            continue
        try:
            answer = model.create_chat_completion(messages=prompt(row), max_tokens=650,
                             temperature=0.2, top_p=0.9)["choices"][0]["message"]["content"].strip()
            status = "DRAFT_REQUIRES_DOMAIN_QA" if len(answer) >= 160 and answer != "INSUFFICIENT_EVIDENCE" else "HOLD_INSUFFICIENT_EVIDENCE"
            result = {"id":oid,"sourceLocale":row["sourceLocale"],
                      "sourceFingerprint":digest,"status":status,
                      "draft":answer if status.startswith("DRAFT") else None,
                      "verified":False,"published":False,"translations":{}}
        except Exception as exc:
            result = {"id":oid,"sourceLocale":row["sourceLocale"],
                      "sourceFingerprint":digest,"status":"HOLD_MODEL_ERROR",
                      "errorType":type(exc).__name__,"verified":False,"published":False,"translations":{}}
        records.append(result)
        by_id[oid] = result
        processed += 1
        yield {"schemaVersion":1,"mode":"FAST_TRACK_QWEN_CANDIDATES_ONLY",
               "records":records}, result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--model",type=Path,required=True)
    parser.add_argument("--limit",type=int,default=30)
    a = parser.parse_args()
    if not 1 <= a.limit <= 100:
        parser.error("--limit must be 1..100")
    rows = validate_inputs(read(a.inventory))
    previous = read(a.output) if a.output.exists() else {}
    from llama_cpp import Llama
    llm = Llama(model_path=str(a.model),n_ctx=4096,
               n_threads=min(4,max(1,os.cpu_count() or 2)),n_gpu_layers=0,verbose=False)
    for result,record in generate(rows,previous,llm,a.limit):
        atomic_save(a.output,result)
        print(record["id"],record["status"],flush=True)

if __name__=="__main__":
    main()
