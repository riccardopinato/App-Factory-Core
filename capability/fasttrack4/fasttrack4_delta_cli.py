#!/usr/bin/env python3
"""Fast Track 4.2 offline CLI: init, apply, compile, verify, status.

Source updates must be a complete authoritative event feed; verify compares
against an independently supplied complete source snapshot. All outputs are
source-only, unpublished CAS artifacts, NEVER an app's production catalog.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from fasttrack4_engine import canonical
from fasttrack4_delta_benchmark import isolated_compile, structural_qa
from fasttrack4_incremental import FastTrack42


def load_rows(path: Path) -> list:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("records") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ValueError("NONEMPTY_NORMALIZED_SOURCE_REQUIRED")
    return rows


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True,
                        help="Durable local SQLite index outside application assets")
    parser.add_argument("--cache", type=Path, required=True,
                        help="Immutable content-addressed staging directory")
    parser.add_argument("--receipt", type=Path, help="Optional source-only receipt JSON")
    sub = parser.add_subparsers(dest="command", required=True)
    seed=sub.add_parser("init")
    seed.add_argument("--records", type=Path, required=True)
    seed.add_argument("--source-revision", required=True)
    seed.add_argument("--defer-initial-build", action="store_true")
    events=sub.add_parser("apply")
    events.add_argument("--events", type=Path, required=True,
                        help="JSON with eventId, expectedRevision, sourceRevision, changes")
    compile_command=sub.add_parser("compile")
    compile_command.add_argument("--limit", type=int, default=100)
    compile_command.add_argument("--workers", type=int, default=1,
                                 help="1=serial, 2–4=bounded parallel pure stages")
    check=sub.add_parser("verify")
    check.add_argument("--records", type=Path, required=True,
                       help="Full authoritative snapshot, not merely changed records")
    sub.add_parser("status")
    args=parser.parse_args(argv)
    with FastTrack42(args.db, args.cache) as engine:
        if args.command=="init":
            report=engine.bootstrap(load_rows(args.records),
                source_revision=args.source_revision,
                schedule_initial=not args.defer_initial_build)
        elif args.command=="apply":
            payload=json.loads(args.events.read_text(encoding="utf-8"))
            if not isinstance(payload,dict) or set(("eventId","expectedRevision",
                    "sourceRevision","changes"))-set(payload):
                raise ValueError("INVALID_SOURCE_EVENT_ENVELOPE")
            report=engine.apply_batch(
                event_id=payload["eventId"],
                expected_revision=payload["expectedRevision"],
                source_revision=payload["sourceRevision"],
                changes=payload["changes"])
        elif args.command=="compile":
            # Safe example compiler: explicit structural-only output, NEVER
            # domain-certified QA or production publication.
            if args.workers == 1:
                report=engine.run_pending(qa=structural_qa,
                    compile_artifact=isolated_compile,limit=args.limit)
            else:
                from fasttrack4_parallel import run_parallel
                report=run_parallel(engine,qa=structural_qa,
                    compile_artifact=isolated_compile,
                    workers=args.workers,limit=args.limit)
        elif args.command=="verify":
            report=engine.verify_full(load_rows(args.records))
        else:
            report=engine.stats()
    if args.receipt:
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_bytes(canonical(report)+b"\n")
    print("FASTTRACK42_OFFLINE_CLI",json.dumps(report,ensure_ascii=False,sort_keys=True))
    return report


if __name__=="__main__":
    main()
