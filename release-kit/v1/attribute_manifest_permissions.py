#!/usr/bin/env python3
"""Read-only aapt2/AGP manifest merger correlation. NEVER certifies Play Data safety."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

AAPT_PERMISSION = re.compile(r"uses-permission(?:-sdk-23)?:\s*name=['\"]([^'\"]+)['\"]")
HEADER = re.compile(r"^uses-permission(?:-sdk-23)?#([^\s]+)")
MERGE_EVENT = re.compile(r"^\s*(ADDED|MERGED|INJECTED|IMPLIED)\s+from\s+(.+?)\s*$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def permissions_from_aapt2(text):
    if "package:" not in text and "uses-permission:" not in text:
        raise ValueError("Not an aapt2 dump permissions output")
    return sorted(set(AAPT_PERMISSION.findall(text)))


def merger_origins(text):
    """Record only literal permission-node entries; no guessed dependency attribution."""
    found = {}
    current = None
    for line in text.splitlines():
        head = HEADER.match(line)
        if head:
            current = head.group(1)
            found.setdefault(current, [])
            continue
        event = MERGE_EVENT.match(line)
        if current is not None and event:
            entry = {"action": event.group(1), "origin": event.group(2).strip()}
            if entry not in found[current]:
                found[current].append(entry)
        elif line and not line[0].isspace():
            current = None
    return found


def create_report(permissions_text, merger_text=None, apk=None, variant=None, source_sha=None):
    observed = permissions_from_aapt2(permissions_text)
    origins = merger_origins(merger_text) if merger_text is not None else {}
    return {
        "schema": "app-factory-android-permission-attribution/v1",
        "evidence_level": "APK_AAPT2_AND_AGP_REPORT" if apk and merger_text is not None
                          else "APK_AAPT2_ONLY" if apk else "AAPT2_TEXT_ONLY",
        "artifact_sha256": digest(apk) if apk else None,
        "artifact_verification": "APK_HASHED_AND_AAPT2_EXECUTED" if apk else "NOT_VERIFIED_TEXT_ONLY",
        "source_sha_declared": source_sha,
        "variant_declared": variant,
        "merger_report_sha256": hashlib.sha256(merger_text.encode("utf-8")).hexdigest() if merger_text is not None else None,
        "permission_entries": [
            {"permission": p, "origin_candidates": origins.get(p, []),
             "attribution": "REPORT_ENTRIES_PRESENT" if origins.get(p) else "UNRESOLVED"}
            for p in observed
        ],
        "merger_report_permissions_not_in_apk": sorted(set(origins) - set(observed)),
        "data_safety_assessment": "NOT_VERIFIED",
        "warnings": [
            "Build-system origin is not proof of actual collection or sharing",
            "Variant and source SHA must be independently bound to the exact build run",
            "Review provider SDK disclosures and runtime traffic before Play declarations",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--apk", type=Path, help="Exact APK to inspect with official aapt2")
    source.add_argument("--permissions-dump", type=Path, help="Saved aapt2 text (unverified artifact linkage)")
    parser.add_argument("--aapt2", default="aapt2", help="Android SDK aapt2 executable")
    parser.add_argument("--merger-report", type=Path, help="AGP manifest-merger-VARIANT-report.txt")
    parser.add_argument("--variant", help="Variant name declared by calling workflow")
    parser.add_argument("--source-sha", help="Verified immutable source SHA; independent linkage still required")
    parser.add_argument("--output", type=Path, help="Write JSON report to path")
    args = parser.parse_args(argv)
    if args.source_sha and not HEX40.fullmatch(args.source_sha):
        parser.error("--source-sha must be lowercase 40-hex commit SHA")
    try:
        if args.apk:
            result = subprocess.run([args.aapt2, "dump", "permissions", str(args.apk)],
                                    check=True, capture_output=True, text=True)
            aapt_text = result.stdout
        else:
            aapt_text = args.permissions_dump.read_text(encoding="utf-8")
        merger_text = args.merger_report.read_text(encoding="utf-8") if args.merger_report else None
        report = create_report(aapt_text, merger_text, args.apk, args.variant, args.source_sha)
    except (OSError, UnicodeError, ValueError, subprocess.CalledProcessError) as err:
        parser.error(f"Cannot inspect permission evidence: {err}")
    output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
