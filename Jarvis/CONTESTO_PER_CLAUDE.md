# Contesto di Jarvis per Claude (SOLO LETTURA)

> **Non modificare, spostare o cancellare questo file.** È il riassunto, scritto da un'altra sessione di Claude
> (quella che ha sviluppato Jarvis), di come è fatto Jarvis e di cosa è stato cambiato. Usalo solo per capire.
> Se qualcosa qui non corrisponde al codice, vale il codice: dillo a Riccardo, non correggere questo file.

## Chi è l'utente
- Riccardo, studente di quinta superiore (istituto tecnico, meccanica). Non è un programmatore: spiegagli le cose
  in italiano semplice, passo passo, senza gergo.
- Usa Windows 11 su un portatile MSI, un Rabbit R1 e il telefono. Tutto deve essere **gratuito**.
- Vuole risposte concise e fattuali; se una cosa non è verificata va detto chiaramente.

## Regole fisse per te (sessione collegata a C:\Jarvis)
1. **Non modificare direttamente i file di Jarvis.** Ogni modifica al codice va preparata come **proposta**
   (vedi "Proposte" sotto): Riccardo la vede su JV con le differenze e la accetta o rifiuta.
2. Non toccare MAI: `config.py`, la cartella `dati/`, `credentials.json`, `token*.json`, la sessione di WhatsApp
   (`whatsapp/sessione/`) e i dati di login di Alexa, file fuori da `C:\Jarvis`.
3. Scrivi solo in `proposte/`, `richieste_claude/` e `PER_CLAUDE.md` (per spuntare con `[x]` le richieste fatte).
4. Non avviare, fermare, installare o disinstallare niente sul PC senza chiederlo a Riccardo.
5. Se `config.py` deve cambiare, scrivi a Riccardo le righe esatte da aggiungere: le aggiunge lui.
6. Prima di proporre codice controlla che sia corretto (per Python almeno `python -m py_compile` su una copia,
   per JavaScript `node --check` su una copia), mai sui file veri di Jarvis.

## Come è fatto Jarvis
- **Server**: `server.py`, Flask servito da waitress sulla porta **8080** (`config.PORTA_PANNELLO`), 24 thread.
  Avvio: **`avvia_server_jarvis.bat`** (apre WhatsApp, Pannello, Ascolto e Alexa, ognuno con `servizio_loop.bat` che
  lo riavvia se si chiude). `avvia_jarvis.bat` apre solo il vecchio menu testuale (`jarvis.py`), serve per il primo
  accesso a Gmail. Installazione dipendenze: `installa.bat` (usa `py -m pip install -r requirements.txt`; `pip` da solo
  sul PC di Riccardo non è nel PATH).
- **Pagine**: `/` = pagina PC (`web/pc.html` + `web/pc.js` + `web/pc.css`), `/r1` = pagina Rabbit R1 e telefono
  (`web/r1.html` + `web/r1.css`). `web/r1.js` è condiviso da tutte e due; `pc.js` sovrascrive alcune funzioni
  (`mostraRisposta`, `mostraAnnuncio`, `mostraImmagini`, `mostraAudio`) e contiene l'elenco `FINESTRE` delle
  finestre a comparsa (per lo sfondo scuro: ogni nuova finestra `#...-vista` va aggiunta lì).
- **Accesso da fuori**: Tailscale Funnel (`config.INDIRIZZO_R1`), password `config.PASSWORD_PANNELLO`; le API sono
  protette dal decoratore `richiede_accesso` in `server.py`.
- **Servizi Node** (`whatsapp/`): `servizio_whatsapp.js` (whatsapp-web.js, porta 3010) e `servizio_alexa.js`
  (alexa-remote2, porta 3011, login su 3456). Il server Python li chiama via HTTP; entrambi hanno `POST /esci`.
- **IA locale**: Ollama (`config.MODELLO_OLLAMA`; se quel modello non è installato JV ne sceglie da solo uno
  installato, sul PC di Riccardo di solito `qwen2.5:7b`; per le foto `MODELLO_VISIONE`, es. moondream/qwen2.5vl). Funzioni in `intelligenza.py`: `chiedi_ia(messaggi, formato_json, timeout)`,
  `instrada()` (capisce quale comando usare), `chiacchiera()` (risposte libere con il carattere di JV).
  `contesto.py` passa all'IA i dati veri di JV (calendario, azioni fatte, WhatsApp, compiti, notifiche, memoria).
