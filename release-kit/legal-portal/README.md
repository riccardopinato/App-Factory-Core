# App Factory Legal Portal — Fase 1 (staging sicuro)

**Status:** PREPARED / DRAFT_NOT_PUBLISHABLE — non è un'informativa privacy pubblicata e non sostituisce le policy specifiche già esistenti.

Contratto centrale: `release-kit/v1/`; fonte Factory: `CURRENT.yaml`. Baseline iniziale di preparazione: `b2ccbf651e27dcd27055e1bde00853df1e972a10`. Estensione delle bozze del 24/12/2026: baseline `d6b081c3ba374a580bd25248e6e9efe72f5a318f`, mantenendo le fonti storiche delle sei schede già presenti.

## Contenuto
- `catalog.json`: nove schede prodotto derivate dalle rispettive fonti GitHub a commit fissato; campi legali non inventati, `null`.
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

## Prima ondata: copertura delle bozze interne

Le cinque candidate della matrice amministrativa — Rotate 180°, Tabletop Motion Alarm, PDF Unifier, Gallery Drift e FrameLab — hanno ora una scheda in anteprima interna. Le tre schede aggiunte (Tabletop, Gallery Drift e FrameLab) sono ricavate da documenti GitHub a SHA fissato, non da dichiarazioni Play né da prove di pubblicazione. I campi legali e URL restano `null`; nessun HOLD o gate cambia stato.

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
