#!/usr/bin/env python3
"""Read-only Android SDK/permission inventory. Never certifies Google Play Data safety."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

NS = "{http://schemas.android.com/apk/res/android}"
PERMISSION_RE = re.compile(r"uses-permission(?:-sdk-23)?:\s*name=['\"]([^'\"]+)['\"]")
GRADLE_RE = re.compile(r'\b(?:implementation|api|runtimeOnly)\s*\(\s*(?:platform\()?\s*"([^"]+)"')
TREE_RE = re.compile(r"(?m)^[ |+\\]*[+\\]---\s+([\w.\-]+:[\w.\-]+:[\w.\-]+)")
SENSITIVE = ("MANAGE_EXTERNAL_STORAGE", "SYSTEM_ALERT_WINDOW", "PACKAGE_USAGE_STATS",
             "READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO", "READ_MEDIA_VISUAL_USER_SELECTED",
             "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE", "QUERY_ALL_PACKAGES",
             "ACCESS_FINE_LOCATION", "ACCESS_BACKGROUND_LOCATION", "CAMERA",
             "RECORD_AUDIO", "READ_CONTACTS", "READ_SMS", "READ_PHONE_STATE")
REVIEWS = {
    "advertising": ("google_mobile_ads", "ads-mobile-sdk", "play-services-ads"),
    "consent": ("user-messaging-platform",),
    "purchases": ("in_app_purchase", "billingclient", ":billing:", "purchases_flutter"),
    "identity": ("google_sign_in", "play-services-auth"),
    "telemetry": ("firebase-analytics", "firebase-crashlytics", "sentry"),
}


def permissions_from_xml(data):
    root = ET.fromstring(data)
    if root.tag != "manifest":
        raise ValueError("Unexpected root: expected <manifest>")
    permissions = {node.attrib.get(NS + "name") for node in root
                   if node.tag in ("uses-permission", "uses-permission-sdk-23")}
    return sorted(p for p in permissions if p)


def direct_gradle(root):
    paths = [root / "app/build.gradle.kts", root / "app/build.gradle",
             root / "android/app/build.gradle.kts", root / "android/app/build.gradle"]
    found = set()
    for path in paths:
        if path.is_file():
            found.update(GRADLE_RE.findall(path.read_text(encoding="utf-8")))
    return sorted(found)


def flutter_packages(root):
    file = root / "pubspec.yaml"
    if not file.is_file():
        return []
    found, active = set(), False
    for line in file.read_text(encoding="utf-8").splitlines():
        if line == "dependencies:":
            active = True
            continue
        if active and line and not line.startswith((" ", "#")):
            break
        if active:
            match = re.match(r"^  ([a-zA-Z][\w]*):", line)
            if match and match.group(1) not in ("flutter", "flutter_localizations"):
                found.add(match.group(1))
    return sorted(found)


def resolved_flutter(root):
    lock = root / "pubspec.lock"
    if not lock.is_file():
        return []
    results = []
    package = None
    for line in lock.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^  ([\w-]+):\s*$", line)
        if match:
            package = match.group(1)
        elif package:
            version = re.match(r'^    version:\s*["\']?([^"\'\s]+)', line)
            if version:
                results.append(f"{package}@{version.group(1)}")
                package = None
    return sorted(set(results))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_permissions(apk, aab, aapt2, bundletool):
    if apk:
        output = subprocess.run([aapt2, "dump", "permissions", str(apk)],
                                capture_output=True, text=True, check=True).stdout
        if "package:" not in output and "uses-permission:" not in output:
            raise ValueError("aapt2 produced an unexpected permissions dump")
        return sorted(set(PERMISSION_RE.findall(output)))
    output = subprocess.run(["java", "-jar", str(bundletool), "dump", "manifest",
                             "--bundle", str(aab), "--module", "base"],
                            capture_output=True, text=True, check=True).stdout
    return permissions_from_xml(output)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Checkout root of one app")
    parser.add_argument("--apk", type=Path, help="Exact APK to inspect with aapt2")
    parser.add_argument("--aab", type=Path, help="Exact AAB to inspect with bundletool")
    parser.add_argument("--aapt2", default="aapt2", help="aapt2 binary for APK inspection")
    parser.add_argument("--bundletool-jar", type=Path, help="bundletool jar for AAB inspection")
    parser.add_argument("--runtime-deps-file", type=Path,
                        help="Saved Gradle releaseRuntimeClasspath dependency tree")
    parser.add_argument("--source-sha", help="Verified immutable app commit SHA")
    parser.add_argument("--output", type=Path, help="Write machine-readable report as JSON")
    parser.add_argument("--require-artifact", action="store_true",
                        help="Fail closed when no APK/AAB is supplied")
    args = parser.parse_args(argv)
    if args.apk and args.aab:
        parser.error("Choose either --apk or --aab")
    if args.aab and not args.bundletool_jar:
        parser.error("--aab requires --bundletool-jar")
    root = args.project.resolve()
    kit = root / "release-kit/manifest.json"
    if not kit.is_file():
        parser.error("release-kit/manifest.json not found")
    manifest = json.loads(kit.read_text(encoding="utf-8"))
    native = (root / "android/app/src/main/AndroidManifest.xml"
              if manifest["app"]["framework"] == "flutter"
              else root / "app/src/main/AndroidManifest.xml")
    if not native.is_file():
        parser.error(f"Source AndroidManifest.xml not found: {native}")
    source_permissions = permissions_from_xml(native.read_text(encoding="utf-8"))
    direct = sorted(set(direct_gradle(root) + flutter_packages(root)))
    resolved = resolved_flutter(root)
    if args.runtime_deps_file:
        resolved = sorted(set(resolved + TREE_RE.findall(
            args.runtime_deps_file.read_text(encoding="utf-8"))))
    reviewed = sorted(set(direct + resolved))
    review_areas = sorted(key for key, needles in REVIEWS.items()
                          if any(needle in sdk.lower() for needle in needles
                                 for sdk in reviewed))
    artifact = args.apk or args.aab
    binary = None
    if artifact:
        if not artifact.is_file():
            parser.error(f"Artifact not found: {artifact}")
        try:
            actual = artifact_permissions(args.apk, args.aab, args.aapt2,
                                          args.bundletool_jar)
        except (OSError, ValueError, subprocess.CalledProcessError) as err:
            parser.error(f"Artifact permission extraction failed: {err}")
        binary = {"type": "APK" if args.apk else "AAB", "sha256": sha256(artifact),
                  "permissions": actual, "permission_additions": sorted(set(actual) - set(source_permissions)),
                  "permission_omissions": sorted(set(source_permissions) - set(actual))}
    report = {
        "schema": "app-factory-android-inventory/v1",
        "app": manifest["app"]["name"],
        "repository": manifest["app"]["repository"],
        "application_id_declared": manifest["app"]["application_id"],
        "source_sha": args.source_sha or None,
        "evidence_level": "ARTIFACT_PERMISSIONS_EXTRACTED" if binary else "SOURCE_ONLY",
        "source_manifest": native.relative_to(root).as_posix(),
        "permissions_source": source_permissions,
        "permissions_sensitive_source": [p for p in source_permissions
                                         if any(p.endswith("." + name) for name in SENSITIVE)],
        "sdk_direct_declared": direct,
        "sdk_resolved_listed": resolved,
        "sdk_review_areas": review_areas,
        "artifact": binary,
        "data_safety_assessment": "NOT_VERIFIED",
        "unresolved": [
            "Review exact SDK versions and transitive dependencies packaged in the release",
            "Review runtime network flows and third-party data handling",
            "Reconcile Google Play Data safety and permission declarations",
            "Verify Play Console, policy, notices and physical evidence separately",
        ],
    }
    output = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    if args.require_artifact and not binary:
        print("NOT VERIFIED: an exact APK or AAB is required", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
