# NOTE — SUPERSEDED LIMITS (2026-12-01)

This is the historical Fast Track Massivo 2.0 tranche-1 record.
The executable Fast Track IA 3.0 profile, revised 500/1000-ID logical
windows, 25-ID physical microbatches, 8 coordinator and 16 QA lanes,
Art Drift approved-asset reconciliation, and portable checkpoint format
are documented in [`FAST_TRACK_3_PROFILE.md`](FAST_TRACK_3_PROFILE.md).
**Numbers below are not current production defaults.**

---

# Fast Track IA Massivo 2.0 — tranche 1 (P0)

**Stato: CANDIDATE / SOURCE ONLY.** Baseline verificata: App-Factory-Core
`7e76d6eb8cbe65273387f6e1e73d872253bb91aa`.
Ambito: roadmap approvata step 1–3. Non promuove alcuna Golden o donor,
non modifica Master, non pubblica dati nelle app, non configura servizi.

## Architettura e responsabilità

- `massive_orchestrator.py inventory`: inventario read-only dei record,
  completezza **strutturale** per locale, ID duplicati, esclusioni, HOLD e
  ID dichiarati già integrati. Non svolge analisi semantica, controllo di fonti
  o interrogazioni GitHub.
- `massive_orchestrator.py plan`: rimuove dal lavoro gli ID già completi per
  struttura, gli HOLD/esclusi e gli ID in uno snapshot di integrazione fornito;
  produce lotti deterministici di ID disgiunti da massimo 100, usando
  `fast_track_v2.batches`. Per l'intake istituzionale World Days il limite
  consumer resta **50**, non 100.
- `massive_orchestrator.py run`: esegue **solo** un worker locale
  esplicitamente autorizzato; riusa `fast_track_v2.run` e la sua
  bisezione degli errori. Coordina 1–4 corsie reali tramite pool delimitato.
  Una tabella SQLite in WAL conserva ID, fingerprint, esito, HOLD e lease
  individuali fra esecuzioni. Le transazioni `BEGIN IMMEDIATE` e i token
  proprietario con fencing impediscono doppie acquisizioni e commit tardivi.
  Il heartbeat rinnova il lease; un'interruzione permette un reclaim dopo
  la scadenza del lease (120 secondi), senza cancellare esiti conclusi.
- Non sono stati aggiunti scheduler, agent remoti, account, LLM a pagamento,
  dipendenze esterne o workflow automatici di pubblicazione.

**Il formato comune richiede un adapter di lettura consumer** per convertire
il catalogo dell'app in questo contratto. Nessuno scanner esistente viene
sostituito: quelli di Cooking Anime, World Days e Art Drift restano i proprietari
dei rispettivi controlli di dominio. Non trattare i risultati degli adapter
futuri come già realizzati nella tranche 1.

## Input normalizzato

```json
{
  "schemaVersion": 1,
  "privacy": "PUBLIC_EDITORIAL",
  "locales": ["en", "it", "es", "fr", "de", "pt"],
  "records": [
    {
      "id": "wd-001",
      "payload": {"title": "Example"},
      "existingLocales": {"en": "Existing original"},
      "excluded": false
    },
    {
      "id": "wd-002",
      "payload": {"title": "Pending source"},
      "hold": "MISSING_PRIMARY_SOURCE"
    }
  ]
}
```

`existingLocales` rappresenta i testi già presenti nel catalogo.
`payload` contiene i campi canonici necessari al worker specifico.
Il sistema non deduce il significato dai nomi delle chiavi né garantisce che
testi presenti siano fedeli, completi, originali o legalmente utilizzabili.
`hold` ed `excluded` sono decisioni **esplicite dell'input**.

Snapshot opzionale, prodotto da uno scanner consumer che abbia esaminato la
versione canonica e verificato realmente lo SHA del suo repo:

```json
{
  "repository": "owner/app",
  "commitSha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "ids": ["wd-003"]
}
```

**Attenzione:** il Core controlla il formato SHA e l'appartenenza degli ID
all'input, **non** verifica direttamente che il commit corrisponda al
repository. Il report lo chiama
`USER_SUPPLIED_SNAPSHOT_NOT_REMOTE_VERIFIED` e conta soltanto
`DECLARED_INTEGRATED`, non record realmente confermati su main.

## Comandi

```bash
python3 reference_engines/fast_track/massive_orchestrator.py inventory \
  --input /tmp/editorial_input.json --output /tmp/inventory.json
python3 reference_engines/fast_track/massive_orchestrator.py plan \
  --input /tmp/editorial_input.json --batch-size 100 \
  --output /tmp/plan.json
python3 reference_engines/fast_track/massive_orchestrator.py run \
  --input /tmp/editorial_input.json --batch-size 100 --workers 4 \
  --state /tmp/fasttrack/ledger.sqlite \
  --staging /tmp/fasttrack/staging.json \
  --output /tmp/fasttrack/report.json \
  --worker-bin python3 --worker-arg tool/canonical_domain_worker.py \
  --worker-version domain-review-1
```

Le directory `/tmp` sono illustrative; il database SQLite deve risiedere su
disco persistente per avere una vera ripresa fra sessioni. In CI effimera serve
un artifact o volume persistente **esplicitamente** configurato dal consumer.
La cache è vincolata al fingerprint del record, delle lingue, della versione
del motore e dei byte eseguibili locali quando disponibili. Cambiare logica
di revisione non contenuta nel worker impone cambiare `--worker-version`.

`--retry-hold` riprova solamente gli HOLD non cambiati; senza il flag,
gli HOLD rimangono isolati. Per evitare il ripristino prematuro di un lavoro
ancora vivo non forzare l'expiry del lease. Un processo bloccato può lasciare
esiti `RUNNING` fino alla scadenza: è un limite noto e segnalato.

Gli stati `STAGED_PENDING_DOMAIN_QA`, `HOLD`, `PARTIAL`,
`STRUCTURALLY_COMPLETE_UNVERIFIED` e `DECLARED_INTEGRATED` non equivalgono
a PASS editoriale o `INTEGRATED_MAIN`. Il report registra sempre
`appIntegratedByOrchestrator: 0` e `semanticQa: NOT_PERFORMED`.
Import, confronto con main, QA semantica e PR di contenuto rimangono gate
separati della roadmap (step 4–8).

## Test e limiti

```bash
python3 -m py_compile reference_engines/fast_track/*.py
python3 -m unittest discover -s reference_engines/fast_track -p 'test_*.py' -v
```

Copertura specifica: inventario senza mutazione, completezza parziale,
deduplicazione fail-closed, determinismo 205 ID = 100+100+5, snapshot
non verificato, ripresa senza rigenerazione, invalidazione a fingerprint,
HOLD individuale, retry esplicito, lease esclusivo e fencing.
Nessun benchmark di produzione o test su cataloghi reali è implicito.

**Backlog successivo:** step 4 Donor Registry; 5 adapter di dominio; 6
integrazione Semantic QA incrementale; 7 import e PR cumulativa; 8 tre piloti;
9 benchmark; 10 proposta di standard/Golden solo dopo evidenze.
