#!/usr/bin/env python3
"""Fast Track 4.3 read-only REAL SOURCE pilot adapter.

Input: unchanged checked-out source files from pinned external repository SHAs.
Output: normalized, non-publishable records to exercise the *central engine*.

It NEVER modifies external app repos, marks content human-certified, validates
external rights, downloads source data or accepts runtime approval.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import re

from fasttrack4_engine import LOCALES, canonical, sha, validate

ART_COUNT = 100
DAYS_COUNT = 41
HEX = re.compile(r"[a-f0-9]{40}\Z")
FINGERPRINT = re.compile(r"[a-f0-9]{64}\Z")
ART_REVISION = "real-source-artdrift-walters-read-only-v1"
DAYS_REVISION = "real-source-world-days-originator-read-only-v1"


def _assert_commit(value: str) -> str:
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("PINNED_GITHUB_COMMIT_SHA_REQUIRED")
    return value


def _validate_records(rows: list[dict]) -> None:
    seen: set[str] = set()
    for row in rows:
        key = row["id"]
        if key in seen:
            raise ValueError("CROSS_SOURCE_DUPLICATE_ID:" + key)
        seen.add(key)
        issues = validate(row)
        if issues:
            raise ValueError(f"SOURCE_ONLY_NORMALIZATION_HOLD:{key}:{','.join(issues)}")


def normalized_art_walters(data: dict, *, source_commit: str) -> list[dict]:
    _assert_commit(source_commit)
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("ART_EDITORIAL_RECORDS_REQUIRED")
    records = data["records"]
    if len(records) != ART_COUNT:
        raise ValueError("ART_EDITORIAL_COUNT_CHANGED_REVIEW_REQUIRED")
    normalized = []
    for original in records:
        source_key = original.get("sourceKey")
        fingerprint = original.get("sourceFingerprint")
        facts = original.get("sourceFacts")
        locales = original.get("locales")
        if (not isinstance(source_key, str) or not source_key.startswith("walters:")
                or not source_key.split(":",1)[1].isdigit()
                or not isinstance(fingerprint, str)
                or not FINGERPRINT.fullmatch(fingerprint)
                or not isinstance(facts,dict) or not facts
                or not isinstance(locales,dict) or set(locales) != set(LOCALES)):
            raise ValueError("INVALID_ART_SOURCE_CONTRACT")
        row = {
            "id": "art." + source_key.replace(":", "."),
            "status": "RESEARCH_ONLY",
            "approvedForRuntime": False,
            "canonical": {"sourceKey": source_key,
                          "sourceFacts": facts,
                          "originalEditorialStatus": original.get("status")},
            "sources": [{"ref": source_key,
                         "sourceFingerprint": fingerprint,
                         "sourceCommit": source_commit}],
            "rights": {"imageRightsCertifiedByCore": False,
                       "externalDomainReviewPreserved": True},
            "sourceRevision": ART_REVISION + ":" + fingerprint,
            "locales": locales,
        }
        normalized.append(row)
    _validate_records(normalized)
    return normalized


def normalized_world_days(data: dict, *, source_commit: str) -> list[dict]:
    _assert_commit(source_commit)
    if (not isinstance(data,dict) or not isinstance(data.get("records"),list)
            or data.get("publicationAuthorized") is not False):
        raise ValueError("WORLD_DAYS_RESEARCH_ONLY_SOURCE_REQUIRED")
    originals = data["records"]
    if len(originals) != DAYS_COUNT:
        raise ValueError("WORLD_DAYS_SOURCE_COUNT_CHANGED_REVIEW_REQUIRED")
    normalized = []
    for original in originals:
        rid = original.get("id")
        local_titles = original.get("localizedTitles")
        texts = original.get("editorialDrafts")
        url = original.get("sourceUrl")
        if (not isinstance(rid,str) or not rid
                or not isinstance(local_titles,dict) or set(local_titles)!=set(LOCALES)
                or not isinstance(texts,dict) or set(texts)!=set(LOCALES)
                or not isinstance(url,str) or not url.startswith("https://")
                or original.get("publicationAuthorized") is not False):
            raise ValueError("INVALID_WORLD_DAYS_ORIGINATOR_SOURCE")
        row = {
            "id": "days." + rid,
            "status": "RESEARCH_ONLY",
            "approvedForRuntime": False,
            "canonical": {key:value for key,value in original.items()
                          if key not in ("localizedTitles","editorialDrafts")},
            "sources": [{"ref": url, "originator":original.get("primaryOriginatorHost"),
                         "sourceCommit":source_commit}],
            "rights": {"sourceResearchOnly":True,
                       "humanCertificationsInCore":False},
            "sourceRevision": DAYS_REVISION + ":" + data.get("batchId", ""),
            "locales": {lang: {"title":local_titles[lang],
                               "story":texts[lang]} for lang in LOCALES},
        }
        normalized.append(row)
    _validate_records(normalized)
    return normalized


def from_real_sources(art_path: Path, days_path: Path, *,
                      art_commit: str, days_commit: str,
                      variant: str = "baseline") -> tuple[list[dict],dict]:
    if variant not in ("baseline","one-italian-demo-edit","reverted"):
        raise ValueError("INVALID_PILOT_VARIANT")
    art_path,days_path=Path(art_path),Path(days_path)
    art_raw=art_path.read_bytes()
    days_raw=days_path.read_bytes()
    rows=(normalized_art_walters(json.loads(art_raw),source_commit=art_commit)
          + normalized_world_days(json.loads(days_raw),source_commit=days_commit))
    _validate_records(rows)
    original_hash=sha(rows)
    changed = False
    if variant == "one-italian-demo-edit":
        # Explicit synthetic variation of a REAL source record, in isolated CI.
        # NEVER modifies a fetched file, repo or production app.
        rows=copy.deepcopy(rows)
        rows[0]["locales"]["it"]["short"] += " [Test incrementale di origine sintetica]."
        changed=True
        _validate_records(rows)
    report = {
        "schemaVersion": 1,
        "mode": "PINNED_EXTERNAL_PUBLIC_SOURCES_READ_ONLY",
        "sourceFiles": [
            {"repo":"riccardopinato/ArtDrift-Infinite-Art-Gallery",
             "path":"assets/gallery/editorial_walters_6lang.json",
             "pinnedCommit":art_commit,
             "sourceFileSha256":sha_bytes(art_raw),"records":ART_COUNT},
            {"repo":"riccardopinato/World-Days",
             "path":"data/intake/fasttrack3_primary_global41_20261201.json",
             "pinnedCommit":days_commit,
             "sourceFileSha256":sha_bytes(days_raw),"records":DAYS_COUNT},
        ],
        "realSourceRecords":ART_COUNT+DAYS_COUNT,
        "sourceLocaleSlots":(ART_COUNT+DAYS_COUNT)*len(LOCALES),
        "originalNormalizedSha256": original_hash,
        "syntheticTestEdit": changed,
        "syntheticEditLocaleSlots": 1 if changed else 0,
        "runtimePublished": False,
        "domainQaCertifiedByCore": False,
        "externalRepoModified": False,
    }
    return rows,report


def sha_bytes(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def main(argv: list[str] | None = None) -> dict:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--art-source",type=Path,required=True)
    parser.add_argument("--days-source",type=Path,required=True)
    parser.add_argument("--art-commit",required=True)
    parser.add_argument("--days-commit",required=True)
    parser.add_argument("--variant",choices=("baseline","one-italian-demo-edit","reverted"),
                        default="baseline")
    parser.add_argument("--records-out",type=Path,required=True)
    parser.add_argument("--report-out",type=Path,required=True)
    args=parser.parse_args(argv)
    rows,report=from_real_sources(args.art_source,args.days_source,
        art_commit=args.art_commit,days_commit=args.days_commit,
        variant=args.variant)
    args.records_out.parent.mkdir(parents=True,exist_ok=True)
    args.report_out.parent.mkdir(parents=True,exist_ok=True)
    args.records_out.write_bytes(canonical(rows)+b"\n")
    args.report_out.write_bytes(canonical(report)+b"\n")
    print("FASTTRACK43_READ_ONLY_REAL_DATA",json.dumps(report,sort_keys=True))
    return report


if __name__=="__main__":
    main()
