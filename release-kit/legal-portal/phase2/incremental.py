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
    keys(registry, {"schema_version", "state", "previous", "admitted"}, "admission registry")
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
    admitted = registry["admitted"]
    require(isinstance(admitted, list) and len(admitted) <= len(staged) - len(published),
            "invalid admitted list")
    result = {}
    if admitted:
        require(previous["manifest_sha256"] is not None and previous["receipt_sha256"] is not None,
                "previous actual manifest/receipt digest pins required")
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


def validate_packet(packet, anchor, admitted, inventory):
    keys(packet, {"schema_version", "state", "site", "previous_inventory_sha256",
                  "previous_manifest_sha256", "previous_receipt_sha256", "records",
                  "release_packet_sha256"}, "incremental packet")
    seal(packet, "release_packet_sha256")
    require(type(packet["schema_version"]) is int and packet["schema_version"] == 2
            and packet["state"] == STATE, "wrong incremental review state")
    require(packet["previous_manifest_sha256"] == anchor["manifest_sha256"]
            and packet["previous_receipt_sha256"] == anchor["receipt_sha256"]
            and packet["previous_inventory_sha256"] == digest(inventory), "previous evidence mismatch")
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


def json_external(path):
    data = read_regular(external(path), LEGACY["MAX_BYTES"])
    return json.loads(data.decode("utf-8"), object_pairs_hook=LEGACY["strict_object"],
                      parse_constant=LEGACY["no_constant"])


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


def make_plan(packet, anchor, previous_records, old, approved):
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
    return files, manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for arg in ("check-admissions", "check-release", "export-release", "check-release-receipt", "publish"):
        mode.add_argument("--" + arg, action="store_true")
    for arg in ("previous-manifest", "previous-receipt", "previous-files", "inventory", "approval", "receipt", "out"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args(argv)
    if args.publish:
        print("BLOCKED: incremental legal-site preparation never deploys.", file=sys.stderr)
        return 3
    try:
        anchor, admitted = strict_registry(LEGACY["read_json"](HERE / "admitted_candidates.json"),
                                           LEGACY["read_json"](PORTAL / "catalog.json"))
        inputs = (args.previous_manifest, args.previous_receipt, args.previous_files,
                  args.inventory, args.approval)
        if args.check_admissions:
            require(not any((*inputs, args.receipt, args.out)), "unexpected input for admission check")
            print(f"PASS: {len(admitted)} admitted record(s); no deployment authority")
            return 0
        require(bool(admitted), "no admitted legal candidates")
        require(all(x is not None for x in inputs), "complete previous release and review inputs required")
        require((args.out is not None) == args.export_release, "only export takes required --out")
        require((args.receipt is not None) == args.check_release_receipt, "only receipt check takes --receipt")
        previous_manifest = json_external(args.previous_manifest)
        previous_receipt = json_external(args.previous_receipt)
        inventory = json_external(args.inventory)
        records = validate_previous(anchor, previous_manifest, previous_receipt, inventory)
        packet = json_external(args.approval)
        approved = validate_packet(packet, anchor, admitted, inventory)
        old = previous_files(args.previous_files, anchor["files"])
        files, manifest = make_plan(packet, anchor, records, old, approved)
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
