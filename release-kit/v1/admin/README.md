# App Factory — Play Console Admin Desk v1

**Stato: PREPARATO / NON DEPOSITATO.** Dossier amministrativo comune per il portafoglio di app Android. Si prepara qui **solo documentazione**; NON si modifica il codice delle app, NON si eseguono test su telefoni/APK, NON si apre una release, NON si inviano dichiarazioni alla Console e NON si attiva alcun servizio a pagamento.

Factory baseline di questa preparazione: `2be1278f5b7b2f8abc1d791d26f7469525527ed3` (CURRENT Master v27, Golden Index v31). Le disposizioni Google sono state ricontrollate il **4 dicembre 2026**; ricontrollarle prima di ogni invio futuro.

## Scopo: compilare una volta i dati comuni, per-app solo le differenze

1. **Dossier unico dell'editore** — `ACCOUNT_OWNER_INTAKE.template.json`: tipo account Play, denominazione e contatti pubblici, dati di identità già verificati, profilo per pagamenti, eventuale posizione fiscale e status trader/non-trader, supporto, paesi di vendita. NON inserire nel repository nome legale privato, telefono, indirizzo, documenti d'identità, IBAN, chiavi o credenziali. Il template rimane con valori `null` finché l'utente non conferma su canale appropriato.
2. **Scheda per ciascuna app** — `PLAY_CONSOLE_ADMIN_MATRIX_2026-12-04.md`: privacy policy, accesso/revisore, annunci, pubblico e contenuti, IARC, sicurezza dei dati, cancellazione account se pertinente, dichiarazioni salute/finanza, permessi soggetti a policy, scheda Store/contatti e release metadata. Riutilizzare i dati comuni, **non** riciclare risposte per una seconda app se differiscono comportamenti o SDK.
3. **Portale privacy esistente** — `release-kit/legal-portal/` resta `STAGING_ONLY`, con nove bozze `DRAFT_NOT_PUBLISHABLE`; non creare un secondo portale, non inventare URL, non pubblicare policy incomplete o sovrascrivere una privacy policy già in produzione.
4. **Manifest per-app esistente** — `release-kit/manifest.json` in ciascuna app resta il riferimento dello stato delle dichiarazioni. Non alterarne i PASS/NOT_VERIFIED senza prove. La scheda centrale fotografa ciò che è documentato e segnala i vuoti.
5. **Handoff Play Console** — l'utente titolare deve effettuare/approvare personalmente identità, trader, pagamenti, dati fiscali, dichiarazioni ufficiali, copyright, eventuali verifiche, consensi e submission. Registrare solo l'esito documentato, non screenshot con dati personali nel repo.

## Estensione del 17/12/2026 — 25 app

La [matrice amministrativa esistente](PLAY_CONSOLE_ADMIN_MATRIX_2026-12-04.md)
contiene ora le 25 righe operative, le cinque bozze differenziali della prima
ondata, il percorso unico di evidenza per variante e il passaggio proprietario.
I cinque dossier del 04/12 restano storici. Il Legal Portal include anche la
bozza PDF Unifier in staging. L'estensione documentale del 24/12/2026 aggiunge le tre schede interne di Tabletop Motion Alarm, Gallery Drift e FrameLab: tutte le cinque candidate della prima ondata sono ora rappresentate, senza URL pubblico o invio in Console.

## Dossier precompilati del 04/12/2026 — SOLO burocrazia

- [Schede App content delle cinque app](PLAY_APP_CONTENT_PREFILL_2026-12-04.md): bozze di dichiarazione Annunci, Accesso, Pubblico/IARC, Financial/Health, Data safety, account deletion, con snapshot SHA e risposte **esplicitamente non inviate**. Send to PC in sola lettura.
- [Sportello fornitori per Data safety](DATA_SAFETY_PROVIDER_DESK_2026-12-04.md): questionario riutilizzabile per Ads/UMP, Billing, RevenueCat, Google Sign-In/Drive e lookup; **0/5 risposte certificate in Play Console**.
- [TasteAI Store IT — bozza](TASTEAI_STORE_IT_DRAFT.md): titolo, descrizione breve e lunga entro i limiti Play, fondate sulle funzionalità documentate, da approvare prima di copiarle.

**Nessun test telefonico o build, nessuna modifica alle app, nessun accesso alla Play Console, nessuna policy pubblicata.** Google richiede anche conferma **per ciascuna app** dello stato di professionista quando l'account dichiara tale stato. Lo status e le eventuali informazioni di contatto pubblico restano decisioni dell'editore.

## Ordine burocratico suggerito (indipendente dai test sui dispositivi)

