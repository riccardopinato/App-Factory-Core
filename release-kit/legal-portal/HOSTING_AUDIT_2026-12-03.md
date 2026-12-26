# Hosting audit — 3 dicembre 2026

**Fase:** preparazione, NON deploy / NON attivazione Google Play. Factory baseline: `b2ccbf651e27dcd27055e1bde00853df1e972a10`.

| Servizio | Evidenza | Cosa prova | Cosa NON prova |
|---|---|---|---|
| GitHub Pages — Send to PC | Repo `riccardopinato/Send-to-pc`: `has_pages=true`; workflow `pages build and deployment` success dopo merge PR #36; `docs/privacy.html` già presente | Provider e pubblicazione tecnica associati a questo repo | Accessibilità diretta da utente esterno, identità legale e completezza contatto |
| Vercel — Rotate 180° Privacy | Progetto esistente `rotate180-privacy` con dominio `rotate180-privacy.vercel.app`; deployment production `READY` | Hosting già configurato per policy della prima app | HTTP 200 finale e validità giuridica del testo |
| Vercel — Control Center | Progetto esistente `app-factory-control-center` con dominio `app-factory-control-center.vercel.app`; deployment production `READY` | Hosting statico già disponibile nel portfolio | Il Control Center non è automaticamente il portale legale né il suo deploy prova che le policy siano disponibili |
| App-Factory-Core | Repo GitHub `has_pages=false`, kit `release-kit/v1/` presente | Source of truth della Factory e validazione condivisa | Un host pubblico attivo per il nuovo portale |
| Idee-app-Archivi-riferimenti/16-APP-FACTORY-SITE | Sorgente HTML esistente e README che descrive un deploy Vercel manuale/non collegato a Git | Dà un riferimento a infrastruttura statica già conosciuta | Deploy automatico dei nuovi file da GitHub |

**Vincolo:** nessun endpoint HTTP delle policy candidate è stato validato come accessibile dall'esterno in questa ricognizione. Non contrassegnare `links.privacy_policy` o `privacy_public` come PASS sulla base di `READY`, Pages abilitato o file HTML presente.

## Scelta progettuale

- Il portale comune viene preparato in `release-kit/legal-portal/` in App-Factory-Core, senza nuovi repository, servizi, domini, provider o deployment.
- Il sito **non** è aggiunto al `docs/` pubblicato di Send to PC, alla produzione Rotate 180°, al Control Center già attivo, né a workflow di deploy.
- I testi dei cinque prodotti sono bozze di lavoro derivate dai documenti sorgente, **non informative finali**. Nessuna pubblicazione automatica; l'output preview viene generato fuori dal repository e marcato NOINDEX.
- Un futuro hosting comune può essere realizzato *sull'infrastruttura già presente* dopo decisione dell'URL, conferma che il sito esistente non venga sovrascritto e collaudo HTTP dell'esatto percorso. Il Control Center non deve essere sostituito soltanto per riutilizzarne il dominio.
- Gli URL esistenti di Rotate 180° e i documenti GitHub Pages di Send to PC non vanno sostituiti e restano distinti dai cinque draft del portale.

## Gate per la prima pubblicazione vera

1. Confermare titolare/operator, canale di contatto pubblico, data di efficacia, versioni e destinatari.
2. Ricontrollare testo contro sorgente esatto AAB, SDK, backup, rete, permessi, dati locali e account su ogni app.
3. Verificare che informative già pubblicate e nuova versione non si contraddicano; mantenere link stabili o reindirizzamenti validati.
4. Approvare *per-app* i testi e qualificare proprietà, configurazione, termini e destinazione HTTPS dell'hosting neutrale, senza sostituire deploy esistenti. La raggiungibilità effettiva delle informative candidate è verificata dopo il deploy al punto 5b, non anticipata al pre-deploy.
5. Con un intervento autorizzato separato, mantenere due verifiche distinte e obbligatorie:
   - **5a — pre-deploy:** qualificare proprietà e configurazione dell'hosting, autorizzazione, esatto export approvato, assenza di sovrascrittura e piano di rollback; senza questi riscontri non eseguire il deploy.
   - **5b — post-deploy:** dopo il deploy separatamente autorizzato, verificare accesso anonimo HTTPS 200 senza redirect, TLS, MIME e digest esatto dei file pubblici attesi. Solo a verifica positiva dichiarare pubblicate le informative e aggiornare i link nelle app e Play Console, registrando la prova; nessun gate Android/Store è chiuso automaticamente.
6. Nessuno dei passi precedenti è sostituito da CI del portale né da build Android verde.
