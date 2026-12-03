#!/usr/bin/env python3
"""Check App Factory release manifests without pretending to certify the release."""
import argparse
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

REQUIRED = (
    "privacy_public", "privacy_in_app", "data_safety", "permission_disclosures",
    "support_contact", "signed_release", "physical_qa", "store_listing",
    "store_assets", "play_console",
)
CONDITIONAL = {
    "account_deletion": "accounts",
    "ads_consent": "ads",
    "billing_verification": "in_app_purchases",
    "fgs_declaration": "foreground_service",
}
STATES = {"NOT_VERIFIED", "BLOCKED", "FAIL", "PASS", "NOT_APPLICABLE"}
FEATURES = ("accounts", "ads", "in_app_purchases", "cloud_sync",
            "foreground_service", "sensitive_permissions")
DOCS = ("privacy_in_app", "data_inventory", "release_checklist", "store_listing")


def reject_unknown(obj, allowed, where, failures):
    for key in sorted(set(obj) - set(allowed)):
        failures.append(f"Unexpected {where} field: {key}")


def https(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return bool(parsed.scheme == "https" and parsed.netloc and
                    not parsed.username and not parsed.password and
                    not any(ch.isspace() for ch in value))
    except ValueError:
        return False


def relative_file(value):
    if not isinstance(value, str) or not value.strip():
        return False
    p = Path(value)
    return not p.is_absolute() and ".." not in p.parts and not value.startswith("~")


def check(manifest_path):
    failures = []
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return [f"Cannot read JSON manifest: {err}"], []
    if not isinstance(payload, dict):
        return ["Manifest must be an object"], []
    reject_unknown(payload, ("release_kit_version", "app", "capabilities",
                             "links", "documents", "gates"), "manifest", failures)
    if type(payload.get("release_kit_version")) is not int or payload["release_kit_version"] != 1:
        failures.append("release_kit_version must be 1")
    app = payload.get("app")
    if not isinstance(app, dict):
        app = {}
        failures.append("app must be an object")
    reject_unknown(app, ("name", "repository", "platform", "framework",
                         "application_id"), "app", failures)
    for key in ("name", "repository", "platform", "application_id"):
        if not isinstance(app.get(key), str) or not app[key].strip():
            failures.append(f"app.{key} must be a nonempty string")
        elif key in ("repository", "application_id") and len(app[key]) < 3:
            failures.append(f"app.{key} must be at least 3 characters")
    if app.get("platform") != "android":
        failures.append("v1 supports android only; extend contract before iOS/web")
    if not isinstance(app.get("framework"), str) or app["framework"] not in {"flutter", "kotlin"}:
        failures.append("app.framework must be flutter or kotlin")
    capabilities = payload.get("capabilities")
    if not isinstance(capabilities, dict):
        capabilities = {}
        failures.append("capabilities must be an object")
    reject_unknown(capabilities, FEATURES, "capabilities", failures)
    for feature in FEATURES:
        if type(capabilities.get(feature)) is not bool:
            failures.append(f"capabilities.{feature} must be a boolean")
    links = payload.get("links")
    if not isinstance(links, dict):
        links = {}
        failures.append("links must be an object")
    reject_unknown(links, ("privacy_policy", "support", "account_deletion"),
                   "links", failures)
    for key in ("privacy_policy", "support", "account_deletion"):
        if key not in links:
            failures.append(f"links.{key} must exist (null if unresolved)")
        elif links[key] is not None and not https(links[key]):
            failures.append(f"links.{key} must be HTTPS or null")
    documents = payload.get("documents")
    if not isinstance(documents, dict):
        documents = {}
        failures.append("documents must be an object")
    reject_unknown(documents, DOCS, "documents", failures)
    repository_root = manifest_path.parent.parent
    for key in DOCS:
        path = documents.get(key)
        if key not in documents:
            failures.append(f"documents.{key} must exist (null if unavailable)")
        elif path is not None:
            if not relative_file(path):
                failures.append(f"documents.{key} must be a repo-relative file path or null")
            elif not (repository_root / path).is_file():
                failures.append(f"documents.{key} file not found: {path}")
    gates = payload.get("gates")
    if not isinstance(gates, dict):
        gates = {}
        failures.append("gates must be an object")
    expected = set(REQUIRED) | set(CONDITIONAL)
    for name in sorted(expected - set(gates)):
        failures.append(f"Missing gate: {name}")
    for name in sorted(set(gates) - expected):
        failures.append(f"Unknown gate: {name}")
    pending = []
    for name in sorted(expected & set(gates)):
        gate = gates[name]
        if not isinstance(gate, dict):
            failures.append(f"gates.{name} must be an object")
            continue
        reject_unknown(gate, ("status", "evidence"), "gates." + name, failures)
        status = gate.get("status")
        if not isinstance(status, str) or status not in STATES:
            failures.append(f"gates.{name}.status invalid")
            continue
        applies = name in REQUIRED or capabilities.get(CONDITIONAL.get(name)) is True
        if applies and status == "NOT_APPLICABLE":
            failures.append(f"gates.{name} cannot be NOT_APPLICABLE")
        if not applies and status != "NOT_APPLICABLE":
            failures.append(f"gates.{name} must be NOT_APPLICABLE when feature is false")
        if "evidence" not in gate:
            failures.append(f"gates.{name}.evidence required even if inapplicable")
        evidence = gate.get("evidence", [])
        if not isinstance(evidence, list) or not all(isinstance(s, str) and s.strip() for s in evidence):
            failures.append(f"gates.{name}.evidence must be a list of nonempty references")
        if status == "PASS" and not evidence:
            failures.append(f"gates.{name} PASS requires evidence references")
        # A missing destination or source document may remain unresolved, not PASS.
        required_link = {"privacy_public": "privacy_policy",
                         "support_contact": "support",
                         "account_deletion": "account_deletion"}.get(name)
        required_doc = {"privacy_in_app": "privacy_in_app",
                        "data_safety": "data_inventory",
                        "store_listing": "store_listing",
                        "signed_release": "release_checklist"}.get(name)
        if applies and status == "PASS":
            if required_link and not https(links.get(required_link)):
                failures.append(f"gates.{name} PASS requires links.{required_link}")
            if required_doc and not relative_file(documents.get(required_doc)):
                failures.append(f"gates.{name} PASS requires documents.{required_doc}")
        if applies and status != "PASS":
            pending.append(f"{name}={status}")
    return failures, pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--require-ready", action="store_true",
                        help="Fail if any applicable gate is not declared PASS (not certification)")
    args = parser.parse_args()
    failures, pending = check(args.manifest)
    if failures:
        for failure in failures:
            print("INVALID:", failure, file=sys.stderr)
        return 2
    print("MANIFEST STRUCTURE VALID; no legal, physical, artifact or Play certification implied.")
    if pending:
        print("NOT READY:", ", ".join(pending))
    else:
        print("ALL GATES DECLARED PASS; evidence is not independently verified.")
    return int(bool(args.require_ready and pending))


if __name__ == "__main__":
    sys.exit(main())
