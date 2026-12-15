# Golden provider/freshness review queue — 2026-11-10

Factory baseline: v27 ACTIVE; Golden Index v29; Registry v2.
Source: `golden/GOLDEN_REGISTRY.yaml` at PR #93.
This is triage, **not** a provider re-verification. No item below is newly
certified, copy-ready or production/consumer verified by this report.

## First priority: widely reusable COPY_READY but NEEDS_REVIEW

| ID | Domain | Admission | Provider check |
|---|---|---|---|
| `google_auth_supabase` | Google OAuth / Supabase | COPY_READY | Missing |
| `secure_storage_android_keystore` | Android protected storage | COPY_READY | Missing |
| `notification_reliability` | Notifications / provider and OS | COPY_READY | Missing |
| `localization` | Flutter/localization | COPY_READY | Missing |
| `theme_m3` | Material 3/platform theming | COPY_READY | Missing |

These may still be copied with an explicit review and consumer tests; freshness
CURRENT and COPY_READY are different dimensions. Validate provider docs, SDK
versions, policy and permissions **at adoption time**, and record exact links,
date, test surface and any mismatch.

## Second priority: CANDIDATE, not auto-admissible

| ID | Category |
|---|---|
| `android_signing_release_identity` | release |
| `play_billing_lifetime_entitlement` | monetization |
| `android_native_reliability` | native |
| `android_alarm_escalation` | native |
| `android_local_pin_verifier_keystore` | security |
| `sensor_fusion_android` | native |
| `capability_permission_health` | native |
| `fastlane_android_delivery` | release |
| `app_icon_branding` | UI |
| `coderabbit_pr_review` | governance |
| `oss_reuse_reconnaissance` | governance |

Until independently verified, retain CANDIDATE and NEEDS_REVIEW. Provider
sensitive items must not be promoted from changed document timestamps alone.

## Acceptance for each review

1. Fresh official provider policy/documentation link and date verified.
2. Pinned package/API versions and license/commercial-use boundary checked.
3. Adapter/source tests and consumer compatibility scope recorded.
4. Hardware/auth/billing/notification delivery cases validated on the
   relevant actual surface (device/provider/store) or marked NOT_VERIFIED.
5. Golden Registry freshness/provenance updated with its Index/status only
   on actual evidence; all Golden promotions require their separate gates.

## Do not infer

A green Core validator tests registry/document consistency, NOT OAuth,
Play Billing, hardware sensor, notification receipt or keystore behavior.


## 2026-12-15 — incremental review / reuse consolidation

Baseline: `f8324930727ccd5481754eb91f3ee369bf349ffa`, v27 ACTIVE / Index v32 / Registry v2, Registry blob `6ea6c65d30e9c09688013436a57ed1a87969255e`. Reconciled all 16 existing NEEDS_REVIEW records against their pinned Golden contracts; targeted source/document inspection, not provider re-verification. Five COPY_READY and eleven CANDIDATE retained; no freshness, admission, certification or provider date changes. Prior 10 Nov triage retained. P0/P1/P2 below are proposed execution priorities, not changes to product roadmaps. Validate fresh official docs, exact SDK version/license, consumer evidence and required real surface before changing registry freshness. No provider, device, store or binary tests run in this review.

