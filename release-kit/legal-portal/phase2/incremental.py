#!/usr/bin/env python3
"""Add-only legal site preparation. No network, publication or deployment authority."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import sys

HERE = Path(__file__).resolve().parent
PORTAL = HERE.parent
LEGACY = runpy.run_path(str(HERE / "build.py"), run_name="legal_phase2_legacy")
require = LEGACY["require"]
keys = LEGACY["keys"]
plain = LEGACY["plain"]
digest = LEGACY["canonical_sha256"]
Invalid = LEGACY["Invalid"]
Blocked = LEGACY["Blocked"]
STATE = "LEGAL_SITE_INCREMENTAL_PREDEPLOY_REVIEWED_BY_OWNER"
PLAN = "LOCAL_LEGAL_SITE_INCREMENTAL_PLAN_NOT_DEPLOYED"
RECOVERY_TYPE = "RECOVERY_EVIDENCE_ANCHOR_V1"
RECOVERY_STATE = "LEGAL_SITE_INCREMENTAL_RECOVERY_PREDEPLOY_REVIEWED_BY_OWNER"
SITE_REFS = LEGACY["SITE_REFS"]
APP_REFS = LEGACY["APP_REFS"]
IDENTITIES = LEGACY["RELEASE_IDENTITIES"]
ORIGIN = LEGACY["SITE_ORIGIN"]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
HEX40 = re.compile(r"[a-f0-9]{40}")
HEX64 = re.compile(r"[a-f0-9]{64}")
FIXED = {"index.html", "style.css", "robots.txt"}
MAX_PUBLIC_BYTES = 1024 * 1024
ADMISSION_FIELDS = LEGACY["DRAFT_FIELDS"] | {
    "final_policy", "candidate_scope_review_reference", "hold_scope_review_reference",
    "admission_review_reference",
}
RECORD_FIELDS = {"slug", "draft_sha256", "final_policy_sha256", "effective_date",
                 "publication_url", "release_review_sha256", "admission_sha256"} | IDENTITIES | APP_REFS


def sha(value, pattern=HEX64):
    require(isinstance(value, str) and pattern.fullmatch(value) and set(value) != {"0"},
            "invalid or zero SHA")
    return value


def slug(value):
    require(isinstance(value, str) and len(value) <= 80 and SLUG.fullmatch(value), "invalid slug")
    return value


def seal(value, field):
    require(value[field] == digest({k: v for k, v in value.items() if k != field}), field + " mismatch")


def references(value, names):
    LEGACY["require_refs"](value, names)


def strict_registry(registry, catalog):
    """Version-controlled admission pins, never supplied by an approval packet."""
    errors = LEGACY["phase1_globals"]()["check_catalog"](catalog)
    require(not errors, "invalid Phase1 catalog")
    staged = {a["slug"]: a for a in catalog["apps"]}
    expected_registry = {"schema_version", "state", "previous", "admitted"}
    if isinstance(registry, dict) and "recovery_anchor" in registry:
        expected_registry.add("recovery_anchor")
    keys(registry, expected_registry, "admission registry")
    require(type(registry["schema_version"]) is int and registry["schema_version"] == 1
            and registry["state"] == LEGACY["DRAFT_STATE"], "invalid registry state")
    previous = registry["previous"]
    keys(previous, {"release_id", "hosting_version", "manifest_sha256", "receipt_sha256",
                    "published", "files"}, "previous release anchor")
    for f in ("release_id", "hosting_version"):
        plain(previous[f], f, 100)
    for f in ("manifest_sha256", "receipt_sha256"):
        if previous[f] is not None:
            sha(previous[f])
    published = previous["published"]
    require(isinstance(published, dict) and 2 <= len(published) <= len(staged), "invalid previous policy roster")
    for k, name in published.items():
        slug(k)
        plain(name, "published name", 160)
        require(k in staged, "published slug missing in Phase1")
    require(all(published.get(k) == v["name"] for k, v in LEGACY["CANDIDATES"].items()),
            "first release policy roster must be preserved")
    expected = FIXED | {k + ".html" for k in published}
    keys(previous["files"], expected, "previous complete file inventory")
    for value in previous["files"].values():
        sha(value)
    if set(published) == set(LEGACY["CANDIDATES"]):
        require(previous["release_id"] == FIRST_RELEASE["release_id"]
                and previous["hosting_version"] == FIRST_RELEASE["hosting_version"]
                and previous["files"]["index.html"] == FIRST_RELEASE["index_sha256"],
                "first observed five-file release anchor changed")
    # First two policy pages, CSS and robots never change in the add-only lane.
    require(all(previous["files"].get(k) == v for k, v in FIRST_IMMUTABLE.items()),
            "historical first release bytes changed")
    recovery = strict_recovery_pin(registry.get("recovery_anchor"), previous)
    admitted = registry["admitted"]
    require(isinstance(admitted, list) and len(admitted) <= len(staged) - len(published),
            "invalid admitted list")
    result = {}
    if admitted:
        require(recovery is not None or (previous["manifest_sha256"] is not None
                and previous["receipt_sha256"] is not None),
                "previous actual manifest/receipt or distinct recovery evidence pins required")
    for d in admitted:
        keys(d, ADMISSION_FIELDS, "admitted app")
        k = slug(d["slug"])
        require(k in staged and k not in published and k not in result, "unadmitted/duplicate/published slug")
        require(all(d[f] == staged[k][f] for f in ("name", "repository", "package_id")),
                "Phase1 identity mismatch")
        sha(d["source_sha"], HEX40)
        sha(d["apk_sha256"])
        sha(d["aab_sha256"])
        require(d["apk_sha256"] != d["aab_sha256"], "distinct APK/AAB evidence required")
        plain(d["version_name"], "version_name", 80)
        require(type(d["version_code"]) is int and 0 < d["version_code"] <= 2100000000,
                "invalid version_code")
        require(d["signing_scope"] in ("INTERNAL", "PRODUCTION"), "QA/unqualified signer forbidden")
        plain(d["candidate_evidence_url"], "candidate_evidence_url", 512)
        require(re.fullmatch(r"https://github\.com/" + re.escape(d["repository"]) + r"/actions/runs/[1-9][0-9]*",
                             d["candidate_evidence_url"]), "exact candidate run reference required")
        references(d, {"candidate_evidence_url", "candidate_scope_review_reference",
                       "hold_scope_review_reference", "admission_review_reference"})
        plain(d["legal_operator"], "legal_operator", 160)
        LEGACY["valid_email"](d["privacy_contact"], "privacy_contact")
        require(all(d[f] is None for f in ("effective_date", "review_reference", "publication_url")),
                "staging dates, reviews and public URLs must remain null")
        LEGACY["text_list"](d["open_gates"], "open_gates")
        require(len(set(d["open_gates"])) == len(d["open_gates"]), "duplicate open gate")
        # No global string substitution or implicit conversion of draft into final text.
        LEGACY["validate_policy"](d["policy"])
        LEGACY["validate_policy"](d["final_policy"])
        result[k] = d
    return previous, result


FIRST_RELEASE = {
    "release_id": "1798470920541000",
    "hosting_version": "86ffc8cafdcbe8f6",
    "index_sha256": "9d311360ad00920bfe270819122f47a3f2fddc064e215ad48f306b26b8545eab",
}
FIRST_IMMUTABLE = {
    "rotate-180.html": "1bc2081b6e7332d07869583e41f207754e12cfd98796675d129b6f9261048cd6",
    "tabletop-motion-alarm.html": "f778b26f9e3c7b7e3279010b65e5f8626f9019d150ec77952fde804799c228c4",
    "robots.txt": "16ceb5ee3e0dc13aa9adf31a3ebbe45a1d965b8c2b9f72eaf84e5911e140ed95",
    "style.css": "27dbf0c53681658435d22ec07bbb39367bbf31790e1402cd08096591a41dc5b6",
}


# These are digest attestations of the original observed receipt, not a reconstruction
# of the missing exported manifest. No private reference or receipt content is stored here.
HISTORICAL_RECEIPT_SHA256 = "b364300325fb8b0f4d426ba73d48842a43bb5ee87fcb03ec56fb4384ab7ee976"
HISTORICAL_RECEIPT_RAW_SHA256 = "897853d895f5ab29520063d4d47c4daf6ed32afd2d7ea3f79486d5ee5931c0ee"
HISTORICAL_ATTESTED_MANIFEST_SHA256 = "78e4fda49a5efc3a06436c6dac8ffbaa52b5ab4fc3a0915a07fe6f1995091d33"
HISTORICAL_DRAFT_SHA256 = {
    "rotate-180": "2f1cf43d109db9e54c854cd637f82cf7355d0f8a195ae7a2d2c56519774a90e5",
    "tabletop-motion-alarm": "0355f512008d6a317e601e6d3c4e022d3954fbd22dcf313e1c45d73422c72510",
}
HISTORICAL_POLICY_SHA256 = {
    "rotate-180": "d33a6a91cf106490ace5bb752ec1f4a72d1a81087e0c7b794e328cf98f882da5",
    "tabletop-motion-alarm": "31326775a69c8735e7dca971b86ff782f591f1c670a9dab8bf04de8d540886be",
}
HISTORICAL_EFFECTIVE_DATE = "2026-12-28"
RECOVERY_REFS = {"owner_recertification_reference", "independent_review_reference",
                 "historical_policy_dossier_reference", "original_receipt_custody_reference"}
RECOVERY_INVENTORY_REFS = {"authenticated_inventory_reference", "rollback_review_reference",
                           "project_configuration_review_reference"}


def strict_recovery_pin(pin, anchor):
    if pin is None:
        return None
    keys(pin, {"type", "manifest_recovery", "evidence_sha256", "receipt_sha256"}, "recovery pin")
    require(pin["type"] == RECOVERY_TYPE and pin["manifest_recovery"] == "NOT_RECOVERED",
            "wrong recovery pin type/state")
    sha(pin["evidence_sha256"])
    sha(pin["receipt_sha256"])
    require(anchor["manifest_sha256"] is None and anchor["receipt_sha256"] is None,
            "recovery cannot replace or mix with actual original custody pins")
    require(set(anchor["published"]) == set(LEGACY["CANDIDATES"])
            and anchor["release_id"] == FIRST_RELEASE["release_id"]
            and anchor["hosting_version"] == FIRST_RELEASE["hosting_version"]
            and anchor["files"] == {**FIRST_IMMUTABLE, "index.html": FIRST_RELEASE["index_sha256"]},
            "recovery restricted to the exact first historical release")
    return pin


def historical_policy_records(drafts):
    """Known approved policy text/candidate/date only; never invent original review digest."""
    require(isinstance(drafts, dict) and set(drafts) == set(LEGACY["CANDIDATES"]),
            "historical draft roster incomplete")
    out = []
    for k in sorted(drafts):
        d = drafts[k]
        pin = LEGACY["CANDIDATES"][k]
        require(all(d[f] == v for f, v in pin.items()), "historical candidate identity changed")
        draft_hash = digest(d)
        final_hash = digest(LEGACY["final_policy"](d))
        require(draft_hash == HISTORICAL_DRAFT_SHA256[k] and final_hash == HISTORICAL_POLICY_SHA256[k],
                "historical draft or final policy text changed")
        out.append({"slug": k, **pin, "draft_sha256": draft_hash, "final_policy_sha256": final_hash,
                    "effective_date": HISTORICAL_EFFECTIVE_DATE,
                    "publication_url": ORIGIN + "/" + k + ".html",
                    "original_open_gates": d["open_gates"],
                    "original_release_review_sha256": None,
                    "provenance": "RECERTIFIED_HISTORICAL_POLICY_NOT_ORIGINAL_MANIFEST"})
    return out


def validate_historical_receipt(raw, anchor):
    # The original receipt is retained, independently pinned by both raw and canonical
    # digest. Its attested manifest is missing: do not feed a fabricated manifest
    # into the legacy receipt validator.
    require(hashlib.sha256(raw).hexdigest() == HISTORICAL_RECEIPT_RAW_SHA256,
            "original receipt raw bytes changed")
    receipt = decode_json(raw)
    require(digest(receipt) == HISTORICAL_RECEIPT_SHA256, "original receipt canonical digest changed")
    keys(receipt, {"state", "manifest_sha256", "hosting_release_reference",
                   "review_reference", "checks"}, "original historical receipt")
    require(receipt["state"] == "OBSERVED_PUBLIC_HTTPS"
            and receipt["manifest_sha256"] == HISTORICAL_ATTESTED_MANIFEST_SHA256,
            "original receipt manifest attestation changed")
    references(receipt, {"hosting_release_reference", "review_reference"})
    checks = receipt["checks"]
    require(isinstance(checks, list) and len(checks) == len(anchor["files"]),
            "historical receipt does not cover every file")
    seen = set()
    for item in checks:
        keys(item, {"path", "url", "status", "body_sha256", "content_type",
                    "anonymous", "tls_valid", "no_redirect"}, "historical file observation")
        name = plain(item["path"], "historical path", 120)
        require(name in anchor["files"] and name not in seen, "unknown/duplicate historical file")
        require(item["url"] == ORIGIN + ("/" if name == "index.html" else "/" + name)
                and type(item["status"]) is int and item["status"] == 200
                and item["anonymous"] is True and item["tls_valid"] is True
                and item["no_redirect"] is True and item["body_sha256"] == anchor["files"][name],
                "historical HTTPS status or bytes differ")
        mime = "text/html" if name.endswith(".html") else ("text/css" if name.endswith(".css") else "text/plain")
        require(isinstance(item["content_type"], str)
                and item["content_type"].split(";", 1)[0].strip().lower() == mime,
                "historical response media type differs")
        seen.add(name)
    require(seen == set(anchor["files"]), "historical receipt coverage mismatch")


def validate_recovery_inventory(inventory, anchor):
    keys(inventory, {"project_id", "site_id", "origin", "plan", "hosting_service",
                    "analytics_enabled", "release_id", "hosting_version", "authenticated",
                    "complete_inventory", "observed_file_count", "files", "provider_metadata",
                    "rollback_release_id", "rollback_hosting_version"} | RECOVERY_INVENTORY_REFS,
         "authenticated historical Hosting inventory")
    require(inventory["project_id"] == inventory["site_id"] == LEGACY["SITE_ID"]
            and inventory["origin"] == ORIGIN and inventory["plan"] == "SPARK"
            and inventory["hosting_service"] == "FIREBASE_HOSTING"
            and inventory["analytics_enabled"] is False
            and inventory["authenticated"] is True and inventory["complete_inventory"] is True,
            "wrong or incomplete authenticated Spark inventory")
    require(all(inventory[f] == anchor[f] for f in ("release_id", "hosting_version", "files"))
            and inventory["rollback_release_id"] == anchor["release_id"]
            and inventory["rollback_hosting_version"] == anchor["hosting_version"],
            "live file roster/release/version or rollback differs")
    references(inventory, RECOVERY_INVENTORY_REFS)
    # Hosting UI counts provider-generated metadata as well as export files.
    # No assumed extra files: only independently evidenced non-public provider
    # metadata can explain a count above the exact five-file export roster.
    metadata = inventory["provider_metadata"]
    require(isinstance(metadata, list) and len(metadata) <= 100, "invalid provider metadata roster")
    names = set(anchor["files"])
    for item in metadata:
        keys(item, {"path", "sha256", "classification", "provider_reference", "review_reference"},
             "provider-generated metadata evidence")
        name = plain(item["path"], "provider metadata path", 512)
        require(not name.startswith("/") and "\\" not in name
                and all(part not in ("", ".", "..") for part in name.split("/"))
                and name not in names, "unsafe/duplicate provider metadata path")
        require(item["classification"] == "PROVIDER_GENERATED_NOT_PUBLIC_EXPORT",
                "unaccounted extra Hosting file")
        sha(item["sha256"])
        references(item, {"provider_reference", "review_reference"})
        names.add(name)
    require(type(inventory["observed_file_count"]) is int
            and inventory["observed_file_count"] == len(names),
            "Hosting count has unaccounted missing/extra files")


def validate_recovery(pin, anchor, evidence, evidence_receipt, original_receipt_raw, inventory, drafts):
    require(strict_recovery_pin(pin, anchor) is not None, "no version-controlled recovery evidence pin")
    require(digest(evidence) == pin["evidence_sha256"]
            and digest(evidence_receipt) == pin["receipt_sha256"], "recovery custody digest mismatch")
    validate_historical_receipt(original_receipt_raw, anchor)
    validate_recovery_inventory(inventory, anchor)
    keys(evidence, {"schema_version", "type", "manifest_recovery", "historical_attested_manifest_sha256",
                    "original_receipt_sha256", "original_receipt_raw_sha256", "inventory_sha256",
                    "site_origin", "release_id", "hosting_version", "files", "records"} | RECOVERY_REFS,
         "new private recovery evidence (not original manifest)")
    require(type(evidence["schema_version"]) is int and evidence["schema_version"] == 1
            and evidence["type"] == RECOVERY_TYPE and evidence["manifest_recovery"] == "NOT_RECOVERED"
            and evidence["historical_attested_manifest_sha256"] == HISTORICAL_ATTESTED_MANIFEST_SHA256
            and evidence["original_receipt_sha256"] == HISTORICAL_RECEIPT_SHA256
            and evidence["original_receipt_raw_sha256"] == HISTORICAL_RECEIPT_RAW_SHA256
            and evidence["inventory_sha256"] == digest(inventory)
            and evidence["site_origin"] == ORIGIN
            and all(evidence[f] == anchor[f] for f in ("release_id", "hosting_version", "files")),
            "recovery evidence not bound to exact historical/live custody")
    references(evidence, RECOVERY_REFS)
    records = historical_policy_records(drafts)
    require(evidence["records"] == records, "historical policy roster/candidate/text/date differs")
    keys(evidence_receipt, {"schema_version", "type", "state", "evidence_sha256",
                           "inventory_sha256", "review_reference", "owner_reference"},
         "new recovery evidence review receipt")
    require(type(evidence_receipt["schema_version"]) is int and evidence_receipt["schema_version"] == 1
            and evidence_receipt["type"] == RECOVERY_TYPE
            and evidence_receipt["state"] == "RECERTIFICATION_EVIDENCE_REVIEWED_NOT_ORIGINAL_RECEIPT"
            and evidence_receipt["evidence_sha256"] == digest(evidence)
            and evidence_receipt["inventory_sha256"] == digest(inventory)
            and evidence_receipt["review_reference"] == evidence["independent_review_reference"]
            and evidence_receipt["owner_reference"] == evidence["owner_recertification_reference"],
            "new recovery review receipt mismatch")
    references(evidence_receipt, {"review_reference", "owner_reference"})
    return records


def validate_previous(anchor, manifest, receipt, inventory):
    """Independent authenticity/current Hosting inventory still require real review."""
    require(anchor["manifest_sha256"] is not None and anchor["receipt_sha256"] is not None,
            "prior release custody digest pins missing")
    require(digest(manifest) == anchor["manifest_sha256"] and digest(receipt) == anchor["receipt_sha256"],
            "previous custody digest mismatch")
    require(isinstance(manifest, dict) and isinstance(receipt, dict), "invalid previous custody objects")
    require(manifest.get("site_origin") == ORIGIN and manifest.get("files") == anchor["files"],
            "previous manifest/file inventory mismatch")
    require(manifest.get("state") in ("LOCAL_LEGAL_SITE_PLAN_NOT_DEPLOYED", PLAN),
            "unknown previous export state")
    LEGACY["validate_public_receipt"](receipt, manifest)
    records = manifest.get("records")
    require(isinstance(records, list) and len(records) == len(anchor["published"]),
            "previous records incomplete")
    require(all(isinstance(x, dict) for x in records)
            and {x.get("slug") for x in records} == set(anchor["published"]), "previous records mismatch")
    keys(inventory, {"release_id", "hosting_version", "files", "observed_reference",
                     "rollback_reference"}, "previous live inventory")
    require(all(inventory[f] == anchor[f] for f in ("release_id", "hosting_version", "files")),
            "current Hosting inventory or rollback anchor changed")
    references(inventory, {"observed_reference", "rollback_reference"})
    return records


def validate_packet(packet, anchor, admitted, inventory, recovery=None):
    common = {"schema_version", "state", "site", "previous_inventory_sha256",
              "records", "release_packet_sha256"}
    if recovery is None:
        keys(packet, common | {"previous_manifest_sha256", "previous_receipt_sha256"},
             "incremental packet")
        require(type(packet["schema_version"]) is int and packet["schema_version"] == 2
                and packet["state"] == STATE, "wrong incremental review state")
        require(packet["previous_manifest_sha256"] == anchor["manifest_sha256"]
                and packet["previous_receipt_sha256"] == anchor["receipt_sha256"],
                "previous evidence mismatch")
    else:
        require(strict_recovery_pin(recovery, anchor) is not None, "no recovery anchor")
        keys(packet, common | {"recovery_evidence_sha256", "recovery_receipt_sha256"},
             "incremental recovery packet")
        require(type(packet["schema_version"]) is int and packet["schema_version"] == 3
                and packet["state"] == RECOVERY_STATE, "wrong recovery review state")
        require(packet["recovery_evidence_sha256"] == recovery["evidence_sha256"]
                and packet["recovery_receipt_sha256"] == recovery["receipt_sha256"],
                "recovery evidence mismatch")
    seal(packet, "release_packet_sha256")
    require(packet["previous_inventory_sha256"] == digest(inventory), "previous inventory mismatch")
    site = packet["site"]
    keys(site, {"project_id", "site_id", "origin", "plan", "hosting_service",
                "analytics_enabled"} | SITE_REFS, "dedicated Spark review")
    require(site["project_id"] == site["site_id"] == LEGACY["SITE_ID"]
            and site["origin"] == ORIGIN and site["plan"] == "SPARK"
            and site["hosting_service"] == "FIREBASE_HOSTING"
            and site["analytics_enabled"] is False, "wrong project/site/plan/provider/analytics")
    references(site, SITE_REFS)
    records = packet["records"]
    require(isinstance(records, list) and 1 <= len(records) <= len(admitted),
            "no admitted apps selected")
    seen, approved = set(), []
    for r in records:
        keys(r, RECORD_FIELDS, "incremental review record")
        k = slug(r["slug"])
        require(k in admitted and k not in seen and k not in anchor["published"],
                "unknown/duplicate/published app")
        d = admitted[k]
        require(r["admission_sha256"] == digest(d), "admission changed")
        draft = {f: d[f] for f in LEGACY["DRAFT_FIELDS"]}
        require(r["draft_sha256"] == digest(draft) and r["final_policy_sha256"] == digest(d["final_policy"]),
                "draft/final text changed")
        require(all(r[f] == d[f] for f in IDENTITIES), "candidate/owner evidence mismatch")
        LEGACY["valid_date"](r["effective_date"])
        require(r["publication_url"] == ORIGIN + "/" + k + ".html", "wrong exact publication URL")
        LEGACY["validate_publication_url"](r["publication_url"], k)
        references(r, APP_REFS)
        seal(r, "release_review_sha256")
        seen.add(k)
        approved.append((d, r))
    return sorted(approved, key=lambda x: x[0]["slug"])


def read_regular(path, max_bytes):
    # External inputs must be in private reviewer-controlled directories.
    # Do not silently follow symlinks or special files, even for metadata.
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "input is not a single regular file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as f:
        opened = os.fstat(f.fileno())
        require(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1 and
                (st.st_dev, st.st_ino) == (opened.st_dev, opened.st_ino), "input changed on open")
        data = f.read(max_bytes + 1)
        after = os.fstat(f.fileno())
    end = path.lstat()
    require(len(data) <= max_bytes and len(data) == st.st_size, "input size invalid")
    ident = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink, s.st_mode)
    require(ident(st) == ident(opened) == ident(after) == ident(end), "input changed during read")
    return data


def external(path):
    # Reject symlinks in path or ancestors, then apply legacy outside-repo rule.
    path = path.absolute()
    require(not any(p.is_symlink() for p in (path, *path.parents)), "symlink in private input path")
    return LEGACY["outside_repo"](path, "private input")


def decode_json(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=LEGACY["strict_object"],
                      parse_constant=LEGACY["no_constant"])


def json_external(path):
    return decode_json(read_regular(external(path), LEGACY["MAX_BYTES"]))


def previous_files(directory, hashes):
    directory = external(directory)
    require(directory.is_dir(), "previous export directory required")
    names = {p.name for p in directory.iterdir()}
    require(names == set(hashes), "previous export has missing/extra files")
    result = {}
    for name in sorted(names):
        require(name in FIXED or name.endswith(".html") and slug(name[:-5]), "unsafe previous filename")
        data = read_regular(directory / name, MAX_PUBLIC_BYTES)
        require(hashlib.sha256(data).hexdigest() == hashes[name], "previous exact file bytes mismatch")
        result[name] = data.decode("utf-8")
    require({p.name for p in directory.iterdir()} == names, "previous directory changed during read")
    return result


def page(d, r):
    # Shared safe document and escaping; only already explicitly final text.
    esc = LEGACY["esc"]
    parts = ['<nav><a href="index.html">Privacy notices</a></nav>', f'<h1>{esc(d["name"])}</h1>',
             f'<p class="muted">{esc(d["package_id"])} · {esc(d["version_name"])} ({d["version_code"]})</p>',
             f'<p>Data di efficacia / Effective date: {esc(r["effective_date"])}</p>']
    for lang in LEGACY["LOCALES"]:
        doc = d["final_policy"][lang]
        parts.append(f'<section lang="{lang}"><h2>{esc(doc["title"])}</h2>')
        for section in doc["sections"]:
            paragraphs = "".join(f'<p>{esc(p)}</p>' for p in section["paragraphs"])
            parts.append(f'<section class="card"><h3>{esc(section["heading"])}</h3>{paragraphs}</section>')
        parts.append("</section>")
    return LEGACY["public_document"](d["name"], "\n".join(parts))


def make_plan(packet, anchor, previous_records, old, approved, recovery=None):
    files = dict(old)
    labels = dict(anchor["published"])
    records = list(previous_records)
    for d, r in approved:
        k = d["slug"]
        require(k not in labels and k + ".html" not in files, "existing policy cannot be replaced")
        files[k + ".html"] = page(d, r)
        labels[k] = d["name"]
        records.append({"slug": k, "draft_sha256": r["draft_sha256"],
                        "final_policy_sha256": r["final_policy_sha256"],
                        "release_review_sha256": r["release_review_sha256"],
                        "source_sha": d["source_sha"], "apk_sha256": d["apk_sha256"],
                        "aab_sha256": d["aab_sha256"], "effective_date": r["effective_date"],
                        "publication_url": r["publication_url"], "original_open_gates": d["open_gates"]})
    esc = LEGACY["esc"]
    index = ['<h1>Informative sulla privacy / Privacy notices</h1>']
    index.extend(f'<section class="card"><h2><a href="{k}.html">{esc(labels[k])}</a></h2></section>'
                 for k in sorted(labels))
    files["index.html"] = LEGACY["public_document"]("Privacy notices", "\n".join(index))
    hashes = {k: hashlib.sha256(v.encode("utf-8")).hexdigest() for k, v in sorted(files.items())}
    require(all(hashes.get(k) == v for k, v in anchor["files"].items() if k != "index.html"),
            "previous policy/static bytes changed")
    require(set(hashes) == FIXED | {k + ".html" for k in labels}, "unexpected public bytes")
    manifest = {"state": PLAN, "site_origin": ORIGIN, "previous_release_id": anchor["release_id"],
                "previous_hosting_version": anchor["hosting_version"],
                "previous_manifest_sha256": anchor["manifest_sha256"],
                "previous_receipt_sha256": anchor["receipt_sha256"],
                "review_packet_sha256": digest(packet),
                "exporter_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "legacy_exporter_sha256": hashlib.sha256((HERE / "build.py").read_bytes()).hexdigest(),
                "records": records, "files": hashes, "approval_authenticity_verified": False,
                "deployment_performed": False, "postdeploy_state": "PENDING_ANONYMOUS_HTTPS_AND_BYTES",
                "app_release_state": "OPEN_PHYSICAL_PLAY_AND_APP_ALIGNMENT_NOT_CERTIFIED"}
    if recovery is not None:
        require(strict_recovery_pin(recovery, anchor) is not None, "no recovery anchor")
        manifest["historical_recovery"] = {
            "type": RECOVERY_TYPE, "manifest_recovery": "NOT_RECOVERED",
            "historical_attested_manifest_sha256": HISTORICAL_ATTESTED_MANIFEST_SHA256,
            "original_receipt_sha256": HISTORICAL_RECEIPT_SHA256,
            "original_receipt_raw_sha256": HISTORICAL_RECEIPT_RAW_SHA256,
            "recovery_evidence_sha256": recovery["evidence_sha256"],
            "recovery_receipt_sha256": recovery["receipt_sha256"],
        }
    return files, manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for arg in ("check-admissions", "check-release", "export-release", "check-release-receipt", "publish"):
        mode.add_argument("--" + arg, action="store_true")
    for arg in ("previous-manifest", "previous-recovery", "previous-receipt", "recovery-receipt",
                "previous-files", "inventory", "approval", "receipt", "out"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args(argv)
    if args.publish:
        print("BLOCKED: incremental legal-site preparation never deploys.", file=sys.stderr)
        return 3
    try:
        registry = LEGACY["read_json"](HERE / "admitted_candidates.json")
        catalog = LEGACY["read_json"](PORTAL / "catalog.json")
        anchor, admitted = strict_registry(registry, catalog)
        recovery = registry.get("recovery_anchor")
        inputs = (args.previous_receipt, args.previous_files, args.inventory, args.approval)
        if args.check_admissions:
            require(not any((*inputs, args.previous_manifest, args.previous_recovery,
                             args.recovery_receipt, args.receipt, args.out)), "unexpected input for admission check")
            print(f"PASS: {len(admitted)} admitted record(s); no deployment authority")
            return 0
        require(bool(admitted), "no admitted legal candidates")
        require(all(x is not None for x in inputs), "complete previous release and review inputs required")
        if recovery is None:
            require(args.previous_manifest is not None and args.previous_recovery is None
                    and args.recovery_receipt is None, "normal custody requires actual prior manifest only")
        else:
            require(args.previous_manifest is None and args.previous_recovery is not None
                    and args.recovery_receipt is not None, "recovery requires distinct evidence and no original manifest")
        require((args.out is not None) == args.export_release, "only export takes required --out")
        require((args.receipt is not None) == args.check_release_receipt, "only receipt check takes --receipt")
        inventory = json_external(args.inventory)
        if recovery is None:
            records = validate_previous(anchor, json_external(args.previous_manifest),
                                        json_external(args.previous_receipt), inventory)
        else:
            drafts = LEGACY["validate_drafts"](LEGACY["read_json"](HERE / "draft_policies.json"), catalog)
            raw = read_regular(external(args.previous_receipt), LEGACY["MAX_BYTES"])
            records = validate_recovery(recovery, anchor, json_external(args.previous_recovery),
                                        json_external(args.recovery_receipt), raw, inventory, drafts)
        packet = json_external(args.approval)
        approved = validate_packet(packet, anchor, admitted, inventory, recovery)
        old = previous_files(args.previous_files, anchor["files"])
        files, manifest = make_plan(packet, anchor, records, old, approved, recovery)
        if args.check_release_receipt:
            LEGACY["validate_public_receipt"](json_external(args.receipt), manifest)
            print("RECEIPT CONSISTENT: external observations not authenticated; app gates remain OPEN")
            return 0
        if args.export_release:
            LEGACY["write_preview"](external(args.out), files)
        print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
        return 0
    except Blocked as exc:
        print("BLOCKED:", exc, file=sys.stderr)
        return 3
    except (OSError, ValueError, UnicodeError) as exc:
        print("INVALID:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
