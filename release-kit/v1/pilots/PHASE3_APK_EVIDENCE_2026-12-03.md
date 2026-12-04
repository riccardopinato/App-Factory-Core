# Phase 3 — Android APK manifest evidence (2026-12-03)

**Scope:** binary manifest extraction from five real APK files belonging to four App Factory apps; pinned GitHub workflow provenance. This is **artifact-side preliminary evidence**, not final Google Play Data safety / production release certification. Earlier [source-only baseline](PHASE3_SOURCE_BASELINE_2026-12-03.md) is retained unchanged.

Factory base: `cb046882da0aa21e6af1fc9a016d99074ff45395` (Master v27, Golden Index v31).

## Extraction contract and limitations

Artifacts were downloaded from GitHub Actions on 2026-12-03. Each APK's `AndroidManifest.xml` was extracted from the ZIP and read with a local, dependency-free **Android binary-XML parser**; the resulting manifest included actual `uses-permission` nodes and merged component declarations. The SHA-256 hashes below were computed directly from the APK bytes. For Battery Guard, the calculated APK SHA-256 also matches `SHA256SUMS.txt` inside the upstream GitHub Actions bundle.

**Pending independent corroboration:** execute `aapt2 dump permissions <exact.apk>` in an Android SDK environment; for AAB use `bundletool` and inspect feature modules. This extraction alone does **not** prove SDK attribution, runtime collection, consent compliance, billing correctness, signature verification, Play Console state, or physical-device behavior. Different build variants have different manifest contents.

## APK observations

