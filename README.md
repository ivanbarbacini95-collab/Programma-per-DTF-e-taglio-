# Print Studio — Cut & DTF

Applicazione web per scontorno, anteprima su fondo bianco/nero/trasparente, correzioni e preparazione di file EPS/PDF per taglio e stampa DTF.

## Pubblicazione su GitHub Pages

1. Caricare il contenuto di questa cartella nella radice di un repository GitHub.
2. In Settings → Pages, scegliere Deploy from a branch, branch `main`, cartella `/ (root)` e salvare. La disponibilità di Pages per repository privati dipende dal piano GitHub.
3. Aprire l'indirizzo HTTPS mostrato da Pages in Safari. Per installarla: Condividi → Aggiungi alla schermata Home.

La versione web statica elabora le immagini nel browser: scontorno per colore, correzione manuale, anteprima, EPS/PDF e PNG. Non richiede un server. I file compatibili dipendono dal browser; per HEIC/PDF/EPS non decodificabili e per interpretazione AI delle istruzioni usare il server locale.

## Motore AI locale (opzionale)

Nella cartella `local/` sono presenti il server Python originale, la versione HTML abbinata e le istruzioni. Installare le dipendenze `requirements-ai.txt` e avviare `python server.py` da quella cartella. Per dettagli e requisiti leggere `local/LEGGIMI.txt`. Non esporre questo server locale direttamente su Internet: occorrono autenticazione, limiti di risorse e configurazione di produzione. Il motore AI scarica modelli al primo utilizzo e non è stato collaudato end-to-end.

## Stampa

Verificare il nome della tinta spot White e la compatibilità delle separazioni con il RIP prima della produzione. Non tutti i RIP interpretano le separazioni nello stesso modo.