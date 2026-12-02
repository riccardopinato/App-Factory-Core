#!/usr/bin/env python3
"""Fast Track 4.3 bounded CAS maintenance: never evict active QA/artifacts.

Dry-run by default; --apply is explicit. SQLite stage-cache index entries are
removed before unreachable bytes. A process crash between those operations
leaves harmless orphans, which a later run may reclaim.

Run on quiescent, trusted local state (no concurrent worker, pack or restore).
All archive/asset publication and network access remain out of scope.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from fasttrack4_engine import sha
from fasttrack4_incremental import (ENGINE_REVISION, FastTrack42, SHA_PATTERN,
                                    ConflictError, CacheIntegrityError)


def compact(state_dir: Path, *, max_bytes: int, apply: bool = False) -> dict:
    if not isinstance(max_bytes,int) or max_bytes < 0 or max_bytes > 2**40:
        raise ValueError("INVALID_CACHE_BUDGET")
    with FastTrack42(Path(state_dir)/"index.sqlite3",Path(state_dir)/"cas") as store:
        if store.revision < 1:
            raise ConflictError("INDEX_NOT_INITIALIZED")
        rows=store.db.execute(
            "SELECT rowid,stage,input_sha,output_sha FROM stage_cache "
            "ORDER BY rowid").fetchall()
        pinned=set()
        for (rid, facts_hash, lang, locale_hash) in store.db.execute("""
                SELECT records.id,records.facts_sha,locales.lang,locales.locale_sha
                FROM records JOIN locales ON records.id=locales.id
                WHERE records.active=1"""):
            qa_key=sha({"engine":ENGINE_REVISION,"stage":"qa",
                        "version":store._meta("qaVersion"),
                        "facts":facts_hash,"locale":locale_hash,
                        "id":rid,"lang":lang})
            pinned.add(("qa",qa_key))
        pinned.update(("compiler",stage_sha) for (stage_sha,) in store.db.execute(
            "SELECT stage_sha FROM outputs"))
        all_keys={(stage,input_sha) for _,stage,input_sha,_ in rows}
        # A registered active compiler artifact MUST still be indexed.
        for key in pinned:
            if key[0]=="compiler" and key not in all_keys:
                raise CacheIntegrityError("ACTIVE_ARTIFACT_CACHE_INDEX_MISSING")
        protected={key for key in pinned if key in all_keys}
        counts=Counter(output_sha for _,_,_,output_sha in rows)
        cas=store.cache_dir
        objects={}
        for group in cas.iterdir():
            if group.is_symlink() or not group.is_dir() or len(group.name)!=2:
                raise CacheIntegrityError("UNEXPECTED_CAS_DIRECTORY")
            for file in group.iterdir():
                if file.is_symlink() or not file.is_file():
                    raise CacheIntegrityError("UNEXPECTED_CAS_FILE_TYPE")
                digest=file.name
                if not SHA_PATTERN.fullmatch(digest) or group.name!=digest[:2]:
                    raise CacheIntegrityError("UNEXPECTED_CAS_FILE_NAME")
                data=file.read_bytes()
                if hashlib.sha256(data).hexdigest()!=digest:
                    raise CacheIntegrityError("CORRUPTED_CAS_FILE")
                objects[digest]=len(data)
        for digest in counts:
            if digest not in objects:
                raise CacheIntegrityError("STAGE_CACHE_OBJECT_MISSING")
        before_bytes=sum(objects.values())
        pinned_hashes={digest for _,stage,input_sha,digest in rows
                       if (stage,input_sha) in protected}
        required_bytes=sum(objects[digest] for digest in pinned_hashes)
        if max_bytes < required_bytes:
            if apply:
                raise ConflictError("CACHE_BUDGET_BELOW_LIVE_ARTIFACT_FLOOR")
        removed=[]
        # All files not indexed by stage_cache are safe orphan candidates.
        referenced_size=sum(objects[digest] for digest in counts)
        for rowid,stage,input_sha,digest in rows:
            if referenced_size<=max_bytes:
                break
            if (stage,input_sha) in protected:
                continue
            removed.append((stage,input_sha))
            counts[digest]-=1
            if counts[digest]==0:
                referenced_size-=objects[digest]
        remaining={digest for digest,num in counts.items() if num>0}
        unreferenced=set(objects)-remaining
        after_bytes=sum(objects[digest] for digest in remaining)
        can_fit=after_bytes<=max_bytes
        if apply and not can_fit:
            raise ConflictError("CACHE_BUDGET_NOT_SATISFIABLE_SAFELY")
        if apply:
            store.db.execute("BEGIN IMMEDIATE")
            try:
                for stage,key in removed:
                    store.db.execute(
                        "DELETE FROM stage_cache WHERE stage=? AND input_sha=?",
                        (stage,key))
                store.db.execute("COMMIT")
            except BaseException:
                store.db.execute("ROLLBACK")
                raise
            for digest in sorted(unreferenced):
                store._cas_path(digest).unlink(missing_ok=True)
        return {"schemaVersion":1,"mode":"APPLIED" if apply else "DRY_RUN",
                "maxBytes":max_bytes,"liveProtectedBytes":required_bytes,
                "physicalBytesBefore":before_bytes,
                "projectedBytesAfter":after_bytes,
                "stageCacheEntriesRemoved":len(removed),
                "objectsRemoved":len(unreferenced),
                "budgetSatisfied":can_fit,
                "runtimePublished":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir",type=Path,required=True)
    parser.add_argument("--max-mb",type=int,required=True,
                        help="Maximum megabytes after compaction, preserving live CAS")
    parser.add_argument("--apply",action="store_true",
                        help="Explicitly remove only stale cache rows and orphan files")
    args=parser.parse_args()
    report=compact(args.state_dir,max_bytes=args.max_mb*1024*1024,apply=args.apply)
    print("FASTTRACK43_CACHE_MAINTENANCE",json.dumps(report,sort_keys=True))
    return report


if __name__=="__main__":
    main()
