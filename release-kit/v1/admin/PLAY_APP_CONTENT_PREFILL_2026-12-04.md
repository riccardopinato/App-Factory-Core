# Google Play — precompilazione burocratica delle 5 app (04/12/2026)

**Stato: BOZZA INTERNA / NON INVIATA A GOOGLE.** Questo dossier contiene risposte preliminari basate su `release-kit/manifest.json` e documenti del prodotto. **Non è un modulo Google Play completato**, non è un'opinione legale e non prova l'assenza di trasferimenti dati degli SDK. Non include APK, test su telefono, manifest edits, pubblicazione o login alla Play Console.

**Perimetro repository:** solo App-Factory-Core. **Send to PC è in sola lettura in questa chat**: il team/chat che la sviluppa mantiene il controllo del relativo repository. I suoi dati sono un'istantanea, non una conferma della scheda in produzione.

**Fonte Factory:** baseline `e46c52b2ed57df9b3a82fc47d9d9b4c1e3b58d81`, CURRENT Master v27 / Index v31. I commit delle app sono identificati qui sotto. **Stati possibili**: `DA_COPIARE_DOPO_CONFERMA` = opzione coerente con dichiarazione sorgente ma non approvata dall'owner; `DA_VALUTARE` = domanda aperta; `NON_VERIFICATO_CONSOLE` = nessuna prova di invio/approvazione.

## 1. Moduli / informazioni che ricorrono in ogni app

| Sezione | Dove prepararla | Cosa possiamo predisporre oggi | Quando diventa completa |
|---|---|---|---|
| Privacy policy | Play Console > Contenuti app > Norme sulla privacy; campo URL scheda | Testo distinto per app e contatto editore comune; portale `release-kit/legal-portal/` già in STAGING_ONLY | Policy approvata, URL HTTPS reale raggiungibile, collegamento coerente anche dentro l'app |
| Annunci pubblicitari | Contenuti app > Annunci | Booleana sorgente `ads` specifica per app (tabella seguente) | Publisher verifica variante effettiva e seleziona l'opzione reale in Console |
| Accesso per il revisore | Contenuti app > Accesso all'app | Nota su modalità ospite/login e su schermate premium, senza password | Google può accedere alle funzionalità richieste; eventuali istruzioni sicure approvate |
| Pubblico/età | Contenuti app > Gruppo target | Campi e valutazione del prodotto | Target per app deciso da editore; mai dedurre automaticamente che sia per bambini |
| Classificazione contenuti IARC | Contenuti app > Classificazione contenuti | Inventario delle caratteristiche e Ads come indizio | Questionario compilato in modo specifico, rating effettivo assegnato |
| Financial features declaration | Contenuti app > Funzionalità finanziarie | Check che distingue *vendere un'app* da *offrire un servizio finanziario* | Dichiarazione completata anche quando NON offre funzionalità finanziarie |
| Health apps declaration | Contenuti app > App per la salute | Verifica del prodotto secondo le categorie Google | Dichiarazione completata anche quando NON offre funzionalità di salute |
| Data safety + cancellazione dati | Contenuti app > Sicurezza dei dati | Inventario app/SDK, località vs trasmissione, eventuale account/dati remoti | Risposte controllate per distribuzione reale e inviate; no precompilazione falsa di 'non raccoglie dati' |
| Permessi speciali / FGS | Contenuti app e dichiarazioni richieste dalla Console | Solo indice dei casi da dichiarare/giustificare, senza intervenire sul permesso | Completamento e approvazione Google quando pertinente |
| Scheda Store | Scheda principale dello Store | Titolo, short/full copy, contatti, privacy URL, mercati/lingue | Copia approvata, contatto email valido, asset e diritti confermati, scheda salvata |
| Monetizzazione | Prezzi e distribuzione / Prodotti | Classificazione paid-upfront, annunci, acquisti e dipendenze merchant | Profilo pagamenti, decisione commerciale ed eventuali prodotti configurati |

**Limiti generali campi Store verificati:** nome massimo **30** caratteri, descrizione breve **80**, descrizione completa **4000**. Fonte: https://support.google.com/googleplay/android-developer/answer/9859152.

**Precisazione importante:** la dichiarazione di *professionista/non professionista* è **a livello account** e, se si sceglie 'professionista', Google richiede anche la conferma sulle singole app. Scadenza generale account attivi: **01/02/2027**, fonte https://support.google.com/googleplay/android-developer/answer/17594752. L'assenza di partita IVA da sola non risponde al quesito; questo dossier non sceglie lo status.

## 2. Snapshot per-app delle sole informazioni riutilizzabili

