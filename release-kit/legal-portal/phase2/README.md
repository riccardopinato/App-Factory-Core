# Legal Portal — Fase 2, preparazione per revisione privata

**STAGING ONLY / NO DEPLOY.** Questo modulo non modifica la Fase 1, non certifica
la conformità legale o Google Play, non effettua richieste di rete e non può
pubblicare. Il comando `--publish` è sempre bloccato. Tutte le nove schede Fase 1
restano bozze; qui sono ammessi esclusivamente i due slot iniziali Rotate 180°
e Tabletop Motion Alarm, con identità e SHA dei candidati INTERNAL già verificati.

`draft_policies.json` contiene testi di lavoro distinti IT/EN. Nessuna approvazione
per-app, data di efficacia o URL pubblico è dichiarata. I gate aperti restano tali.
L'assenza di SDK rilevati nell'AAB non dimostra l'assenza di ogni trattamento fuori
dall'app: hosting, supporto ed eventuali backup richiedono ancora evidenza.
Un candidato successivo richiede aggiornamento delle evidenze e nuova revisione.
Tabletop aggiornato al code 7: run 51722096834, source `23bf4c1457cae89de6f8b46e5755a3d6506ace53`; APK e AAB firmati INTERNAL e hash verificati dal pacchetto in custodia privata. L'APK compilato mantiene assenza INTERNET e le dichiarazioni dei permessi/backup; il diff da code 6 non cambia manifest, regole backup o dipendenze, salvo versionCode. Nessun collaudo code 7 dichiarato. Il testo nuovo richiede nuova revisione esatta.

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
