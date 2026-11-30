#!/usr/bin/env python3
"""Read-only, SHA-pinned consumer pilots for Fast Track IA Massivo.

Consumes the existing *app-owned* semantic QA exporters; never copies their
domain logic or publishes source content. Art Drift uses its immutable 100-work
source pilot with immutable catalogue blob checks. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CORE = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "semantic_qa"))

from massive_orchestrator import inventory, plan
from semantic_qa import audit


CONSUMERS = {
    "world_days": {
        "repository": "riccardopinato/World-Days",
        "sha": "5a023babb04380ea6413854a26983fefb3d67388",
        "sourceLocale": "en",
        "locales": ("en", "it", "es", "fr", "de", "pt"),
        "contract": "PUBLISHED_DOSSIERS_ONLY_NOT_CANONICAL_1111",
    },
    "cooking_anime": {
        "repository": "riccardopinato/CookingAnime",
        "sha": "53e689de86ffcde9c064272bb025ece5afb1a473",
        "sourceLocale": "it",
        "locales": ("it", "en", "es", "fr", "de", "pt"),
        "contract": "AUTHORING_RECIPES_162_NOT_GENERATED_RUNTIME_PROOF",
    },
    "art_drift": {
        "repository": "riccardopinato/ArtDrift-Infinite-Art-Gallery",
        "sha": "11be523ef47d5fd7441c9852037e4371bd267f14",
        "sourceLocale": "en",
        "locales": ("it", "en", "fr", "es", "de", "pt"),
        "contract": "SOURCE_SNAPSHOT_100_NOT_AI_GENERATED_NOT_IMAGE_LICENSED",
    },
}


def _local_module(path: Path):
    if not path.is_file():
        raise ValueError(f"consumer-owned adapter is missing: {path}")
    spec = importlib.util.spec_from_file_location("pinned_consumer_semantic_adapter",
                                                  str(path))
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load consumer-owned adapter: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _nonempty(value: object) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return bool(value) and all(_nonempty(x) for x in value)
    if isinstance(value, dict):
        return bool(value) and any(_nonempty(x) for x in value.values())
    return value is not None


def _localized_complete(source: object, target: object) -> bool:
    """Conservative parity. Only populated source fields establish requirements."""
    if isinstance(source, str):
        return not source.strip() or isinstance(target, str) and bool(target.strip())
    if isinstance(source, list):
        return not source or (isinstance(target, list)
                              and len(source) == len(target)
                              and all(_localized_complete(a, b)
                                      for a, b in zip(source, target)))
    if isinstance(source, dict):
        return not source or (isinstance(target, dict)
                              and all(k in target and _localized_complete(v, target[k])
                                      for k, v in source.items()))
    return True


def normalize_semantic(app: str, exported: dict) -> dict:
    cfg = CONSUMERS[app]
    if (exported.get("schemaVersion") != 1
            or exported.get("privacy") != "PUBLIC_EDITORIAL"
            or exported.get("sourceLocale") != cfg["sourceLocale"]
            or set(exported.get("targetLocales", []))
               != set(cfg["locales"]) - {cfg["sourceLocale"]}
            or not isinstance(exported.get("records"), list)):
        raise ValueError("consumer semantic QA export contract mismatch")
    conflicts = {c["id"] for c in exported.get("sourceWarnings", {})
                 .get("conflictingDuplicateDossiers", [])}
    ids = set()
    rows = []
    for record in exported["records"]:
        rid = record.get("id")
        if not isinstance(rid, str) or not rid or rid in ids:
            raise ValueError("missing or duplicate consumer canonical ID")
        ids.add(rid)
        source = record.get("source")
        if not isinstance(source, dict) or not _nonempty(source):
            raise ValueError(f"{rid}: missing editorial source")
        translated = record.get("translations", {})
        if not isinstance(translated, dict):
            raise ValueError(f"{rid}: malformed translated content")
        existing = {cfg["sourceLocale"]: json.dumps(source, ensure_ascii=False)}
        for locale in cfg["locales"]:
            if locale == cfg["sourceLocale"]:
                continue
            target = translated.get(locale)
            if (isinstance(target, dict) and _nonempty(target)
                    and _localized_complete(source, target)):
                existing[locale] = json.dumps(target, ensure_ascii=False)
        row = {"id": rid, "payload": record, "existingLocales": existing}
        if rid in conflicts:
            row["hold"] = "CONFLICTING_PUBLISHED_DOSSIERS_REVIEW"
        rows.append(row)
    if not rows:
        raise ValueError("empty consumer export")
    unknown = conflicts - ids
    if unknown:
        raise ValueError("conflict references unknown IDs")
    return {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL",
            "locales": list(cfg["locales"]), "records": rows}


def _git_blob(path: Path) -> str:
    raw = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def normalize_art(root: Path) -> tuple[dict, dict]:
    pilot_path = root / "data/qwen_pilot/pilot_100.json"
    pilot = json.loads(pilot_path.read_text(encoding="utf-8"))
    cfg = CONSUMERS["art_drift"]
    if (pilot.get("schema_version") != "artdrift.qwen.editorial.pilot.v1"
            or set(pilot.get("locales", [])) != set(cfg["locales"])
            or len(pilot.get("artworks", [])) != 100):
        raise ValueError("unexpected Art Drift immutable pilot schema")
    catalogs = {}
    for rel, expected in pilot.get("source_catalog_blobs", {}).items():
        if rel not in ("assets/gallery/catalog.json", "assets/museums/catalog.json"):
            raise ValueError(f"unexpected Art Drift source catalog: {rel}")
        file = root / rel
        if _git_blob(file) != expected:
            raise ValueError(f"Art Drift source catalog drifted: {rel}")
        entries = json.loads(file.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise ValueError("catalog must be a list")
        keys = [str(x["id"]) for x in entries]
        if len(set(keys)) != len(keys):
            raise ValueError(f"duplicate art source IDs in {rel}")
        catalogs[rel] = {str(x["id"]): x for x in entries}
    if set(catalogs) != {"assets/gallery/catalog.json", "assets/museums/catalog.json"}:
        raise ValueError("Art Drift source snapshot incomplete")
    seen, museums, records, missing_media = set(), set(), [], []
    for item in pilot["artworks"]:
        rid, rel, source = item.get("source_key"), item.get("source_catalog"), item.get("source_record")
        if (not isinstance(rid, str) or not rid or rid in seen
                or rel not in catalogs or not isinstance(source, dict)):
            raise ValueError("missing, duplicate or untrusted artwork identity")
        seen.add(rid)
        actual = catalogs[rel].get(str(source.get("id")))
        if actual is None:
            raise ValueError(f"{rid}: artwork not in pinned catalog")
        for field in ("title", "artist_title", "date_display", "artwork_type_title",
                      "medium_display", "bootstrap_asset", "is_public_domain"):
            expected = source.get(field)
            if expected is not None and actual.get(field) != expected:
                raise ValueError(f"{rid}: catalog source mismatch in {field}")
        museum = source.get("museum_source") or ("aic" if rel.endswith("gallery/catalog.json") else None)
        if not museum or not rid.startswith(f"{museum}:"):
            raise ValueError(f"{rid}: museum/source key mismatch")
        museums.add(museum)
        asset = source.get("bootstrap_asset")
        row = {"id": rid, "payload": {"sourceRecord": source,
                                      "sourceCatalog": rel, "editorialScope": "DRAFT_ONLY"},
               "existingLocales": {}}
        if (not isinstance(asset, str) or not asset.startswith("assets/")
                or ".." in Path(asset).parts or not (root / asset).is_file()):
            row["hold"] = "MISSING_BUNDLED_MEDIA_SOURCE"
            missing_media.append(rid)
        records.append(row)
    if len(museums) != 6:
        raise ValueError("Art Drift 100-work pilot must cover six museums")
    return {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL",
            "locales": list(cfg["locales"]), "records": records}, {
                "museumCount": len(museums), "missingBundledMedia": missing_media,
                "catalogSha": dict(pilot["source_catalog_blobs"]),
            }


def load_consumer(app: str, root: Path) -> tuple[dict, dict | None, dict]:
    if app not in CONSUMERS or not root.is_dir():
        raise ValueError("invalid consumer or missing root directory")
    if app == "art_drift":
        data, info = normalize_art(root)
        return data, None, info
    adapter = _local_module(root / "tool/semantic_qa_adapter.py")
    qa_data = adapter.collect(root)
    return normalize_semantic(app, qa_data), qa_data, {
        "sourceWarnings": qa_data.get("sourceWarnings", {}),
        "consumerExporter": "tool/semantic_qa_adapter.py",
    }


def run_pilot(app: str, root: Path, batch_size: int = 100, workers: int = 4) -> dict:
    if not 1 <= workers <= 8 or not 1 <= batch_size <= 100:
        raise ValueError("workers must be 1..8; batch size 1..100")
    data, qa_data, context = load_consumer(app, root)
    report, _ = inventory(data)
    planning, batches = plan(data, None, batch_size)
    if not report["valid"]:
        raise ValueError("inventory invalid")
    if len({r["id"] for b in batches for r in b}) != planning["pendingCount"]:
        raise ValueError("non-disjoint planned IDs")
    result = {
        "schemaVersion": 1, "app": app, "sourceRepository": CONSUMERS[app]["repository"],
        "expectedPinnedSourceSha": CONSUMERS[app]["sha"],
        "sourceCheckoutShaVerifiedByRunner": False,
        "scope": CONSUMERS[app]["contract"],
        "inventory": {"recordCount": report["recordCount"], "counts": report["counts"],
                      "authority": report["authority"]},
        "plan": {"pendingCount": planning["pendingCount"],
                 "batchSizes": [len(b) for b in batches], "workersConfigured": workers,
                 "workersExecuted": 0, "generationExecuted": False},
        "QA": {"mode": "NOT_PERFORMED", "semanticModelActuallyUsed": False},
        "integration": {"newlyIntegratedByPilot": 0, "publish": False,
                        "sourceModified": False, "runtimeVerified": False},
        "context": context,
    }
    if qa_data is not None:
        cache = {}
        cold = audit(qa_data, workers=workers, batch_size=batch_size, cache=cache)
        warm = audit(qa_data, workers=workers, batch_size=batch_size, cache=cache)
        if (warm["cachedComparisons"] < cold["cachedComparisons"]
                or cold["comparisonCount"] != warm["comparisonCount"]
                or cold["counts"] != warm["counts"]):
            raise ValueError("Semantic QA incremental cache regression")
        result["QA"] = {
            "mode": "OFFLINE_ONLY_NOT_SEMANTICALLY_CERTIFIED",
            "recordCount": cold["recordCount"],
            "comparisonCount": cold["comparisonCount"],
            "coldCachedComparisons": cold["cachedComparisons"],
            "warmCachedComparisons": warm["cachedComparisons"],
            "counts": cold["counts"], "semanticModelActuallyUsed": False,
            "certification": "NOT_CERTIFIED",
        }
    else:
        result["QA"]["reason"] = "NO_AUTHORED_SIX_LOCALE_TRANSLATIONS_IN_ART_SOURCE_PILOT"
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", choices=sorted(CONSUMERS), required=True)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--batch-size", type=int, default=100)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    result = run_pilot(args.app, args.root, args.batch_size, args.workers)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                           encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("app", "inventory", "plan", "QA",
                                                    "integration")}, sort_keys=True))


if __name__ == "__main__":
    main()
