# Phase 3.2 — merged-main artifact reconciliation (2026-12-03)

**Scope:** audit of immutable build outputs from current merged source commits. This document supplements [Phase 3.1 current artifacts](PHASE3_CURRENT_ARTIFACT_EVIDENCE_2026-12-03.md), which remains an earlier historical snapshot. Source-of-truth baseline: App-Factory-Core `6113badf9ad5ea0a0ed76c168ba9c19188cfb25c`, CURRENT.yaml Master v27, Golden Index v31.

**Workstream boundary:** **Send to PC is read-only** here. Its application source, workflow and build configuration are maintained in a separate chat. Its previously documented immutable build evidence is not permission to change that repository.

## Verified artifacts — SHA-256 recomputed from downloaded workflow ZIP bytes

| App / merged source SHA | Producer workflow | Exact QA / INTERNAL files and computed SHA-256 | Permission inventory | Signing / status |
|---|---|---|---|---|
| Battery Guard `86666e9678ecd2765283d263f05b0190b3b9afb1` | [main 47220655560](https://github.com/riccardopinato/Battery_Guard/actions/runs/47220655560), CI **PASS** | FREE ARM64 APK `2a4675d0a0420a445a844d3ba1d1bb73c81b0cce766eeb8652796f189a35742b`; PREMIUM-TEST ARM64 APK `3304d95167954bf2852b3b21c1f26cf718bc25640c3a832f9ef8b78bdd4f61b9`; FREE AAB `b3620ee7d5818c86b7b85265dec24985837d5d323a9085de45d9a2cb0c963fdd` | FREE and PREMIUM-TEST both **14** permissions; the two aapt2 captures are byte-identical | `signingLane=internal`; certificate in producer BUILD_EVIDENCE; **not production-signing verified** |
| TasteAI `3f9cd5d7abfe477f828396ae1dd99c4450b31923` | [main 47219835376](https://github.com/riccardopinato/TasteAI/actions/runs/47219835376), CI **PASS** | QA ARM64 APK `c42ee2ea5a4e4f03d00f5a8d3c156bddbab587854d058994bdfbc6139b4f24be`; QA AAB `57e3caeca1027d1879b39bf501e0be59a788703bff91e7df6862608551ddd549` | **6** permission names, from aapt2 | `purpose=QA_ONLY_NON_PRODUCTION`; APK uses **Android Debug** signing identity; no production provider secrets, not release verified |
| Rotate 180° `7de721f33b3013d19c48d20ee719988f232a90c8` | [main 47219565311](https://github.com/riccardopinato/180FlipCharge/actions/runs/47219565311), CI **PASS** | QA APK `6081f6f6caf933e334c84db9fa9a676f4109ec3be223c5724e85ef16680f1fb8`; QA AAB `dcace7b4acd522663929688c1a181e8fa135c6a1cbe1dd35d50593f134ea8bb3` | **7** | unsigned release QA artifacts; previously captured in Phase 3.1 |
| Send to PC `f143d19beddaa214dcd97077c48b8d2a104fe287` | [main 47219273014](https://github.com/riccardopinato/Send-to-pc/actions/runs/47219273014), CI **PASS** | Internal slim APK `b26ef891c90993d02cf83da90f5f07c6f8ed25fa93559d6c1e71b0892b3f5d69` | **9** | immutable read-only reference, **no changes in this workstream** |

Battery Guard official AGP manifest merger and runtime classpath have been collected in the **main** artifact:
- `AD_ID`, `ACCESS_ADSERVICES_AD_ID`, `ACCESS_ADSERVICES_ATTRIBUTION`, and `ACCESS_ADSERVICES_TOPICS`: introduced through `com.google.android.gms:play-services-ads-api:25.4.0` (other AD_ID merge contributors include play-services-ads-identifier and measurement SDK).
- `BILLING`: `com.android.billingclient:billing:8.0.0`.
- `POST_NOTIFICATIONS`, `FOREGROUND_SERVICE_SPECIAL_USE`, `RECEIVE_BOOT_COMPLETED`: declared in the application's own manifest.
- The identical 14 permissions do **not** prove that FREE and PREMIUM-TEST make identical ad requests. Ads-disabled premium behavior needs actual runtime network/consent verification.

TasteAI official AGP manifest merger and runtime classpath have been collected in the **main** artifact:
- `USE_BIOMETRIC` and `USE_FINGERPRINT` from `androidx.biometric:biometric:1.1.0`.
- `BILLING` from `com.android.billingclient:billing:8.3.0`; `com.revenuecat.purchases:purchases:10.30.5` is part of the merged component/SDK environment.
- No `AD_ID` in the exact QA APK manifest. This is not a statement of provider/network Data safety behavior or of the production variant.

## Omni Cleaner: policy and pipeline reconciliation

- [PR #95](https://github.com/riccardopinato/Android-Omni-Cleaner/pull/95) added evidence collection; initial push/main [run 47220531399](https://github.com/riccardopinato/Android-Omni-Cleaner/actions/runs/47220531399) **FAILED** because the evidence step ran before the main-only release build.
- [Hotfix PR #96](https://github.com/riccardopinato/Android-Omni-Cleaner/pull/96) rearranged the workflow so the main build precedes evidence capture. Its exact-head Android CI, OpenSpec and visual checks **PASS**; it was merged as `59bbe00dd50e03b589b3826d545c1cd5fb3d5aae`. The postmerge [main run 47223053670](https://github.com/riccardopinato/Android-Omni-Cleaner/actions/runs/47223053670) was **in progress** when this snapshot was written; do not promote it to PASS or reuse PR-head hashes.
- The **18** permissions from the PR-head QA APK include `MANAGE_EXTERNAL_STORAGE` (declared by the application), media reading and visual-selected permission, ads, billing and foreground-service permissions. The definitive postmerge main output and signing identity must be captured separately.
- Source review of `STORAGE_PERMISSION_POLICY.md`, `DATA_SAFETY.md`, `PRODUCT_BIBLE.md`, `StorageAccess.kt` and `FileInventoryScanner.kt` supports a **specific potential core use case** for `MANAGE_EXTERNAL_STORAGE`: user-initiated deep file/folder inventory, duplicate discovery, large-file and maintenance operations that span multiple shared-storage directories. Gallery is separately supported via MediaStore/Selected Photos Access; EXIF via SAF. This is **policy rationale, not Google Play approval**.
- Retain the scoped-only fallback in case Play rejects all-files access. Do not remove the permission or disable core Deep Cleaning solely as an unverified compliance guess. Actual physical behavior, just-in-time request UX and declaration acceptance still require validation.

## Outstanding gates — explicitly not verified

- Google Play **Data safety = NOT_VERIFIED** for **all 5** apps; aapt2/manifest provenance cannot prove data transfer, consent, deletion, or third-party SDK behavior.
- **Store Ready = NOT_VERIFIED** for **all 5** apps. No APK in this report is a certified production-signed, physical-device-tested, Play-approved distributable.
- No Play upload, secret creation, production signing claim or permission/policy form submission was performed.
- Next: reconcile **Omni main** build, perform per-provider SDK network/consent checks on physical devices, document actual signer identities/update-in-place tests, and submit/validate required Play Console declarations.

Policy references: [Google Play Data safety](https://support.google.com/googleplay/android-developer/answer/10787469), [all files access](https://support.google.com/googleplay/android-developer/answer/10467955), [Android selected photos](https://developer.android.com/about/versions/14/changes/partial-photo-video-access). Vendor policy approval is separate from application source review.

**Evidence discipline:** same-source CI PASS does not certify runtime; different commit/build/variant -> different artifact identity. SHA-256 values above were recomputed from actual ZIP APK/AAB members, not merely copied from CI text files.


## Verified 2026-12-04 closure — supersedes older pending-status statements above

**Factory source pinned for this continuation:** `a4f737391aea6addbc30a6da413d6685c9e37bc0` (Master v27, Golden Index v31). Earlier entries remain historical observations; the final outcome is below. This update is **evidence-only**, not a Play production release.

### Android Omni Cleaner — new exact main artifact

- Main source: `59bbe00dd50e03b589b3826d545c1cd5fb3d5aae` ([PR #96](https://github.com/riccardopinato/Android-Omni-Cleaner/pull/96) merged). **Postmerge [Android CI 47223053670](https://github.com/riccardopinato/Android-Omni-Cleaner/actions/runs/47223053670) PASS**: full main Gradle verification, Phase 3 evidence capture and artifact upload all completed successfully.
- Immutable workflow artifact: `OmniCleaner-phase3-qa-59bbe00dd50e03b589b3826d545c1cd5fb3d5aae` (GitHub artifact ID `15784265509`). Source and workflow SHAs match main in `PROVENANCE.txt`; `variant=release-unsigned-QA-ads-not-production` and `signing=NOT_VERIFIED`.
- APK `OmniCleaner-UNSIGNED-QA.apk`: SHA-256 `c451fc07fc697543d6b400946d841b4f11de7942b1817fe82023e451335a0baa`, **4,977,594 bytes**.
- AAB `OmniCleaner-UNSIGNED-QA.aab`: SHA-256 `e67d466702f4e86111eac00dc77cc7e964229a152a1cbeb23cf817f47385517d`, **10,057,607 bytes**.
- **18 APK `uses-permission` names**, recomputed from actual workflow `APK_PERMISSIONS.txt`. Main AGP merger confirms `MANAGE_EXTERNAL_STORAGE` and `READ_MEDIA_VISUAL_USER_SELECTED` originate in the application manifest; `AD_ID` and ad-services permissions from `com.google.android.gms:play-services-ads-api:25.5.0`; `BILLING` from `com.android.billingclient:billing:9.1.0`; dynamic receiver permission from `androidx.core:core:1.18.0`.
- Source review of `BentoScanRuntime.kt`: user-enqueued filesystem scan foreground service has `dataSync` type, no `BOOT_COMPLETED` launch and an `onTimeout` callback that interrupts the scanner and stops service. These are **source-only** observations, not proof on Android 15/16 hardware or proof of permission declaration approval. Android's `dataSync` budget and timeout must be tested on-device.
- Prior PR-head APK `5dd58ce8...` is historical and **must not** be presented as the current main APK. **Unsigned QA artifacts cannot be treated as installable, production-signed release evidence.**

### Other apps / concurrent-source boundary

- App Factory Core [PR #172](https://github.com/riccardopinato/App-Factory-Core/pull/172) merged at `a4f737391aea6addbc30a6da413d6685c9e37bc0`; exact PR CI and postmerge [main validation 47223573246](https://github.com/riccardopinato/App-Factory-Core/actions/runs/47223573246) **PASS**.
- Battery Guard `86666e9678ecd2765283d263f05b0190b3b9afb1`, TasteAI `3f9cd5d7abfe477f828396ae1dd99c4450b31923` and Rotate 180° `7de721f33b3013d19c48d20ee719988f232a90c8` remain the inspected main source SHAs with previous PASS evidence; their computed artifact hashes are in the table above.
- **Send to PC is maintained in a separate chat and remains READ-ONLY in this workstream.** Its GitHub `main` advanced to `2ddff373dacd0150f0eda792fdf4d70ee26d8986` after the older `f143d19...` evidence. The 9 permissions and older APK hash above apply **only to the historical `f143d19...` build**, not to the new Send to PC main. No Send to PC source, workflow or manifest was modified by this continuation.

### Current release verdict / next verification

**CI/source evidence complete for this 4-app scoped snapshot; Store Ready NOT_VERIFIED (5/5), Play Data safety NOT_VERIFIED (5/5).** No production release signature or external Play permission approval is inferred. Continue with the [exact-artifact physical QA runbook](PHASE3_PHYSICAL_VALIDATION_RUNBOOK_2026-12-04.md) for the four apps in scope. Send to PC's physical/runtime work belongs to its separate chat.

Current policy references: [Google Play All-files access](https://support.google.com/googleplay/android-developer/answer/10467955), [Play Data safety and SDK responsibility](https://support.google.com/googleplay/android-developer/answer/10787469), [Android foreground-service types](https://developer.android.com/develop/background-work/services/fgs/service-types), [Android 15 foreground-service timeouts](https://developer.android.com/develop/background-work/services/fgs/timeout).
