# Phase 3 — exact-artifact physical QA and Play declaration handoff
Date: 2026-12-04
Status: **TEST PLAN / NOT EXECUTED** — no physical, production-signing or Play approval claim.

## Scope, evidence rules

**In this chat:** Battery Guard, TasteAI, Rotate 180° and Android Omni Cleaner. **Send to PC: read-only historical reference only**; its code/build modifications and product QA are owned in a separate chat. The older Send to PC source SHA `f143d19...` is not current main (observed new head `2ddff373dacd0150f0eda792fdf4d70ee26d8986`).

Source evidence: [2026-12-03/04 artifact reconciliation](PHASE3_MAIN_RECONCILIATION_2026-12-03.md). Factory baseline pinned `a4f737391aea6addbc30a6da413d6685c9e37bc0` (Master v27, Golden Index v31).

**Before any physical scenario**, record: source SHA, producer workflow/run, variant/track, application ID, versionCode/versionName, artifact SHA-256 recomputed from **the installed bytes**, signing certificate SHA-256 (e.g. `apksigner verify --print-certs`), targetSdk, device model/OEM, API/Android version, installation/upgrade path, timestamp, expected/observed/logcat/screenshot, PASS/FAIL/BLOCKED/NOT_VERIFIED. Keep screenshots/logs privacy-safe; exclude customer files or personal images.

