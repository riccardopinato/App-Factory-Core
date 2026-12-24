# App Factory — matrice delle pratiche comuni Play Console (4 dicembre 2026)

**Ambito:** preparazione documentale, legale e commerciale centralizzata; **nessun lavoro pratico su telefono, SDK, APK o codice applicativo**. Ogni voce `DA_CONFERMARE` indica una verifica amministrativa da completare; `BOZZA` è materiale pronto da compilare, **non** una voce già salvata in Google Play.

Fonte interna: `release-kit/manifest.json` dei cinque repository, documenti Store e `release-kit/legal-portal/catalog.json` (quest'ultimo ha commit storici: non è inventario del codice attuale). Factory base `2be1278f5b7b2f8abc1d791d26f7469525527ed3`. Per app aggiuntive, creare nuove righe utilizzando lo stesso modello, senza inventare caratteristiche. Non usare dati della memoria/chat come sostituto della Console verificata.

## A. Lavori UNA VOLTA per il publisher (riutilizzabili in tutte le app)

| Oggetto comune | Stato | Azione documentale | Campo/evidenza richiesta all'account owner |
|---|---|---|---|
| Nome sviluppatore, tipo account, identità verificata | **DA_CONFERMARE** | Template unico `ACCOUNT_OWNER_INTAKE.template.json` | Stato Play Console, senza salvare documenti d'identità in Git |
| Email sviluppatore e recapito supporto verificati | **DA_CONFERMARE** | Scegliere una casella pubblica gestibile comune; ogni app può specificarne una diversa | Recapito effettivo, verifica Google |
| Recapito privacy e responsabile informativa | **DA_CONFERMARE** | Riutilizzare struttura/testo generale, con destinatario e flussi specifici per app | Identità legale e contatto effettivo, fuori repo quando sensibili |
| **Traders EEA/UK** | **DA_CONFERMARE** — scadenza Google **01/02/2027** | Valutare status trader/non-trader, conseguenze di visibilità, eventuali Termini di servizio | Decisione e dichiarazione effettiva nella Console |
| Profilo pagamenti/merchant e dati fiscali | **DA_CONFERMARE** | Un unico inventario dei prodotti monetizzati, senza presumere che profilo fiscale sia configurato | Profilo pagamenti attivo, trattamento fiscale da verificare separatamente |
| Dominio/pagine legali | **BOZZA STAGING_ONLY** | Riutilizzare `release-kit/legal-portal/`; nessun hosting nuovo né deploy automatico | Approvazione delle informative e verifica HTTPS del percorso pubblico |
| Paesi, lingue, supporto e criteri editoriali | **DA_CONFERMARE** | Set di default proposto dal publisher, con eccezioni per app | Paesi e lingue effettivamente scelti |
| Eventuale requisito closed testing 12 tester/14 giorni | **APPLICABILITÀ DA_CONFERMARE** | Preparare l'indicatore condizionale; non organizzare test da questo filone | Tipo di account e data di apertura; la prova di test è fuori scope |

**Importante:** essere una persona fisica senza partita IVA **non basta** per dichiararsi non-trader; l'inquadramento va valutato in base alla reale attività commerciale. Non viene deciso dal repository.

## B. Compilazione per-app — differenze da non copiare meccanicamente

I seguenti booleani **derivano dalle dichiarazioni dei manifest sorgente**, non dalla Console o da test runtime.

| App | Ads dichiarati | Acquisti in-app dichiarati | Account dichiarati | Privacy pubblica / supporto nel manifest | Bozza scheda Store già presente | Azioni burocratiche differenziali |
|---|---|---|---|---|---|---|
| **Rotate 180°** | NO | NO | NO | Privacy URL candidato `https://rotate180-privacy.vercel.app/`, **non attestato pubblicato/aggiornato**; supporto GitHub Issues | `store/listings/it-IT.md` | Confermare modello *app a pagamento* separato dagli acquisti in-app; verificare contatto/policy; IARC, pubblico, Financial/Health, Data Safety; dichiarazione FGS/speciali se richiesta |
| **Send to PC** | SÌ | NO | NO | Nel manifest `null` / `null`, nonostante hosting privacy storico da riconciliare in altra chat | `store/PLAY_LISTING.md` | **SOLO LETTURA** da questo filone; riusare i campi comuni e inoltrare checklist al progetto proprietario, senza modifiche a codice, workflow o repo; ads/consenso, IARC, pubblico, Data Safety, FGS |
| **Battery Guard** | SÌ | SÌ | NO | `null` / `null` | `PLAY_STORE_LISTING.md` | Ads + IAP; dati SDK e consenso; privacy pubblica/contatto; promesse corrette sulla batteria; compilare comunque dichiarazione Health (salute umana non confusa con battery health), Financial, IARC, pubblico |
| **Android Omni Cleaner** | SÌ | SÌ | NO | `null` / `null` | `PLAY_STORE_LISTING_DRAFT.md` | Ads + IAP; file access `MANAGE_EXTERNAL_STORAGE` e uso dichiarato; FGS, media access; informativa su Safe Trash e trattamento di file; una dichiarazione Play sui permessi può richiedere revisione Google |
| **TasteAI** | NO | SÌ | SÌ | `null` / `null` | **Nessun percorso Store listing dichiarato** | Preparare scheda Store; Google Sign-In facoltativo e backup Drive; **verificare applicabilità della cancellazione account/dati e relativo URL pubblico**; RevenueCat, IARC, audience, Financial/Health |

- I file privacy centralizzati per tutti e cinque sono **bozze non pubblicabili** nel portale interno; nessuno dei loro campi legali `null` è approvato.
- Quando un campo è `null`, il dato non è presente nel **manifest**: non significa assenza assoluta di un sito pubblicato altrove.
- `Account = NO` è una dichiarazione di prodotto valida solo finché non viene aggiunta un'autenticazione con creazione di account. Per TasteAI `accounts=true` rende prioritario chiarire la policy Google di eliminazione account: non dichiariamo automaticamente di aver già predisposto il link.
- L'elenco potrebbe cambiare quando le app evolvono. **Send to PC** viene aggiornata in un'altra chat: non convalidare l'ultima versione con queste evidenze storiche.
- L'esistenza di `ads=true` o `in_app_purchases=true` non dimostra l'effettivo stato delle inserzioni/prodotti nella Play Console.

### B.1 — Estensione operativa al 17 dicembre 2026: 25 app

Baseline Core: `d6b081c3ba374a580bd25248e6e9efe72f5a318f` (Master 27, Golden Index 32).
Le cinque righe sopra sono lo **storico del 4 dicembre**; la tabella operativa
qui sotto include quelle stesse cinque app e aggiunge 20 app, senza creare un
secondo registro. Il perimetro è quello dell’audit delle 25 app; escluse altre
app, prototipi e il duplicato storico FrameLab `app-fotografia`. Non è un audit
del codice, e non modifica i manifest per-app.

**24/25 manifest letti a SHA esatto**: 23 da main, 1 dalla PR CamperBoss #34 non integrata.
Send to PC resta una riga storica non riletta, fuori perimetro.
Ads/IAP/account/sync sono dichiarazioni della fonte, non attestazioni della
variante distribuita. `?` = non verificato, `S`/`N` = dichiarato sì/no.
Listing = percorso dichiarato nella fonte, non verifica del materiale. Pagina
privacy/supporto candidata non equivale a pubblicazione, e URL assente nel
manifest non prova che manchi una pagina altrove.

| # | App | Manifest sorgente | Ads / IAP / account / sync | Listing dichiarato | Azione differenziale da verificare | Console |
|---|---|---|---|---|---|---|
| 1 | Rotate 180° | [`4760087`](https://github.com/riccardopinato/180FlipCharge/blob/47600876ed6216398fef4f0a9ac226f58b32ee3b/release-kit/manifest.json) | N / N / N / N | `store/listings/it-IT.md` | Firma e continuità; variante e modello a pagamento da confermare | NON_VERIFICATO_IN_CONSOLE |
| 2 | Tabletop Motion Alarm | [`78f815a`](https://github.com/riccardopinato/Tabletop-Motion-Alarm/blob/78f815a978cd7f3f7866d86e41c8c4b4ab85206e/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | AAB, servizi Android e prova sensori con display spento | NON_VERIFICATO_IN_CONSOLE |
| 3 | PDF Unifier | [`f8d3c27`](https://github.com/riccardopinato/PDF-Unifier/blob/f8d3c27bba3456a718a6a31cc6373bfcad5ab903/release-kit/manifest.json) | S / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Pipeline release; SAF locale, SDK ads e consenso | NON_VERIFICATO_IN_CONSOLE |
| 4 | GalleryDrift | [`a55e315`](https://github.com/riccardopinato/GalleryDrift/blob/a55e315a45e266caeec100d505a8005a545171c9/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Accesso media parziale, cestino e inventario ML Kit; NO-GO | NON_VERIFICATO_IN_CONSOLE |
| 5 | FrameLab | [`2974123`](https://github.com/riccardopinato/FrameLab-Google-AI-Studio/blob/2974123fb5b6526f1a7c0154a4bdb7fb0cf0d72c/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Backup/trasferimento Android, screenshot reali, AAB e diritti | NON_VERIFICATO_IN_CONSOLE |
| 6 | Corpo Umano | [`0ac2ef4`](https://github.com/riccardopinato/App-corpo-umano/blob/0ac2ef44bee1cf3b150c1e15590b37ff2640b8f2/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Diritti immagini, revisione contenuti e dichiarazione salute | NON_VERIFICATO_IN_CONSOLE |
| 7 | Send to PC | Storico sopra (04/12) | S / N / N / ? | `store/PLAY_LISTING.md` (storico) | SOLO LETTURA; snapshot storico, gestione separata | NON_VERIFICATO_IN_CONSOLE |
| 8 | FocuSense | [`e812a82`](https://github.com/riccardopinato/FocuSense/blob/e812a824aebfd00c4137da6fcc25a82a77decdb3/release-kit/manifest.json) | S / S / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Microfono/FGS, Ads e Billing nella variante reale | NON_VERIFICATO_IN_CONSOLE |
| 9 | Notification Control | [`379d521`](https://github.com/riccardopinato/Notification-Control/blob/379d521ebef59b2a83d03abd232885037dc74e9f/release-kit/manifest.json) | N / S / S / N | `release-kit/PLAY_LISTING_DRAFT.md` | Accesso notifiche, funzioni premium e dipendenze SDK | NON_VERIFICATO_IN_CONSOLE |
| 10 | Android Omni Cleaner | [`f9d5773`](https://github.com/riccardopinato/Android-Omni-Cleaner/blob/f9d5773fa46e71ec60aea154772720fc6631250a/release-kit/manifest.json) | S / S / N / N | `PLAY_STORE_LISTING_DRAFT.md` | Accesso a tutti i file, cestino, Ads e IAP; Pages fuori da questa corsia | NON_VERIFICATO_IN_CONSOLE |
| 11 | Anna’s Diary | [`27de67e`](https://github.com/riccardopinato/Agenda-per-Anna/blob/27de67ed2b8e699c985a538ffae135bd4d64e5e7/release-kit/manifest.json) | N / S / S / S | `docs/PLAY_STORE_LISTING.md` | Sync, condivisione, migrazione e account/deletion se applicabile | NON_VERIFICATO_IN_CONSOLE |
| 12 | Pockara | [`e382bb3`](https://github.com/riccardopinato/Pocket-Guard/blob/e382bb303b7548b45fc6a00b340f7ace784a4681/release-kit/manifest.json) | N / S / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Entitlement, FGS e variante senza scorciatoie QA | NON_VERIFICATO_IN_CONSOLE |
| 13 | Deskland | [`b569319`](https://github.com/riccardopinato/Adaptive-Landscape-Android/blob/b5693197e3e6643fae963df57f00998080a1752d/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | GPU, librerie native e licenze degli asset | NON_VERIFICATO_IN_CONSOLE |
| 14 | TasteAI | [`65a41cc`](https://github.com/riccardopinato/TasteAI/blob/65a41ccfbc8df0bc248dab5e42f872aa689b13db/release-kit/manifest.json) | N / S / S / S | `docs/PLAY_LISTING_DRAFT.md` | Account/Drive, RevenueCat e applicabilità della cancellazione | NON_VERIFICATO_IN_CONSOLE |
| 15 | CamperBoss | [`d44f40b`](https://github.com/riccardopinato/CamperBoss/blob/d44f40b611da31fbed4a0c13e8be9a1fd96c0106/release-kit/manifest.json) — [PR #34](https://github.com/riccardopinato/CamperBoss/pull/34), non su main | N / N / N / N | Non indicato | Inventario e target da attestare sul binario; i dati della PR non certificano main | NON_VERIFICATO_IN_CONSOLE |
| 16 | Battery Guard | [`5577e91`](https://github.com/riccardopinato/Battery_Guard/blob/5577e915c2758ed57ffe88266e8d77ec8a97edf5/release-kit/manifest.json) | S / S / N / N | `PLAY_STORE_LISTING.md` | Acquisti, Ads/consenso, lookup e FGS; salute della batteria ≠ salute umana | NON_VERIFICATO_IN_CONSOLE |
| 17 | Notes Ecosistema | [`0e201bd`](https://github.com/riccardopinato/Notes-Ecosistema/blob/0e201bd7ddbd36bfd13af9f23734dff5d2046370/release-kit/manifest.json) | N / N / S / S | `release-kit/PLAY_LISTING_DRAFT.md` | Continuità dati/OAuth e cancellazione account se applicabile | NON_VERIFICATO_IN_CONSOLE |
| 18 | CashMate AI | [`af32524`](https://github.com/riccardopinato/CashMateAI/blob/af32524df48e7ed5c95438dd913f92259f1cd35b/release-kit/manifest.json) | N / N / S / S | `release-kit/PLAY_LISTING_DRAFT.md` | Migrazione/sicurezza dati e funzioni finanziarie | NON_VERIFICATO_IN_CONSOLE |
| 19 | TrailPath | [`c61a8c1`](https://github.com/riccardopinato/TrailPath/blob/c61a8c186aef927d708b69a8bb693dd73c5bbb28/release-kit/manifest.json) | N / N / N / N | `docs/PLAY_LISTING_DRAFT.md` | Localizzazione, routing e dichiarazione servizio in background | NON_VERIFICATO_IN_CONSOLE |
| 20 | Wonderlog | [`9b1286c`](https://github.com/riccardopinato/Wonderlog/blob/9b1286c8c85ada6c1ae750637d6dbd5379a249ec/release-kit/manifest.json) | N / S / S / S | `release-kit/PLAY_LISTING_DRAFT.md` | Migrazioni, sync, posizione e cancellazione account se applicabile | NON_VERIFICATO_IN_CONSOLE |
| 21 | GenitoriAI | [`40dbd1e`](https://github.com/riccardopinato/ParentsAI/blob/40dbd1e5892605aeba95570d2d8b83603d526f9e/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Pubblico effettivo, dati dei minori e flussi AI | NON_VERIFICATO_IN_CONSOLE |
| 22 | Cooking Anime | [`7982d35`](https://github.com/riccardopinato/CookingAnime/blob/7982d3567c903c24e3ca7b9f1bb181509ef9a016/release-kit/manifest.json) | N / N / N / N | `docs/PLAY_LISTING_DRAFT.md` | HOLD commerciale #107; diritti editoriali e dati Ads/Billing solo su candidato | NON_VERIFICATO_IN_CONSOLE |
| 23 | Art Drift | [`2198121`](https://github.com/riccardopinato/ArtDrift-Infinite-Art-Gallery/blob/2198121260ce865faf90b22e35e80a79cdf62a3b/release-kit/manifest.json) | N / N / N / N | `docs/PLAY_LISTING_DRAFT.md` | NO-GO #31; diritti immagini e memoria bitmap | NON_VERIFICATO_IN_CONSOLE |
| 24 | World Days | [`6453359`](https://github.com/riccardopinato/World-Days/blob/64533595796c865b3bfe065d332ed6787dc6af87/release-kit/manifest.json) | S / S / N / N | `docs/PLAY_STORE_LISTING_DRAFT_2026-11-03.md` | OWNER_RELEASE_HOLD; fonti e gate editoriali, Ads/IAP da confermare per variante | NON_VERIFICATO_IN_CONSOLE |
| 25 | Phone Guard | [`83c8cc2`](https://github.com/riccardopinato/Phone-Guard/blob/83c8cc21a2f1e79cd62b4e8ee3ba76987da094ba/release-kit/manifest.json) | N / N / N / N | `release-kit/PLAY_LISTING_DRAFT.md` | Differita; lifecycle, permessi/FGS e consumo | NON_VERIFICATO_IN_CONSOLE |

Non copiare le risposte storiche: un manifest di main non sostituisce
l’inventario della variante release. Gli HOLD esistenti non vengono rimossi.

### B.2 Prima ondata — bozze amministrative per app

Queste cinque schede preparano le differenze da portare alla Console. Per tutte:
informativa pubblica e in-app, contatti, App access, audience, IARC, Financial e
Health, Data safety, dichiarazioni di permesso, asset e paesi restano da
confermare sul candidato. Non inferire «nessuna raccolta» dal solo manifest o
«nessun account» dalla sola possibilità di avviare l'app offline.
Usare il percorso listing dichiarato nella fonte della riga, senza duplicare
la scheda Store in Core. Se manca un percorso dichiarato, chiedere evidenza:
non significa che il materiale sia inesistente.

| App | Bozza specifica, non da inviare | Prova minima prima di confermare |
|---|---|---|
| Rotate 180° | Separare eventuale app a pagamento dagli IAP; chiarire orientamento/servizio persistente, eventuali notifiche e relativi permessi. | Stesso package e percorso Play App Signing/upload key verificati, prova di orientamento e permessi, conferma titolo/prezzo/paesi. Un APK storico non certifica l'AAB. |
| Tabletop Motion Alarm | Descrivere sensori e allarme locale, senza promettere copertura o affidabilità di antifurto; esaminare notifiche, eventuale servizio in primo piano e comportamento a schermo spento. | Verificare inventario variante, sensori e notifiche su dispositivo. Tenere separati certificato INTERNAL, upload key e Play App Signing. |
| PDF Unifier | Distinguere accesso al file scelto nel selettore SAF da trasferimenti di documenti; inventariare SDK pubblicitari/consenso della variante effettiva. | Evidenze su selezione/annullamento, file non leggibile, PDF grandi, esportazione e log; manifest bundle, dipendenze runtime e configurazione annunci per la dichiarazione. |
| GalleryDrift | Distinguere pieno accesso e selezione parziale, analisi sul dispositivo e SDK, e cestino gestito tramite MediaStore. Non dichiarare idoneità Play del permesso né assenza di telemetria ML Kit senza prova. | Manifest AAB e inventario SDK, prova accesso negato/parziale/revocato e conferma cestino; decisione sulla necessità dell'accesso ampio. NO-GO invariato. |
| FrameLab | Descrivere catalogo, note e raccolte offline; non promettere che i dati non lascino mai il dispositivo. Verificare backup/trasferimento Android e titolarità immagini, fonti e testi. | Target 36 verificato sul candidato QA documentato nel [run #50059676631](https://github.com/riccardopinato/FrameLab-Google-AI-Studio/actions/runs/50059676631); non è un AAB commerciale. Provare cloud restore e trasferimento separatamente, acquisire schermate reali e approvare i diritti. |

### B.3 Una raccolta di evidenze, nessun nuovo gate

Registrare nel fascicolo AppLab/Release Kit già esistente, **per variante e SHA
immutabile**, repo e commit/tree, workflow/run/job, ID e scadenza artefatto,
sha256 dell'AAB, package, versionCode/versionName, min/targetSdk, tipo di firma
con fingerprint pubblico atteso/osservato. Distinguere debug, INTERNAL, upload
key e certificato Play App Signing; non registrare chiavi o credenziali.

1. Riutilizzare `release-kit/v1/audit_android_surface.py` sul candidato esatto:
   usare il percorso AAB con bundletool e riesaminare moduli feature, SDK e
   comportamento runtime. Non dedurre Data safety dalla lista permessi.
2. Registrare ZIP/ELF 16 KB sul binario reale e su tutte le ABI native
   distribuite usando il preflight Android/AppLab del progetto. Se manca
   artefatto o receipt esatta, lasciare `NOT_VERIFIED`.
3. Riutilizzare `release-kit/v1/product-quality-2027/inspect_artifact.py`
   per hash e DEX locale; prove di shrinking/obfuscation/R8 e dati Play Vitals
   sono separati. La stima ZIP non è un esito Play Console.
4. Riutilizzare Store Readiness 100 e Release Kit 14 gate senza promuovere
   stati per effetto di questa matrice. Dot prepara le bozze; solo il titolare
   conferma decisioni, prove esterne e invii.

### B.4 Unico passaggio proprietario (privato, non in GitHub)

- **Una volta per l'account:** verificare tipo/data apertura, stato identità,
  trader e recapiti pubblici, supporto/privacy, pagamenti e paesi. Non copiare
  documenti, credenziali, indirizzi privati o informazioni fiscali nel repo.
  Riutilizzare l'intake storico senza sostituire i valori `null` con ipotesi.
- **Una volta per il primo candidato:** confermare package, presenza della
  scheda in Console, firma Play e fingerprint upload (solo dati pubblici),
  eventuale app a pagamento e paesi. Approvare il testo specifico, gli asset e
  le risposte App content dopo la prova sul candidato.
- **Poi track per singola app:** se applicabile all'account, test chiuso con
  almeno 12 tester opt-in per 14 giorni continui. Una lista può essere riusata
  senza trasferire opt-in o esiti tra app. Fonte:
  [Google Play: test per account personali](https://support.google.com/googleplay/android-developer/answer/14151465).
  Il modulo Data safety ha un'esenzione per app esclusivamente nel track
  interno, non per test chiusi: [Google Play: Data safety](https://support.google.com/googleplay/android-developer/answer/10787469).
  Nessuna attivazione, pubblicazione, deploy, nuova firma o rimozione HOLD.

### B.5 — Risposte precompilabili e registro dei blocchi, fase 2

**S = dichiarazione sorgente; A = osservato nell’artefatto indicato;
B = bozza da validare sul candidato; O = decisione/prova del proprietario.**
Le risposte sotto non sono state inserite nella Console. La fonte per-app
rimane il fascicolo release esistente; questa vista raccoglie soltanto i delta
e il responsabile del prossimo blocco, senza duplicare inventari o controlli.

| App | Annunci / accesso revisore | Data Safety / permessi: risposta in bozza o fatto | Prossima prova che sblocca il campo |
|---|---|---|---|
| Rotate 180° | S: nessun Ads/IAP/account nel manifest citato. B: accesso senza account; prezzo app non è IAP. | B: separare notifiche/servizio persistente dal trattamento dei dati; niente dichiarazione «nessuna raccolta» senza verifica variante. | O: verificare firma Play, modello a pagamento/paesi; confermare testo e dichiarazione del servizio sul candidato. |
| Tabletop Motion Alarm | S: nessun Ads/IAP/account nel manifest citato. B: istruzioni al revisore senza account con sensori disponibili. | B: sensori e allarme locale; distinguere elaborazione locale da raccolta, notifiche e comportamento a schermo bloccato. | Collaudo fisico falsi allarmi/consumi; O: verificare firma Play separata da INTERNAL e dare assenso alle dichiarazioni. |
| PDF Unifier | A/S: AAB QA con Google Mobile Ads; sorgente usa identificativi di test e inizializza/carica annunci. B: accesso senza account; UMP non dimostrato. | A: Android backup abilitato sull'AAB QA; regole e restore da verificare. B: documenti SAF/OCR e condivisione avviata dall’utente distinti dal traffico SDK. | Chiudere privacy HTTPS + in-app, UMP/SDK e backup; bozza [P0 nel Legal Portal](../../legal-portal/README.md), non pubblicata. |
| GalleryDrift | S: nessun Ads/IAP/account nel manifest citato. B: il revisore deve poter usare album con accesso parziale o negato. | B: distinguere accesso a foto, analisi locale e metriche SDK, inclusi ML Kit e trasporto dati; niente claim su funzioni tenute in HOLD. | Prova su accesso parziale/revocato e inventario runtime; O: validare permessi e due certificati Play distinti. |
| FrameLab | S: nessun Ads/IAP/account nel manifest citato. B: percorso offline Esplora/Dettaglio/Archivio, senza credenziali. | A: manifest QA senza policy esplicita di backup. B: nota, raccolta e preferito offline non dimostrano esclusione da backup/trasferimento Android. | Provare restore e trasferimento; O: approvare licenze, screenshot reali e firma del candidato commerciale. |

**Campi ancora O per tutte:** pubblico effettivo e questionario IARC; Financial e
Health da compilare anche se la risposta finale è «nessuna funzionalità»;
cancellazione account solo dopo verifica che l’app consenta o meno la creazione
di un account; contatto pubblico, link privacy HTTPS, store listing, diritti,
firma/Play, e conferma delle effettive dichiarazioni Ads e Data Safety. Il
vecchio URL di PDF Unifier risultava HTTP 404 nel controllo precedente: il render
locale non lo sostituisce e non può essere inserito in Console.

**Delta documentale — 24/12/2026:** il [Legal Portal in staging](../../legal-portal/README.md)
copre tutte le cinque candidate (nove schede interne totali). Le tre nuove
schede rimandano a:
- [Tabletop Motion Alarm — bozza privacy, main 1098da8](https://github.com/riccardopinato/Tabletop-Motion-Alarm/blob/1098da8867a6f07a0a9afcda48c9e71b0adb78e8/release-kit/PRIVACY_POLICY_DRAFT.md)
- [FrameLab — inventario dati, main 081ac96](https://github.com/riccardopinato/FrameLab-Google-AI-Studio/blob/081ac96f6b2a06888c7a5022e4174f940970e133/release-kit/DATA_SAFETY_SOURCE_MATRIX.md)
- [Gallery Drift — comportamento documentato, main d470076](https://github.com/riccardopinato/GalleryDrift/blob/d4700765af336ec5673f00737f8777cba064a104/README.md)

La matrice storica dei 25 manifest resta distinta dal delta di contenuto. Tutti
i campi legali e gli URL delle bozze rimangono null; nessun PASS, dichiarazione
Play, certificazione, modifica del prodotto o pubblicazione deriva dall'anteprima.

**Controllo policy (17/12/2026):** confermate la data trader
[1 febbraio 2027](https://support.google.com/googleplay/android-developer/answer/17594752)
e la data Product Requirements memoria/DEX
[15 febbraio 2027](https://support.google.com/googleplay/android-developer/answer/19029379).
Per nuove app/aggiornamenti smartphone è in vigore il
[target 36 dal 31 agosto 2026](https://support.google.com/googleplay/android-developer/answer/11926878);
verificare le eccezioni form factor sul candidato e non ipotizzare un termine
API 37. Nessun aggiornamento necessario alle soglie o date canoniche.

## C. Pratiche da preparare per OGNI singola scheda Google Play

| Pratica in Play Console | Materiale preparabile qui | Non segnare completata finché |
|---|---|---|
| **Informativa privacy** | Base comune + capitoli specifici su dati, SDK, durata, cancellazione e contatti | URL HTTPS accessibile, testo approvato, coerente con app e SDK |
| **Sicurezza dei dati (Data safety)** | Inventario delle categorie di dati e delle comunicazioni SDK già documentate; domande precompilate ma senza risposte inventate | Risposte verificabili per la versione distribuita e inviate in Console |
| **Pubblicità** | Presenza dichiarata sopra; possibili UMP/AdMob | Confermata la dichiarazione Ads nella scheda della singola app |
| **Accesso all'app per revisione** | Testo istruzioni per funzionalità riservate, login o uso senza account | Credenziali demo o procedura reale fornita (senza esporre password nel repo) |
| **Pubblico destinatario e contenuti** | Bozza fascia d'età e verifica eventuale policy Famiglie | Risposte specifiche approvate per app |
| **Classificazione IARC** | Registro delle caratteristiche del contenuto e presenza annunci | Questionario compilato in Console e rating assegnato |
| **Dichiarazione funzioni finanziarie** | Modulo di valutazione: anche per app prive di funzioni finanziarie | È stata inviata la risposta corretta per ciascuna app |
| **Dichiarazione app salute** | Modulo di valutazione: anche per app prive di funzioni di salute umana | È stata inviata la risposta corretta per ciascuna app |
| **Cancellazione account e dati** | Decisione documentata sulle funzionalità di account e relativa pagina web, solo se applicabile | Meccanismo e URL conformi, verificati e dichiarati (TasteAI in revisione) |
| **Permessi soggetti a policy** | Testo tecnico/giustificazione già presente nei repository; no modifica permessi | Dichiarazione e approvazione Google quando richiesta |
| **Scheda dello Store** | Titolo, descrizione, categoria, lingue, indirizzi contatto, link, copyright e diritti asset | Testi/asset definitivi approvati e presenti in Console |
| **Modello commerciale** | Prezzo iniziale, annunci, IAP, eventuale paese e profilo pagamenti | Proprietario conferma merchant/pagamenti e scelte di prezzo/paesi |
| **Dichiarazioni speciali / regionali** | Checklist aggiornata con requisiti che si attivano per feature, area o età | Il titolare ha esaminato la sezione App content della specifica app |

**Tutte le righe della colonna Play Console restano `NON_VERIFICATO_IN_CONSOLE`.** Un modello compilabile non costituisce una certificazione ufficiale.

## D. Cosa escludere da questo lavoro

Nessun intervento su telefono fisico, APK/AAB, build, certificati, manifest Android, permessi, runtime, privacy UI nell'app, Firebase/Google Cloud OAuth, servizio pubblicitario, gateway pagamenti, Play uploading, test tester o rilascio. Il perimetro resta esclusivamente **documentale/amministrativo**.

## E. Unica raccolta decisionale per sbloccare le pratiche comuni

La raccolta deve avvenire sul canale privato e gestito dal titolare, **non qui nei file GitHub**:

1. Conferma del tipo di account Play e delle verifiche identità/recapiti.
2. Decisione legale trader/non-trader con esame dei ricavi attesi (ads, app a pagamento e IAP).
3. Recapito pubblico di supporto/privacy e dati dell'editore da usare nelle informative.
4. Conferma di profilo pagamenti e aspetti fiscali relativi alla monetizzazione.
5. Convalida dei testi privacy prima della pubblicazione su URL pubblici; selezione dei mercati.

Dopo quei dati, il modello centrale potrà essere riempito una volta e propagato alle **bozze** per-app senza rifare la ricerca amministrativa. La scelta delle risposte Data Safety e l'invio a Play Console **non** devono mai essere automatizzati sulla sola base del template.

## Fonti Google Play — controllo effettuato il 04/12/2026

- App content: https://support.google.com/googleplay/android-developer/answer/9859455
- Account verification: https://support.google.com/googleplay/android-developer/answer/13628312
- Trader EEA/UK (scadenza 01/02/2027): https://support.google.com/googleplay/android-developer/answer/17594752
- Privacy policy: https://support.google.com/googleplay/android-developer/answer/18265346
- Data safety & SDK: https://support.google.com/googleplay/android-developer/answer/10787469
- IARC rating: https://support.google.com/googleplay/android-developer/answer/9898843
- Target audience: https://support.google.com/googleplay/android-developer/answer/9867159
- Financial features declaration (anche nessuna funzione): https://support.google.com/googleplay/android-developer/answer/13849271
- Health declaration (anche nessuna funzione): https://support.google.com/googleplay/android-developer/answer/14738291
- Account deletion: https://support.google.com/googleplay/android-developer/answer/13327111
- Paid apps/IAP profile payments: https://support.google.com/googleplay/android-developer/answer/3092739/link-a-google-play-developer-account-to-your-payments-profile
- Conditional 12/14 closed test: https://support.google.com/googleplay/android-developer/answer/14151465

**Esito:** struttura condivisa pronta per compilazione/approvazione; **ZERO dichiarazioni Play Console inviate** e **ZERO stati legali certificati**.