| Product | GitHub Actions source/run | APK SHA-256 | Variant / manifest summary | Status versus current app main |
|---|---|---|---|---|
| Battery Guard **Free ARM64** | [run 47147143571](https://github.com/riccardopinato/Battery_Guard/actions/runs/47147143571), `cc323191f1ba83a0b4b408ea160428510388932a` | `a071ae56d650e857261258f2bc497a6dd7d4c05c37529975977bcf3e300dbd14` | Internal; v1.8.1; targetSdk 36; **14** permissions; APK `versionCode=2027` (release bundle evidence reports base code 27; split-ABI version code must be considered separately) | **Same source SHA** |
| Battery Guard **Premium Test ARM64** | Same run/SHA | `40155a6326f58a824ec46af86e320d971d0610918d382020b973729b95379965` | Internal Premium Test (not commercial Premium); v1.8.1; **14** permissions, same permission names as Free | **Same source SHA** |
| Send to PC **slim** | [run 47148506568](https://github.com/riccardopinato/Send-to-pc/actions/runs/47148506568), `5b14ad8fe4b19114f243c8911e86532e83e767c1` | `5fd23cf73d5e2872d9303bace53585be3f738e44c1145cbad8aa6768675a7a71` | Internal/slim; v1.27.3, `versionCode=36`, targetSdk 36; **9** permissions | **Same source SHA**, but not production release |
| Rotate 180° **internal** | [run 43311222983](https://github.com/riccardopinato/180FlipCharge/actions/runs/43311222983), `05bc1e2a13f37563ec1ee52874855a8b52d168b1` | `d2d4bafeb869a0bd5fa45095293111ae37da851dc066f4d6bb9da64498fdbcc4` | Internal, v0.8.3/`versionCode=13`, targetSdk 36; **7** permissions | **Historical source** (current main `7f38014e`) |
| Android Omni Cleaner **release variant (historical)** | [run 44651995292](https://github.com/riccardopinato/Android-Omni-Cleaner/actions/runs/44651995292), `f95c3fc417c6ff900f28586723d1fe247f0f68fc` on `release/omni-apk-evaluation-20261120` | `c6e9ee9638ab494f060d3978176449694b515d04d5ce6d87b986dc70f5c1fc3c` | v1.0.1-rc1, `versionCode=15`, targetSdk 36; **16** permissions | **Historical source** (current main `549fd9f7`); CANNOT certify Phase 2 code |
| TasteAI | No downloadable APK found in the repository Actions artifacts at observation time | — | No binary audit; source main manifest alone is insufficient | **NO ARTIFACT** (main `caae4624`) |

## Manifest-level findings on matching source SHA

### Battery Guard (current main, INTERNAL)

Main `android/app/src/main/AndroidManifest.xml` explicitly requests **8** permissions. Both ARM64 APKs contain those plus **6** additional names in the merged manifest:

- `com.google.android.gms.permission.AD_ID`
- `android.permission.ACCESS_ADSERVICES_AD_ID`
- `android.permission.ACCESS_ADSERVICES_ATTRIBUTION`
- `android.permission.ACCESS_ADSERVICES_TOPICS`
- `com.android.vending.BILLING`
- `com.riccardopinato.batteryguard.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`

These match the app's advertising/purchase feature areas and AndroidX receiver infrastructure but individual provenance should be confirmed with Gradle's **manifest merger report**. The identical Premium Test permission set demonstrates that an app variant with ad placements disabled can still package permissions associated with SDK code. Do not equate any individual permission with proof of actual data collection.

### Send to PC (current main, INTERNAL/slim)

Main `app/src/main/AndroidManifest.xml` explicitly requests **6** permissions. The slim APK has **3** additional names:

- `android.permission.READ_BASIC_PHONE_STATE`
- `com.google.android.gms.permission.AD_ID`
- `com.riccardopinato.inviaalpc.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`

**P1 reconciliation:** investigate `READ_BASIC_PHONE_STATE` origin and effective use in the exact `slim` variant. The permission is present in the compiled manifest; this does not establish access to a phone number, call log, or actual transmission. Inspect the variant-specific manifest-merger report and SDK documentation before any privacy or Data safety claims.

### Rotate 180° (historical INTERNAL)

The historical manifest has **6** explicitly requested permissions and the APK contains the same six plus `com.flipcharge.app.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`. No `INTERNET` permission is present in this historical APK. It still uses special `SYSTEM_ALERT_WINDOW`, `PACKAGE_USAGE_STATS` and foreground `specialUse` capabilities; a policy/runtime review remains required. Newer current main needs its own exact-artifact assessment.

### Omni Cleaner (historical release candidate)

The historical binary includes `MANAGE_EXTERNAL_STORAGE`, modern media read permissions, `com.android.vending.BILLING`, `com.google.android.gms.permission.AD_ID`, three `ACCESS_ADSERVICES_*` entries, `WAKE_LOCK`, foreground service and the AndroidX dynamic receiver permission. Its **16 permissions** are linked ONLY to source `f95c3fc`. This is not a comparison against current `main`; subsequent code adds foreground data-sync and notifications features, so reusing the 2026-11-20 binary for release assessment would be invalid.

## Data safety, next gates and ownership

**Data safety: 0/5 PASS; Store Ready: 0/5.** The current evidence confirms binary manifest facts for two current-main *internal* builds and two older artifacts, not final SDK data practices. Google Play requires inclusion of data handled by third-party SDKs and consistent app/Console disclosure.

Next bounded steps, in order:
1. Reproduce APK permission extraction using official `aapt2` and inspect corresponding merged-manifest blame reports for the two same-source internal artifacts; investigate `READ_BASIC_PHONE_STATE`.
2. Produce final *production-equivalent* build artifact, resolved dependency graph and permission report for all five (Rotate/Omni/TasteAI need updated binaries), preserving source and artifact hashes.
3. Review Mobile Ads / UMP / Billing / RevenueCat / OAuth/Drive data handling by release configuration; observe runtime flows and consent tests on authorized test devices.
4. Only then reconcile the five per-app draft privacy policies, Store permission explanations and Play Console Data safety forms. No auto-publishing, signature assertions, policy approvals or gate promotion.

References: [Google Play Data safety](https://support.google.com/googleplay/android-developer/answer/10787469), [SDK requirements](https://support.google.com/googleplay/android-developer/answer/13323374), [Android merged manifest](https://developer.android.com/build/manage-manifests), [AdMob Android data disclosures](https://developers.google.com/admob/android/privacy/play-data-disclosure).
