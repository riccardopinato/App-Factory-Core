# MODELLO — Data safety / inventario dei flussi (per singola app)

Stato: TEMPLATE / non è un modulo Play Console compilato né certificato.

Per ogni dato o evento:
- Categoria/dato: [es. preferenze, localizzazione, accesso alle app installate]
- Origine: [utente, dispositivo, SDK, backend]
- Finalità: [funzione app / pubblicità / statistiche / sicurezza]
- Locale o trasmesso: [evidenza reale, non ipotesi]
- SDK destinatario: [nome, versione e comportamento effettivo]
- Raccolto/condiviso secondo le definizioni di Google Play: [da verificare]
- Necessario o facoltativo: [da verificare]
- Conservazione/eliminazione: [da verificare]
- Permessi Android pertinenti: [da verificare]
- File, test, artifact e data di controllo: [link o percorso]
- Stato: NOT_VERIFIED / BLOCKED / FAIL / PASS

Controllare anche backup gestiti dal sistema, dati diagnostici, crash analytics, identificatori pubblicitari, login, integrazioni di terzi e SDK introdotti transitivamente. Non compilare Data safety dalla sola intenzione progettuale.