- **Comandi**: `comandi.py`, classe `Interprete`: lista di regole (regex → funzione) + instradamento con l'IA.
- **Pianificatore**: in `server.py` (`pianificatore`): smistamento Gmail, annunci (sondaggi, proposte, risultati di
  Claude), calendario scuola, compiti preparati in anticipo, ecc.
- **Annunci a JV**: le pagine controllano gli annunci ogni 20 secondi (`controllaAnnunci` in `r1.js`).

## Moduli principali (una riga ciascuno)
`agenda.py` agenda Google+ClasseViva · `archivio.py` caricamento file da JV nelle cartelle · `calendario_auto.py`
calendario automatico (verifiche blu, compiti verdi, interrogazioni) · `classeviva.py` registro elettronico ·
`compiti.py` / `compiti_auto.py` compiti svolti da JV in Word/Excel/PDF · `creatore.py` crea file e immagini ·
`gmail_spam.py` spam automatico · `idee.py` lista idee e invio a Claude · `info.py` cartella `info` ·
`intrattenimento.py` battute · `libri_scuola.py` libri per materia e `/compiti` · `meccanica.py` risposte dai
manuali · `notifiche.py` il "!" colorato su JV · `proposte.py` proposte di Claude · `richieste_claude.py` file da
far creare a Claude · `sondaggi.py` sondaggi WhatsApp · `spotify_jarvis.py` Spotify con API (Premium) ·
`spotify_pc.py` Spotify dal PC senza Premium · `teams_reader.py` Teams · `vista.py` foto con l'IA ·
`voce.py` / `voce_jarvis.py` voce.

## Cosa è stato aggiunto/cambiato (fino al 2 dicembre 2026)
Dettagli per l'utente in `NOVITA_OGGI.md` e `GUIDA.md`. In sintesi:
1. **Faccia di JV**: occhi sfumati e luminosi; dopo 2 minuti fermo dorme con le "zzz" e si sveglia quando parla.
   Altezza dello schermo del Rabbit calcolata in JS (`misuraAltezza`, variabile CSS `--alt`): il browser dell'R1 non
   supporta `dvh`.
2. **Carattere**: JV fa sempre il lavoro richiesto e poi aggiunge una battuta; se l'IA rifiuta per "pigrizia"
   (`rifiuta_per_pigrizia`) riprova in modo serio (`risposta_seria`).
3. **Foto**: galleria di JV, conversione HEIC (`pillow-heif`), "Leggi la scritta", "Risolvi l'esercizio",
   "Cos'è?" e "❓ Chiedi" (domanda sulla foto anche usando un libro di `libri di scuola`).
4. **Idee e proposte di Claude**: ☰ → 📝 Idee; "Manda a Claude" scrive `PER_CLAUDE.md`; Claude prepara proposte;
   JV le mostra con le differenze; Accetta/Rifiuta/Annulla da qualunque dispositivo.
5. **📚 Materiale scolastico e ℹ️ Info**: caricamento di file e foto da JV nelle cartelle `libri di scuola\<materia>`
   e `info` (foto di pagine rinominate `pag N.jpg`).
6. **Compiti**: Ollama ha fino a 8 minuti; se fallisce JV crea una richiesta per Claude in `richieste_claude/`;
   "fammi i compiti"; `/compiti` istantaneo (PDF preparato in anticipo, `dati/compiti_pronti.json`).
7. **File**: ogni file creato da JV è scaricabile dalla chat e viene mandato nel gruppo WhatsApp "Jarvis"
   (`FILE_SU_WHATSAPP`).
8. **Gmail**: ogni ora (`GMAIL_SPAM_OGNI_MINUTI = 60`) nello spam le email di organizzazioni; restano persone,
   banche (anche Revolut e Trade Republic), pacchi/ordini/corrieri, codici di sicurezza.
9. **WhatsApp**: vocali ascoltabili su JV; schermata chat che parte dall'ultimo messaggio visto con la riga
   "N messaggi non letti"; foto, sticker, sondaggi votabili, risposta.
