# Release Kit — Phase 3: Android SDK, permissions and Data safety

Status: **CANDIDATE / READ-ONLY**, not a Golden and not a Play Console certification. Factory baseline: `765a9d7a15299d780e64f3b45925bbac5db677be` (Master v27, Index v31).

## Tool

`audit_android_surface.py` inventories declared native/Flutter dependencies and the **source** Android manifest. It optionally reads a saved Gradle dependency resolution tree and extracts the **exact APK/AAB** permissions using locally installed Android tooling. It writes deterministic JSON, including SDK review signals, permission deltas, source/artifact identities and explicit unknowns. It never writes a Data safety form or changes release gates.

Run from App-Factory-Core checkout:

```bash
python3 release-kit/v1/audit_android_surface.py /path/to/APP --source-sha VERIFIED_COMMIT --output /tmp/app-source-inventory.json
python3 release-kit/v1/audit_android_surface.py /path/to/APP --apk /path/to/exact-release.apk --aapt2 /path/to/aapt2 --require-artifact --output /tmp/app-apk-inventory.json
python3 release-kit/v1/audit_android_surface.py /path/to/APP --aab /path/to/exact-release.aab --bundletool-jar /path/to/bundletool.jar --require-artifact --output /tmp/app-aab-inventory.json
```

For native Android, capture the *release variant's* resolved dependency tree before scanning (the command may need adjustment for flavors):

```bash
./gradlew :app:dependencies --configuration releaseRuntimeClasspath > /tmp/release-runtime-deps.txt
python3 /path/to/App-Factory-Core/release-kit/v1/audit_android_surface.py . --runtime-deps-file /tmp/release-runtime-deps.txt
```

For Flutter, the tool reads `pubspec.yaml` and, when present, `pubspec.lock`. Gradle transitive dependencies must also be assessed; Dart dependency names alone do **not** establish the native SDKs present in an AAB. APK permissions are read with `aapt2 dump permissions`; AAB base-module permissions use `bundletool dump manifest`. Other AAB modules and conditional delivery require additional review.

## Required reconciliation

1. Preserve exact app commit, build variant, build workflow and SHA-256 of APK/AAB. Verify the artifact is the same one intended for release.
2. Resolve Flutter/Gradle dependencies, including transitives. Compare against bundled SDKs; classify analytics, ads, consent, billing, identity and external-network components by **actual behavior**, not by name alone.
3. Compare source permissions to merged/published manifest, including SDK-added permissions and maxSdkVersion restrictions. Review dangerous/special permissions and in-app just-in-time explanations.
4. Verify network flows on real devices, optional features, account creation/deletion, consent flows, purchase restore/revoke, backups and third-party data movement.
5. Reconcile each item against per-app privacy policy, final Play Console Data safety and current provider disclosures. No automatic PASS from this report.

`evidence_level=ARTIFACT_PERMISSIONS_EXTRACTED` means **only permissions were extracted from binary**. It does not attest SDK completeness, actual collection/sharing, Play submission, physical QA or legal correctness. `data_safety_assessment` remains `NOT_VERIFIED` regardless of scanner output. A source-only run remains explicitly `SOURCE_ONLY`.

## Tests

```bash
python3 -m unittest discover -s release-kit/v1/tests -v
```

Documentation: [Google Play Data safety](https://support.google.com/googleplay/android-developer/answer/10787469), [User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311), [Android merged manifest](https://developer.android.com/build/manage-manifests).

## Five-app pilot

See [Phase 3 source baseline](pilots/PHASE3_SOURCE_BASELINE_2026-12-03.md). This is a risk-triage record only. AppLab remains owner of exact-artifact, physical-runtime and release certification evidence. No published policy, Console field or app manifest is changed by this tool.
