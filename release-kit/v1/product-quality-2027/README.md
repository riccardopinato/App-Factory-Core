# Google Play Product Requirements — febbraio 2027

**Fonte di policy verificata:** 10 dicembre 2026.
**Prima applicazione/enforcement possibile:** 15 febbraio 2027.
**Tipo:** preflight di triage, non un'ulteriore authority di release.

Fonti primarie:
- [Annuncio del 9 dicembre 2026](https://support.google.com/googleplay/android-developer/answer/19029379)
- [Memory Usage & DEX Optimization, tabelle correnti](https://support.google.com/googleplay/android-developer/answer/18852573)
- [Calendario ufficiale](https://support.google.com/googleplay/android-developer/table/12921780)

## 1. Memoria: misurazione reale, non lint

Google Play valuta il **P90 giornaliero su una finestra mobile di 7 giorni**
per **anonymous RSS + swap** e **bitmap memory**. Le soglie **non sono un
numero universale**: dipendono da categoria (app/gioco), fascia RAM,
app state e metrica. Si applicano a telefoni/tablet; le metriche sono
riportate da Android 16+ quando disponibili.

L'evidenza per PER-03 deve includere app/package, release, periodo,
app state, RAM tier, P90 e soglia ufficiale vigente per quella fascia.
Fonte probatoria: **Android vitals in Play Console**, oppure reporting API
con accesso autorizzato. Esplorare profiler/heap dump/Perfetto, immagini
downsampled, cache controllate e onTrimMemory per correggere problemi.
**Nessun dato Vitals = NOT_VERIFIED**, non automaticamente FAIL o PASS.

Per canvas/gallerie (Art Drift, Gallery Drift, FrameLab) conviene dare
precedenza a decode a dimensione vista, memoria bitmap e sgombero cache
quando l'interfaccia si nasconde. Non modificare per supposizione:
raccogliere una misura e riprodurre le condizioni prima del fix.

## 2. DEX: triage ZIP e conferma in Console

Requisito di Google Play, **su tutti i form factor**, se dimensione DEX
ufficiale supera 10 MB per app o 50 MB per giochi:
almeno **25% in ciascuna metrica disponibile** fra optimization,
shrinking e obfuscation. Le metriche non disponibili NON si inventano.
R8 è consigliato, non l'unica implementazione possibile.

Il preflight facoltativo non crea un build:

    python3 release-kit/v1/product-quality-2027/inspect_artifact.py \
      /path/to/candidate-release.aab --kind app

L'output JSON riporta hash SHA-256 del file, nomi class*.dex, somma delle
dimensioni ZIP *uncompressed* e un **indicatore locale** sopra/sotto la
soglia decimale. Non è equivalente alla misurazione di Google sul
bundle effettivamente caricato: restano da leggere la dimensione DEX
e le percentuali optimization/shrinking/obfuscation in **App bundle explorer**.

Né l'esistenza di R8/ProGuard né `minifyEnabled=true` garantisce >=25%.
Nemmeno un APK debug, una stima locale bassa o CI GREEN danno PASS.
Non aggiungere SDK, runner, emulatori o AAB a ogni normale PR source-only.

## 3. Requisiti di prova e decisione

| Prova | Autorità minima | Senza prova |
| --- | --- | --- |
| Artifact esatto | Repo + source SHA, package, variant, versionCode, SHA-256 AAB | NOT_VERIFIED |
| DEX dimensione + metriche % | Play Console App bundle explorer sul bundle caricato | NOT_VERIFIED |
| Memoria P90 per fascia/stato | Android vitals, finestra e threshold | NOT_VERIFIED |
| QA su device e conservazione dati | Golden Release Reality / QA fisica indipendente | NOT_VERIFIED |
| Pubblicazione o rimedio policy | Play Console e approvazione del titolare | NON ESEGUITO |

Non confondere l'utility con un PASS certificato: serve unicamente a decidere
dove concentrare l'ottimizzazione. Restano **100 controlli Store/14 gate
Release Kit** senza nuovi manifest e senza dichiarazioni automatiche di
conformità. La policy sui sigilli governativi citata nell'email è applicabile
solo se l'app usa segni/asset che possono indurre in errore.

**Aggiornare le soglie dal documento Google vigente prima della submission.**
