#!/usr/bin/env python3
"""Read-only, source-only Play declarations preflight. Never submits or publishes."""
import argparse
import json
from pathlib import Path
import re
import sys

STATE = "STAGING_ONLY_NOT_VERIFIED_CONSOLE"
SCOPES = {"SOURCE_ONLY", "HISTORICAL_ONLY"}
ITEM_STATES = {"DRAFT_SOURCE", "NOT_VERIFIED", "OWNER_DECISION"}
DECLARATIONS = (
    "ads", "app_access", "target_audience", "iarc", "data_safety",
    "account_deletion", "health", "financial", "fgs",
    "permission_disclosures", "export_cryptography",
)
OWNER_ONLY = {"target_audience", "iarc"}
ROOT_KEYS = {"schema_version", "state", "factory_baseline", "apps"}
RECORD_KEYS = {"repository", "package_id", "source_sha", "scope",
               "manifest_path", "declarations"}
REPO = re.compile(r"riccardopinato/[A-Za-z0-9._-]+", re.I)
SHA = re.compile(r"[0-9a-f]{40}")
PACKAGE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
PINNED = re.compile(r"https://github\.com/(riccardopinato/[A-Za-z0-9._-]+)/blob/([0-9a-f]{40})/release-kit/manifest\.json", re.I)
HOLD = re.compile(r"\b(?:HOLD|NO-GO|Differita|OWNER_RELEASE_HOLD)\b", re.I)
SENSITIVE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|ca-app-pub-|BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_", re.I)
HERE = Path(__file__).resolve().parent
DEFAULT_MATRIX = HERE.parent / "v1/admin/PLAY_CONSOLE_ADMIN_MATRIX_2026-12-04.md"
DEFAULT_REGISTRY = HERE / "play-preflight.json"


def object_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_no_duplicates)


def relative_path(value):
    return isinstance(value, str) and bool(value) and not any(
        c in value for c in ("\\", ":", "\x00", "\n", "\r", "\t")
    ) and not value.startswith(("/", "~")) and all(
        part not in {"", ".", ".."} and part.strip() == part
        for part in value.split("/")
    )


