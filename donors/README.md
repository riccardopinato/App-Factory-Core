# Donor e Reuse Passports — aggiornato 25/12/2026

Registro: [donors/REGISTRO_DONOR_CAPABILITY.json](donors/REGISTRO_DONOR_CAPABILITY.json).
Passports: [reuse/PASSPORTS.json](reuse/PASSPORTS.json).

### Snapshot storico del 08/11/2026

**17 progetti donatori**, **20 capability scoped**, tra cui **9 nuovi E3** provenienti da **6 progetti** con SHA/test e CI exact-head: FocusSense (due), Pocket Guard (una, shadow-only), Notification Control (due), TasteAI (due), 180FlipCharge (una), Tabletop Motion Alarm (una).

11 donor precedenti restano **legacy scoped** secondo Golden ufficiali, non ricalcolati; Send-to-PC è esplicitamente E2 data CI storica non coincidente con il main corrente. Un scope E3 non implica il funzionamento device/provider o un prodotto completo. E5 richiede una seconda adozione con prove reali.

Per riuso, si devono leggere soltanto: passport corrispondente, file sorgenti puntati e contratto Golden pertinente. Se source/test **Git blob** coincidono, mantenere prova E3 precedente e saltare l'audit donor; eseguire solo test adapter consumer. Se cambia blob, contratto, SDK, rights o sicurezza: ricontrollare quel delta. Nessuna promo globale implicita.

Non serve un secondo progetto per certificare E3. Nessuna scrittura di app, store, cloud o Play.

## Mini-batch 08/11/2026 — sei donor legacy certificati E3 in modo puntuale

Il batch [CERTIFICAZIONI_E3_BATCH_2026-11-08.md](CERTIFICAZIONI_E3_BATCH_2026-11-08.md) ha verificato **6 file source + 6 test alla SHA del donor, gli stessi blob sul main attuale, 6 run CI con head esatto e suite pertinente riuscita**. Da 9 E3 exact-head a **15 E3 exact-head**, senza nuovi donor, senza cambiare app, senza nuove CAP/Golden/decisioni di prodotto. Rimangono 4 legacy certificati e 1 E2 non certificato.

Corretto `notes_links`: il file test diretto esercita `reference_lifecycle.dart`, non `stable_links.dart`; certificazione **ristretta al lifecycle di riferimenti**. `cooking_catalog` resta legacy perché il test storico del Quality Engine non esercita il `compile_recipe_catalog.py` indicato: richiede un puntamento test/source coerente e prova di suite diretta prima di promuovere. Le parti hardware/cloud/device continuano ad avere gate indipendenti.

## Refresh 25/12/2026 — evidenza exact-head e admission scoped

Baseline Factory `74280186ff8abb9ff216093af5d83bcabb0c58c1`. I record precedenti restano storicamente consultabili nei campi `previous_admissions` dei quattro record aggiornati; quelli non interessati dal refresh sono invariati.

- 14/15 donor E3 precedenti sono risultati identici per coppia source/test sul main corrente. Anna MediaAssetStore ha cambiato source blob e viene ripinnato alla CI exact-main; non va trattato come mera equivalenza.
- Quattro record aggiornati: `anna_media` (refresh), `wonderlog_merge`, `send_upload_bounds`, `cooking_catalog` (nuova evidenza exact-head circoscritta).
- Tre nuovi scope distinti: `frame_bundled_catalog_integrity`, `anna_same_isolate_restore_gc`, `taste_related_recipes`. Non sovrascrivono il donor storico FrameLab editoriale o Anna MediaAssetStore; il matching a livello di app non implica equivalenza dei contratti.
- Totale corrente: **23 Passport, 21 E3 exact-head, 2 E3 source-pinned legacy**. Nessuna promozione Golden E5, nessun consumer dichiarato E4, nessuna modifica alle app o pubblicazione in questo lotto.
- Il gate offline mantiene source/test/path/CI/consumer checks, richiede gli ID esatti di questo lotto e invalida il riuso rapido anche se cambiano i blob delle dipendenze registrate. Le prove storiche non sono cancellate e non autorizzano il codice corrente dopo un cambio del blob.

| Scope aggiornato | Source SHA e prova exact-head | Limite |
|---|---|---|
| Anna media | [26ec24e5](https://github.com/riccardopinato/Agenda-per-Anna/commit/26ec24e5d9f57eca854a6a689c02ea264d8c3e3f), [CI 51498911498](https://github.com/riccardopinato/Agenda-per-Anna/actions/runs/51498911498), cinque test media store nominati, 1.014 Flutter test passati, 11 skipped | Non certifica tutti i percorsi recovery/restore e supporti fisici; scope GC/restore separato |
| Wonderlog merge | [9b1286c8](https://github.com/riccardopinato/Wonderlog/commit/9b1286c8c85ada6c1ae750637d6dbd5379a249ec), [CI 48999912094](https://github.com/riccardopinato/Wonderlog/actions/runs/48999912094), un caso diretto nominato su PENDING_UPLOAD/remote più recente | Non estende la prova a tutto il merge, media, backend o roundtrip |
| Send to PC bounds | [f8512f82](https://github.com/riccardopinato/Send-to-pc/commit/f8512f826d2a5a73ea268375f4d6aa29788fd4da), [CI 50030054105](https://github.com/riccardopinato/Send-to-pc/actions/runs/50030054105), checkout verificato, task Gradle testDebugUnitTest senza filtro PASS; dodici metodi diretti presenti | Nessun log per-metodo, nessuna prova ripresa/ACK/TLS/rete reale |
| Cooking authoring | [90b29a1f](https://github.com/riccardopinato/CookingAnime/commit/90b29a1fdc44f850688162cc064cb9f8a4ce9505), [CI 51364217892](https://github.com/riccardopinato/CookingAnime/actions/runs/51364217892), 162 ricette check CLI, unittest 242 eseguiti (241 passati, 1 skipped) | Corretto il pairing source/test: recipe_authoring_lib.py <-> test_recipe_authoring.py (sette metodi diretti non-skipped nel sorgente); nessuna certificazione di contenuti o sicurezza alimentare |

Gli altri tre nuovi scope sono descritti dai relativi record con i rispettivi test, SHA, job ed esplicite esclusioni. I componenti appartengono al portfolio dell'utente; il riuso interno non costituisce permesso di redistribuzione generico né licenza dei componenti terzi. Resta necessario controllare licenze/dipendenze/adapter e prove specifiche del consumer.