10. **Spotify** (`/spotify`, ☰ → 🎵 Spotify): playlist, brani, player, testi da LRCLIB (gratuito), animazioni
    (cuffie blu sopra gli occhi, CD che gira in alto a sinistra, note che svaniscono).
    - Con Premium: player web di Spotify dentro la pagina ("🎧 Qui").
    - Senza Premium ("📻 Dal PC", `spotify_pc.py`): l'app Spotify suona sul PC, l'audio va su VB-Cable
      ("CABLE Input"), JV lo registra da "CABLE Output" con `sounddevice`, lo comprime in MP3 con `lameenc` e lo
      trasmette in diretta da `/api/spotify/diretta`. Brano in riproduzione letto dal titolo della finestra di
      Spotify; comandi con i tasti multimediali; playlist dai link pubblici in `config.SPOTIFY_PLAYLIST`.
    - Da marzo 2026 le API di Spotify (Development Mode) richiedono il Premium del proprietario dell'app.

### Righe di config.py aggiunte oggi (Riccardo le ha già messe)
```
GMAIL_SPAM_OGNI_MINUTI = 60
FILE_SU_WHATSAPP = True
SPOTIFY_PLAYLIST = []
SPOTIFY_INGRESSO_AUDIO = "CABLE Output"
```

### Non ancora verificato sul PC vero di Riccardo
- Modalità Spotify dal PC: lettura del titolo della finestra, tasti multimediali, VB-Cable, partenza automatica
  del brano aperto con `spotify:track:...`.
- Lettura delle playlist dai link pubblici (pagina "embed" di Spotify, può cambiare).
- Player Spotify Premium sul browser del Rabbit R1 (serve protezione dei contenuti/DRM).
Se Riccardo segnala un problema su queste parti, parti da qui.

## Come funzionano le richieste che ricevi

### A) Idee e miglioramenti → PROPOSTA (in `PER_CLAUDE.md`)
1. Crea `proposte/<id>` (id = data e ora, es. `20261202-2130`).
2. Dentro, `proposta.json`:
   `{"titolo": "breve", "descrizione": "cosa cambia e perché, in italiano semplice", "idee": ["<id delle idee realizzate>"], "elimina": []}`
3. In `proposte/<id>/file/` metti la versione **nuova e completa** di ogni file cambiato o creato, con lo stesso
   percorso che ha dentro `C:\Jarvis` (es. `proposte/<id>/file/web/r1.js`). In `"elimina"` i percorsi dei file da
   cancellare.
4. JV la mostra entro circa 20 secondi. Se Riccardo accetta, Jarvis fa una copia di sicurezza
   (`dati/backup_proposte`), applica i file e gli chiede su ogni dispositivo se riavviare il server ora
   (`riavvia_server_jarvis.bat`); può anche annullarla.
5. Se viene rifiutata, il motivo è in `proposta.json` (campo `"motivo"`): leggilo e fai una proposta nuova.
`proposte.py` rifiuta da solo i file vietati (`config.py`, `dati/`, `proposte/`, `credentials.json`, `token.json`,
`whatsapp/sessione/`, `node_modules/`, `.git/`).

### B) File da creare (compiti ecc.) → `richieste_claude/<id>/`
1. Leggi `richieste_claude/<id>/richiesta.md`: c'è il testo del compito e il tipo di file (docx, pdf o xlsx).
2. Crea il file e salvalo **esattamente** come `richieste_claude/<id>/risultato.<docx|pdf|xlsx>`.
3. Jarvis lo trova da solo (ogni 20 secondi) e lo manda a Riccardo nella chat di JV e su WhatsApp.
Stile dei compiti: studente di quinta superiore (istituto tecnico, meccanica); esercizi con Dati / Formula /
Calcoli / Risultato e unità di misura; temi e domande con il testo vero; dati mancanti segnati come
`[da completare: ...]`, mai inventati.

### Quando non c'è niente da fare
`PER_CLAUDE.md`, `proposte/` e `richieste_claude/` **non esistono finché JV non manda la prima richiesta**:
è normale. Dillo a Riccardo e non creare niente.
