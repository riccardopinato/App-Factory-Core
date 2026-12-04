# Phase 3 — source-based inventory (five-app pilot)

Date: **2026-12-03**. State: **SOURCE REVIEW ONLY / NOT PLAY CERTIFIED**.

The six Phase 2 PRs are merged, including Core [#167](https://github.com/riccardopinato/App-Factory-Core/pull/167). Central Factory baseline: `765a9d7a15299d780e64f3b45925bbac5db677be` (Master v27, Golden Index v31). Five app `main` commits were pinned below when this inventory was prepared.

**Scope:** app `release-kit/manifest.json`, `app/build.gradle.kts` or `pubspec.yaml`, main AndroidManifest.xml and existing per-app privacy/Data safety drafts. **Not inspected:** resolved complete transitive trees, final merged manifest, exact release APK/AAB binaries, device/network traces or submitted Play Console forms. All five `data_safety` release gates remain `NOT_VERIFIED`.

| Product (pinned main SHA) | Declared direct SDKs/integrations requiring review | Main manifest permissions of particular interest | Primary reconciliation |
|---|---|---|---|
| [Rotate 180°](https://github.com/riccardopinato/180FlipCharge/commit/7f38014e443ee1a108acb58b890ba86d3b918a7e) `7f38014e` | AndroidX/Compose; no advertising dependency declared in app Gradle | `SYSTEM_ALERT_WINDOW`, `PACKAGE_USAGE_STATS`, `FOREGROUND_SERVICE_SPECIAL_USE`, `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED` | Verify user explanation of overlay, Usage Access, installed-app inventory; `allowBackup=true` requires accurate backup/restore disclosure; a candidate HTTPS policy URL in manifest does not prove publication |
| [Send to PC](https://github.com/riccardopinato/Send-to-pc/commit/5b14ad8fe4b19114f243c8911e86532e83e767c1) `5b14ad8f` | Google Ads Next-Gen `ads-mobile-sdk:1.5.0`, UMP `4.0.0`; ZXing | `INTERNET`, `ACCESS_NETWORK_STATE`, `WAKE_LOCK`, `FOREGROUND_SERVICE_DATA_SYNC`, `POST_NOTIFICATIONS` | Differentiate LAN transfer from ad network; validate TLS/browser transfer behavior; release Gradle may fall back to test AdMob IDs if production configuration absent; reconcile SDK disclosures |
| [Battery Guard](https://github.com/riccardopinato/Battery_Guard/commit/cc323191f1ba83a0b4b408ea160428510388932a) `cc323191` | Flutter `google_mobile_ads:9.1.0`, `in_app_purchase:3.3.1`, `in_app_purchase_android:0.5.3` | `INTERNET`, `ACCESS_NETWORK_STATE`, `FOREGROUND_SERVICE_SPECIAL_USE`, `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED` | Ad SDK collection/consent, purchases/entitlements, device-model lookup provider, special-use foreground service and installed SDK versions; backup disabled in source |
| [Android Omni Cleaner](https://github.com/riccardopinato/Android-Omni-Cleaner/commit/549fd9f70bd35f1ca87eee5a3a89ab2661e3de21) `549fd9f7` | Google Mobile Ads `play-services-ads:25.5.0`, UMP `4.0.0`, Play Billing `9.1.0`, WorkManager, EXIF | **`MANAGE_EXTERNAL_STORAGE`**, `READ_MEDIA_IMAGES`, `READ_MEDIA_VIDEO`, `READ_MEDIA_VISUAL_USER_SELECTED`, `FOREGROUND_SERVICE_DATA_SYNC`, legacy storage limited to older API levels | Highest special-permission Play-policy risk; justify All files access against core function, confirm selected-media handling and Safe Trash retention; release build gates on production ad configuration |
| [TasteAI](https://github.com/riccardopinato/TasteAI/commit/caae4624d4aab19149028751e1f5f81a628f377e) `caae4624` | Flutter `google_sign_in:^7.2.0`, `purchases_flutter:^10.13.2`, `http:^1.2.2`; optional Drive flows described in privacy gap doc | **No `uses-permission` declared in main manifest**: merged manifests may include permissions from Flutter plugins and SDKs | Account identity, Drive scopes/data, RevenueCat collection, account deletion, remote backups and entitlement; must inspect exact merged release manifest and runtime network flows |

## Source-to-artifact discrepancies to investigate

- All five pilot `release-kit/manifest.json` records have `data_safety.status=NOT_VERIFIED`. Do not change any status without source-linked evidence and verified release build.
- Several apps expose GitHub Issues in the Phase 2 UI yet `release-kit/manifest.json` still has `links.support=null`; the app-side navigation is not equivalent to an approved official support contact. Verify operator-owned contact and update the contract only after confirmation.
- The Phase 2 technical privacy overview is intentionally **not** the official public privacy notice. A public HTTPS destination must be checked separately against the content actually published.
- A main `AndroidManifest.xml` is *not* the final manifest. Libraries can add permissions, including `INTERNET`, through merging; build variants and `maxSdkVersion` also matter.
- `pubspec.yaml` and direct Gradle dependencies are not an SBOM. Resolve locked/transitive SDK versions for each exact release build and check advertised SDK data practices.
- A source-level statement that content is processed locally does not resolve advertising identifiers, diagnostics, payment SDK traffic, account/OAuth flows or platform backups.

## Evidence required to close Phase 3

For **each** app, archive in its existing QA/Release Kit process:
1. `sourceSHA`, target variant, Android toolchain, exact `artifactSHA256`, signing lane, build workflow and immutable file reference.
2. Resolved dependency tree/SBOM (including transitive Android SDKs) with classification and provider disclosures.
3. Manifest as packaged in the exact release APK/AAB; all permissions, merged additions, special-use declarations, relevant `maxSdkVersion` and optional feature modules.
4. Captured runtime transmission/consent matrix for features that send or share data, plus backup/account deletion/storage-retention behavior.
5. Side-by-side mapping to draft privacy wording and **Play Console Data safety** answers, with owner approval and evidence URL.

**Gate result:** 5/5 SOURCE SURFACES REVIEWED; 0/5 EXACT RELEASE ARTIFACTS ANALYZED BY THIS PHASE; 0/5 DATA SAFETY GATES CERTIFIED. This report does not imply failure of the apps or a Play policy decision.

References: [Google Play Data safety instructions](https://support.google.com/googleplay/android-developer/answer/10787469), [User data policy](https://support.google.com/googleplay/android-developer/answer/10144311), [Android merged manifest](https://developer.android.com/build/manage-manifests).
