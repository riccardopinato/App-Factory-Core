#!/usr/bin/env python3
"""Fast Track 4.2: transactional event-sourced incremental engine, offline only.

Trust boundary: the upstream source MUST deliver a complete, authoritative,
gap-free changed-record event feed. An unreported change is unknowable here.
A full source snapshot requires reconciliation outside this fast path.

Only writes to its explicitly configured SQLite database and content-addressed
staging directory. It never writes application assets or grants publication.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from typing import Callable

from fasttrack4_engine import LOCALES, SAFE_ID, VERSION, canonical, sha, validate

ENGINE_REVISION = "app-factory-fasttrack4-incremental-v1"
SCOPES = ("qa", "compiler")
SHA_PATTERN = re.compile(r"[a-f0-9]{64}\Z")


class ConflictError(ValueError):
    """Stale source revision, untrusted update or conflicting event identity."""


class CacheIntegrityError(ValueError):
    """Cached bytes fail a recorded content digest; never use silently."""


def facts_of(row: dict) -> dict:
    return {"canonical": row["canonical"], "sources": row["sources"],
            "status": row["status"], "rights": row.get("rights"),
            "sourceRevision": row.get("sourceRevision")}


def locale_sha(rid: str, language: str, value: object) -> str:
    return sha({"format": VERSION, "id": rid, "locale": language, "value": value})


def derived_sha(facts_hash: str, locale_hash: str) -> str:
    return sha({"canonical": facts_hash, "locale": locale_hash})


def checked_row(row: dict, expected_id: str | None = None) -> str:
    if not isinstance(row, dict):
        raise ConflictError("RECORD_MUST_BE_OBJECT")
    rid = row.get("id")
    if not isinstance(rid, str) or not SAFE_ID.fullmatch(rid):
        raise ConflictError("INVALID_SOURCE_ID")
    if expected_id is not None and rid != expected_id:
        raise ConflictError("EVENT_RECORD_ID_MISMATCH")
    issues = validate(row)
    if issues:
        raise ConflictError("SOURCE_QA_HOLD:" + ",".join(issues))
    return rid


class FastTrack42:
    """One trusted source stream / one SQLite index / immutable stage cache.

    Call bootstrap only once. apply_batch requires optimistic global revision
    plus per-record/per-locale CAS hashes; no guess based on mtime or path.
    Tests may pass a one-shot fake QA/compiler; neither may auto-publish.
    """

    def __init__(self, database: Path, cache_dir: Path):
        self.database = Path(database)
        self.cache_dir = Path(cache_dir)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.database), timeout=20, isolation_level=None)
        self.db.execute("PRAGMA busy_timeout=20000")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS records (
            id TEXT PRIMARY KEY, data TEXT NOT NULL, facts_sha TEXT NOT NULL,
            content_sha TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)));
        CREATE TABLE IF NOT EXISTS locales (
            id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,
            lang TEXT NOT NULL, locale_sha TEXT NOT NULL, derived_sha TEXT NOT NULL,
            PRIMARY KEY(id,lang));
        CREATE TABLE IF NOT EXISTS edges (
            parent TEXT NOT NULL, child TEXT NOT NULL, PRIMARY KEY(parent,child));
        CREATE INDEX IF NOT EXISTS edges_parent ON edges(parent);
        CREATE TABLE IF NOT EXISTS pending (
            id TEXT NOT NULL, lang TEXT NOT NULL, reason TEXT NOT NULL,
            revision INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'PENDING',
            PRIMARY KEY(id,lang));
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY, input_sha TEXT NOT NULL,
            before_rev INTEGER NOT NULL, after_rev INTEGER NOT NULL,
            receipt_json TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS stage_cache (
            stage TEXT NOT NULL, input_sha TEXT NOT NULL, output_sha TEXT NOT NULL,
            PRIMARY KEY(stage,input_sha));
        CREATE TABLE IF NOT EXISTS outputs (
            id TEXT NOT NULL, lang TEXT NOT NULL,
            stage_sha TEXT NOT NULL, output_sha TEXT NOT NULL,
            revision INTEGER NOT NULL, PRIMARY KEY(id,lang));
        """)

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "FastTrack42":
        return self

    def __exit__(self, *_args) -> None:
        self.close()

    def _meta(self, key: str) -> str | None:
        row = self.db.execute("SELECT value FROM metadata WHERE name=?", (key,)).fetchone()
        return row[0] if row else None

    def _set_meta(self, key: str, value: str) -> None:
        self.db.execute("INSERT INTO metadata(name,value) VALUES(?,?) "
                        "ON CONFLICT(name) DO UPDATE SET value=excluded.value",
                        (key, value))

    @property
    def revision(self) -> int:
        value = self._meta("revision")
        return int(value) if value is not None else 0

    def _add_edges(self, rid: str) -> None:
        facts = "facts:" + rid
        for lang in LOCALES:
            loc = f"locale:{rid}:{lang}"
            qa = f"qa:{rid}:{lang}"
            artifact = f"artifact:{rid}:{lang}"
            self.db.executemany("INSERT OR IGNORE INTO edges(parent,child) VALUES(?,?)",
                                [(facts, qa), (loc, qa), ("policy:qa", qa),
                                 (qa, artifact), ("policy:compiler", artifact),
                                 (facts, artifact)])

    def _remove_edges(self, rid: str) -> None:
        for lang in LOCALES:
            self.db.execute("DELETE FROM edges WHERE parent=? OR child=?",
                            (f"locale:{rid}:{lang}", f"qa:{rid}:{lang}"))
            self.db.execute("DELETE FROM edges WHERE parent=? OR child=?",
                            (f"qa:{rid}:{lang}", f"artifact:{rid}:{lang}"))
            self.db.execute("DELETE FROM edges WHERE child=?",
                            (f"artifact:{rid}:{lang}",))
        self.db.execute("DELETE FROM edges WHERE parent=?", ("facts:" + rid,))

    def impacted(self, seed_nodes: list[str]) -> list[tuple[str, str]]:
        """Traverse persisted DAG. A facts edit fans out six languages."""
        affected: set[tuple[str, str]] = set()
        for seed in seed_nodes:
            nodes = self.db.execute("""
                WITH RECURSIVE reach(node) AS (
                    SELECT child FROM edges WHERE parent=?
                    UNION
                    SELECT edges.child FROM edges JOIN reach
                        ON edges.parent=reach.node
                ) SELECT node FROM reach WHERE node LIKE 'artifact:%'
            """, (seed,)).fetchall()
            for (node,) in nodes:
                _, rid, lang = node.split(":", 2)
                if self.db.execute("SELECT active FROM records WHERE id=?",
                                   (rid,)).fetchone() == (1,):
                    affected.add((rid, lang))
        return sorted(affected)

    def _save_record(self, row: dict, *, replace: bool = True) -> tuple[str, str]:
        rid = checked_row(row)
        fhash = sha(facts_of(row))
        content_hash = sha(row)
        if replace:
            self.db.execute("""INSERT INTO records(id,data,facts_sha,content_sha,active)
                VALUES(?,?,?,?,1) ON CONFLICT(id) DO UPDATE SET
                data=excluded.data,facts_sha=excluded.facts_sha,
                content_sha=excluded.content_sha,active=1""",
                (rid, canonical(row).decode("utf-8"), fhash, content_hash))
        else:
            self.db.execute("""INSERT INTO records(id,data,facts_sha,content_sha,active)
                VALUES(?,?,?,?,1)""",
                (rid, canonical(row).decode("utf-8"), fhash, content_hash))
        for lang in LOCALES:
            lhash = locale_sha(rid, lang, row["locales"][lang])
            self.db.execute("""INSERT INTO locales(id,lang,locale_sha,derived_sha)
                VALUES(?,?,?,?) ON CONFLICT(id,lang) DO UPDATE SET
                locale_sha=excluded.locale_sha,derived_sha=excluded.derived_sha""",
                (rid, lang, lhash, derived_sha(fhash, lhash)))
        self._add_edges(rid)
        return fhash, content_hash

    def bootstrap(self, rows: list[dict], *,
                  source_revision: str, schedule_initial: bool = True) -> dict:
        if not isinstance(source_revision, str) or not source_revision.strip():
            raise ConflictError("SOURCE_SNAPSHOT_REVISION_REQUIRED")
        if not isinstance(rows, list) or not rows:
            raise ConflictError("NONEMPTY_BASELINE_REQUIRED")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.revision != 0:
                raise ConflictError("INDEX_ALREADY_INITIALIZED")
            seen = set()
            hashes = []
            for row in rows:
                rid = checked_row(row)
                if rid in seen:
                    raise ConflictError("DUPLICATE_SOURCE_ID:" + rid)
                seen.add(rid)
                _, content_hash = self._save_record(row, replace=False)
                hashes.append([rid, content_hash])
                if schedule_initial:
                    self.db.executemany(
                        "INSERT INTO pending(id,lang,reason,revision) VALUES(?,?,'BOOTSTRAP',1)",
                        [(rid, lang) for lang in LOCALES])
            self._set_meta("revision", "1")
            self._set_meta("sourceRevision", source_revision)
            self._set_meta("engineRevision", ENGINE_REVISION)
            self._set_meta("qaVersion", "qa-v1")
            self._set_meta("compilerVersion", "compiler-v1")
            snapshot_sha = sha(sorted(hashes))
            self._set_meta("snapshotSha256", snapshot_sha)
            self.db.execute("COMMIT")
            return {"revision": 1, "sourceRevision": source_revision,
                    "records": len(seen), "locales": len(seen)*len(LOCALES),
                    "snapshotSha256": snapshot_sha,
                    "pending": len(seen)*len(LOCALES) if schedule_initial else 0,
                    "runtimePublished": False}
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _get_record(self, rid: str) -> tuple[dict, str, str, bool]:
        rec = self.db.execute(
            "SELECT data,facts_sha,content_sha,active FROM records WHERE id=?",
            (rid,)).fetchone()
        if not rec:
            raise ConflictError("UNKNOWN_RECORD_ID:" + rid)
        return json.loads(rec[0]), rec[1], rec[2], bool(rec[3])

    def locale_hash(self, rid: str, lang: str) -> str:
        value = self.db.execute(
            "SELECT locale_sha FROM locales WHERE id=? AND lang=?",
            (rid, lang)).fetchone()
        if not value:
            raise ConflictError("UNKNOWN_RECORD_LOCALE")
        return value[0]

    def _apply_one(self, event: dict) -> tuple[list[str], str | None, int]:
        if not isinstance(event, dict) or event.get("op") not in (
                "locale", "facts", "upsert", "remove", "policy"):
            raise ConflictError("UNSUPPORTED_SOURCE_EVENT")
        op = event["op"]
        if op == "policy":
            scope = event.get("scope")
            version = event.get("version")
            if scope not in SCOPES or not isinstance(version, str) or not version.strip():
                raise ConflictError("INVALID_POLICY_EVENT")
            key = "qaVersion" if scope == "qa" else "compilerVersion"
            if event.get("expectedVersion") != self._meta(key):
                raise ConflictError("POLICY_REVISION_MISMATCH")
            if version == self._meta(key):
                return [], None, 0
            self._set_meta(key, version)
            return ["policy:" + scope], None, 0
        rid = event.get("id")
        if not isinstance(rid, str) or not SAFE_ID.fullmatch(rid):
            raise ConflictError("INVALID_EVENT_ID")
        prior = self.db.execute(
            "SELECT data,facts_sha,content_sha,active FROM records WHERE id=?",
            (rid,)).fetchone()
        if op == "upsert":
            row = event.get("record")
            checked_row(row, rid)
            if prior:
                if event.get("expectedContentSha256") != prior[2]:
                    raise ConflictError("RECORD_CAS_MISMATCH")
                old = json.loads(prior[0])
                if prior[3] and old == row:
                    return [], None, 0
                seeds = (["facts:" + rid] if (not prior[3] or
                            facts_of(old) != facts_of(row)) else
                         [f"locale:{rid}:{lang}" for lang in LOCALES
                          if old["locales"][lang] != row["locales"][lang]])
            else:
                if event.get("expectedContentSha256") is not None:
                    raise ConflictError("UNEXPECTED_RECORD_CAS")
                seeds = ["facts:" + rid]
            self._save_record(row)
            return seeds, None, len(LOCALES)
        if prior is None or not prior[3]:
            raise ConflictError("RECORD_MISSING_OR_INACTIVE:" + rid)
        old, old_fact_hash, old_content_sha = json.loads(prior[0]), prior[1], prior[2]
        if op == "remove":
            if event.get("expectedContentSha256") != old_content_sha:
                raise ConflictError("REMOVE_CAS_MISMATCH")
            self.db.execute("UPDATE records SET active=0 WHERE id=?", (rid,))
            self.db.execute("DELETE FROM pending WHERE id=?", (rid,))
            self.db.execute("DELETE FROM outputs WHERE id=?", (rid,))
            self._remove_edges(rid)
            return [], rid, 0
        if op == "locale":
            lang = event.get("locale")
            if lang not in LOCALES:
                raise ConflictError("INVALID_EVENT_LOCALE")
            if event.get("expectedLocaleSha256") != self.locale_hash(rid, lang):
                raise ConflictError("LOCALE_CAS_MISMATCH")
            value = event.get("value")
            if old["locales"][lang] == value:
                return [], None, 0
            old["locales"][lang] = value
            checked_row(old, rid)
            lhash = locale_sha(rid, lang, value)
            self.db.execute("UPDATE records SET data=?,content_sha=? WHERE id=?",
                            (canonical(old).decode(), sha(old), rid))
            self.db.execute("UPDATE locales SET locale_sha=?,derived_sha=? "
                            "WHERE id=? AND lang=?",
                            (lhash, derived_sha(old_fact_hash, lhash), rid, lang))
            return [f"locale:{rid}:{lang}"], None, 1
        if op == "facts":
            if event.get("expectedCanonicalSha256") != old_fact_hash:
                raise ConflictError("FACTS_CAS_MISMATCH")
            fields = event.get("fields")
            if not isinstance(fields, dict) or not fields or set(fields) - set(facts_of(old)):
                raise ConflictError("UNSUPPORTED_FACTS_FIELDS")
            for key, value in fields.items():
                old[key] = value
            checked_row(old, rid)
            new_fact_hash = sha(facts_of(old))
            if new_fact_hash == old_fact_hash:
                return [], None, 0
            self.db.execute("UPDATE records SET data=?,facts_sha=?,content_sha=? WHERE id=?",
                            (canonical(old).decode(), new_fact_hash, sha(old), rid))
            for lang, old_lhash in self.db.execute(
                    "SELECT lang,locale_sha FROM locales WHERE id=?", (rid,)):
                self.db.execute("UPDATE locales SET derived_sha=? WHERE id=? AND lang=?",
                                (derived_sha(new_fact_hash, old_lhash), rid, lang))
            return ["facts:" + rid], None, 0
        raise ConflictError("UNREACHABLE_EVENT_KIND")

    def apply_batch(self, *, event_id: str, expected_revision: int,
                    source_revision: str, changes: list[dict]) -> dict:
        """Atomic CAS event acceptance; no filesystem publication.

        A complete source stream's event ID and global revision are required.
        Undelivered changes cannot be inferred. Deletes are HOLD-only.
        """
        if not isinstance(event_id, str) or not SAFE_ID.fullmatch(event_id):
            raise ConflictError("INVALID_BATCH_ID")
        if not isinstance(expected_revision, int) or expected_revision < 1:
            raise ConflictError("INVALID_EXPECTED_REVISION")
        if not isinstance(source_revision, str) or not source_revision.strip():
            raise ConflictError("SOURCE_REVISION_REQUIRED")
        if not isinstance(changes, list) or not changes:
            raise ConflictError("EMPTY_DELTA_NOT_ALLOWED")
        fingerprint = sha({"eventId": event_id, "expectedRevision": expected_revision,
                           "sourceRevision": source_revision, "changes": changes})
        self.db.execute("BEGIN IMMEDIATE")
        try:
            prior = self.db.execute(
                "SELECT input_sha,after_rev,receipt_json FROM events WHERE event_id=?",
                (event_id,)).fetchone()
            if prior:
                if prior[0] != fingerprint or prior[1] != self.revision:
                    raise ConflictError("DUPLICATE_OR_STALE_EVENT")
                self.db.execute("COMMIT")
                return dict(json.loads(prior[2]), replayed=True)
            if self.revision != expected_revision:
                raise ConflictError("SOURCE_REVISION_CAS_MISMATCH")
            if (source_revision == self._meta("sourceRevision")
                    and not all(isinstance(item, dict) and item.get("op") == "policy"
                                for item in changes)):
                raise ConflictError("SOURCE_REVISION_MUST_ADVANCE")
            seen_items: set[str] = set()
            exclusive_ids: set[str] = set()
            edited_ids: set[str] = set()
            seeds, removed = [], []
            locale_hashes = 0
            for event in changes:
                if not isinstance(event, dict):
                    raise ConflictError("INVALID_SOURCE_EVENT")
                op = event.get("op")
                if op == "policy":
                    key = "policy:" + str(event.get("scope"))
                else:
                    rid = str(event.get("id"))
                    if rid in exclusive_ids:
                        raise ConflictError("AMBIGUOUS_MULTI_EDIT_BATCH:" + rid)
                    if op in ("upsert", "remove"):
                        if rid in edited_ids:
                            raise ConflictError("AMBIGUOUS_MULTI_EDIT_BATCH:" + rid)
                        exclusive_ids.add(rid)
                    else:
                        edited_ids.add(rid)
                    key = (f"locale:{rid}:{event.get('locale')}" if op == "locale"
                           else f"{op}:{rid}")
                if key in seen_items:
                    raise ConflictError("AMBIGUOUS_MULTI_EDIT_BATCH:" + key)
                seen_items.add(key)
                changed, deleted, hashed = self._apply_one(event)
                seeds.extend(changed)
                if deleted:
                    removed.append(deleted)
                locale_hashes += hashed
            affected = self.impacted(seeds)
            for rid, lang in affected:
                self.db.execute("""INSERT INTO pending(id,lang,reason,revision,state)
                    VALUES(?,?,?,?,'PENDING') ON CONFLICT(id,lang) DO UPDATE SET
                    reason=excluded.reason,revision=excluded.revision,state='PENDING'""",
                    (rid, lang, "EVENT_DEPENDENCY_CHANGED", expected_revision+1))
            self._set_meta("revision", str(expected_revision+1))
            self._set_meta("sourceRevision", source_revision)
            active = self.db.execute(
                "SELECT COUNT(*) FROM records WHERE active=1").fetchone()[0]
            receipt = {
                "schemaVersion": 1, "engineRevision": ENGINE_REVISION,
                "eventId": event_id, "beforeRevision": expected_revision,
                "revision": expected_revision+1, "sourceRevision": source_revision,
                "affected": [{"id": rid, "locale": lang} for rid, lang in affected],
                "affectedLocales": len(affected),
                "untouchedLocaleSlots": active*len(LOCALES)-len(affected),
                "localeValuesHashed": locale_hashes,
                "removedHeld": sorted(removed),
                "scope": "AUTHORITATIVE_DELTA_ONLY",
                "runtimePublished": False,
                "domainQaCertified": False,
                "replayed": False}
            self.db.execute("INSERT INTO events(event_id,input_sha,before_rev,after_rev,receipt_json) "
                            "VALUES(?,?,?,?,?)",
                            (event_id, fingerprint, expected_revision, expected_revision+1,
                             canonical(receipt).decode()))
            self.db.execute("COMMIT")
            return receipt
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def export_inventory(self) -> dict:
        """Full independent verification path; intentionally O(total records)."""
        items: dict[str, dict] = {}
        for rid, fhash, content_hash in self.db.execute(
                "SELECT id,facts_sha,content_sha FROM records WHERE active=1 ORDER BY id"):
            locales = {}
            derived = {}
            for lang, loc_hash, d_hash in self.db.execute(
                    "SELECT lang,locale_sha,derived_sha FROM locales WHERE id=?", (rid,)):
                locales[lang] = loc_hash
                derived[lang] = d_hash
            if set(locales) != set(LOCALES):
                raise CacheIntegrityError("INDEX_MISSING_LOCALE")
            items[rid] = {"canonicalSha256": fhash,
                          "localeSha256": locales, "derivedSha256": derived,
                          "contentSha256": content_hash}
        return {"schemaVersion": 1, "engineVersion": VERSION,
                "requiredLocales": list(LOCALES), "items": items, "held": [],
                "valid": len(items), "heldCount": 0,
                "semanticallyCertified": False, "runtimePublished": False}

    def verify_full(self, rows: list[dict]) -> dict:
        """Mandatory O(N) reconciliation with the actual authoritative catalog.

        A missing upstream event cannot be discovered by event-only hashing.
        Full comparison detects unreported edits, duplicate IDs and removals.
        The report never certifies factual claims, rights or translations.
        """
        from fasttrack4_engine import inventory
        if not isinstance(rows, list) or not rows:
            raise ConflictError("AUTHORITATIVE_FULL_SOURCE_REQUIRED")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            expected = inventory(rows)
            if expected["heldCount"] or expected["valid"] != len(rows):
                raise ConflictError("AUTHORITATIVE_SNAPSHOT_INVALID")
            observed = self.export_inventory()
            if expected != observed:
                raise CacheIntegrityError("EVENT_STREAM_AND_FULL_SNAPSHOT_DIVERGED")
            digest = sha([[rid, x["contentSha256"]]
                          for rid, x in sorted(observed["items"].items())])
            self._set_meta("lastFullVerifiedRevision", str(self.revision))
            self._set_meta("lastFullVerifiedSha256", digest)
            self.db.execute("COMMIT")
            return {"revision": self.revision, "verifiedIds": expected["valid"],
                    "verifiedLocaleSlots": expected["valid"]*len(LOCALES),
                    "contentManifestSha256": digest,
                    "upstreamEventStreamReconciled": True,
                    "semanticQaCertified": False,
                    "runtimePublished": False}
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _cas_path(self, digest: str) -> Path:
        if not isinstance(digest, str) or not SHA_PATTERN.fullmatch(digest):
            raise CacheIntegrityError("BAD_CACHE_DIGEST")
        return self.cache_dir / digest[:2] / digest

    def _get_cached(self, stage: str, input_digest: str) -> bytes | None:
        row = self.db.execute(
            "SELECT output_sha FROM stage_cache WHERE stage=? AND input_sha=?",
            (stage, input_digest)).fetchone()
        if row is None:
            return None
        path = self._cas_path(row[0])
        if not path.is_file():
            raise CacheIntegrityError("CACHE_OBJECT_MISSING")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != row[0]:
            raise CacheIntegrityError("CACHE_OBJECT_CORRUPT")
        return data

    def _cache_put(self, stage: str, input_digest: str, data: bytes) -> str:
        if not isinstance(data, bytes):
            raise ValueError("STAGE_OUTPUT_MUST_BE_BYTES")
        if len(data) > 16_000_000:
            raise ValueError("UNBOUNDED_STAGE_ARTIFACT")
        digest = hashlib.sha256(data).hexdigest()
        existing = self.db.execute("SELECT output_sha FROM stage_cache "
                                   "WHERE stage=? AND input_sha=?",
                                   (stage, input_digest)).fetchone()
        if existing and existing[0] != digest:
            raise CacheIntegrityError("NONDETERMINISTIC_STAGE_OUTPUT")
        path = self._cas_path(digest)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise CacheIntegrityError("CONTENT_ADDRESS_COLLISION_OR_CORRUPTION")
        else:
            fd, tempname = tempfile.mkstemp(prefix=".cas-", dir=path.parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                # A concurrent same-key writer must never silently replace bytes.
                if path.exists():
                    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                        raise CacheIntegrityError("CONCURRENT_CAS_COLLISION")
                else:
                    os.replace(tempname, path)
                    tempname = ""
            finally:
                if tempname and os.path.exists(tempname):
                    os.unlink(tempname)
        self.db.execute("INSERT OR IGNORE INTO stage_cache(stage,input_sha,output_sha) "
                        "VALUES(?,?,?)", (stage, input_digest, digest))
        return digest

    def run_pending(self, *, qa: Callable[[dict, str], dict],
                    compile_artifact: Callable[[dict, str, dict], bytes],
                    limit: int = 100) -> dict:
        """Actually produce only queued per-locale artifacts into isolated CAS.

        Caller supplies pure, deterministic, versioned handlers. Their QA result
        controls HOLD, but even PASS does not authorize runtime publication.
        Cache corruption or handler failure is isolated and retained for review.
        """
        if not callable(qa) or not callable(compile_artifact):
            raise ValueError("EXPLICIT_STAGE_HANDLERS_REQUIRED")
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("INVALID_RUN_LIMIT")
        rows = self.db.execute("""SELECT id,lang,revision FROM pending
            WHERE state='PENDING' ORDER BY revision,id,lang LIMIT ?""",
            (limit,)).fetchall()
        executed_qa = executed_compiler = cached_qa = cached_compiler = 0
        finished = held = 0
        failures: list[dict] = []
        for rid, lang, queued_revision in rows:
            try:
                record, facts_hash, _, active = self._get_record(rid)
                if not active:
                    raise ConflictError("INACTIVE_PENDING_SOURCE")
                lhash = self.locale_hash(rid, lang)
                qa_key = sha({"engine": ENGINE_REVISION, "stage": "qa",
                              "version": self._meta("qaVersion"),
                              "facts": facts_hash, "locale": lhash, "id": rid, "lang": lang})
                qa_bytes = self._get_cached("qa", qa_key)
                if qa_bytes is None:
                    qa_result = qa(record, lang)
                    if not isinstance(qa_result, dict) or "status" not in qa_result:
                        raise ValueError("INVALID_QA_HANDLER_RESULT")
                    qa_bytes = canonical(qa_result)
                    self._cache_put("qa", qa_key, qa_bytes)
                    executed_qa += 1
                else:
                    cached_qa += 1
                qa_result = json.loads(qa_bytes)
                if qa_result["status"] != "PASS":
                    self.db.execute("UPDATE pending SET state='HOLD',reason=? "
                                    "WHERE id=? AND lang=? AND revision=?",
                                    ("DOMAIN_QA_HOLD", rid, lang, queued_revision))
                    held += 1
                    continue
                artifact_key = sha({"engine": ENGINE_REVISION, "stage": "compiler",
                                    "version": self._meta("compilerVersion"),
                                    "qa": hashlib.sha256(qa_bytes).hexdigest(),
                                    "facts": facts_hash, "locale": lhash,
                                    "id": rid, "lang": lang})
                output = self._get_cached("compiler", artifact_key)
                if output is None:
                    output = compile_artifact(record, lang, qa_result)
                    self._cache_put("compiler", artifact_key, output)
                    executed_compiler += 1
                else:
                    cached_compiler += 1
                output_sha = hashlib.sha256(output).hexdigest()
                self.db.execute("BEGIN IMMEDIATE")
                try:
                    row = self.db.execute("SELECT revision,state FROM pending "
                                          "WHERE id=? AND lang=?", (rid, lang)).fetchone()
                    if row != (queued_revision, "PENDING"):
                        raise ConflictError("SOURCE_CHANGED_DURING_COMPILATION")
                    self.db.execute("""INSERT INTO outputs(id,lang,stage_sha,output_sha,revision)
                        VALUES(?,?,?,?,?) ON CONFLICT(id,lang) DO UPDATE SET
                        stage_sha=excluded.stage_sha,output_sha=excluded.output_sha,
                        revision=excluded.revision""",
                        (rid, lang, artifact_key, output_sha, queued_revision))
                    self.db.execute("DELETE FROM pending WHERE id=? AND lang=?",
                                    (rid, lang))
                    self.db.execute("COMMIT")
                    finished += 1
                except BaseException:
                    self.db.execute("ROLLBACK")
                    raise
            except Exception as exc:
                if isinstance(exc, (CacheIntegrityError, ConflictError)):
                    # Fail closed, preserve pending event until explicit repair.
                    pass
                self.db.execute("UPDATE pending SET state='HOLD',reason=? "
                                "WHERE id=? AND lang=? AND revision=?",
                                (type(exc).__name__, rid, lang, queued_revision))
                held += 1
                failures.append({"id": rid, "locale": lang, "errorType": type(exc).__name__})
        return {"engineRevision": ENGINE_REVISION,
                "compiled": finished, "held": held, "qaComputed": executed_qa,
                "qaCacheHits": cached_qa, "artifactsComputed": executed_compiler,
                "artifactCacheHits": cached_compiler, "failures": failures,
                "remainingPending": self.db.execute(
                    "SELECT COUNT(*) FROM pending WHERE state='PENDING'").fetchone()[0],
                "runtimePublished": False, "domainQaCertifiedByEngine": False}

    def artifact(self, rid: str, lang: str) -> bytes:
        row = self.db.execute(
            "SELECT stage_sha,output_sha FROM outputs WHERE id=? AND lang=?",
            (rid, lang)).fetchone()
        if not row:
            raise CacheIntegrityError("ARTIFACT_NOT_AVAILABLE")
        result = self._get_cached("compiler", row[0])
        if result is None or hashlib.sha256(result).hexdigest() != row[1]:
            raise CacheIntegrityError("ARTIFACT_SOURCE_MISSING_OR_STALE")
        if self.db.execute("SELECT 1 FROM pending WHERE id=? AND lang=?",
                           (rid, lang)).fetchone():
            raise CacheIntegrityError("ARTIFACT_INVALIDATED_PENDING_QA")
        return result

    def stats(self) -> dict:
        active = self.db.execute(
            "SELECT COUNT(*) FROM records WHERE active=1").fetchone()[0]
        return {"engineRevision": ENGINE_REVISION, "revision": self.revision,
                "sourceRevision": self._meta("sourceRevision"), "activeIds": active,
                "localeSlots": active*len(LOCALES),
                "pending": dict(self.db.execute(
                    "SELECT state,COUNT(*) FROM pending GROUP BY state")),
                "stagedArtifacts": self.db.execute(
                    "SELECT COUNT(*) FROM outputs").fetchone()[0],
                "cacheEntries": dict(self.db.execute(
                    "SELECT stage,COUNT(*) FROM stage_cache GROUP BY stage")),
                "runtimePublished": False}
