# Store Readiness 100 — audit sovrapposizioni (09/12/2026)

Baseline Factory: `814302aedbe1c2de8b7890b7a901ecb7211ef47e` (Master v27, Index v31).
Questo è un **audit documentale di capacità e responsabilità**, non 100 verifiche runtime.

| Superficie canonica già presente | Copertura pertinente | Scelta |
|---|---|---|
| `release-kit/v1/manifest.schema.json`, `check_manifest.py` | 14 gate di Store/privacy/firmware, N/A e dichiarazioni | Riusare il manifest; mappare i 14 gate, nessun clone |
| `GOLDEN_APPLAB_QA_CERTIFICATION_v1.txt` | source/test/build/trusted runtime, FAST/FULL/CERTIFIED | AppLab rimane l'authority, catalogo solo advisory |
| `GOLDEN_RELEASE_REALITY_PHYSICAL_VALIDATION_v1_DRAFT.txt` | device reali, OEM, sensori, aggiornamenti, canale | Non promuovere emulator/CI a prova fisica |
| `GOLDEN_IMMUTABLE_BUILD_TEST_ARTIFACT_v1.txt` | SHA di fonte e build, stesso artifact distribuito | Accettare solo evidenza con identity coerente |
| `GOLDEN_ANDROID_SIGNING_RELEASE_IDENTITY_v1_DRAFT.txt` | package, certificati, upload signature | Richiedere prova build/canale, non inventare |
| `GOLDEN_CI_RELEASE_WEB_DEPLOY_FLUTTER_v2.txt` | pipeline CI e release | Riutilizzare workflow esistenti |
| `GOLDEN_FASTLANE_ANDROID_DELIVERY_FLUTTER_v1_DRAFT.txt` | automazione store candidatа | Non automatizzare la submission |
| `GOLDEN_APP_ICON_BRANDING_FLUTTER_v1_DRAFT.txt` | iconografia, branding e assets | Valutare per app |
| `GOLDEN_APP_SHELL_RESPONSIVE_VISUAL_QA_FLUTTER_v1_DRAFT.txt` | viewport, navigazione e visual QA | QA per app/dispositivo |
| `GOLDEN_PRODUCT_OWNED_DESIGN_SYSTEM_v1_DRAFT.txt` | estetica approvata dall'utente | Nessun restyling imposto |
| `GOLDEN_SECURE_STORAGE_ANDROID_KEYSTORE_FLUTTER_v1.txt` | storage protetto | Applicare quando app pertinente |
| `GOLDEN_CAPABILITY_PERMISSION_HEALTH_FLUTTER_v1_DRAFT.txt` | permessi e health funzionale | Capability != granted permission |
| `GOLDEN_BACKUP_RECOVERY_FLUTTER_v1_DRAFT.txt` e `GOLDEN_ENTITY_LIFECYCLE_TRASH_FLUTTER_v1_DRAFT.txt` | recovery/retention | Verificare solo se dati/funzioni esistono |
| `GOLDEN_ADMOB_SAFE_ADAPTIVE_MONETIZATION_v1_DRAFT.txt` | Ads + consenso | Condizionale |
| `GOLDEN_ENTITLEMENT_CONTRACT_FLUTTER_v1.txt`, `GOLDEN_PLAY_BILLING_LIFETIME_ENTITLEMENT_FLUTTER_v1_DRAFT.txt` | premium/restore/revoca | Condizionale; store sandbox non provato |

## Risultato del confronto
- **14/14 gate del Release Kit mappati a controlli esistenti** del catalogo, senza duplicare schema o raccolta evidenze.
- **86/100 controlli** costituiscono voci addizionali di verifica risk-based o raffinamenti documentali, *non* 86 nuove capability software.
- La presenza di una Golden pertinente non è evidenza che l'app abbia superato quel controllo.
- Marketing, ASO, supporto e osservabilità post-release richiedono soprattutto prove operative/manuali; non attribuire loro PASS con scansioni automatiche.
- App senza `release-kit/manifest.json`: `ONBOARDING_PENDING`; non precompilare dichiarazioni per loro.

## Mappatura 14 gate / ID
- `privacy_public` → `PRI-01` (Informativa privacy pubblica HTTPS)
- `privacy_in_app` → `PRI-02` (Informativa privacy accessibile nell'app)
- `data_safety` → `PRI-04` (Data Safety coerente con release reale)
- `ads_consent` → `PRI-05` (Consenso annunci applicabile verificato)
- `account_deletion` → `PRI-08` (Cancellazione account se applicabile)
- `permission_disclosures` → `PRI-09` (Permessi minimi e informative contestuali)
- `signed_release` → `AND-04` (Package e firma identici al canale previsto)
- `physical_qa` → `AND-08` (Versioni OS e OEM pertinenti collaudati)
- `fgs_declaration` → `AND-09` (Foreground service dichiarato se applicabile)
- `store_listing` → `STR-01` (Scheda Store conforme e coerente)
- `store_assets` → `STR-02` (Asset grafici Store conformi)
- `support_contact` → `STR-04` (Contatto supporto verificato)
- `play_console` → `STR-09` (Stato Play Console/App Store dimostrato)
- `billing_verification` → `MON-01` (Acquisti validati nel canale Store se presenti)

**Pilota documentale:** Battery Guard @ `86666e9678ecd2765283d263f05b0190b3b9afb1`. Nessun gate Store PASS; i suoi blocchi fisici/Console/billing restano aperti.
