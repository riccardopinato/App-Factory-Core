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