def is_sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def matrix_rows(text):
    """Reuse the actual administrative matrix as portfolio scope, not a second registry."""
    try:
        scope = text.split("### B.1 — Estensione operativa", 1)[1].split("### B.2", 1)[0]
    except IndexError as err:
        raise ValueError("matrix section B.1 missing") from err
    rows = {}
    numbers = []
    for line in scope.splitlines():
        if not line.startswith("| "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells or not cells[0].isdigit():
            continue
        if len(cells) != 7:
            raise ValueError("matrix row has unexpected column count")
        number, app, source, flags, listing, action, console = cells
        numbers.append(int(number))
        found = PINNED.search(source)
        historical = not found and app == "Send to PC" and "Storico" in source
        if not found and not historical:
            raise ValueError(f"matrix source not pinned: {app!r}")
        if console != "NON_VERIFICATO_IN_CONSOLE":
            raise ValueError(f"matrix Console status unexpectedly changed: {app!r}")
        repo = found.group(1) if found else "riccardopinato/Send-to-pc"
        key = repo.casefold()
        if key in rows:
            raise ValueError(f"duplicate matrix repo {repo!r}")
        rows[key] = {"repository": repo, "name": app, "matrix_source_sha": found.group(2).lower() if found else None,
                     "matrix_disposition": action, "historical_matrix": historical,
                     "matrix_hold": action if HOLD.search(action) else None}
    if not rows or numbers != list(range(1, len(numbers)+1)):
        raise ValueError("matrix numbering not contiguous")
    return rows


def validate(payload, portfolio):
    errors = []
    if not isinstance(payload, dict) or set(payload) != ROOT_KEYS:
        return ["invalid registry root fields"]
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        errors.append("invalid schema_version")
    if payload["state"] != STATE:
        errors.append("registry must remain staging-only, not verified in Console")
    if not is_sha(payload["factory_baseline"]):
        errors.append("factory_baseline must be an immutable 40hex SHA")
    if not isinstance(payload["apps"], list):
        return errors + ["apps must be a list"]
    seen = set()
    for i, record in enumerate(payload["apps"]):
        where = f"apps[{i}]"
        if not isinstance(record, dict) or not RECORD_KEYS <= set(record) or set(record) - RECORD_KEYS - {"hold"}:
            errors.append(f"{where}: unexpected/missing record fields")
            continue
        repo = record["repository"]
        if not isinstance(repo, str) or not REPO.fullmatch(repo):
            errors.append(f"{where}: invalid repository")
            continue
        key = repo.casefold()
        if key in seen:
            errors.append(f"{where}: duplicate repo")
        seen.add(key)
        row = portfolio.get(key)
        if row is None:
            errors.append(f"{where}: repository not in current matrix")
        if not isinstance(record["package_id"], str) or not PACKAGE.fullmatch(record["package_id"]):
            errors.append(f"{where}: invalid package_id")
        if not is_sha(record["source_sha"]):
            errors.append(f"{where}: invalid source_sha")
        if not isinstance(record["scope"], str) or record["scope"] not in SCOPES:
            errors.append(f"{where}: invalid scope")
        if not relative_path(record["manifest_path"]):
            errors.append(f"{where}: invalid manifest_path")
        if row:
            # Preserve the actual matrix disposition, never create new authority.
            expected_hold = row["matrix_hold"]
            if expected_hold is not None:
                if record.get("hold") != expected_hold:
                    errors.append(f"{where}: preserve exact matrix hold")
            elif "hold" in record:
                errors.append(f"{where}: invented hold")
        declarations = record["declarations"]
        if not isinstance(declarations, dict) or set(declarations) != set(DECLARATIONS):
            errors.append(f"{where}: invalid declaration keys")
            continue
        for name in DECLARATIONS:
            item = declarations[name]
            label = f"{where}.{name}"
            if not isinstance(item, dict) or set(item) != {"state", "answer", "evidence"}:
                errors.append(f"{label}: invalid item fields")
                continue
            state, answer, refs = item["state"], item["answer"], item["evidence"]
            if not isinstance(state, str) or state not in ITEM_STATES:
                errors.append(f"{label}: invalid declaration state")
            if name in OWNER_ONLY and state != "OWNER_DECISION":
                errors.append(f"{label}: owner decision required")
            if state == "DRAFT_SOURCE":
                if not isinstance(answer, str) or not answer.strip() or SENSITIVE.search(answer):
                    errors.append(f"{label}: missing draft answer or prohibited sensitive value")
            elif answer is not None:
                errors.append(f"{label}: unresolved answers must remain null")
            if not isinstance(refs, list):
                errors.append(f"{label}: evidence must be a list")
                continue
            unique = set()
            anchored = False
            for ref in refs:
                if not isinstance(ref, dict) or set(ref) != {"path", "sha"} or not relative_path(ref["path"]) or not is_sha(ref["sha"]):
                    errors.append(f"{label}: invalid evidence reference")
                    continue
                pair = ref["path"], ref["sha"]
                if pair in unique:
                    errors.append(f"{label}: duplicate evidence reference")
                unique.add(pair)
                anchored |= ref["sha"] == record["source_sha"]
            if state == "DRAFT_SOURCE" and not anchored:
                errors.append(f"{label}: draft requires source-SHA evidence")
    return errors


def report(payload, portfolio):
    records = {record["repository"].casefold(): record for record in payload["apps"]}
    return {
        "state": STATE,
        "factory_baseline": payload["factory_baseline"],
        "portfolio_count": len(portfolio),
        "record_count": len(records),
        "backlog_count": len(portfolio) - len(records),
        "apps": [{"repository": row["repository"], "name": row["name"],
                  "matrix_source_sha": row["matrix_source_sha"],
                  "matrix_disposition": row["matrix_disposition"],
                  "record_status": "PREPARED_SOURCE_ONLY" if key in records else "BACKLOG_NOT_PREPARED",
                  "record_source_sha": records[key]["source_sha"] if key in records else None,
                  "declaration_states": {name: records[key]["declarations"][name]["state"] for name in DECLARATIONS}
                  if key in records else None}
                 for key, row in portfolio.items()],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--report", action="store_true")
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--matrix", type=Path, default=DEFAULT_MATRIX)
    args = parser.parse_args(argv)
    try:
        portfolio = matrix_rows(args.matrix.read_text(encoding="utf-8"))
        payload = read_json(args.registry)
        errors = validate(payload, portfolio)
    except (OSError, ValueError) as err:
        print(f"INVALID: {err}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print("INVALID:", error, file=sys.stderr)
        return 2
    data = report(payload, portfolio)
    if args.report:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"SOURCE-ONLY PREFLIGHT STRUCTURE VALID: {data['record_count']}/{data['portfolio_count']} records, "
              f"{data['backlog_count']} backlog; no Play Console or release verification implied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
