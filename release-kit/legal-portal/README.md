# App Factory Legal Portal — Fase 1 (staging sicuro)

**Status:** PREPARED / DRAFT_NOT_PUBLISHABLE — non è un'informativa privacy pubblicata e non sostituisce le policy specifiche già esistenti.

Contratto centrale: `release-kit/v1/`; fonte Factory: `CURRENT.yaml`. Baseline di preparazione: `b2ccbf651e27dcd27055e1bde00853df1e972a10`.

## Contenuto
- `catalog.json`: sei schede prodotto derivate dalle rispettive fonti GitHub a commit fissato; campi legali non inventati, `null`.
- `build.py`: validazione strutturale e **preview locale soltanto**, in HTML responsive senza JavaScript, immagini, cookie, storage o chiamate di rete.
- `tests/`: test fail-closed, nomi/commit, HTML escaping, robots NOINDEX, blocco pubblicazione.
- `HOSTING_AUDIT_2026-12-03.md`: stato host esistenti e gate esterni.
- Nessun webhook, workflow Pages/Vercel, API o modifica runtime alle app.

## Esecuzione
```bash
python3 release-kit/legal-portal/build.py --check
python3 -m unittest discover -s release-kit/legal-portal/tests -p "test_*.py" -v
python3 release-kit/legal-portal/build.py --preview --out /tmp/app-factory-legal-preview
```

`--preview` crea solo una copia **esplicitamente indicata come bozza interna non pubblicabile**. La destinazione deve trovarsi fuori dal repo Git e deve essere assente prima dell'esecuzione.

`--publish` è *intenzionalmente vietato in Fase 1*, anche se i record venissero modificati. La fase successiva dovrà introdurre una pipeline di approvazione per-app, verifica HTTPS e deployment separato.

## PDF Unifier: sostituzione del link non disponibile (preparazione soltanto)

La proposta usa `pdf-unifier.html` della preview locale e la bozza sorgente
immutabile indicata nel catalogo. Non è un URL Console e non corregge ancora
il link in-app. Il titolare sceglie una destinazione HTTPS esistente e approva
titolare, contatto, testo, data e comportamento dei dati sul candidato.
Dopo autorizzazione distinta alla pubblicazione, verificare GET 200 senza login,
testo approvato e apertura in-app sul candidato esatto; poi aggiornare i
riferimenti Console. Qui non viene abilitato alcun deploy.

## Perché non copiare direttamente su un dominio
Le policy attuali sono incomplete o richiedono riscontri sull'exact-AAB. Pubblicare un file con dati legali `null` o un testo apparentemente definitivo sarebbe fuorviante. Un `READY` provider non è prova legale, Play o di disponibilità HTTP.

## Fonte e ownership
Ogni record specifica repo, SHA e percorso del documento specifico. I contenuti giuridici resteranno responsabilità del prodotto/titolare e la release verrà verificata con AppLab e i gate per-app. Qui non sono creati nuovi obblighi normativi né riscritte policy esistenti.
