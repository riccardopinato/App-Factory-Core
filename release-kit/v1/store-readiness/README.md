# Store Release Readiness 100 — catalogo canonico
Catalogo di 100 controlli in 10 aree. Non sostituisce `release-kit/v1/manifest.schema.json`, `check_manifest.py`, AppLab trusted verifier, prove fisiche o Play Console.

- `controls.json`: ID stabili, testo, mapping dei 14 gate del Release Kit dove esiste sovrapposizione.
- Mapping `manifest_gate`: solo collegamento documentale, mai promozione automatica a PASS verificato.
- AppLab importa questo file come input `--controls`; nessuna copia proprietaria del catalogo.
- `NOT_APPLICABLE` ammesso solo con motivazione; `NOT_VERIFIED` è predefinito.
- Un report con tutti i 100 stati PASS non autorizza distribuzione o pubblicazione senza evidenze indipendenti.

La readiness di Store rimane distinta da build, QA, dispositivo fisico, testing su canale Store e approvazione della Console.