**Critical artifact constraints:**
- Battery Guard has real persistent **INTERNAL** signer in [run 47220655560](https://github.com/riccardopinato/Battery_Guard/actions/runs/47220655560); Free and Premium Test are different APK bytes and feature variants. Test separately; do not call either Play production.
- TasteAI [run 47219835376](https://github.com/riccardopinato/TasteAI/actions/runs/47219835376) QA APK uses Android Debug signing and **no production provider credentials**. It can test offline guest UI, not production Google OAuth/RevenueCat.
- Rotate 180° [run 47219565311](https://github.com/riccardopinato/180FlipCharge/actions/runs/47219565311) release QA artifact is **unsigned**. A separate signed INTERNAL/release candidate and its own checksum are required before device testing.
- Omni Cleaner [run 47223053670](https://github.com/riccardopinato/Android-Omni-Cleaner/actions/runs/47223053670) release QA artifact is **unsigned**. Do **not** install by silently re-signing and retaining the old hash: a signed candidate is a new artifact with a separate SHA-256/signature and test record.
- Production signing, update-in-place and Play Console/provider checks require their own authorized production lane; do not invent, rotate or commit private keys.

## Physical-device acceptance matrix — all scenarios initially NOT_VERIFIED

| ID | App | Device / prerequisite | Procedure and expected result | Evidence required |
|---|---|---|---|---|
| O-01 | Omni Cleaner | Android 11–16; all-files access DENIED | Open app, exercise Standard Cleaning/Gallery; no startup permission wall, no false assertion of Deep Cleaning availability | Android version, permission screen, screenshot, logs |
| O-02 | Omni Cleaner | Android 11–16; sacrificial mixed folder tree | Explicitly start Deep Cleaning, inspect just-in-time request; reject and grant in separate runs; check scanned/unreadable totals without inventing full coverage | Before/after appops, scan counts, logcat |
| O-03 | Omni Cleaner | Android 14+ Selected Photos Access | Grant only selected media, scan and change selection; show partial capability, never claim full library | Picker video/screenshot and observed MediaStore items |
| O-04 | Omni Cleaner | Device/test-only duplicates and throwaway files | Duplicate keeper check, revalidation after external file mutation, Safe Trash restore and MediaStore system trash; never delete personal data; bytes freed only after actual delete | File digests, before/after paths, undo/trash result |
| O-05 | Omni Cleaner | Android 15/16; repeated queued background scans | Observe `dataSync` foreground notification, cancel, task completion, OS background restriction and timeout recovery; verify no service crash and pending state truthful | FGS/logcat/notification and failure-recovery capture |
| O-06 | Omni Cleaner | Play billing/ads consent test configurations | Verify UMP privacy options, ad requests by entitlement, offline behavior, store purchase cancellation; reconcile network traces with SDK declarations | Opt-in state, sanitized network capture, sandbox receipt |
| B-01 | Battery Guard | Android OEMs with distinct battery APIs | Free telemetry/charge session: verify absent sensor info marked unknown, provenance shown and no fabricated health/charge-control capability | Device model, sensor availability, UI vs observed state |
| B-02 | Battery Guard | Real charger/cable, background, notifications denied/granted | Observe threshold/alarm accuracy, background service reliability and restart behavior; notification channels reflect actual state | Charging log/session timeline, logcat, screenshot |
| B-03 | Battery Guard | Separate Free and PREMIUM-TEST artifacts | Consent on/off; Free test ads where permitted; **Premium must make no ad request**, not merely hide a rendered banner; check in app and network | Distinct APK hashes, signed identity, sanitized network evidence |
| B-04 | Battery Guard | OEM with charge limit support / unsupported OEM | Charge Protection says verified only after the actual observed charging-to-not-charging transition under configured threshold conditions; unsupported OEM degrades gracefully | Chronological charging-state transition evidence |
| B-05 | Battery Guard | Two **distinct** versionCodes signed with same intended identity | Install N -> upgrade N+1, verify settings/local data and no accidental uninstall/reset; same versionCode variant switching does not substitute | Before/after package info, signer, persistence record |
| T-01 | TasteAI | Guest mode, offline | Search canonical recipes, favorites/units, relaunch; no cloud AI requirement and no lost local state | Screenshots, offline network trace, DB state |
| T-02 | TasteAI | Provider-configured **signed** candidate | Google OAuth sign-in, Drive private app-data backup and restore, revoke/disconnect; check release SHA-1/SHA-256 mapping and absence of false sync confirmation | Consent screens, OAuth configuration IDs sans secrets, restore result |
| T-03 | TasteAI | Biometric present and absent | Enable lock; accept/reject/cancel; verify fallback/restore behavior and no sensitive-data exposure after process restart | Screen recording + sanitized logs |
| T-04 | TasteAI | RevenueCat/Play sandbox with approved product | Buy/cancel/restore Plus, verify entitlement and offline grace behavior where defined; no QA token mistaken for production | Sandbox receipt, entitlement state, network data |
| R-01 | Rotate 180° | Physical handset with real sensor/orientation | Manual 0°/180°, charge automation and app exceptions: no 90°/270° promise, no false active state | Device/orientation video, logs |
| R-02 | Rotate 180° | Usage Access and overlay permissions denied/granted | Request/deny/allow separately, verify actual OS settings read-back and user-facing repair action | OS appops, screenshots, state transition |
| R-03 | Rotate 180° | Reboot and Quick Settings tile | Restore expected mode and tile state without background-start crashes; validate foreground service, notifications and battery restrictions | Reboot test log, tile state, service evidence |
| R-04 | Rotate 180° | Production-intended signer / versionCodes | Direct APK update-in-place and Play signing/upload-key distinction; no unverified signer claim | APK cert fingerprint, before/after package, test result |

## Google Play handoff (human/provider gates; no automatic approvals)

1. **Omni Cleaner:** document exactly why broad, user-initiated file management cannot be provided by SAF/MediaStore alone; complete the **All files access** declaration; preserve Standard Cleaning fallback if permission denied or Play rejects it. Confirm `FOREGROUND_SERVICE_DATA_SYNC` actual local-processing use and Play FGS declaration when requested. Android 15+ cumulative `dataSync` background service budget is six hours per 24-hour period (subject to foreground interaction reset), and `Service.onTimeout` must terminate work. Code contains a timeout handler; runtime still unverified.
2. **All monetized apps:** map the exact SDK versions and network/consent events to providers' current Data Safety guidance; do not infer 'no data collected' from local-first code or from a manifest permission list. Ads/UMP and billing are independent from user content processing.
3. **TasteAI:** distinguish account/Drive and purchase/account deletion behavior from offline guest flow. Production provider configuration and signed OAuth fingerprints are **not verified** by the QA APK.
4. **Battery Guard / Rotate 180°:** verify special-use/overlay/usage permissions correspond to genuine core features; prepare exact Play declaration rationales where required, including how permission denial changes the UI.
5. Freeze product variants and exact APK/AAB identities, then gather physical test records and Play Console declaration evidence **before** any STORE READY promotion.

**Completion condition:** no scenario changes to PASS without device/run log evidence tied to exact installed bytes. If an SDK/permission/dependency or source commit changes, affected scenarios and Data Safety assessment must be reconsidered. All tests remain **NOT_VERIFIED** at creation.

Primary references: https://support.google.com/googleplay/android-developer/answer/10467955 ; https://support.google.com/googleplay/android-developer/answer/10787469 ; https://developer.android.com/develop/background-work/services/fgs/service-types ; https://developer.android.com/develop/background-work/services/fgs/timeout
