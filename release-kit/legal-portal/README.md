# App Factory Legal Portal — Fase 1 (staging sicuro)

**Status:** PREPARED / DRAFT_NOT_PUBLISHABLE — non è un'informativa privacy pubblicata e non sostituisce le policy specifiche già esistenti.

Questo stato riguarda esclusivamente la Fase 1. Le due informative effettivamente pubblicate nella Fase 2 sono documentate nella [prima pubblicazione legale osservata](phase2/README.md#prima-pubblicazione-legale-osservata--28-dicembre-2026); il catalogo Fase 1 e le altre bozze non cambiano stato.

Contratto centrale: `release-kit/v1/`; fonte Factory: `CURRENT.yaml`. Baseline iniziale di preparazione: `b2ccbf651e27dcd27055e1bde00853df1e972a10`. Estensione delle bozze del 24/12/2026: baseline `d6b081c3ba374a580bd25248e6e9efe72f5a318f`, mantenendo le fonti storiche delle sei schede già presenti.

## Contenuto
- `catalog.json`: venticinque schede prodotto derivate dalle rispettive fonti GitHub a commit fissato; campi legali non inventati, `null`.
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

## Seconda ondata: Cooking Anime e World Days

Le due ulteriori schede del 28/12/2026 sono bozze ricavate da fonti GitHub a SHA fissato. Cooking Anime distingue il profilo sorgente dalla variante commerciale in HOLD; World Days mantiene il proprio OWNER_RELEASE_HOLD e separa le ammissioni editoriali dalle fonti di ricerca. I campi legali e gli URL restano `null`; nessun gate, dichiarazione Play o informativa Fase 2 cambia stato.

## Copertura dell'inventario Play: ulteriori 14 app

Sono state aggiunte esclusivamente anteprime interne ricavate da fonti GitHub a SHA fissato per le altre 14 app dell'inventario tecnico Play. Ora tutte le 25 app censite hanno una scheda Fase 1, non un'informativa pubblicata. Le precedenti undici schede restano identiche; verifica per-app, campi legali e URL nulli e HOLD applicabili invariati. Nessuna modifica alla Fase 2 o al sito pubblico.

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


## Preflight dichiarazioni Play / esportazione — preparazione trasversale

Il registro interno `play-preflight.json` e il comando offline
`play_preflight.py` riutilizzano le 25 app della matrice amministrativa
`../v1/admin/PLAY_CONSOLE_ADMIN_MATRIX_2026-12-04.md` (§ B.1). Non cambiano
i gate, gli HOLD, le informative, la pipeline o la governance. Per le app
non ancora esaminate il report mostra un backlog, non una risposta presunta.
Le ulteriori app entrano nel perimetro quando la matrice esistente viene
riconciliata con il portafoglio. Non aggiungere dati privati o credenziali.

```sh
python3 release-kit/legal-portal/play_preflight.py --check
python3 release-kit/legal-portal/play_preflight.py --report
```

Per ogni app, lo SHA immutabile e le fonti puntuali collegano la **bozza
tecnica** alle funzioni osservate: ads, app access, pubblico, IARC, Data
Safety/backup, account deletion, salute, finanza, FGS, permessi speciali,
crittografia ed esportazione. `manifest_path` indica il manifest sorgente
o, quando generato, il relativo script di generazione (non un manifest
compilato). `DRAFT_SOURCE` significa osservazione sorgente con evidenza,
`NOT_VERIFIED` significa non verificato, `OWNER_DECISION` significa
decisione/attestazione ancora necessaria. Nessuno stato equivale a una
dichiarazione accettata in Play Console. Il validatore controlla struttura
e riferimenti, non verifica autenticità, completezza del codice o diritto.

### Completamento dossier sorgente senza build dedicate

Preparare e aggiornare tutti i 25 dossier testuali con SHA sorgente immutabili,
fonti puntuali e revisione indipendente, senza compilare APK/AAB solo per il
dossier. Per ogni campo distinguere il fatto documentato, l'evidenza ancora
mancante e la decisione del titolare; non inventare dichiarazioni o confondere
la chiusura della precompilazione con un'informativa definitiva o una
certificazione. L'ammissione alle informative pubbliche resta disciplinata
dalla Fase 2, inclusa la regola di riuso dei candidati già qualificati.

Riconciliare le evidenze con la variante commerciale esatta, il merged
manifest, dipendenze/SDK, traffico, backup, consenso e prove fisiche quando
applicabili. Differenziare: firma/integrità, autenticazione/PIN e
crittografia per riservatezza dei dati; l'uso del sistema Android o della
crittografia di una libreria non determina automaticamente un ECCN,
un'esenzione o un'autorizzazione all'esportazione. Non affermare la
conformità sulla base del solo codice. Le attestazioni legali, inclusa
quella all'apertura della scheda e i moduli App content, richiedono
verifica e decisione del titolare, separate dalla preparazione di questo
registro. Fonti ufficiali da ricontrollare al momento della dichiarazione:

- [Google Play: export compliance](https://support.google.com/googleplay/android-developer/answer/113770)
- [BIS: cryptography for data confidentiality](https://media.bis.gov/learn-support/encryption-controls/cryptography-for-data-confidentiality)
- [Google Play: preparazione App content](https://support.google.com/googleplay/android-developer/answer/9859455)
- [Google Play: User Data](https://support.google.com/googleplay/android-developer/answer/10144311)
- [Google Play: foreground services](https://support.google.com/googleplay/android-developer/answer/13392821)

Il report è solo stdout e non entra nel sito, nei renderer o nei pacchetti
pubblici. Non pubblica, non crea schede e non abilita automatismi Store.
