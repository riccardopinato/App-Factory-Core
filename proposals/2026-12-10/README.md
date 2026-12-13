# D — preparazione non consolidata · 10 dicembre 2026

**Solo bozze su branch; la baseline `main@24971bfc4913d4d9be399c138185fb089e30c970` resta autoritativa.**

L'utente ha avviato A/B/C in parallelo e chiesto di **preparare D senza consolidare**. Questo fascicolo è in `proposals/`, non in `golden/`: le due nuove proposte non hanno ID nel Golden Registry né uno stato di ammissione.

- [Proposta Flutter Toolchain](GOLDEN_FLUTTER_TOOLCHAIN_COMPATIBILITY_v0_PROPOSAL.txt)
- [Proposta On-Device AI Model Admission](GOLDEN_ON_DEVICE_AI_MODEL_ADMISSION_v0_PROPOSAL.txt)
- [Addenda Master v27 non applicate](MASTER_V27_ADDENDA_NOT_APPLIED.txt)
- [Matrice di convergenza A/B/C → D, con prove, limiti e gate](INTEGRATION_MATRIX_A_B_C_TO_D.md)

Dipendenze attive: catalogo [PR #198](https://github.com/riccardopinato/Idee-app-Archivi-riferimenti/pull/198); AppLab [PR #256](https://github.com/riccardopinato/AppLab/pull/256); Engines [PR #4](https://github.com/riccardopinato/App-Factory-Engines/pull/4). I loro risultati e gli HEAD/CI vanno letti prima di integrare Golden o Master.

**Gate di accettazione:** nessuna mutazione di `CURRENT.yaml`, `golden/GOLDEN_REGISTRY.yaml`, `golden/GOLDEN_INDEX_CURRENT.txt`, Master canonico o fallback nella PR preparatoria. Nessuna promozione dei donor; ogni futura PR Core richiede modifiche coerenti al modulo canonico, fallback generato e `validate_factory.py` verde sul commit esatto.

Questa PR preparatoria **non deve essere unita** finché non viene deciso come integrare/superare le proposte e non è stata eseguita la convalida finale.
