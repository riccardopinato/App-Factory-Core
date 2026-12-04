# Release Kit Phase 2 — native in-app legal access (REFERENCE_ONLY)

## Product responsibility
These are **portable design/implementation references**, not certified Golden implementations. They do NOT contain any legal texts, URLs, analytics, cookie notices, pricing, SDK declarations or publishing actions. **An in-app technical overview is not a Privacy Policy.**

Each consumer must select labels, content, locale, design tokens, verified issue-contact link and release evidence. No pre-approved `privacy_policy` URL is manufactured. The published policy must be checked separately against the exact release artifact.

### Flutter — `flutter/factory_legal_access_tile.dart`
- A local, offline, dependency-free Material widget that accepts `FactoryLegalAccessCopy`, and an optional `supportUrl`.
- Users can select/copy verified contact URLs without adding `url_launcher`; if no URL exists, support controls are hidden.
- Demo implementation **not yet compiled by Core CI**; Flutter consumer adapters have independent exact-head CI.

### Kotlin / Compose — `compose/FactoryLegalAccessSection.kt`
- A pure Composable driven by `FactoryLegalAccessCopy`. Caller controls styling.
- An optional `onOpenSupportSafely` callback may use a product-owned, **exception-safe** URL handler; if absent, the verified URL is selectable, with no broken/dead link.
- No new Activity, permission or network handler; native consumers compile-test separately.

### Actual app consumers (03/12/2026)
- Rotate 180° PR #22: existing offline policy preserved; support card.
- Battery Guard PR #19: local battery/ads/online lookup disclosure, selectable GitHub support.
- Send to PC PR #37: local TLS/advertising disclosure and safe GitHub support.
- Android Omni Cleaner PR #94: local storage/EXIF/safe-trash disclosure, separate from UMP/EXIF Privacy and safe support.
- TasteAI PR #12: local recipe/optional Drive/RevenueCat disclosure and selectable support.

**Admission:** REFERENCE_ONLY until extracted version is tested in a consumer. The per-app adapters above are evidence of a shared pattern, not proof this exact template has compiled and passed on every target. Do not promote to Golden or STORE READY from Core CI.

### Separation of responsibilities
- Existing UMP Privacy Options remain independent and shown only according to actual SDK consent state.
- Product About/version uses real metadata, never a hard-coded invented version.
- Verified support (public GitHub Issues) is not a legal developer identity or a Play-approved contact channel.
- App release manifest gates remain NOT_VERIFIED until an independent policy/physical/Play check supports PASS.

Source of Truth: `CURRENT.yaml`, Release Kit v1 manifest and Legal Portal Fase 1 in App-Factory-Core.
