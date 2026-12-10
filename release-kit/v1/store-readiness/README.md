# Store Release Readiness 100 — catalogo canonico
Catalogo di 100 controlli in 10 aree. Non sostituisce `release-kit/v1/manifest.schema.json`, `check_manifest.py`, AppLab trusted verifier, prove fisiche o Play Console.

- `controls.json`: ID stabili, testo, mapping dei 14 gate del Release Kit dove esiste sovrapposizione.
- Mapping `manifest_gate`: solo collegamento documentale, mai promozione automatica a PASS verificato.
- AppLab importa questo file come input `--controls`; nessuna copia proprietaria del catalogo.
- `NOT_APPLICABLE` ammesso solo con motivazione; `NOT_VERIFIED` è predefinito.
- Un report con tutti i 100 stati PASS non autorizza distribuzione o pubblicazione senza evidenze indipendenti.

La readiness di Store rimane distinta da build, QA, dispositivo fisico, testing su canale Store e approvazione della Console.

## Google Play Product Requirements — 15 febbraio 2027

I 100 ID restano invariati. PER-03 ora richiede una verifica dei P90
anonymous RSS+swap e bitmap in Android vitals; PER-08 include il controllo
DEX/optimizer (R8 o equivalente), mantenendo gli asset in scope.

- Memoria: P90 giornaliero su 7 giorni, per fascia RAM/stato processo e
  categoria app/gioco; nessun PASS da static analysis o solo emulatore.
- DEX: sopra 10 MB app / 50 MB giochi, >=25% in ciascuna delle metriche
  disponibili: optimization, shrinking, obfuscation del bundle Play.
- Preflight opzionale, non invasivo:
  python3 release-kit/v1/product-quality-2027/inspect_artifact.py path/app.aab --kind app
- Lo script misura soltanto una dimensione DEX locale approssimativa; non misura
  percentuali R8 o Android vitals. All'assenza di prove esterne: NOT_VERIFIED.
- Fonte: https://support.google.com/googleplay/android-developer/answer/18852573

Non aggiungere 2 nuovi gate al manifest né cambiare il totale 100/14.
