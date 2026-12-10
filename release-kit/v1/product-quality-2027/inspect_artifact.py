#!/usr/bin/env python3
"""Read-only local DEX size triage; NOT a Google Play compliance measurement."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

DEX_NAME = re.compile(r"(?:^|/)classes(?:[1-9][0-9]*)?\.dex$", re.IGNORECASE)
THRESHOLDS_DECIMAL_BYTES = {"app": 10_000_000, "game": 50_000_000}
AUTHORITY = "SOURCE_ONLY_ESTIMATE_NOT_PLAY_VERIFIED"


def classify_local_dex_bytes(dex_bytes, *, kind="app"):
    if kind not in THRESHOLDS_DECIMAL_BYTES:
        raise ValueError(f"Unknown kind: {kind}")
    if not isinstance(dex_bytes, int) or dex_bytes < 0:
        raise ValueError("dex_bytes must be a nonnegative integer")
    threshold = THRESHOLDS_DECIMAL_BYTES[kind]
    return "LOCAL_ESTIMATE_ABOVE" if dex_bytes > threshold else "LOCAL_ESTIMATE_AT_OR_BELOW"


def _file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_artifact(path, *, kind="app"):
    path = Path(path)
    if kind not in THRESHOLDS_DECIMAL_BYTES:
        raise ValueError("kind must be app or game")
    if path.suffix.lower() not in {".aab", ".apk"}:
        raise ValueError("Expected an Android .aab or .apk artifact")
    if not path.is_file():
        raise ValueError("Artifact does not exist")
    dex_entries = []
    observed = set()
    try:
        # Only ZIP metadata is read; no archive member is extracted/decompressed.
        with zipfile.ZipFile(path, "r") as archive:
            for info in archive.infolist():
                if info.is_dir() or not DEX_NAME.search(info.filename):
                    continue
                if info.filename in observed:
                    raise ValueError("Duplicate DEX entry name")
                observed.add(info.filename)
                if info.flag_bits & 0x1:
                    raise ValueError("Encrypted DEX member")
                dex_entries.append({"path": info.filename, "uncompressed_bytes": info.file_size})
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError("Cannot inspect Android artifact as ZIP") from exc
    if not dex_entries:
        raise ValueError("No classes*.dex entries found; cannot estimate DEX size")
    dex_entries.sort(key=lambda entry: entry["path"])
    size = sum(item["uncompressed_bytes"] for item in dex_entries)
    return {
        "authority": AUTHORITY,
        "compliance_status": "NOT_VERIFIED",
        "artifact": path.name,
        "artifact_format": path.suffix.lower().lstrip("."),
        "artifact_sha256": _file_sha256(path),
        "category_declared_by_operator": kind,
        "dex_entries": dex_entries,
        "dex_uncompressed_bytes_local": size,
        "dex_mb_decimal_local": round(size / 1_000_000, 3),
        "triage_threshold_bytes_decimal": THRESHOLDS_DECIMAL_BYTES[kind],
        "local_dex_threshold_hint": classify_local_dex_bytes(size, kind=kind),
        "play_bundle_explorer_dex_and_r8_percentages": "NOT_VERIFIED",
        "android_vitals_memory_p90": "NOT_VERIFIED",
        "play_policy_deadline": "2027-02-15",
        "next_action": "Verify uploaded bundle size and available optimization, shrinking and obfuscation percentages in Play Console; read memory P90 from Android vitals by RAM tier and app state.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path, help="Local APK/AAB to inspect without extracting")
    parser.add_argument("--kind", choices=("app", "game"), default="app",
                        help="Play Console category; must match actual listing (default app)")
    args = parser.parse_args(argv)
    try:
        report = inspect_artifact(args.artifact, kind=args.kind)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
