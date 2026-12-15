# App Factory — Android APK Update-in-Place Default
Status: PROPOSED POLICY — applies after merge and central validation
Date: 2026-12-12

## Mandatory user-installable APK contract
For every Android application (Flutter or native Kotlin), every APK delivered for installation on the user's existing device MUST be an update-in-place candidate, not an ephemeral CI/debug artifact.

1. Preserve the existing installed application's exact applicationId/package name; do not append .debug, .dev or change flavor identifiers.
2. Sign with the same permanent per-app signing certificate as the installed APK. Reuse an existing verified key, NEVER generate a new key per build. Keep private keys/passwords outside repositories, artifacts, and chat; maintain verified backups.
3. Increase Android versionCode monotonically above the currently installed version; keep versionName and migration notes accurate.
4. Deliver user-facing test builds as release-like, non-debuggable builds signed with the permanent direct-install key. A debuggable build may be signed with that key only if explicitly justified and its security implications reviewed; prefer a separate debug-only applicationId/key for developer CI and emulator testing. Never call a separately signed debug build an update for the installed production app.
5. Before delivery, check package identity, certificate SHA-256, versionCode and compatibility with the last user-delivered APK; fail closed if any differ unexpectedly. Execute an install-over-previous-version regression test (adb install -r) and verify data retention and migrations when a device/emulator is available. If no such runtime test is possible, report NOT VERIFIED and never claim a proven update.
6. Preserve user data and storage; never prescribe uninstall/reinstall as the normal upgrade path. If an existing installation was signed by a different key, Android cannot normally upgrade it in place merely by changing build settings. Investigate recovery of the original signer, signing lineage if supported, and the actual Play App Signing identity; disclose any unavoidable migration/backup step before delivering.
7. For Play-installed applications, distinguish the Google Play app signing key from the upload key: a direct APK signed with the upload key may NOT replace a Play-signed installation. Verify the actual installed certificate or use Play's authorized distribution lane.
8. Record applicationId, versionCode, signing certificate fingerprint, source SHA, artifact SHA, build run, previous artifact baseline, and test outcome in release evidence. No secrets in evidence.

## Enforcement
- Scope: all new and existing App Factory Android projects; retrofit on the next APK release, not by blindly rotating existing keys.
- AppLab and app release workflows must fail closed on mismatched package/signing/version and label physical install/data-retention testing separately.
- The Golden Android Signing / Release Identity and CI Release process refine this rule; they must not treat a differently signed INTERNAL/debug APK as a user-installable update.
- Any exception requires explicit user approval and a documented data-preserving recovery plan.