| App / commit GitHub | Annunci (dal manifest) | In-app purchases (dal manifest) | Account (dal manifest) | Privacy URL nel manifest | Documentazione Store esistente |
|---|---|---|---|---|---|
| **Rotate 180°** — `7de721f33b3013d19c48d20ee719988f232a90c8` | `false` | `false` | `false` | `https://rotate180-privacy.vercel.app/` (non verificato HTTP) | `store/listings/it-IT.md` |
| **Send to PC** — `eeab25b52dfe963938d02df6b424c22f77738c46` | `true` | `false` | `false` | `null` (non significa nessuna pagina altrove) | `store/PLAY_LISTING.md` |
| **Battery Guard** — `86666e9678ecd2765283d263f05b0190b3b9afb1` | `true` | `true` | `false` | `null` | `PLAY_STORE_LISTING.md` |
| **Android Omni Cleaner** — `59bbe00dd50e03b589b3826d545c1cd5fb3d5aae` | `true` | `true` | `false` | `null` | `PLAY_STORE_LISTING_DRAFT.md` |
| **TasteAI** — `3f9cd5d7abfe477f828396ae1dd99c4450b31923` | `false` | `true` | `true` | `null` | `null`, bozza in [TasteAI Store IT](TASTEAI_STORE_IT_DRAFT.md) |

**Nessuna casella è dichiarata salvata o approvata su Play Console.** Questi valori sono **dichiarazioni prodotto** e possono differire dalla variante distribuita o da modifiche successive. Le 5 schede restano `NON_VERIFICATO_CONSOLE` per tutti i campi.

## 3. Tracce istruttorie pronte per ciascuna app (non incollare senza verifica)

### Rotate 180° — `com.flipcharge.app`

- **Annunci:** proposta per questionario: **NO** (sorgente `ads=false` e modello app a pagamento senza pubblicità). Confermare che la release effettiva non integri annunci.
- **Account:** `accounts=false`. Bozza di nota per l'accesso del revisore: «L'utilizzo dell'app non richiede la creazione di un account; le funzionalità di rotazione sono legate alle autorizzazioni Android pertinenti.» Il percorso nel reviewer environment resta da confermare.
- **Acquisti:** `in_app_purchases=false`; **app a pagamento upfront** riportata nel README, da confermare come configurazione commerciale in Store. L'assenza di IAP non equivale a prezzo gratuito.
- **Salute umana/finanza:** ricerca documentale suggerisce nessuna funzione specifica; il questionario di entrambe le categorie va comunque confermato ed inviato. IARC e target **DA_VALUTARE**.
- **Privacy:** link nel manifest già specificato ma non trattarlo come convalidato; la bozza centrale contiene indicazioni su Usage Access, elenco app, overlay, impostazioni, eventuale backup Android.

### Send to PC — `com.riccardopinato.inviaalpc` — **SOLO LETTURA**

- **Annunci:** proposta: **SÌ** dal manifest (`ads=true`); verificare sulla release corrente nel progetto che sviluppa Send to PC. No modifica in questo filone.
- **Account:** `accounts=false`; collegamento LAN fra telefono e PC non equivale alla creazione di un account Google.
- **Acquisti:** `in_app_purchases=false`; non dedurre l'assenza di un futuro prodotto a pagamento.
- **Privacy:** URL `null` nel manifest; la precedente infrastruttura Pages privacy documentata è una pista di riconciliazione del progetto proprietario, **non** prova di pubblicazione/attualità.
- **Salute, finanza, IARC, pubblico, accesso revisore e Data safety:** `DA_VALUTARE` nella chat proprietaria; questo dossier NON aggiorna app, workflow o listing.

### Battery Guard — `com.riccardopinato.batteryguard`

- **Annunci:** proposta **SÌ** (`ads=true`, Free AdMob/UMP). **Acquisti in-app:** `true`, Premium lifetime previsto; non confondere un prodotto previsto con SKU attivo in Console.
- **Account:** `false`; la conferma di proprietà dell'acquisto Play non crea automaticamente un account applicativo.
- **Health apps:** il nome *Battery Health* descrive lo stato della batteria del **dispositivo** e non, di per sé, la salute di una persona. `DA_VALUTARE` per selezionare «Non fornisce funzioni relative alla salute» **solo se** la release non offre salute umana/fitness/diete/dati sanitari.
- **Finanza:** semplice acquisto dell'app/upgrade è diverso da fornire servizi finanziari; valutare le reali funzioni per dichiarare «Nessuna funzionalità finanziaria».
- **Privacy:** Ads/UMP/Play Billing e una ricerca opzionale online delle specifiche del modello (fonte `DATA_SAFETY.md`); la policy non deve affermare «totalmente offline» o «nessun dato raccolto» senza verifiche.
- **Store/altro:** `PLAY_STORE_LISTING.md`, politica di prezzo e paesi in attesa di conferma; classificazione IARC/età, FGS e Data safety `NON_VERIFICATO_CONSOLE`.

### Android Omni Cleaner — `com.riccardopinato.omnicleaner`

