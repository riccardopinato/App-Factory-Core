# Phase 3.1 — current QA manifest and dependency evidence (2026-12-03)

**Scope:** real GitHub Actions QA APK/AAB evidence, SDK-origin facts and remaining release
gates for the five-pilot cohort. This **does not certify** Google Play Data safety,
provider collection/consent, persistent production signing, physical-device behavior,
or Play policy approval. Every field below is artifact- and variant-scoped.

Factory baseline: `d7da721efa63245cb10db13458823af503ee0c73` (Master v27,
Golden Index v31). Read-only tooling: `release-kit/v1/audit_android_surface.py`
and `release-kit/v1/attribute_manifest_permissions.py`.

## Observed artifacts

| App / source identity | Exact GitHub Actions run and variant | APK SHA-256 | Permissions observed | Evidence boundary |
|---|---|---|---:|---|
| **Send to PC**, `main f143d19beddaa214dcd97077c48b8d2a104fe287` | [47219273014](https://github.com/riccardopinato/Send-to-pc/actions/runs/47219273014), `slim INTERNAL` | `b26ef891c90993d02cf83da90f5f07c6f8ed25fa93559d6c1e71b0892b3f5d69` | 9 | aapt2 + AGP slim merger report, no production signing assertion |
| **Rotate 180°**, `main 7de721f33b3013d19c48d20ee719988f232a90c8` | [47219565311](https://github.com/riccardopinato/180FlipCharge/actions/runs/47219565311), `release UNSIGNED QA` | `6081f6f6caf933e334c84db9fa9a676f4109ec3be223c5724e85ef16680f1fb8` | 7 | aapt2 + AGP merger, **unsigned** APK/AAB |
| **TasteAI**, PR HEAD `86952abe2577a9ee28d18fe4d8bf1b1a198f23f8` | [47218382331](https://github.com/riccardopinato/TasteAI/actions/runs/47218382331), `QA without production provider secrets` | `436180dfd362793887df7e26f93da5a2c2398c524f87b2cc3c6d8e933ade043a` | 6 | aapt2 + AGP report. Main commit after [PR #13](https://github.com/riccardopinato/TasteAI/pull/13) is **different**; rebuild evidence required |
| **Android Omni Cleaner**, PR HEAD `39739298b918f47a1e6f67128862d8ef8683b409` | [47218505862](https://github.com/riccardopinato/Android-Omni-Cleaner/actions/runs/47218505862), `release UNSIGNED QA` | `5dd58ce85ec6c8974be39a006092e14930c8c84927dc99088e6cda559769a966` | 18 | aapt2 + AGP report; PR #95 Android CI PASS, other PR checks pending at observation |
| **Battery Guard**, `main cc323191f1ba83a0b4b408ea160428510388932a` | [47147143571](https://github.com/riccardopinato/Battery_Guard/actions/runs/47147143571), `FREE INTERNAL ARM64` | `a071ae56d650e857261258f2bc497a6dd7d4c05c37529975977bcf3e300dbd14` | 14 | earlier binary-XML preliminary extraction, official aapt2/AGP report in [PR #20](https://github.com/riccardopinato/Battery_Guard/pull/20), not yet merged at observation |

Additional exact AAB hashes: Rotate 180° `dcace7b4acd522663929688c1a181e8fa135c6a1cbe1dd35d50593f134ea8bb3`;
TasteAI PR HEAD `1ff53423be8c8b82e7998e8f6da443c62ab714b69c4ff9bdd41bcc0e42db5c8e`;
Omni Cleaner PR HEAD `9ef708ddce7f9bd9912c500961dd0bf9bcd2083fcd34b4435b8e20fb0ff78157`.
The AAB hashes prove archive identity, **not** base-module or dynamically delivered manifest review.
Battery Guard Premium Test earlier same-source APK `40155a6326f58a824ec46af86e320d971d0610918d382020b973729b95379965` had the same 14 permissions as Free.

### Independent build-identity warning

The Rotate 180° PR HEAD and the later main squash commit produced **different APK bytes**:
`538da0bbb594438a4dff6e7126877a560b6fd72fe427810b5fff92f7cbb10de3` (PR)
versus `6081f6f6caf933e334c84db9fa9a676f4109ec3be223c5724e85ef16680f1fb8` (main).
Do not reuse a PR artifact's tests, hashes or signing claims as if the main APK were identical.
The same exact-artifact boundary applies to TasteAI and Omni Cleaner when their source is
squash-merged.

## Scoped SDK/permission provenance (official AGP merger evidence)

- **Send to PC `READ_BASIC_PHONE_STATE`:** ADDED from
  `com.google.android.libraries.ads.mobile.sdk:ads-mobile-sdk:1.5.0`.
  `AD_ID` is also ADDED from this SDK and MERGED with
  `com.google.android.gms:play-services-ads-identifier:18.0.0`.
  `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` is ADDED from
  `androidx.core:core:1.17.0`.
  This is **build provenance**, not proof of actual telephone-state collection,
  advertising request, tracking or data transfer.
- **Omni Cleaner `MANAGE_EXTERNAL_STORAGE`, `READ_MEDIA_IMAGES` and
  `READ_MEDIA_VIDEO`:** ADDED from the app's own
  `app/src/main/AndroidManifest.xml`. Billing permission from
  `com.android.billingclient:billing:9.1.0`; advertising ID from
  `com.google.android.gms:play-services-ads-api:25.5.0`.
  Its expanded current QA manifest has 18 permission names; the old November APK
  cannot substitute for this evidence.
- **TasteAI:** `USE_BIOMETRIC` from `androidx.biometric:biometric:1.1.0`,
  `BILLING` from `com.android.billingclient:billing:8.3.0`. Six permission names
  are visible in its QA APK; absent production provider config and provider runtime
  testing prevent claims of no sharing.
- **Rotate 180°:** `SYSTEM_ALERT_WINDOW` and `PACKAGE_USAGE_STATS` originate
  in the app manifest; AndroidX `core:1.17.0` adds the dynamic receiver permission.
  No `INTERNET` permission in the exact QA APK; overlays/usage access still
  require native runtime and permission review.
- **Battery Guard:** source APK delta and 14 observed permissions documented in
  [previous report](PHASE3_APK_EVIDENCE_2026-12-03.md); AGP-origin evidence pending.

## Gates / next bounded work

1. **Data safety = NOT_VERIFIED (5/5); Store Ready = NOT_VERIFIED (5/5).**
   No permission inventory proves actual collection, transmission, sharing, deletion,
   consent behavior or Play Console submissions.
2. Keep QA/internal vs production variants distinct. Pin *main* SHA, release
   build contract, actual signing certificate, APK/AAB SHA256 and producer run.
   Do not promote preliminary unsigned or locally signed builds.
3. For Omni Cleaner, document the actual functional necessity and user flow for
   `MANAGE_EXTERNAL_STORAGE`, and the Android photo/video access rationale.
   Review the applicable Google Play special-permission declarations.
4. For Battery Guard and TasteAI, compare Free/Premium/Google OAuth/Drive/
   RevenueCat/Billing/Ads behaviors by configured variant, actual network traffic,
   consent and account-deletion behavior on appropriate devices.
5. Before filing Data safety, reconcile each final provider version against its
   official SDK disclosures and Play policies; perform actual runtime/physical
   verification. Any pending PR/build has no implicit PASS.

Sources: [Google Play Data safety](https://support.google.com/googleplay/android-developer/answer/10787469),
[Android manifest merger](https://developer.android.com/build/manage-manifests),
[Google Play all-files access](https://support.google.com/googleplay/android-developer/answer/10467955).

## Integration reconciliation (snapshot 2026-12-03 22:47 UTC)

- Core tooling PR #170 merged: `d7da721efa63245cb10db13458823af503ee0c73`,
  post-merge exact-main CI PASS.
- Send to PC #39 merged: `f143d19beddaa214dcd97077c48b8d2a104fe287`,
  [main CI 47219273014](https://github.com/riccardopinato/Send-to-pc/actions/runs/47219273014) PASS.
- Rotate 180° #23 merged: `7de721f33b3013d19c48d20ee719988f232a90c8`,
  [main CI 47219565311](https://github.com/riccardopinato/180FlipCharge/actions/runs/47219565311) PASS.
- TasteAI #13 merged: `3f9cd5d7abfe477f828396ae1dd99c4450b31923`,
  [main CI 47219835376](https://github.com/riccardopinato/TasteAI/actions/runs/47219835376)
  pending/in progress at observation; PR-head QA artifact is **not** main's APK.
- Battery Guard #20 merged: `86666e9678ecd2765283d263f05b0190b3b9afb1`,
  [main CI 47220655560](https://github.com/riccardopinato/Battery_Guard/actions/runs/47220655560)
  in progress; the older source `cc323191...` APK is no longer exact current-main.
- Omni Cleaner #95 merged: `746463000c01177ffd815a7cf31d84d1236a367f`.
  **Post-merge main CI 47220531399 FAIL:** Phase 3 collector attempted to read
  release APK before main-only Gradle assembly. PR CI had an earlier build step,
  which explains the branch-specific failure; **not** a permissions/Gradle feature failure.
  [Hotfix PR #96](https://github.com/riccardopinato/Android-Omni-Cleaner/pull/96)
  reorders the main-only build before evidence collection. Its exact-head CI and
  post-merge main CI must pass before this issue can be called resolved.

**Immutable source warning:** This report captures observations at the exact
listed SHAs and workflow runs. Subsequent squash merges and rebuilds invalidate
any claim that a previous APK checksum represents current `main`. Production
signing, SDK data flows, physical QA and Play Data safety remain NOT_VERIFIED.
