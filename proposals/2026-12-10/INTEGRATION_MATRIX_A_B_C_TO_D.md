# D — matrice di integrazione preparatoria (10 dicembre 2026)

**Draft soltanto, nessuna nuova Golden ammessa e nessuna modifica al Master attivo.**  
Baseline Core: `24971bfc4913d4d9be399c138185fb089e30c970`, Master v27, Golden Index v32.

## Evidenze dei cantieri convergenti

| Cantiere | Esito osservato | Implicazione per Core |
| --- | --- | --- |
| A1/A2/A3 | [#198](https://github.com/riccardopinato/Idee-app-Archivi-riferimenti/pull/198), [#199](https://github.com/riccardopinato/Idee-app-Archivi-riferimenti/pull/199), [#200](https://github.com/riccardopinato/Idee-app-Archivi-riferimenti/pull/200) integrate; inventario 44 accessibili, 199 CAP/441 associazioni, 12 `PARZIALE` canoniche | Estendere prima il contratto di *scope completion* senza presentare prove storiche come HEAD corrente; rispettare le 56 decisioni `DA_VALUTARE` già esistenti |
| B1 | [AppLab #256](https://github.com/riccardopinato/AppLab/pull/256) integrata; 24 dossier Source SHA e un FrameLab canonico, World Days owner HOLD preservato | Nessun nuovo Golden Store Readiness: esiste già la candidate, estenderla per anti-drift e responsabilità di pubblicazione |
| B2 | [AppLab #257](https://github.com/riccardopinato/AppLab/pull/257) proposta, non necessariamente mergiata | Un collector GitHub HEAD deve fallire chiuso senza token esplicito, non creare segreti o dichiarare Store PASS. L'eventuale programmazione ricorrente è una fase distinta |
| C1/C2 | [Engines #4](https://github.com/riccardopinato/App-Factory-Engines/pull/4) e [#5](https://github.com/riccardopinato/App-Factory-Engines/pull/5) integrate; 17 ENG referenze, due prove E3 scoped | Drift Core e AlbumPager E3 con i rispettivi test, ma Core `CERTIFIED_DONOR` non ancora aggiornato; non confondere con `CERTIFIED_GOLDEN` |
| C3 | GalleryDrift `pubspec.yaml` pin `564396436d7b6d185b1bcf219ff7d00735b2b91d`; ArtDrift HEAD `dac4e9267dcecb5ebc0d7c22605f42030536c709` | L'adozione Gallery prova la variante pinned precedente, non E5 della versione più recente Art. Servono un upgrade consumer autorizzato e test CI ad hoc |

## Golden Flutter Toolchain — eleggibilità

- ArtDrift [CI #48313495499](https://github.com/riccardopinato/ArtDrift-Infinite-Art-Gallery/actions/runs/48313495499) su commit `dac4e926...` ha superato Flutter test/analyze e build ARM64, ma ha registrato **info di deprecazione/lint** nel core con SDK recente. Sono avvisi di compatibilità tecnica da valutare, non regressioni già provate.
- GalleryDrift [CI #48514621838](https://github.com/riccardopinato/GalleryDrift/actions/runs/48514621838) su `f8b19a...` ha superato i test e il source-pinned core contract. Non si può confrontare il comportamento di Core su HEAD diverse senza riallineare il pin.
- La Golden Toolchain resta DRAFT: servono almeno due piloti di upgrade/toolchain, misure comparable e check ABI/release size; niente cambio globale di Flutter/AGP.

## Golden On-Device AI Model Admission — eleggibilità

- Catalogo AI Models `9c0f41a4df24a8bd593cbedf4c6fe60c00498c1f`: **52 voci, 40 E3 con prova Linux limitata, 11 E0, 1 E2; E4/E5 zero**.
- Native adapter sorgente non equivale a modello commerciale utilizzabile, licenza dei pesi approvata, dispositivo fisico o APK piccolo.
- La Golden resta DRAFT, richiede un pilota Android ARM64 release, diritti di distribuzione modello/label/runtime e dati privati protetti.

## Decisioni di prossima integrazione

1. **Non modificare** `CURRENT.yaml`, Golden Registry/Index, Master Core/moduli o fallback mentre il cantiere D è in sola preparazione.
2. Quando B2 e altre prove consumer sono definitive, redigere una **nuova PR centrale** applicativa con modifiche minime alle sezioni Master v27 pertinenti; rigenerare fallback con `scripts/build_v27_fallback.py --write`, poi `--check` e `scripts/validate_factory.py`.
3. Le due Golden nuove non entrano nel Registry finché non soddisfano i gate specifici e la licenza/compatibilità/performance non è provata. Il fatto che la bozza sia verde in CI non la certifica.
4. Questa matrice è una proposta di convergenza con SHA documentati, non una certificazione cross-app o un via libera Store.
