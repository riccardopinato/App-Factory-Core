#!/usr/bin/env python3
"""Check Golden engine harvest artifacts and portable consumer test-vector shape.

This deliberately does NOT run donor Dart implementations or certify a consumer.
Actual behavioral acceptance requires an adapter in each app plus exact-head CI.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import re

import yaml


ROOT = Path(__file__).resolve().parents[1]
NEW = {
    "gpx_interoperability_engine": "golden/data/GOLDEN_GPX_INTEROPERABILITY_ENGINE_v1_DRAFT.txt",
    "hybrid_local_search_engine": "golden/data/GOLDEN_HYBRID_LOCAL_SEARCH_ENGINE_v1_DRAFT.txt",
    "civil_date_recurrence_engine": "golden/data/GOLDEN_CIVIL_DATE_RECURRENCE_ENGINE_v1.txt",
    "local_rules_automation_engine": "golden/data/GOLDEN_LOCAL_RULES_AUTOMATION_ENGINE_v1_DRAFT.txt",
    "infinite_canvas_ink_engine": "golden/ui/GOLDEN_INFINITE_CANVAS_INK_ENGINE_v1_DRAFT.txt",
    "spatial_clustering_engine": "golden/data/GOLDEN_SPATIAL_CLUSTERING_ENGINE_v1_DRAFT.txt",
    "explainable_recommendation_engine": "golden/data/GOLDEN_EXPLAINABLE_RECOMMENDATION_ENGINE_v1_DRAFT.txt",
    "performance_regression_fixtures": "golden/governance/GOLDEN_PERFORMANCE_REGRESSION_FIXTURES_v1_DRAFT.txt",
}
UPDATED = {
    "golden/data/GOLDEN_IMPORT_EXPORT_PORTABILITY_FLUTTER_v1_DRAFT.txt": "INTEGRAZIONE 03/11/2026",
    "golden/data/GOLDEN_OFFLINE_CONTENT_PACKS_FLUTTER_v1_DRAFT.txt": "INTEGRAZIONE 03/11/2026",
    "golden/data/GOLDEN_BACKUP_RECOVERY_FLUTTER_v1_DRAFT.txt": "INTEGRAZIONE 03/11/2026",
    "golden/data/GOLDEN_VERSIONED_EDITORIAL_CATALOG_FLUTTER_v1_DRAFT.txt": "INTEGRAZIONE 03/11/2026",
    "golden/data/GOLDEN_INCREMENTAL_PERSISTENT_INDEXING_v1_DRAFT.txt": "INTEGRAZIONE 03/11/2026",
    "golden/governance/GOLDEN_SINGLE_DONOR_CAPABILITY_ADMISSION_v1.txt": "E3 EXECUTION RECIPE",
    "golden/release/GOLDEN_IMMUTABLE_BUILD_TEST_ARTIFACT_v1.txt": "EXACT SOURCE TEST-WORKFLOW",
}
CORE_VECTORS = set(list(NEW)[:4])


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise AssertionError(reason)


# This is a single owner-authorized admission, not a generic status exception.
# Pin the exact independent receipt and internal harness bytes so a missing,
# edited or substituted proof cannot promote a harvested candidate.
PERFORMANCE_ID = "performance_regression_fixtures"
PERFORMANCE_STATUS = "COPY-READY PROCESS — SOURCE-HOST FIXTURE HARNESS, ONE INDEPENDENT CONSUMER"
PERFORMANCE_RECEIPT_SHA256 = "7d703d6614f1f684858f5823dd8461e7a0da4995d1220b21b57f04c8bdfd2131"
PERFORMANCE_SOURCE = "reference_engines/lib/src/performance_fixtures.dart"
PERFORMANCE_TEST = "reference_engines/test/performance_fixtures_test.dart"
PERFORMANCE_SOURCE_BLOB = "ee42172a3267e7ea648816c2c38768bab79362e7"
PERFORMANCE_TEST_BLOB = "5690a377005f3648e6ae9e3d8d138e702f6f1495"


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def validate_performance_copy_ready(entry: dict, doc: str,
                                    reference: bytes, reference_test: bytes) -> None:
    require(entry["status"] == PERFORMANCE_STATUS
            and entry["admission_level"] == "COPY_READY",
            "performance fixture process admission mismatch")
    require("Stato: " + PERFORMANCE_STATUS in doc,
            "performance document/status mismatch")
    require(git_blob_sha(reference) == PERFORMANCE_SOURCE_BLOB
            and git_blob_sha(reference_test) == PERFORMANCE_TEST_BLOB,
            "performance reference source/test changed: requalification required")
    require(PERFORMANCE_SOURCE + " blob " + PERFORMANCE_SOURCE_BLOB in doc
            and PERFORMANCE_TEST + " blob " + PERFORMANCE_TEST_BLOB in doc,
            "performance reference document pins missing")
    receipts = [line for line in doc.splitlines()
                if line.startswith('{"authority":')]
    require(len(receipts) == 1, "performance exact independent receipt missing/duplicate")
    require(hashlib.sha256(receipts[0].encode("utf-8")).hexdigest()
            == PERFORMANCE_RECEIPT_SHA256,
            "performance exact independent receipt changed: requalification required")
    receipt = json.loads(receipts[0])
    require(receipt["authority"] == "SOURCE_HOST_PERFORMANCE_FIXTURE_NOT_DEVICE_CERTIFIED"
            and receipt["referenceSha"] == "be73f82f3006687340b6078e18035722b0e968c4"
            and receipt["sourceSHA"] == "933ade572e82662041613fb675666c5e7c39534a"
            and receipt["workflowRunURL"] == "https://github.com/riccardopinato/FrameLab-Google-AI-Studio/actions/runs/51714936854"
            and receipt["thresholdPolicy"] == "correctness_only_no_latency_threshold",
            "performance receipt authority/source/runner scope mismatch")
    require("fail-closed inconsistent output test" in doc
            and b"INCONSISTENT_OUTPUT" in reference_test
            and b"INVALID_MEASUREMENT" in reference_test,
            "performance positive/negative evidence boundary missing")
    require("COPY-READY SCOPE" in doc
            and "performance, universal timing ceilings, comparative speedups" in doc
            and "thermal/FPS/battery, Store readiness, or E5 certification" in doc
            and "One independent implementation is sufficient for COPY-READY only" in doc,
            "performance non-certification boundaries missing")


def main() -> None:
    registry = yaml.safe_load((ROOT / "golden/GOLDEN_REGISTRY.yaml").read_text(encoding="utf-8"))
    current = yaml.safe_load((ROOT / "CURRENT.yaml").read_text(encoding="utf-8"))
    index = (ROOT / "golden/GOLDEN_INDEX_CURRENT.txt").read_text(encoding="utf-8")
    index_version = current["golden_index"]["version"]
    require(index_version >= 28, "Golden Index older than engine harvest baseline v28")
    require(registry["index_version"] == index_version, "Golden Registry vs CURRENT index drift")
    registered = {entry["id"]: entry for entry in registry["goldens"]}
    require(len(registered) == len(registry["goldens"]), "duplicate registry IDs")
    require(len(registered) >= 59, "engine harvest baseline must retain all 59 legacy Goldens")
    scoped_e5 = {
        "hybrid_local_search_ephemeral_scoped": "golden/data/GOLDEN_HYBRID_LOCAL_SEARCH_EPHEMERAL_CORE_v1.txt",
        "gpx_read_only_preview_scoped": "golden/data/GOLDEN_GPX_READ_ONLY_PREVIEW_CORE_v1.txt",
    }
    if index_version >= 29:
        for ident, rel in scoped_e5.items():
            require(ident in registered, "missing scoped E5 Golden: " + ident)
            item = registered[ident]
            require(item["status"] == "CERTIFIED GOLDEN" and item["path"] == rel,
                    "scoped E5 registry mismatch: " + ident)
            doc = (ROOT / rel).read_text(encoding="utf8")
            require("E5" in doc and "INDEPENDENT" in doc.upper() and "NOT CERTIFIED" in doc.upper() or
                    "E5" in doc and "Independent consumer" in doc and "NOT" in doc,
                    "scoped Golden must state evidence and negative boundary: " + ident)
        if index_version == 29:
            require(len(registered) == 61, "v29 scoped index must have 61 Goldens")
        elif index_version in (30, 31, 32):
            # v31 accepts one explicitly registered product-owned design CANDIDATE.
            # Preserve the 62 legacy entries rather than weakening the count gate.
            expected = {30: 62, 31: 63, 32: 64}[index_version]
            require(len(registered) == expected,
                    f"v{index_version} scoped index must have {expected} Goldens")
            if index_version >= 31:
                design = registered.get("product_owned_design_system")
                require(isinstance(design, dict)
                        and design["path"] == "golden/ui/GOLDEN_PRODUCT_OWNED_DESIGN_SYSTEM_v1_DRAFT.txt"
                        and design["status"] == "DRAFT / CANDIDATE — NON COPY-READY"
                        and design["admission_level"] == "CANDIDATE",
                        "product-owned design Golden must remain non-copy-ready")
            if index_version == 32:
                release = registered.get("store_release_readiness")
                require(isinstance(release, dict)
                        and release["path"] == "golden/release/GOLDEN_STORE_RELEASE_READINESS_v1_DRAFT.txt"
                        and release["status"] == "DRAFT / PROCESS CANDIDATE — NON COPY-READY"
                        and release["admission_level"] == "CANDIDATE",
                        "v32 store-readiness Golden must remain a candidate")
                require(release["path"].rsplit("/", 1)[-1] in index,
                        "v32 store-readiness Golden missing from index")
            rea = registered.get("rea_cli_reverse_intelligence")
            require(isinstance(rea, dict), "missing REA CLI Golden in v30/v31")
            expected = ("COPY-READY PROCESS", "COPY_READY") if index_version == 30 else (
                "CERTIFIED PROCESS", "CERTIFIED_PROCESS")
            require(rea["status"] == expected[0] and
                    rea["admission_level"] == expected[1] and
                    rea["path"] == "golden/governance/GOLDEN_REA_CLI_REVERSE_INTELLIGENCE_v1.txt",
                    "REA CLI Golden must honor exact version-scoped admission")
            doc = (ROOT / rea["path"]).read_text(encoding="utf-8")
            require("CLI ONLY" in doc and "CERTIFIED GOLDEN" in doc and
                    "historical user" in doc.lower() and
                    "UNVALIDATED_EXTERNAL_OUTPUT" in doc and "E5" in doc,
                    "REA CLI process must preserve execution, provenance and E5 boundaries")
            require(rea["path"].rsplit("/", 1)[-1] in index,
                    "REA CLI v30/v31 Golden missing from index")
        else:
            raise AssertionError("unreviewed Golden Index version in engine harvest test")
    else:
        require(index_version == 28 and len(registered) == 59,
                "v28 legacy Golden count drift")
    for ident, rel in NEW.items():
        require(ident in registered, "unregistered engine: " + ident)
        entry = registered[ident]
        require(entry["path"] == rel, "wrong path: " + ident)
        doc = (ROOT / rel).read_text(encoding="utf-8")
        if ident == "civil_date_recurrence_engine":
            require(entry["status"].startswith("COPY-READY GOLDEN"), "consumer pilot missing: " + ident)
        elif ident == PERFORMANCE_ID and index_version == 32:
            validate_performance_copy_ready(entry, doc,
                                            (ROOT / PERFORMANCE_SOURCE).read_bytes(),
                                            (ROOT / PERFORMANCE_TEST).read_bytes())
        else:
            require(entry["status"].startswith("DRAFT /"), "unearned certification: " + ident)
        require("DONOR SOURCE (PINNED)" in doc, "missing provenance: " + ident)
        require(re.search(r"@[0-9a-f]{40}", doc) is not None, "missing original SHA: " + ident)
        require("test/" in doc, "missing source test path: " + ident)
        require("CONSUMER TEST MATRIX" in doc or "TEST MATRIX" in doc, "missing consumer gates: " + ident)
        require("END GOLDEN" in doc, "unclosed contract: " + ident)
        require(rel.split("/")[-1] in index, "missing index entry: " + ident)
    for rel, marker in UPDATED.items():
        doc = (ROOT / rel).read_text(encoding="utf-8")
        require(marker in doc, "missing donor consolidation: " + rel)
    fixture = json.loads((ROOT / "contracts/engine_reuse_acceptance_v1.json").read_text(encoding="utf-8"))
    require(fixture["schemaVersion"] == 1, "wrong fixture schema")
    require(fixture["status"] == "CONSUMER_ACCEPTANCE_VECTORS_NOT_IMPLEMENTATION_TESTS",
            "fixtures may not claim runtime correctness")
    vectors = fixture["contracts"]
    require({v["id"] for v in vectors} == CORE_VECTORS, "wrong fixture contract set")
    seen = set()
    count = 0
    for contract in vectors:
        cases = contract["cases"]
        require(len(cases) >= 5, "too few cases: " + contract["id"])
        require(any(c["kind"] == "reject" for c in cases) or (contract["id"] == "civil_date_recurrence_engine" and any(c["expected"].get("resolved") is False for c in cases)), "missing reject or unresolved case: " + contract["id"])
        for case in cases:
            case_id = case["id"]
            require(case_id not in seen, "duplicate case ID: " + case_id)
            seen.add(case_id)
            require(case["kind"] in ("success", "reject"), "unsupported kind: " + case_id)
            require(isinstance(case["input"], dict) and isinstance(case["expected"], dict),
                    "invalid test vector: " + case_id)
            require(bool(case["expected"]), "missing expected results: " + case_id)
            count += 1
    reference_verified = {
        "hybrid_local_search_engine": "reference_engines/lib/src/hybrid_search.dart",
        "local_rules_automation_engine": "reference_engines/lib/src/local_rules.dart",
        "explainable_recommendation_engine": "reference_engines/lib/src/explainable_recommendation.dart",
        "spatial_clustering_engine": "reference_engines/lib/src/spatial_clustering.dart",
    }
    for ident, path in reference_verified.items():
        entry = registered[ident]
        require("REFERENCE IMPLEMENTED" in entry["status"],
                "reference evidence not reflected in registry: " + ident)
        require((ROOT / path).is_file(), "reference implementation missing: " + path)
        require("REFERENCE IMPLEMENTATION / TEST EVIDENCE" in (ROOT / NEW[ident]).read_text(),
                "reference evidence missing in Golden: " + ident)
    partial_reference_verified = {
        "infinite_canvas_ink_engine": "reference_engines/lib/src/canvas_ink.dart",
        "performance_regression_fixtures": "reference_engines/lib/src/performance_fixtures.dart",
    }
    for ident, path in partial_reference_verified.items():
        entry = registered[ident]
        # Performance v32 has an exact proof check above, not a generic bypass.
        # All other partial-reference contracts retain their original status gate.
        if ident == PERFORMANCE_ID and index_version == 32:
            require(entry["status"] == PERFORMANCE_STATUS,
                    "performance reference implementation status stale")
        else:
            require("IMPLEMENTED" in entry["status"],
                    "reference implementation status stale: " + ident)
        require((ROOT / path).is_file(), "missing reference module: " + path)
        require("PARTIAL REFERENCE" in (ROOT / NEW[ident]).read_text(),
                "missing scoped partial certification: " + ident)
    for source in ("reference_engines/lib/src/gpx.dart",
                   "reference_engines/lib/src/civil_date.dart",
                   "reference_engines/test/acceptance_vectors_test.dart"):
        require((ROOT / source).is_file(), "missing reference source: " + source)
    print(f"GOLDEN ENGINE CONTRACT SHAPE: PASS ({len(NEW)} specs, "
          f"{len(UPDATED)} extensions, {count} portable acceptance vectors)")
    print("IMPORTANT: structural/fixture validation only; not consumer Dart runtime tests.")


if __name__ == "__main__":
    main()
