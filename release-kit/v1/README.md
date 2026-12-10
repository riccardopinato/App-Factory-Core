# Factory Release Kit v1 — shared, evidence-first

Owner: App-Factory-Core. Status: CANDIDATE / NOT A CERTIFIED GOLDEN.
Factory baseline at creation: 44bdca48b0c27ee4692780ff666102dac2221b2b (Master v27, Index v31).

## Boundaries

This kit standardizes per-app release declarations, privacy inventory handoff and a structural guard. It does NOT replace the app's Product Bible, Play Console, AppLab, Golden Release Reality, Android Signing Identity, physical QA or legal review. It does not publish privacy notices or create a release. No CI or manifest field alone can establish STORE READY.

Keep exactly one declaration per adopted app at release-kit/manifest.json. Fields are declared intent and document locations; verify against the exact release build, dependencies, merged manifest, network behavior, SDKs and Console. Never infer no collection, no sharing or consent exemption from a boolean.

Roles:
- App-Factory-Core: common contract, templates and static shape validator.
- AppLab: existing release assurance and trusted checks; do not duplicate certification.
- Each app repository: application-specific facts, source inventory, privacy policy, Console declarations and user/device evidence.

## How to adopt

1. Inspect the app's current Product Bible, manifests, SDKs, source and release documents. Reuse rather than replace already working privacy screens, billing/consent flows and store assets.
2. Copy the example shape from the pilot app (riccardopinato/180FlipCharge/release-kit/manifest.json) or create a new manifest conforming to manifest.schema.json.
3. Populate feature flags as DECLARATIONS, not verified claims. For a conditional module that is absent use NOT_APPLICABLE only when its feature flag is false.
4. Link current documents and genuinely published URLs when known. If a link or in-app document is not yet available, use explicit JSON `null` with the corresponding gate `NOT_VERIFIED`/`BLOCKED`; never insert a dummy public URL. Required keys must remain present. A PASS requires its linked URL/document to exist and non-empty evidence; the checker does not verify the legal or runtime truth of those references.
5. Run from a checkout of this Core repository:
   python3 release-kit/v1/check_manifest.py /path/to/app/release-kit/manifest.json
6. Run --require-ready only as a completeness preflight. Even an all-PASS manifest is NOT Play certification: verify evidence, exact AAB, device runs and Play Console separately.
7. For Core tests:
   python3 -m unittest discover -s release-kit/v1/tests -v

## Standard gates

Common: privacy_public, privacy_in_app, data_safety, permission_disclosures, support_contact, signed_release, physical_qa, store_listing, store_assets, play_console.
Conditional: account_deletion (accounts), ads_consent (ads), billing_verification (in_app_purchases), fgs_declaration (foreground_service).

Allowed states: NOT_VERIFIED, BLOCKED, FAIL, PASS, NOT_APPLICABLE. PASS requires a nonempty evidence reference but its correctness is not verified by this tool. An inapplicable conditional gate must be NOT_APPLICABLE; a required gate cannot be skipped.

## Legal and compliance

- Privacy policy: use the per-app template, not one generic legal claim. Public HTTPS, inside the app, actual operator/contact, permissions, SDK collection/sharing, retention, backup, deletion and changes require individual verification.
- Google Play Data safety: reconcile app plus third-party SDK behavior and the distributed bundle; never auto-submit.
- Ads/UMP, billing, account deletion and special permissions apply only when the actual app behavior requires them.
- Developer legal identity, contact, EU trader status, target audiences, release signature, screenshots, Play eligibility and production approval require real external evidence.
- OpenAI/API secrets, keystores, passwords, customer data and Play credentials must never be committed.

Related authorities: golden/release/GOLDEN_RELEASE_REALITY_PHYSICAL_VALIDATION_v1_DRAFT.txt and golden/release/GOLDEN_ANDROID_SIGNING_RELEASE_IDENTITY_v1_DRAFT.txt. These remain DRAFT. Play requirements may change; verify against current official policy before actual submission.

Official references:
- https://support.google.com/googleplay/android-developer/answer/10144311
- https://support.google.com/googleplay/android-developer/answer/10787469

## Unresolved inputs (v1 compatible extension)

`links.privacy_policy`, `links.support`, `links.account_deletion`, and every `documents.*` reference may be JSON `null` when they do not yet exist. This is a declared gap, not acceptance. `--require-ready` still fails for applicable gates without PASS and evidence. Do not treat GitHub source documentation as a published user-facing privacy policy. All existing non-null v1 manifests remain valid.

## Phase 2 native privacy/support access

Platform-neutral, **REFERENCE_ONLY** Kotlin/Compose and Flutter UI patterns, with safe contact-link handling and no invented privacy URLs: [`ui/README.md`](ui/README.md). Product-specific UI and approved legal publishing remain separate gates.

## Google Play — memoria e ottimizzazione DEX (policy 09/12/2026)

Dal 15 febbraio 2027 Google Play valuta P90 di memoria (anonymous RSS +
swap, bitmap) in Android vitals e ottimizzazione del codice DEX per app/giochi
oltre soglie applicabili. Le soglie di RAM sono per categoria, stato app e
fascia RAM; quelle DEX sono >10 MB per app e >50 MB per giochi, con >=25%
per metrica di optimization/shrinking/obfuscation disponibile in Play Console.

Riferimenti:
- https://support.google.com/googleplay/android-developer/answer/19029379
- https://support.google.com/googleplay/android-developer/answer/18852573

Esecuzione senza lavoro inutile: per sviluppo normale mantenere source-only;
nella fase di release, usare il preflight opzionale
release-kit/v1/product-quality-2027/inspect_artifact.py su AAB/APK esatto,
quindi verificare App bundle explorer e Android vitals. Nessun risultato dello
script concede PASS per PER-03/PER-08 né STORE_READY. Dettagli operativi:
release-kit/v1/product-quality-2027/README.md.
