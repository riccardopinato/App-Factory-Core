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
quella verifica rimane indipendente e necessaria. Non si può convertire una bozza
in policy pubblicabile con questa CLI.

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

## Fase successiva separata (non implementata)

Per una futura pubblicazione occorrono: revisione per-app autentica e copia
finale attinente all'esatto candidato, titolare/contatto, fatti legali di
supporto/hosting e retention, data, approvazione distinta dell'host e del deploy,
prova pubblica HTTPS/accesso senza login, allineamento con app e Store e tutti
gli altri Quality Gate pertinenti. Nessuna credenziale, nuovo provider, workflow
o modifica alla governance viene introdotta qui.