| Golden | Priority | Existing admission | Source-level conclusion | Remaining acceptance |
|---|---|---|---|---|
| [google_auth_supabase](../golden/identity/GOLDEN_GOOGLE_AUTH_SUPABASE_FLUTTER_v1.txt) | P0 | COPY_READY | Pinned donor v0.89.0+99, supabase_flutter ^2.17.2 historical; placeholders require real per-app configuration. | Current official OAuth/redirect and SDK contract; release callback Android/Web, cancelled sign-in, offline/session/account isolation; no secrets or provider mutation. |
| [localization](../golden/ui/GOLDEN_LOCALIZATION_FLUTTER_v1.txt) | P1 | COPY_READY | Six ARB locales and device/manual mode; example selector includes literal Sistema/Manuale. | Current Flutter/gen_l10n/intl compatibility; replace literals with ARB at adoption; key parity, unsupported locale fallback, long text and Android/Web parity. |
| [theme_m3](../golden/ui/GOLDEN_THEME_M3_FLUTTER_v1.txt) | P1 | COPY_READY | Already explicitly optional in v1; product-owned identity wins. | Current Flutter API compilation and light/dark, contrast, text scale, 360dp visual QA only in compatible consumers; no forced migration. |
| [secure_storage_android_keystore](../golden/security/GOLDEN_SECURE_STORAGE_ANDROID_KEYSTORE_FLUTTER_v1.txt) | P0 | COPY_READY | Android-only historical envelope; decrypt failure must fail closed. | Current Android Keystore/backup and crypto API behavior; tampering, invalidated/missing key, restore and release device QA; do not persist secrets on Web. |
| [notification_reliability](../golden/notifications/GOLDEN_NOTIFICATION_RELIABILITY_FLUTTER_v1.txt) | P0 | COPY_READY | Stable ID and exact/inexact fallback; timezone lookup can fall back to default. | Current OS/plugin permission/scheduling contract; timezone failure and DST, reboot, edit/delete, denied channel, actual receipt and physical release tap path. |
| [oss_reuse_reconnaissance](../golden/governance/GOLDEN_OSS_REUSE_RECONNAISSANCE_FLUTTER_v1_DRAFT.txt) | P2 | CANDIDATE | Process candidate; donor license and target architecture are distinct. | Current source/license/commit and exact target test evidence per donor; no blanket OSS approval or dependency changes. |
| [coderabbit_pr_review](../golden/governance/GOLDEN_CODERABBIT_PR_REVIEW_FLUTTER_v1_DRAFT.txt) | P2 | CANDIDATE | Archive PR #209 has no automatic CodeRabbit review; Codex review and CI are separate evidence. | Review current provider schema/availability; genuine reviewed PR plus incremental review; retain optional advisory semantics. |
| [fastlane_android_delivery](../golden/release/GOLDEN_FASTLANE_ANDROID_DELIVERY_FLUTTER_v1_DRAFT.txt) | P2 | CANDIDATE | Build-once upload lane template; no current provider/track receipt. | Validate locked Fastlane parameters; signed artifact identity and least privilege; authorized internal-track upload only if later approved. |
| [app_icon_branding](../golden/ui/GOLDEN_APP_ICON_BRANDING_FLUTTER_v1_DRAFT.txt) | P1 | CANDIDATE | Icon-first process with adaptive/monochrome and launcher/store previews. | Current target icon requirements; exact asset provenance, launcher crop/size and actual physical/Store preview. |
| [capability_permission_health](../golden/native/GOLDEN_CAPABILITY_PERMISSION_HEALTH_FLUTTER_v1_DRAFT.txt) | P0 | CANDIDATE | Permission != capability != service != health; existing donor candidates. | Current native permission APIs and target compatibility; stale heartbeat, revoked permission, repair/restart and physical validation. |
| [android_native_reliability](../golden/native/GOLDEN_ANDROID_NATIVE_RELIABILITY_v1_DRAFT.txt) | P0 | CANDIDATE | Lifecycle/recovery and bounded listener/polling pattern. | Current Android background/FGS/boot restrictions; process kill, reboot, Doze/OEM, revocation and no duplicate work on physical device. |
| [android_signing_release_identity](../golden/release/GOLDEN_ANDROID_SIGNING_RELEASE_IDENTITY_v1_DRAFT.txt) | P0 | CANDIDATE | Signing provenance and backup process; unsigned artifact != signed release. | Verify existing certificate fingerprint, exact artifact hash, package/versionCode, key backups owner-side and in-place upgrade; do not create or expose secrets. |
| [play_billing_lifetime_entitlement](../golden/monetization/GOLDEN_PLAY_BILLING_LIFETIME_ENTITLEMENT_FLUTTER_v1_DRAFT.txt) | P0 | CANDIDATE | World Days historical in_app_purchase 3.3.1 adapter; store sandbox explicitly unverified. | Current Play Billing/plugin requirement; actual license tester purchase/pending/cancel/restore/revocation on authorized internal test; no charge or upload in this wave. |
| [sensor_fusion_android](../golden/native/GOLDEN_SENSOR_FUSION_ANDROID_v1_DRAFT.txt) | P1 | CANDIDATE | Pinned Pocket Guard/Tabletop Motion Alarm/Phone Guard examples; physical sensor matrix pending. | Current sensor availability and OEM sampling; missing sensors, false triggers, calibration, listener cleanup and physical matrix. |
| [android_alarm_escalation](../golden/native/GOLDEN_ANDROID_ALARM_ESCALATION_v1_DRAFT.txt) | P1 | CANDIDATE | Detector separated from output; physical QA required before copy-ready. | Current Android camera/audio/DND/FGS rules; restore volume/brightness, stop leaves torch off, user controls and physical testing. |
| [android_local_pin_verifier_keystore](../golden/security/GOLDEN_ANDROID_LOCAL_PIN_VERIFIER_KEYSTORE_v1_DRAFT.txt) | P0 | CANDIDATE | Local PIN verifier is distinct from encrypted secret storage; Android-only. | Current Keystore and KDF configuration; rate limits and fail-closed invalidation/reinstall/backup restore; no raw PIN persistence; physical regression. |

### Engine crosswalk — reuse-first, no duplicate library

