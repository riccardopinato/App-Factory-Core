# Data Safety — sportello documentale per SDK e fornitori (04/12/2026)

**STATO: PREPARATO / TUTTE LE RISPOSTE PLAY RESTANO DA VERIFICARE.** Questo documento serve a preparare le risposte comuni sui fornitori e a non dimenticare dati trasmessi dagli SDK. Non esegue app, non usa telefono, non legge traffico, non modifica dipendenze/manifest e non compila Google Play Console. App Factory Core `e46c52b2ed57df9b3a82fc47d9d9b4c1e3b58d81`.

## Regola del modulo Google

La domanda su dati `raccolti` e `condivisi` si riferisce anche a codice, librerie e SDK di terzi che **trasmettono dati fuori dal dispositivo**. I dati elaborati solo localmente non equivalgono automaticamente a 'raccolta'; le categorie di SDK richiedono comunque riconciliazione. La responsabilità delle risposte è dell'editore. Non inferire da assenza di server proprietario: 'non raccoglie dati'. Fonte Google: https://support.google.com/googleplay/android-developer/answer/10787469.

## Inventario dei fornitori dichiarati nei dossier applicativi

| Fornitore / famiglia | App interessate in base ai documenti | Informazioni documentali utili | Fattori da confermare |
|---|---|---|---|
| **Google Mobile Ads / AdMob** | **Battery Guard**, **Android Omni Cleaner**, **Send to PC** | Google pubblica una guida specifica su identificatori e categorie di dati degli SDK Ads. Battery/Omni documentano anche UMP. | Versione SDK finale e varianti Free/Pro; modalità consenso, ad request effettive e configurazione del provider; risposte Play per identificatori, prestazioni/app activity, condivisione e finalità |
| **Google User Messaging Platform** | Battery Guard, Android Omni Cleaner, Send to PC (dove effettivamente incluso) | UMP gestisce la raccolta/aggiornamento delle preferenze di consenso e le privacy options; non va confuso con «l'assenza di annunci». | Effettiva configurazione di consenso nell'account AdMob, aree geografiche, stato delle scelte e SDK reale |
| **Google Play Billing** | Battery Guard, Android Omni Cleaner; TasteAI attraverso la propria integrazione premium/RevenueCat dove applicabile | Elaborazione acquisti/proprietà affidata al sistema Google Play; non richiede dichiarare dati finanziari come servizio bancario solo perché esistono IAP. | Quali dati l'app riceve/conserva/trasmette, metadati acquisti e finalità; prodotto, cancellazione e supporto dell'utente |
| **RevenueCat** | **TasteAI** (integrabile/configurabile nel progetto) | La guida RevenueCat per Google Play Data Safety identifica **Purchase history** come categoria da dichiarare quando il servizio è realmente usato, con ulteriori categorie condizionali all'uso di attributi/integrations. | La release usa davvero RevenueCat? Quali attributi user ID/email, advertising ID, integrazioni o terze parti sono attivati? Processo di cancellazione cliente/diritti dati |
| **Google Sign-In e Google Drive appData** | **TasteAI**, opzionali | Dossier TasteAI: catalogo e ricerca offline senza login; backup esplicitamente richiesto dall'utente nella cartella privata Drive e contenente preferiti, lingua, unità e timestamp. | Se la variante consente creazione di un app account, informativa consenso, gestione revoca/eliminazione backup, account deletion link se applicabile |
| **Lookup specifiche smartphone** | **Battery Guard**, opzionale e attivato dall'utente | `DATA_SAFETY.md` documenta query del codice modello Android a provider esterni; non è promessa di 'nessun trasferimento dati'. | Provider produttivo definitivo, termini/privacy, cosa appare nei log e categorie Data Safety |
| **Solo funzioni locali e possibili backup di sistema** | **Rotate 180°**; core delle altre app | Il documento di Rotate registra preferenze locali, elenco app/Usage Access e possibile backup Android. Non risultano Ads dichiarati. | Modalità backup e restore, eventuali SDK transitivi, classificazione corretta prima di affermare «nessun dato raccolto» |

**Send to PC resta SOLO LETTURA:** la verifica delle versioni SDK correnti e delle affermazioni pubbliche va eseguita nella chat che gestisce quell'app; qui non si edita il suo repository.

## Fonti ufficiali del fornitore (non sostituiscono evidenza della variante reale)

- Google Mobile Ads SDK (legacy), guida disclosure: https://developers.google.com/admob/android/privacy/play-data-disclosure
- Per **Next-Gen Ads**, guida separata, non confondere con legacy: https://developers.google.com/ad-manager/mobile-ads-sdk/android/next-gen/privacy/play-data-disclosure
- Google UMP Android: https://developers.google.com/admob/android/privacy
- Google Play services SDK disclosures: https://developers.google.com/android/guides/play-data-disclosure
- RevenueCat: https://www.revenuecat.com/docs/platform-resources/google-platform-resources/google-plays-data-safety
- Google account deletion: https://support.google.com/googleplay/android-developer/answer/13327111

**Nota RevenueCat (fonte vendor):** per un'app che usa davvero RevenueCat, la documentazione richiede di considerare `Financial info > Purchase history`. Dati personali identificativi e identificatori dispositivo dipendono da attributi/integrations e devono essere valutati separatamente. La pagina vendor non dimostra l'effettivo deployment né autorizza una risposta finale automatica.

## Schema unico per riempire il questionario di ciascuna app

Per ogni `app × SDK/provider × tipo di dato`, compilare in una sede **privata** oppure solo con riferimenti non sensibili:

- **Provenienza**: nome SDK, versione prevista/distribuita, funzione e fonte;
- **Tipo dato Google Play**: es. Purchase history, Device ID, app activity, diagnostica — solo se supportato da fonte/evidenza;
- **Trasmissione**: locale / off-device / non verificato;
- **Raccolta e condivisione**: distinzione secondo le definizioni Google e i ruoli di service provider — da verificare;
- **Obbligatorietà e finalità**: app functionality, marketing, analytics, fraud prevention, ecc. — confermare la configurazione;
- **Protezione e cancellazione**: cifratura in transito, richiesta eliminazione, retention, accesso/revoca;
- **Consenso/annunci**: Ads o UMP reale, non solo il codice predisposto;
- **Stato Play Console**: `NON_VERIFICATO_CONSOLE` finché non esiste prova amministrativa della scheda salvata/approvata.

Non inserire IP degli utenti, email Google, purchase token, transazioni, documenti o password nel repository centrale.

## Risultato attuale

**Provider mapping documentale: PREPARATO. Risposte Data Safety finali: 0/5 confermate.** L'output è riutilizzabile per tutte le utility future aggiungendo soltanto fornitori e funzioni nuove. Nessuna dichiarazione «nessuna raccolta», «GDPR conforme» o «Google approved» è stata prodotta.
