# Legal Portal — Fase 2, preparazione per revisione privata

**STAGING ONLY / NO DEPLOY.** Questo modulo non modifica la Fase 1, non certifica
la conformità legale o Google Play, non effettua richieste di rete e non può
pubblicare. Il comando `--publish` è sempre bloccato. Tutte le nove schede Fase 1
restano bozze; qui sono ammessi esclusivamente i due slot iniziali Rotate 180°
e Tabletop Motion Alarm, con identità e SHA dei candidati INTERNAL già verificati.

`draft_policies.json` contiene testi di lavoro distinti IT/EN. Nei record non
sono incorporati approvazioni per-app, data di efficacia o URL pubblico.
I gate aperti restano tali.
L'assenza di SDK rilevati nell'AAB non dimostra l'assenza di ogni trattamento fuori
dall'app: hosting, supporto ed eventuali backup richiedono ancora evidenza.
Un candidato binario successivo richiede aggiornamento delle evidenze e nuova
revisione. Un aggiornamento del solo sorgente non è un nuovo candidato binario:
si applica la regola di riuso documentata nella sezione incrementale.
Tabletop riconciliato al code 8: run [52117039691](https://github.com/riccardopinato/Tabletop-Motion-Alarm/actions/runs/52117039691), source `476d5973cf37647e5f38a780b1b4fa582c47dc4a`. APK e AAB firmati INTERNAL, hash verificati direttamente dal pacchetto in custodia privata e coerenti con il receipt della pipeline:
- ZIP: `9b7662873c64f8430f93d4944abc62d35790ab0b7402335331fa754f6e58bf74`.
- APK: `635119e972a923fa0edc09784e5343e0639177a6c8b9e988c2fae95f84929965`.
- AAB: `6e36bc5725d7b7227054a93aa6471690f4c8772dd323e670f81bb934dd1a75f7`.

Il manifest binario dell'APK code 8 conferma package, versione, target 37,
min 26, nove permessi e assenza INTERNET; le regole backup/estrazione e il
metadato delle dipendenze nell'AAB sono identici byte per byte al code 7.
La correzione Source EventRepository preserva il formato locale dei dati e
sospende inserimenti/cancellazione se la cronologia non è leggibile; i testi
IT/EN lo esplicitano senza dichiarare verifiche runtime o Store. La firma
commerciale e il collaudo fisico del code 8 non risultano verificati.

## Prima pubblicazione legale osservata — 28 dicembre 2026

**OBSERVED_PUBLIC_HTTPS (Gate 5b):** per le due informative selezionate,
pubblicate il 28 dicembre 2026, la release dedicata Firebase Hosting (Spark)
è stata verificata dopo l'intervento autorizzato. Data di efficacia: 2026-12-28.
Non è una pubblicazione delle app, una certificazione legale professionale,
né un'attestazione di compatibilità con Google Play.

- Portale: https://rp-digital-legal-portal.web.app/
- [Tabletop Motion Alarm, 1.0.0 (build 8)](https://rp-digital-legal-portal.web.app/tabletop-motion-alarm.html)
- [Rotate 180°, 0.8.4 (build 14)](https://rp-digital-legal-portal.web.app/rotate-180.html)
- Release live `1798470920541000`, versione Hosting `86ffc8cafdcbe8f6`,
  tipo DEPLOY, osservata il `2026-12-28T15:15:20.541Z`.

Tutti e cinque i GET anonimi HTTPS hanno restituito HTTP 200, TLS valido,
nessun redirect, MIME coerente e identico SHA-256 dei byte rispetto all'export
approvato. Il controllo canonico della coerenza del receipt è riuscito.
Riepilogo pubblico dei byte osservati (28 dicembre; non verifica continua):

| Percorso | MIME | SHA-256 |
|---|---|---|
| `/` | `text/html; charset=utf-8` | `9d311360ad00920bfe270819122f47a3f2fddc064e215ad48f306b26b8545eab` |
| `/robots.txt` | `text/plain; charset=utf-8` | `16ceb5ee3e0dc13aa9adf31a3ebbe45a1d965b8c2b9f72eaf84e5911e140ed95` |
| `/rotate-180.html` | `text/html; charset=utf-8` | `1bc2081b6e7332d07869583e41f207754e12cfd98796675d129b6f9261048cd6` |
| `/style.css` | `text/css; charset=utf-8` | `27dbf0c53681658435d22ec07bbb39367bbf31790e1402cd08096591a41dc5b6` |
| `/tabletop-motion-alarm.html` | `text/html; charset=utf-8` | `f778b26f9e3c7b7e3279010b65e5f8626f9019d150ec77952fde804799c228c4` |

Le prove originali, il pacchetto di revisione e il receipt completo restano
conservati privatamente, fuori dal repository. Il precedente endpoint Vercel
di Rotate non è stato sovrascritto. Questa registrazione è circoscritta alle
policy osservate: i cataloghi e i renderer di staging restano invariati;
nessun nuovo gate, permesso, workflow o deployment automatico. I link
nell'app e in Play Console, la firma commerciale, le dichiarazioni, i test
fisici e la pubblicazione Store restano da verificare separatamente sui
rispettivi candidati.

## Controlli locali

Dalla radice del repository:

```sh
python3 release-kit/legal-portal/phase2/build.py --check-drafts
python3 -m unittest discover -s release-kit/legal-portal/tests -p 'test_*.py' -v
```

Il primo comando rende disponibili i digest deterministici del record e del testo.
Sono SHA-256 del JSON canonico: UTF-8, chiavi ordinate, senza spazi superflui,
Unicode non convertito in escape, nessun NaN. Non sono firme digitali.

## Revisione futura: input esplicito, non versionato nel repository

Solo dopo un'effettiva revisione del testo e dei fatti, un responsabile autorizzato
potrà predisporre un file di revisione **esterno al repository**, con:

- oggetto radice: `schema_version: 2`, `state: APPROVED_FOR_LOCAL_PREVIEW`,
  `records` (uno o due record esplicitamente selezionati);
- per ciascun record: `slug`, `state: APPROVED_FOR_LOCAL_PREVIEW`,
  `draft_sha256`, `policy_sha256`, `source_sha`, `apk_sha256`, `aab_sha256`,
  `legal_operator`, `privacy_contact` corrispondenti all'esatto record;
- `effective_date` (data ISO reale da confermare), `review_reference` (URL HTTPS
  specifico alla revisione), `publication_url` (URL HTTPS previsto, senza
  credenziali/parametri/frammenti, percorso `/<slug>.html` o
  `/privacy/<slug>.html`; URL ancora non verificato);
- `gate_reviews`: esattamente una voce per ogni `open_gates`, nello stesso ordine,
  con `gate` identico, `disposition` = `REVIEWED_FOR_LOCAL_PREVIEW`
  oppure `OPEN_PUBLICATION_BLOCKER`, e `review_reference` al riscontro reale.
  Una revisione locale non chiude i gate di pubblicazione: i blocker rimangono
  visibili;
- `approval_sha256`: SHA-256 del JSON canonico di tutti gli altri campi del record.

Non è fornito alcun pacchetto di revisione reale o approvato. Le fixture dei test
sono sintetiche, temporanee e non autorizzano azioni. La verifica del digest
impedisce incoerenze accidentali con il testo/candidato selezionato, ma non
autentica l'identità, l'autorità del revisore o la veridicità del riferimento:
quella verifica rimane indipendente e necessaria. La modalità di revisione privata non converte una bozza
in policy pubblicabile.

Dopo la revisione autorizzata, la CLI può validare l'input e preparare **solo**
l'anteprima privata in una cartella nuova, sotto una directory locale esistente
controllata dal revisore, esterna al repo:

```sh
python3 release-kit/legal-portal/phase2/build.py --check-approval --approval /percorso/privato/revisione.json
python3 release-kit/legal-portal/phase2/build.py --preview --approval /percorso/privato/revisione.json --out /percorso/privato/anteprima
```

Output: sole pagine esplicitamente selezionate, indice, CSS riusato dalla Fase 1,
robots disallow, manifest locale di digest, banner permanente NON PUBBLICARE,
CSP senza script e NOINDEX. Nessun link attivo verso l'URL pubblico previsto.
Il renderer prepara il contenuto in una directory temporanea privata e usa un
rename atomico **senza sovrascrittura** su Linux (renameat2/RENAME_NOREPLACE) e
Windows (rename che rifiuta destinazione esistente); su sistemi/filesystem
sprovvisti di tale garanzia l'anteprima è bloccata. Non utilizzare directory
padri scrivibili da soggetti non fidati o modificate in concorrenza. Il programma
non è un deployer, non protegge output da una successiva copia manuale e non
verifica raggiungibilità, HTTPS effettivo, account hosting o privacy server.

## Prima pubblicazione legale: preparazione locale separata

L'owner ha autorizzato la separazione della pubblicazione delle due informative dai
collaudi fisici e dalla preparazione Store delle app. Questi ultimi rimangono OPEN:
backup, firma Play, allineamento in-app, Data Safety, FGS, collaudo e Console.
Il renderer non promuove alcun gate. Prima del deploy sono necessarie revisione
legale per-app autentica, esatto candidato/artefatti, testo definitivo e digest con
la data effettiva, titolare/contatto, fatti di supporto/Gmail/basi giuridiche/diritti,
proprietà e configurazione del progetto/sito Spark dedicato, termini/trasferimenti,
assenza di sovrascrittura e rollback, e autorizzazione al deploy effettivo.

### Stato storico della revisione owner al 28 dicembre 2026 (prima del deploy)

Il titolare aveva approvato il 26 dicembre i testi finali IT/EN per gli
esatti candidati allora indicati, vincolati ai digest `final_policy_sha256`:

- Tabletop Motion Alarm, build 7 (storico, non più applicabile al candidato corrente): `9213a681c0809cfc6573cd9951e73e9e45823691b05b255217734b87a5ed9c88`.
- Rotate 180°, build 14: `d33a6a91cf106490ace5bb752ec1f4a72d1a81087e0c7b794e328cf98f882da5`. Approvazione esatta invariata.

Nuovo testo proposto, **da approvare nuovamente** per Tabletop build 8:
`31326775a69c8735e7dca971b86ff782f591f1c670a9dab8bf04de8d540886be`.
Il digest della bozza è
`0355f512008d6a317e601e6d3c4e022d3954fbd22dcf313e1c45d73422c72510`.
La precedente approvazione build 7 non si trasferisce al nuovo candidato.
L'unica modifica sostanziale al testo è la gestione della cronologia
non leggibile, oltre all'aggiornamento dell'identità versione.

Il riferimento alla decisione è conservato nella revisione privata esterna al
repository. L'approvazione riguarda solo i testi e non autentica la conformità
legale, il sito, i termini, il deploy o gli artefatti Store. La data effettiva
rimane da determinare secondo il giorno di prima pubblicazione effettiva;
nessuna data è anticipata o retrodatata. Restano necessari i riferimenti reali
della revisione legale, le evidenze di proprietà/configurazione/termini e
trasferimenti del sito, il primo rilascio/rollback e la verifica HTTPS
successiva al deploy. I record JSON restano invariati DRAFT_NOT_PUBLISHABLE;
in questa istantanea pre-deploy non era ancora dichiarato un receipt osservato.
La registrazione successiva è riportata nella sezione di pubblicazione osservata.
I gate 5a/5b
sono distinti nel documento `../HOSTING_AUDIT_2026-12-03.md`.

`--check-final-policy` stampa soltanto i digest della trasformazione testuale
proposta e non costituisce approvazione. La modalità `--check-release --approval`
richiede un pacchetto esterno, sigillato, con i seguenti campi esatti:

- radice: `schema_version: 1`, `state: LEGAL_SITE_PREDEPLOY_REVIEWED_BY_OWNER`,
  `site`, `records` (esattamente le due app), `release_packet_sha256` calcolato sul
  JSON canonico della radice senza il proprio digest;
- `site`: `project_id`, `site_id`, `origin` devono corrispondere al progetto/sito
  `rp-digital-legal-portal` ed al preciso HTTPS web.app, `plan: SPARK`,
  `hosting_service: FIREBASE_HOSTING`, `analytics_enabled: false`, più i riferimenti
  **effettivamente verificati** descritti da `SITE_REFS` nel renderer;
- ogni record: `slug`, `draft_sha256`, `final_policy_sha256`, `effective_date`,
  `publication_url`, `release_review_sha256` (digest del record senza il proprio campo),
  le identità `RELEASE_IDENTITIES` e tutti i riferimenti `APP_REFS` del renderer.
  L'URL deve essere quello esatto del sito, percorso `/<slug>.html`;
- il manifest di piano è esclusivamente stdout privato: nessun riferimento privato,
  receipt o file di approvazione viene copiato nel sito.

Solo `--export-release --approval <packet-esterno> --out <nuova-directory-esterna>`
prepara cinque file statici locali (root, due informative, CSS, robots); stesso
writer atomico senza overwrite, nessuna rete. `--publish` resta bloccato.
Il pacchetto deve essere autenticamente verificato da un operatore autorizzato:
la CLI controlla soltanto forma, identità, digest e confini, non autentica
approvazioni, configurazione cloud, identità dell'owner o idoneità giuridica.
Nessun pacchetto reale è incluso. Le bozze restano DRAFT_NOT_PUBLISHABLE.

Dopo deploy separato, l'operatore raccoglie realmente GET anonimi HTTPS 200 senza
redirect, MIME e SHA-256 dei byte per root, entrambe le policy, CSS e robots.
`--check-release-receipt --approval <stesso-packet> --receipt <receipt-esterno>`
controlla la coerenza di `state: OBSERVED_PUBLIC_HTTPS`, `manifest_sha256`,
`hosting_release_reference`, `review_reference`, `checks` con `path`, `url`, `status`,
`body_sha256`, `content_type`, `anonymous`, `tls_valid`, `no_redirect`. Non effettua
richieste né attesta la veridicità delle osservazioni. Nessun gate Android/Store
viene rimosso; nessuna credenziale, nuovo provider o deploy automatico.

## Estensione incrementale approvata — solo aggiunte, nessun deploy

Il modulo separato `incremental.py` riusa i controlli locali della prima
release, senza cambiare `build.py`, i suoi pin, digest o receipt storico.
Non modifica la Fase 1 né converte le sue bozze in testi pubblicabili. La
registry canonica `admitted_candidates.json` è inizialmente vuota: i due
digest di custodia precedenti sono deliberatamente `null`, non prove
inserite per simulazione. Solo una futura PR con revisione indipendente può
ammettere un'app, agganciando i digest effettivi del manifest e receipt
precedente, l'inventario osservato completo e le identità effettive.
Le funzioni di verifica non autenticano le referenze o le osservazioni.

Ogni nuovo record usa i campi legacy di bozza, più `final_policy` IT/EN
esplicita e i riferimenti `candidate_scope_review_reference`,
`hold_scope_review_reference`, `admission_review_reference`. Nessun
testo sorgente incompleto viene trasformato automaticamente nel testo finale.
Richiede APK/AAB reali e distinti, package/identità coerenti, SHA, versione,
run candidato e scope INTERNAL/PRODUCTION qualificato (non QA separata).
I campi data, review e URL nella bozza restano null. La review di HOLD deve
attestare un perimetro effettivamente autorizzato; non rimuove HOLD.
I riferimenti di approvazione devono essere verificati realmente da un operatore
autorizzato. Il supporto e hosting comuni già approvati non richiedono
una nuova conferma se invariati nel medesimo perimetro; il testo app-specifico,
le basi giuridiche e i dati effettivi richiedono comunque review.

### Riuso di candidati qualificati senza build dedicate alla policy

Per una modifica successiva del sorgente che non incide sui fatti di privacy
si può riutilizzare un candidato INTERNAL/PRODUCTION già qualificato, senza
ricompilare APK/AAB per la sola informativa, a condizione di dimostrare
l'equivalenza privacy-materiale con revisione indipendente. L'evidenza di
ammissione conserva esattamente lo SHA di origine del candidato, gli hash dei
due artefatti reali, package, versione, firma e run corrispondenti. Lo SHA
sorgente successivo non sostituisce alcun pin del candidato e non è attestata
l'esistenza, compilazione o verifica di un nuovo binario.

La revisione, conservata privatamente e richiamata nei riferimenti già
previsti per scope e ammissione, collega entrambi gli SHA, il diff integrale e
le evidenze binarie del candidato: variante e configurazione build, input
del merged manifest e manifest osservato, SDK/dipendenze e lockfile, permessi
e componenti, backup/estrazione, flussi dati, account/consenso, rete e provider,
conservazione, esportazioni e diagnostica. Per ogni superficie pertinente
dimostrare invarianza oppure spiegare perché una modifica esclusivamente
presentazionale non altera il trattamento; in presenza di dipendenze
transitive, input generati, varianti o fatti non verificabili l'equivalenza
rimane non dimostrata. Se necessario, usare verifiche incrementali di manifest
e dipendenze senza produrre un nuovo pacchetto, nei limiti autorizzati.

Il testo pubblico rimane riferito al candidato realmente qualificato e
alla propria approvazione specifica; nessuna ammissione di fonte senza
artefatti qualificati e nessuna promozione dei dossier sorgente.
Alla successiva build ordinaria del prodotto riconciliare il merged manifest,
le dipendenze e il comportamento effettivamente verificato del nuovo binario.
Un cambiamento materiale richiede aggiornamento delle evidenze e del testo
interessato, nuova approvazione specifica e nuova revisione del candidato.
Restano invariati schema, validatori, pin, HOLD, custodia, approvazioni
per-app, data effettiva, inventario/rollback e Gate 5a/5b di hosting. La
regola non autorizza deploy, chiavi, firma o pubblicazione Store.

Il record precedente in registry contiene release/versione Firebase osservate,
nomi/slug già pubblicati, hash esatti di tutti i file e digest del manifest/
receipt originali (prove private effettive). Per ogni incremento successivo
aggiornare tale ancora solo da precedente receipt autentico e verificato,
con review indipendente. L'export non procede finché i pin di custodia mancano.
I file di input privati devono essere esterni al repository, regolari, senza
symlink, in directory controllate dal revisore; non fornire credenziali.

Il packet esterno schema2 usa state `LEGAL_SITE_INCREMENTAL_PREDEPLOY_REVIEWED_BY_OWNER`,
site con gli stessi SITE_REFS, `previous_inventory_sha256`,
`previous_manifest_sha256`, `previous_receipt_sha256`, `records` e
`release_packet_sha256` (digest di tutti gli altri campi). Ogni record seleziona
solo uno slug ammesso non già pubblicato, con i campi review della prima release
e `admission_sha256` del record registry esatto, più `release_review_sha256`.
L'inventario precedente esterno contiene `release_id`, `hosting_version`,
`files`, `observed_reference`, `rollback_reference`: tutti corrispondenti a
evidenze reali in custodia, non una nuova verifica di rete automatica.

```sh
python3 release-kit/legal-portal/phase2/incremental.py --check-admissions
python3 release-kit/legal-portal/phase2/incremental.py --check-release \
  --previous-manifest /private/manifest.json --previous-receipt /private/receipt.json \
  --previous-files /private/previous-export --inventory /private/live-inventory.json \
  --approval /private/incremental-review.json
```

Sostituire `--check-release` con `--export-release --out /private/new-export`
per soli byte locali, in directory nuova; dopo deploy separatamente autorizzato,
`--check-release-receipt --receipt /private/new-receipt.json` controlla la
coerenza della ricevuta contro tutti i file. Il risultato è sempre un piano
locale, senza attivazione Firebase. `--publish` è permanentemente bloccato.

Prima del deploy Gate 5a: ricontrollare da fonti effettive inventario completo del
sito e release corrente, proprietà/configurazione Spark, termini, esatto export
e autorizzazione al deploy, rollback alla release precedente. Un cambiamento
inatteso o impossibilità di verificare tutto blocca il deploy; la CLI confronta
input e digest e non garantisce assenza di concorrenza sul server. L'export
include l'intero sito: vecchie policy, CSS e robots conservati byte per byte,
nuove pagine ammesse, indice rigenerato. La sostituzione di policy esistenti non
è supportata in questa corsia. Prima del deploy approvare l'esatto manifest
completo; nessuna prova privata viene copiata nei file pubblici. Gate 5b:
verificare HTTP anonimo 200/TLS/no redirect/MIME/digest per ogni file e registrare
riferimento release effettivo. Solo allora una nuova informativa può essere
dichiarata pubblicata. Firma commerciale, collaudo, link in-app, dichiarazioni
e pubblicazione Store restano gate distinti. Nessun aggiornamento automatico:
non esiste workflow di deploy aggiunto.


## Ricertificazione eccezionale della primissima release (nessun deploy)

La prima release legale ha un receipt osservato conservato, con digest canonico
`b364300325fb8b0f4d426ba73d48842a43bb5ee87fcb03ec56fb4384ab7ee976` e hash dei byte
`897853d895f5ab29520063d4d47c4daf6ed32afd2d7ea3f79486d5ee5931c0ee`. Il manifest
originale attestato dal receipt (`78e4fda49a5efc3a06436c6dac8ffbaa52b5ab4fc3a0915a07fe6f1995091d33`)
**non è stato recuperato**. Non ricostruire o rinominare un manifest sintetico:
il percorso normale con il manifest e receipt originali resta invariato.

Il percorso alternativo, autorizzato per la ricertificazione della sola release
storica con due policy e cinque file esatti, resta inattivo. La registry
`recovery_anchor` è inizialmente `null`; i pin originali manifest/receipt
restano null e nessuna nuova app è ammessa. Una futura PR revisionata può
registrare soltanto i digest effettivi della nuova prova privata:
`type: RECOVERY_EVIDENCE_ANCHOR_V1`, `manifest_recovery: NOT_RECOVERED`,
`evidence_sha256`, `receipt_sha256`. Non inserire riferimenti privati o
contenuti del receipt storico nel repository. L'ammissione delle app e le
approvazioni 5a/5b non cambiano. Nessuna autorizzazione al deploy deriva dalla
ricertificazione.

La prova privata ha schema1, tipo e stato come sopra, i tre digest storici
attestati, digest dell'inventario osservato, origine, release/versione Firebase,
hash dei cinque file e record delle due policy storiche ricavati dai pin e
testi legacy effettivi, non dal manifest perso. I record includono package,
versione, firma INTERNAL qualificata, sorgente, APK/AAB, run, digest della
bozza e del testo finale, data effettiva 2026-12-28 e URL. Il digest della
review originale resta `null` con provenienza esplicita, senza inventare
un'approvazione storica. I riferimenti autentici della decisione owner,
revisione indipendente, dossier storico e custodia del receipt sono richiesti
separatamente. Il nuovo receipt di revisione è schema1, stesso tipo,
`state: RECERTIFICATION_EVIDENCE_REVIEWED_NOT_ORIGINAL_RECEIPT`, con digest
dell'evidence, inventario, e riferimenti owner/revisore corrispondenti. Entrambi
i digest nuovi devono essere fissati e revisionati nella registry prima dell'uso.

Prima di qualsiasi export alternativo occorre un inventario autenticato,
completo e attuale del progetto/sito Spark dedicato: origine, release/versione
esatte, rollback alla stessa versione storica, configurazione, Analytics false,
esatto roster dei cinque file pubblici e relativi SHA-256. L'inventario dichiara
`authenticated: true`, `complete_inventory: true`, `observed_file_count`,
`files`, `provider_metadata`, riferimenti reali all'inventario, rollback e
configurazione. La CLI non autentica tali affermazioni; l'operatore le verifica
indipendentemente tramite accesso autorizzato. Il conteggio Hosting può includere
file tecnici generati dal provider, ma **nessun extra è presunto**: per ogni
metadata separato occorrono path, SHA-256, classificazione
`PROVIDER_GENERATED_NOT_PUBLIC_EXPORT` e riferimenti reali al provider/revisione.
Il conteggio totale deve coincidere con il roster effettivamente provato.
Un file pubblico inatteso, metadata ignoto, conteggio non riconciliato,
inventario parziale o rollback non verificato blocca tutto. La UI che mostra
sette file non prova la natura dei due ulteriori elementi; fino a verifica
dell'inventario autentico, il gate rimane OPEN.

La modalità con recovery impone il receipt storico originale, prova nuova e
nuovo receipt distinti; rifiuta il mix con `--previous-manifest`. Il packet
esterno schema3 usa state
`LEGAL_SITE_INCREMENTAL_RECOVERY_PREDEPLOY_REVIEWED_BY_OWNER`, i normali site e
record per-app sigillati, `previous_inventory_sha256`,
`recovery_evidence_sha256`, `recovery_receipt_sha256` e digest del packet
integrale. I campi del normale manifest/receipt non vengono riutilizzati per
mascherare i digest di recovery.

```sh
python3 release-kit/legal-portal/phase2/incremental.py --check-release \
  --previous-recovery /private/recertification-evidence.json \
  --previous-receipt /private/original-observed-receipt.json \
  --recovery-receipt /private/recertification-review-receipt.json \
  --previous-files /private/first-release-files --inventory /private/live-inventory.json \
  --approval /private/incremental-recovery-review.json
```

Stesse regole di output esterno/atomico, nessuna rete o deploy, preservazione
byte-identica delle policy e file statici esistenti, solo indice aggiornabile;
`--publish` continua a essere bloccato. Il nuovo manifest di piano, privato,
dichiara `historical_recovery` con i digest distinti e NOT_RECOVERED. Se una
futura release incrementale viene separatamente autorizzata, esportata e
osservata, il suo **reale** manifest/receipt diventa la prossima ancora normale
solo dopo nuova review. Nessuna prova sintetica ammessa in produzione.


## Provenienza alternativa: coppia firmata dall'owner in locale (solo ammissione legale)

Il percorso **OWNER_LOCAL_SIGNED_PAIR_V1** è additivo e non cambia la regola per
candidati prodotti da GitHub Actions: i record legacy non contengono i nuovi
campi e richiedono ancora l'URL esatto del run che ha prodotto la coppia.
Non si può dichiarare un run CI sorgente come produttore di APK/AAB locali.
La regola di riuso privacy-materiale (#199), i pin storici e tutti gli altri
gate di ammissione, approvazione, hosting, rollback e pubblicazione restano
invariati. Nessuna autorizzazione a build, firma, promozione Store, modifica
CI o deploy deriva da questo nuovo profilo.

Un record locale usa tutti i normali campi di ammissione più esattamente:

- `candidate_evidence_type: OWNER_LOCAL_SIGNED_PAIR_V1`;
- `candidate_evidence_url` identifica esclusivamente una **attestazione
  pubblica non sensibile** del repository dell'app, in forma HTTPS
  `https://github.com/<repository>/issues/<numero>` oppure
  `https://github.com/<repository>/pull/<numero>`, senza URL di dossier
  privati, chiavi o riferimenti di download. Anche i riferimenti di review
  dello scope, HOLD e ammissione versionati devono identificare issue/PR
  pubbliche dello stesso repository (eventualmente commenti con frammento).
  Non usare un run CI come attestazione di produzione locale;
- `local_receipt_sha256`: digest SHA-256 canonico del receipt privato;
- `source_ci_run_url`: URL esatto del run Actions dello stesso repository
  che corrobora il sorgente, non produce i binari locali;
- `upload_cert_sha256` e `signer_role: PLAY_UPLOAD_KEY` vincolano il
  certificato della coppia firmata, distinto dalla chiave di firma di
  Google Play e da chiavi QA. Lo scope resta INTERNAL o PRODUCTION
  secondo evidenze reali e gate già applicabili.

La registry è pubblica: è vietato inserirvi il riferimento Drive del dossier,
anche all'interno del testo o di altri campi. Un revisore autorizzato deve
verificare e pubblicare separatamente un'attestazione che non includa dati
privati, segreti o URL di custodia. Il profilo e i pin precedenti sono
verificati nella registry. La verifica
`--check-admissions` non legge o autentica dossier privati e non dichiara
verificato il receipt locale. I record misti, tipi ignoti o omissioni
sono rifiutati. La successiva approvazione per-app (packet schema2 o schema3
esistente) deve ripetere i cinque campi del profilo locale oltre ai normali
campi; `admission_sha256`, `draft_sha256`, `final_policy_sha256`,
`release_review_sha256` e digest integrale legano selezione, identità e testo.
La separazione fra custodia normale e recovery non cambia.

Ogni receipt privato schema1 ha `type: OWNER_LOCAL_SIGNED_PAIR_V1`,
`state: OWNER_LOCAL_SIGNED_PAIR_INDEPENDENTLY_REVIEWED`,
`private_custody_visibility: OWNER_ONLY_PRIVATE` e
`build_environment: OWNER_CONTROLLED_LOCAL_WORKSTATION`. Deve ripetere
`slug`, `repository`, `package_id`, `version_name`, `version_code`,
`source_sha`, `apk_sha256`, `aab_sha256`, `signing_scope`,
`candidate_evidence_url`, `source_ci_run_url`, `upload_cert_sha256`,
`signer_role`. Include:

- `source_tree_sha` (Git tree SHA-1) e `build_inputs_sha256` del
  dossier degli input effettivamente verificati, variante release in
  `build_variant`, `local_build_timestamp_utc` ISO UTC al secondo;
- `unsigned_apk_sha256`, `unsigned_aab_sha256`, `unsigned_apk_bytes`,
  `unsigned_aab_bytes`, `apk_bytes`, `aab_bytes`: quattro artefatti
  reali, distinti, dimensioni positive; nessun APK/AAB generato o ricostruito
  per soddisfare questo schema;
- `google_app_signing_cert_sha256` effettivamente osservato e distinto
  dall'upload cert, `source_ci_source_sha` identico a `source_sha`,
  `source_ci_result: SUCCESS`,
  `source_ci_role: SOURCE_CORROBORATION_NOT_ARTIFACT_PRODUCER`;
- `verification_checks`: esattamente i nomi di `LOCAL_REQUIRED_CHECKS`
  del validatore, tutti veri esclusivamente su prove effettive; questi
  comprendono pulizia sorgente, coppia unsigned, payload identico,
  firma singola e identità manifest, release non debuggable, custodia
  chiave primaria/backup leggibile e corrispondente e review indipendente.
  `r8_check` e `native_alignment_check` sono `VERIFIED` oppure
  `NOT_APPLICABLE_REVIEWED` solo se l'inapplicabilità è documentata;
- `private_dossier_url`, **esclusivamente nel receipt esterno privato**, forma
  `https://drive.google.com/file/d/<id>/view` senza token o parametri, del
  dossier effettivamente owner-only. I riferimenti `LOCAL_RECEIPT_REFS`
  (salvo l'attestazione pubblica `candidate_evidence_url` e questo URL base)
  identificano sezioni specifiche dello stesso dossier mediante frammenti:
  build locale, input, toolchain, decisione owner, custodia chiave/backup,
  review binaria indipendente, review CI sorgente e visibilità privata.
  Autorità owner e review indipendente sono riferimenti distinti; la
  verifica `public_attestation_summary_reviewed` attesta anche la revisione
  dell'attestazione pubblica non sensibile. Il receipt e il dossier non
  vengono mai versionati o copiati nell'output.

La CLI verifica forma, digest e coerenza, **non** autentica il dossier,
autore, permessi, stato remoto del run, provenienza binaria, custodia
critto­grafica, fisica o Play Console. Un responsabile autorizzato deve
verificare questi fatti reali prima di ammettere il pin e conservarli
privatamente. In assenza di prova effettiva, bloccare senza inventare
valori. Non includere chiavi, password, segreti, artefatti, path macchina,
contenuti privati o token nel repository.

In `--check-release`, `--export-release` e `--check-release-receipt`
per selezioni che includono candidati locali, fornire in aggiunta
`--local-evidence /private/owner-local-receipts.json`. Il file esterno usa
esattamente `{"schema_version": 1, "receipts": [...]}` e contiene solo
i receipt dei candidati locali selezionati, nessun duplicato, extra o
ricevuta legacy. La CLI richiede i digest e le identità effettive; input
assente, presenza non richiesta o incoerente blocca l'operazione.
L'output HTML e i file pubblici non contengono receipt, URL privati o profili
di custodia; il manifest privato di piano conserva i pin immutabili del
profilo locale per la provenienza. Il renderer resta locale, add-only e
senza autorità di pubblicazione. `--publish` continua a essere bloccato.