Engine registry: [17 references at aae6ddbec64a14c1d22b760ce4a3b76752abaa06](https://github.com/riccardopinato/App-Factory-Engines/blob/aae6ddbec64a14c1d22b760ce4a3b76752abaa06/registry/engines.yaml), blob 7c4e71825e72e22388ac24ec1fb305e5a67651d7. All remain REFERENCE in Engines; canonical Core admission is separate. Consumer ideas are proposals only; check actual app source and approved roadmap before any adoption. No duplicate package, dependencies or model download.

| Engine | Existing reusable scope / next action |
|---|---|
| ENG-0001 FFmpeg | Reference only; compare native Android media APIs before considering a narrowly scoped licensed adapter; no codec bundle by default. |
| ENG-0002 Hybrid Local Search | [Certified ephemeral scope](../golden/data/GOLDEN_HYBRID_LOCAL_SEARCH_EPHEMERAL_CORE_v1.txt): deterministic in-memory retrieval only, Wonderlog independent CI. Parent remains DRAFT; no persistent/neural search or ACL certification. Check Notes/Anna/Art Drift existing implementation before proposing a delta. |
| ENG-0003 Civil Date Recurrence | [COPY_READY](../golden/data/GOLDEN_CIVIL_DATE_RECURRENCE_ENGINE_v1.txt): date-only Gregorian rules, World Days original donor reintegration, not E5; independent consumer only when product needs it. Not scheduling. |
| ENG-0004 Explainable Recommendation | Core DRAFT reference implemented; candidate for Anna/Notes only if a real gap exists; independent consumer evidence pending. |
| ENG-0005 Local Rules Automation | Core DRAFT reference; reuse rule evaluation where needed, consumer action consent/idempotency and tests remain required. |
| ENG-0006 Infinite Canvas and Ink | Core DRAFT reference; check Art Drift/Gallery shared Drift Core versus Notes ink use; do not conflate distinct scopes. |
| ENG-0007 Spatial Clustering | Core DRAFT reference; TrailPath/Wonderlog candidate only when needed; validate coordinate bounds and real consumer. |
| ENG-0008 GPX | [Certified strict read-only preview](../golden/data/GOLDEN_GPX_READ_ONLY_PREVIEW_CORE_v1.txt), Wonderlog independent CI; namespace URI not validated, no import/export/writeback or routing certification. Parent remains DRAFT. |
| ENG-0009 Bounded Parallel Hashing | Core DRAFT; candidate for Omni Cleaner/transfer tooling only with exact target bounded-memory, cancellation and safe data handling tests. |
| ENG-0010 Semantic QA | Existing shared editorial pipeline; structural offline check is not semantic AI. Prefer existing offline mode; paid provider not authorized; no new model runner. |
| ENG-0011 MuPDF | External reference; evaluate native alternatives and license/commercial rights before PDF reuse. |
| ENG-0012 libvips | External reference; compare actual media workload, transitive licenses and binary footprint first. |
| ENG-0013 whisper.cpp | External reference; optional runtime/model weight license, offline speech/device benchmarking required. |
| ENG-0014 ONNX Runtime | External reference; only an app-specific model/runtime pilot with verified ABI, size and performance. |
| ENG-0015 ExifTool | External reference; compare native EXIF read-only metadata and privacy behavior before integration. |
| ENG-0016 AlbumPager | [E3 scoped evidence](https://github.com/riccardopinato/App-Factory-Engines/blob/aae6ddbec64a14c1d22b760ce4a3b76752abaa06/docs/DONOR_E3_SCOPED_CI_2026-12-10.md): pure Dart bounded paging; independent consumer and physical large-gallery/media permission evidence pending. |
| ENG-0017 TinyAI bridges | Reference; E4/E5 absent in recorded model inventory; actual physical Android ABI/runtime/performance and consumer gates required. |

Shared Drift Core has separate E3 exact-head evidence (Art Drift dac4e9267dcecb5ebc0d7c22605f42030536c709; Gallery consumer f8b19a5669c3149a60ffd0de04ec7c54aa588c60 pins **older** 564396436d7b6d185b1bcf219ff7d00735b2b91d). No promotion to E5 for latest Art HEAD and no silent dependency update. Existing donor evidence dossier is authoritative for scope. Prioritize a verified scoped reuse opportunity over a new certification program. Existing product queues and owner decisions govern consumer changes.

### Disposition

16/16 review queue items triaged, 17/17 engine references crosswalked, 0 admissions promoted, 0 provider checks executed, 0 consumer mutations. Reuse now only within certified scoped or copy-ready contracts and their adoption gates. Retain all other candidates/reference records. Future provider verification is grouped with actual app adoption rather than an unconditional refresh of all provider-sensitive components.