| Momento | Preparabile centralmente | Conferma esterna richiesta |
|---|---|---|
| A. Account | Dati comuni, recapito supporto, privacy contact, checklist identità/trader, profilo pagamenti | Stato verificato nella Console; valutazione giuridica/fiscale e status trader |
| B. Policy | Informative per app in bozza, inventario SDK e categorie di dati, tempi/contatto/cancellazione, pagine di supporto | Approvazione responsabile; URL HTTPS reali e controllati, verifica comportamento effettivo |
| C. Contenuto app | Tracciato delle risposte a Ads, App access, audience, IARC, Data safety, Health apps, Financial features, account deletion | Invio effettivo nelle singole schede App content |
| D. Store | Titolo, descrizione breve/lunga, categorie, email supporto, link privacy, elenco paesi e modello commerciale | Diritti su testi/asset, scelte di prezzo/paesi, conferma delle schede nella Console |
| E. Pagamenti | Elenco app a pagamento/IAP/abbonamenti, checklist profilo pagamenti e aspetti fiscali | Profilo merchant/pagamenti e impostazioni fiscali valide in Console |
| F. Consegna | Registro dello stato burocratico: BOZZA / DA CONFERMARE / CONFERMATO IN CONSOLE | Nessun `STORE READY` automatico: runtime/device/signing/release restano fuori ambito |

## Regole di verità

- `PREPARATO` indica una bozza nel repository, **non** una dichiarazione completata su Play Console.
- `DA_CONFERMARE` indica un dato personale o legale non verificato, **non** una risposta presunta.
- `NON_APPLICABILE` solo se la funzionalità è assente nella variante effettiva; non confondere assenza di backend proprietario con assenza di raccolta da parte di SDK.
- Per status `trader/non-trader`, un'app monetizzata può essere indizio di attività commerciale: **assenza di partita IVA non prova automaticamente non-trader**; la dichiarazione resta scelta del titolare informato.
- Qualunque collegamento alla verifica fisica, alla firma o all'AAB può rimanere `NOT_VERIFIED` senza bloccare la preparazione burocratica. Questo kit **non avvia** quei lavori.
- **Send to PC: esclusivamente audit/lettura e documentazione centrale.** Sviluppo, workflow e modifiche al suo repo sono gestiti in altra chat. La scheda centrale non prevale sulle sue evoluzioni.

## Requisiti verificati su Google Play — 4 dicembre 2026

- **Trader status EEA/UK**: Google chiede agli account sviluppatore attivi di dichiarare trader/non-trader entro **1 febbraio 2027**; lo status ha conseguenze su contatti pubblici e, se trader, termini di servizio e attestazione di conformità. Ricontrollare la scadenza in Console: https://support.google.com/googleplay/android-developer/answer/17594752
- **Identità e recapiti del developer:** verificare indirizzo email pubblicato, informazioni account e l'eventuale numero visibile secondo tipo/status: https://support.google.com/googleplay/android-developer/answer/13628312
- **App content:** privacy, annunci, accesso del revisore, età target, rating, dati, permessi e altre dichiarazioni vivono nella Console di ogni app: https://support.google.com/googleplay/android-developer/answer/9859455
- **Privacy policy:** obbligatoria nell'app e nella scheda Google Play; deve dichiarare contatto, accessi/trattamenti, destinatari, conservazione e cancellazione, coerentemente con i fatti: https://support.google.com/googleplay/android-developer/answer/18265346
- **Data safety:** inventario per app comprensivo di SDK terzi e casi particolari; non compilare in base al solo manifest: https://support.google.com/googleplay/android-developer/answer/10787469
- **Financial features declaration:** il modulo si completa anche se l'app non offre funzionalità finanziarie: https://support.google.com/googleplay/android-developer/answer/13849271
- **Health apps declaration:** il modulo si completa anche per app senza funzionalità di salute umana; attenzione a non confondere "battery health" con "salute umana": https://support.google.com/googleplay/android-developer/answer/14738291
- **Content ratings/IARC** per-app e **target audience** per-app: https://support.google.com/googleplay/android-developer/answer/9898843 ; https://support.google.com/googleplay/android-developer/answer/9867159
- **Account deletion**, quando l'app prevede la creazione di un account secondo le definizioni Google: https://support.google.com/googleplay/android-developer/answer/13327111
- **Merchant/pagamenti:** app a pagamento e acquisti in-app richiedono un profilo pagamenti configurato: https://support.google.com/googleplay/android-developer/answer/3092739/link-a-google-play-developer-account-to-your-payments-profile
- **Closed test 12/14:** è un requisito **condizionale**, per account personali creati dopo 13 novembre 2023; documentarlo come vincolo eventuale, non avviarlo in questo desk: https://support.google.com/googleplay/android-developer/answer/14151465

Questo è un flusso di preparazione, non consulenza fiscale/legale personalizzata né certificazione Google Play.