- **Annunci:** proposta **SÌ**, `ads=true`. **IAP:** `true` per Premium. **Account:** `false` nei manifest adottati.
- **Accesso revisore:** funzioni di pulizia standard e Deep Cleaning richiedono esperienze diverse; predisporre un testo sui percorsi non automatici e sull'accesso volontario ai file solo dopo aver verificato le schermate effettive.
- **Permessi soggetti a policy:** `MANAGE_EXTERNAL_STORAGE` richiesto per Deep Cleaning (giustificazione presente in `STORAGE_PERMISSION_POLICY.md`); documentare la procedura di revisione/approvazione Play senza auto-inviare. Distinguere gallery/media tramite MediaStore/SAF.
- **Privacy:** includere la particolarità di Safe Trash — copie locali reversibili in storage condiviso che possono sopravvivere alla disinstallazione — e Ads/UMP/Billing; non dichiarare cancellazione automatica universale.
- **Health/finanza:** `DA_VALUTARE` per assenza di funzioni umane/finanziarie; il Play Billing Premium non è automaticamente una funzionalità finanziaria. IARC, target, FGS, media access e Data safety `NON_VERIFICATO_CONSOLE`.

### TasteAI — `com.riccardopinato.tasteai`

- **Annunci:** proposta **NO** (`ads=false`); **IAP:** `true` con TasteAI Plus/RevenueCat *quando configurato*. **Account:** `true` nel manifest; Google Sign-In è opzionale per backup privato `drive.appdata`, guest funziona offline.
- **Accesso revisore:** bozza istruzioni: «Le ricette, la ricerca e i preferiti principali sono accessibili senza account. Il collegamento Google/backup e le funzioni Plus sono opzionali e dipendono dalla configurazione della release.» **Non** attribuire al revisore credenziali demo o entitlement inesistenti.
- **Account deletion — ALTA PRIORITÀ:** secondo Google, se l'utente può **creare un account applicativo** nell'app, anche mediante flussi SSO, sono richiesti un percorso in-app e un link web per richiederne la cancellazione con i dati associati. **Un semplice OAuth per accedere direttamente ai dati Google Drive non dimostra da solo** come sia modellato l'«app account». Il team deve classificare il flusso reale; link oggi `null`. Non inventare un URL.
- **Health apps — NOTA SPECIFICA:** Google include **Nutrition and Weight Management** per il monitoraggio dell'alimentazione e per la pianificazione dei pasti/diete. Il catalogo TasteAI è un ricettario con ricerca e funzione anti-spreco, non evidenza sufficiente di diario nutrizionale o dieta. **Decisione: `DA_VALUTARE`**, non preselezionare automaticamente «nessuna funzione salute» prima di leggere la descrizione commerciale finale.
- **Finanza:** IAP/RevenueCat non equivalgono di per sé a servizi finanziari; compilare comunque la relativa dichiarazione. Privacy, backup, eventuale cancellazione remota e Data safety `NON_VERIFICATO_CONSOLE`.
- **Store listing:** il manifest indica `null`. Qui è disponibile una bozza **IT** non pubblicata: [TasteAI Store](TASTEAI_STORE_IT_DRAFT.md).

## 4. Decisioni lasciate intenzionalmente aperte

1. **Publisher account:** conferma verifiche identità/recapiti e stato professionista/non professionista, e (se professionista) conferma nelle app.
2. **Modello commerciale:** profilo merchant, prezzi, paesi, testi commerciali, diritti/asset e eventuale esperienza pubblicitaria.
3. **Per-app App content:** audience, IARC, dati e SDK, dichiarazioni Financial/Health, app access, policy permessi/FGS.
4. **TasteAI:** decidere account deletion e classificazione Nutrition; approvare scheda Store non ancora presente nell'app.
5. **Policy HTTPS:** non pubblicare `STAGING_ONLY`, non riutilizzare indirizzi fittizi e non dichiarare che una privacy policy sia online senza accessibilità e approvazione.

**Separazione dei gate:** il lavoro burocratico qui può avanzare senza test di smartphone o firma; quello che non è verificabile documentalmente resta aperto. Nessuna voce `DA_VALUTARE` può essere convertita in "No" solo perché non abbiamo prove.

## Fonti Google Play verificate il 04/12/2026

- App content (privacy, ads, accesso, rating): https://support.google.com/googleplay/android-developer/answer/9859455
- Status professionista/non professionista: https://support.google.com/googleplay/android-developer/answer/17594752
- Store listing e limiti caratteri: https://support.google.com/googleplay/android-developer/answer/9859152
- Health Apps (incl. Nutrition and Weight Management): https://support.google.com/googleplay/android-developer/answer/14738291
- Financial features: https://support.google.com/googleplay/android-developer/answer/13849271
- Account deletion (SSO / in-app / link web): https://support.google.com/googleplay/android-developer/answer/13327111
- Data safety incl. terze parti: https://support.google.com/googleplay/android-developer/answer/10787469
- Requisiti privacy link in app e Store: https://support.google.com/googleplay/android-developer/answer/18265346
- Test 12 tester/14 giorni **solo per account personali creati dopo 13/11/2023**, fuori da questo filone amministrativo: https://support.google.com/googleplay/android-developer/answer/14151465

**Tutte le risposte ufficiali restano `NON_VERIFICATO_CONSOLE`.**
