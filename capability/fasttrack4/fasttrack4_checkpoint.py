#!/usr/bin/env python3
"""Fast Track 4.3 safe portable SQLite + CAS checkpoint bundles.

This protects integrity (SHA256 and SQLite consistency), NOT authenticity.
Require a separate trusted out-of-band SHA256 witness at restoration.
Never trust arbitrary user-uploaded archives or resume from a stranger's cache.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import zipfile

from fasttrack4_engine import canonical, SAFE_ID
from fasttrack4_incremental import CacheIntegrityError, FastTrack42, SHA_PATTERN

BUNDLE_VERSION = "app-factory-fasttrack4-checkpoint-v1"
MAX_BYTES = 512 * 1024 * 1024
MAX_OBJECTS = 100000


def checksum(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_namespace(namespace: str) -> None:
    if not isinstance(namespace,str) or not SAFE_ID.fullmatch(namespace):
        raise ValueError("CHECKPOINT_NAMESPACE_REQUIRED")


def pack(state_dir: Path, destination: Path, *, namespace: str) -> dict:
    """Atomic portable bundle. SQLite online backup handles source WAL safely."""
    _validate_namespace(namespace)
    state_dir, destination = Path(state_dir), Path(destination)
    if destination.exists():
        raise FileExistsError("CHECKPOINT_FILE_ALREADY_EXISTS")
    destination.parent.mkdir(parents=True,exist_ok=True)
    file_descriptor, tmp = tempfile.mkstemp(prefix=".fasttrack43-checkpoint-",
                                            suffix=".zip", dir=destination.parent)
    os.close(file_descriptor)
    try:
        with FastTrack42(state_dir/"index.sqlite3",state_dir/"cas") as store:
            if store.revision < 1:
                raise ValueError("EMPTY_INDEX_CANNOT_BE_CHECKPOINTED")
            # Verify all cache entries rather than trusting their path or filename.
            entries = store.db.execute(
                "SELECT DISTINCT output_sha FROM stage_cache ORDER BY output_sha").fetchall()
            if len(entries) > MAX_OBJECTS:
                raise ValueError("TOO_MANY_STAGE_CACHE_OBJECTS")
            objects = []
            payload_size = 0
            with tempfile.TemporaryDirectory(prefix=".ft43-sqlite-") as temp:
                backup = Path(temp)/"index.sqlite3"
                with sqlite3.connect(backup) as target:
                    store.db.backup(target)
                db_blob = backup.read_bytes()
                if len(db_blob) > MAX_BYTES:
                    raise ValueError("DATABASE_EXCEEDS_CHECKPOINT_BOUND")
                payload_size += len(db_blob)
                with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED,
                                     compresslevel=4,allowZip64=False) as archive:
                    archive.writestr("state/index.sqlite3",db_blob)
                    for (digest,) in entries:
                        path = store._cas_path(digest)
                        if path.is_symlink() or not path.is_file():
                            raise CacheIntegrityError("CACHE_OBJECT_MISSING_OR_SYMLINK")
                        data=path.read_bytes()
                        if checksum(data) != digest:
                            raise CacheIntegrityError("CACHE_OBJECT_CORRUPT")
                        payload_size+=len(data)
                        if payload_size>MAX_BYTES:
                            raise ValueError("CHECKPOINT_UNCOMPRESSED_SIZE_EXCEEDED")
                        archive.writestr("cas/"+digest[:2]+"/"+digest,data)
                        objects.append({"sha256":digest,"bytes":len(data)})
                    manifest={"schemaVersion":1,"version":BUNDLE_VERSION,
                              "namespace":namespace,
                              "databaseSha256":checksum(db_blob),
                              "databaseBytes":len(db_blob),
                              "engineRevision":store._meta("engineRevision"),
                              "indexRevision":store.revision,
                              "sourceRevision":store._meta("sourceRevision"),
                              "qaVersion":store._meta("qaVersion"),
                              "compilerVersion":store._meta("compilerVersion"),
                              "objects":objects,
                              "runtimePublished":False,
                              "sourceQaCertified":False}
                    archive.writestr("manifest.json",canonical(manifest)+b"\n")
        os.replace(tmp,destination)
        tmp=""
        return {"bundleVersion":BUNDLE_VERSION,"namespace":namespace,
                "bundleSha256":checksum(destination.read_bytes()),
                "sourceRevision":manifest["sourceRevision"],
                "indexRevision":manifest["indexRevision"],
                "cachedObjects":len(objects),
                "uncompressedBytes":payload_size,
                "runtimePublished":False}
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def restore(archive_path: Path, state_dir: Path, *,
            namespace: str, expected_sha256: str) -> dict:
    """Restore ONLY when a separately trusted exact bundle hash is supplied."""
    _validate_namespace(namespace)
    if not isinstance(expected_sha256,str) or not SHA_PATTERN.fullmatch(expected_sha256):
        raise ValueError("TRUSTED_BUNDLE_HASH_REQUIRED")
    archive_path,state_dir=Path(archive_path),Path(state_dir)
    if state_dir.exists():
        raise FileExistsError("RESTORE_WILL_NOT_OVERWRITE_ANY_STATE")
    blob = archive_path.read_bytes()
    if checksum(blob) != expected_sha256:
        raise CacheIntegrityError("CHECKPOINT_TRUSTED_DIGEST_MISMATCH")
    if len(blob)>MAX_BYTES:
        raise ValueError("ARCHIVE_EXCEEDS_CHECKPOINT_BOUND")
    with zipfile.ZipFile(archive_path) as source:
        infos=source.infolist()
        names=[item.filename for item in infos]
        if len(set(names)) != len(names) or "manifest.json" not in names:
            raise CacheIntegrityError("INVALID_ARCHIVE_MEMBER_NAMES")
        if sum(item.file_size for item in infos)>MAX_BYTES:
            raise CacheIntegrityError("ZIP_EXPANSION_LIMIT")
        manifest=json.loads(source.read("manifest.json"))
        if (manifest.get("schemaVersion")!=1 or
                manifest.get("version")!=BUNDLE_VERSION or
                manifest.get("namespace")!=namespace or
                manifest.get("runtimePublished") is not False):
            raise CacheIntegrityError("CHECKPOINT_MANIFEST_INCOMPATIBLE")
        objects=manifest.get("objects")
        if not isinstance(objects,list) or len(objects)>MAX_OBJECTS:
            raise CacheIntegrityError("INVALID_OBJECT_INDEX")
        expected={"manifest.json","state/index.sqlite3"}
        for entry in objects:
            if not isinstance(entry,dict) or not SHA_PATTERN.fullmatch(
                    str(entry.get("sha256",""))) or not isinstance(entry.get("bytes"),int):
                raise CacheIntegrityError("INVALID_CACHE_ENTRY")
            digest=entry["sha256"]
            expected.add("cas/"+digest[:2]+"/"+digest)
        if set(names) != expected or len(names) != len(expected):
            raise CacheIntegrityError("UNEXPECTED_ARCHIVE_CONTENTS")
        db_blob=source.read("state/index.sqlite3")
        if (len(db_blob)!=manifest["databaseBytes"] or
                checksum(db_blob)!=manifest["databaseSha256"]):
            raise CacheIntegrityError("DATABASE_DIGEST_MISMATCH")
        state_dir.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".ft43-restored-",
                                         dir=state_dir.parent) as staged_temp:
            staged=Path(staged_temp)/"state"
            staged.mkdir()
            (staged/"index.sqlite3").write_bytes(db_blob)
            for entry in objects:
                digest=entry["sha256"]
                raw=source.read("cas/"+digest[:2]+"/"+digest)
                if len(raw)!=entry["bytes"] or checksum(raw)!=digest:
                    raise CacheIntegrityError("CHECKPOINT_CACHE_BYTES_CORRUPT")
                target=staged/"cas"/digest[:2]/digest
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
            with FastTrack42(staged/"index.sqlite3",staged/"cas") as engine:
                integrity=engine.db.execute("PRAGMA integrity_check").fetchone()[0]
                if integrity!="ok":
                    raise CacheIntegrityError("SQLITE_CHECKPOINT_INTEGRITY_FAILED")
                if (engine.revision!=manifest["indexRevision"] or
                        engine._meta("sourceRevision")!=manifest["sourceRevision"] or
                        engine._meta("engineRevision")!=manifest["engineRevision"] or
                        engine._meta("qaVersion")!=manifest["qaVersion"] or
                        engine._meta("compilerVersion")!=manifest["compilerVersion"]):
                    raise CacheIntegrityError("CHECKPOINT_INDEX_METADATA_MISMATCH")
                stored={row[0] for row in engine.db.execute(
                    "SELECT DISTINCT output_sha FROM stage_cache")}
                if stored != {entry["sha256"] for entry in objects}:
                    raise CacheIntegrityError("CHECKPOINT_CACHE_GRAPH_MISMATCH")
            # Commit to a brand-new state dir, after checking every payload.
            staged.rename(state_dir)
    return {"bundleVersion":BUNDLE_VERSION,"namespace":namespace,
            "restoredIndexRevision":manifest["indexRevision"],
            "restoredSourceRevision":manifest["sourceRevision"],
            "verifiedCachedObjects":len(objects),
            "trustedExternalSha256Matched":True,
            "runtimePublished":False}


def main(argv: list[str] | None = None) -> dict:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir",type=Path,required=True)
    parser.add_argument("--namespace",required=True)
    sub=parser.add_subparsers(dest="cmd",required=True)
    make=sub.add_parser("pack")
    make.add_argument("--out",type=Path,required=True)
    take=sub.add_parser("restore")
    take.add_argument("--archive",type=Path,required=True)
    take.add_argument("--expected-sha256",required=True)
    args=parser.parse_args(argv)
    if args.cmd=="pack":
        report=pack(args.state_dir,args.out,namespace=args.namespace)
    else:
        report=restore(args.archive,args.state_dir,namespace=args.namespace,
                       expected_sha256=args.expected_sha256)
    print("FASTTRACK43_CHECKPOINT",json.dumps(report,ensure_ascii=False,sort_keys=True))
    return report


if __name__=="__main__":
    main()
