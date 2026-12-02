# Tutorial: le novità di JV di oggi

Prima di tutto installa l'aggiornamento:
1. Chiudi Jarvis (chiudi le finestre nere).
2. Estrai `aggiornamento_oggi.zip` dentro `C:\Jarvis` e scegli **Sostituisci i file**. Il tuo `config.py` non viene toccato.
3. Apri il prompt dei comandi nella cartella `C:\Jarvis` e scrivi `pip install -r requirements.txt` (aggiunge il supporto alle foto HEIC e `lameenc` per Spotify dal PC).
4. Aggiungi queste righe in fondo al tuo `config.py`:
   ```
   GMAIL_SPAM_OGNI_MINUTI = 60
   FILE_SU_WHATSAPP = True
   SPOTIFY_PLAYLIST = []
   SPOTIFY_INGRESSO_AUDIO = "CABLE Output"
   ```
   Se `GMAIL_SPAM_OGNI_MINUTI` c'è già, cambia solo il numero in 60.
5. Riapri Jarvis con **`avvia_server_jarvis.bat`** (apre 4 finestre ridotte a icona: WhatsApp, Pannello, Ascolto, Alexa; non chiuderle). `avvia_jarvis.bat` è solo il vecchio menu testuale.

---

## 1. Faccia di JV sul Rabbit (e sul PC)
**Cosa cambia**
- Gli occhi sono più morbidi e luminosi, con meno contrasto.
- Se non parli con JV per 2 minuti, sbadiglia, chiude gli occhi e compaiono le **zzz**.
- Appena scrivi, parli o arriva un avviso, riapre gli occhi.

**Prova così:** lascia JV fermo 2 minuti, poi scrivi «ciao».

## 2. JV è sempre simpatico, ma fa sempre il lavoro
- JV fa **sempre** quello che chiedi, poi aggiunge una battuta o una presa in giro.
- Se l'IA prova a dire «non ho voglia», JV riprova in modo serio e ti dà la risposta.

**Prova così:** «dimmi le prime 100 parole della Divina Commedia».

## 3. Foto: galleria, testo, domande col libro
- **🖼 Galleria di JV:** tocca **＋** → **🖼 Galleria**. Trovi le foto scattate con JV; con 📁 scegli una foto dal dispositivo. Le foto HEIC dei telefoni vengono convertite da sole.
- **Pulsanti sotto una foto:**

  | Pulsante | Cosa fa |
  |---|---|
  | **Leggi la scritta** | legge il testo della foto, con Ollama |
  | **Risolvi l'esercizio** | risolve l'esercizio fotografato |
  | **Cos'è?** | descrive la foto |
  | **❓ Chiedi** | fai una domanda sulla foto, anche usando un libro |

- **Domanda col libro:** scatta la foto → **❓ Chiedi** → scrivi «rispondi alla domanda 2 usando il libro di meccanica». JV legge la foto e cerca la risposta nei PDF di `libri di scuola\Meccanica`, dicendoti file e pagina.

## 4. 📝 Idee e Claude che migliora JV (con la tua approvazione)
1. Apri **☰ → 📝 Idee e miglioramenti** e scrivi le tue idee. Puoi anche dire a JV «idea: …».
2. Premi **🤖 Manda a Claude le idee nuove**: le idee finiscono in `C:\Jarvis\PER_CLAUDE.md`.
3. Nell'app Claude sul PC, con la cartella `C:\Jarvis` collegata, scrivi: **«fai le richieste in PER_CLAUDE.md»**.
4. Claude **non modifica niente da solo**: prepara una proposta. JV ti avvisa su ogni dispositivo con **🤖 Claude propone…**.
5. Tocca **Vedi la proposta**: vedi le righe aggiunte (verde) e tolte (rosso).
6. Scegli cosa fare:
   - **✅ Accetta:** JV applica le modifiche e si riavvia da solo, in circa 20 secondi.
   - **❌ Rifiuta:** scrivi il perché; Claude lo legge e rifà la proposta.
   - **↩ Annulla:** rimette tutto com'era, anche dopo aver accettato.

Claude non può mai toccare `config.py`, password e dati personali.

## 5. 📚 Materiale scolastico e ℹ️ Info
Dal menu **☰** (PC, telefono, Rabbit):
- **📚 Materiale scolastico:** scegli la materia (＋ per una nuova) e carica PDF, Word, PowerPoint o foto. **Foto di una pagina del libro:** scrivi prima il numero di pagina, così il file diventa `pag 40.jpg` e JV lo trova per /compiti.
- **ℹ️ Info:** carica documenti con informazioni tue. JV li usa **solo** quando dici «prendi da info …».
- **📷 Scatta foto** funziona anche sul Rabbit. **✕** elimina un file.

## 6. Compiti in pochi minuti e /compiti istantaneo
- **Compiti più veloci:** JV fa i compiti su Word, Excel o PDF con Ollama, che ha fino a 8 minuti per compito.
- **Se Ollama non ce la fa:** JV prepara la richiesta per Claude. Su Claude scrivi «fai le richieste in PER_CLAUDE.md». Appena Claude crea il file, ti arriva da solo in chat e su WhatsApp.
- **«fammi i compiti»:** JV svolge subito i compiti nuovi.
- **/compiti:** il PDF con i compiti sul libro arriva **subito**, perché JV lo prepara in anticipo ogni volta che controlla ClasseViva e Teams.

## 7. File scaricabili e gruppo WhatsApp «Jarvis»
- **Da scaricare:** ogni file creato da JV compare nella chat di JV con il pulsante per scaricarlo (sul Rabbit ⬇️).
- **Su WhatsApp:** lo stesso file arriva nel **gruppo WhatsApp «Jarvis»**, dove arrivano anche gli avvisi di JV. Crea il gruppo con quel nome esatto; se non c'è, i file arrivano nella chat «Tu».
- **Per non riceverli su WhatsApp:** `FILE_SU_WHATSAPP = False` in `config.py`.

## 8. Spam automatico ogni ora
Ogni ora JV sposta nello spam le email delle organizzazioni.
- **Restano nella posta:** persone vere, banche (anche Revolut e Trade Republic), pacchi, ordini, corrieri e codici di sicurezza.
- **Per vedere cosa ha spostato:** chiedi «cosa hai messo nello spam».
- **Se sbaglia:** scrivi «non è spam» seguito dal numero dell'email in quell'elenco, per esempio «non è spam 2». L'email torna nella posta in arrivo.

## 9. WhatsApp: vocali e chat come su WhatsApp
- **Vocali:** quando chiedi «leggi whatsapp» o «leggi SIMONI», sotto ai messaggi c'è il lettore ▶ dei vocali. Per quelli vecchi tocca «🎤 Vocale: tocca per ascoltarlo».
- **Chat complete:** apri **☰ → 💬 WhatsApp**, oppure tocca **«Leggi tutta la chat»** dopo «leggi SIMONI».
  - La chat parte dall'**ultimo messaggio che hai visto**. Sotto c'è la riga verde «N messaggi non letti» con quelli nuovi da scorrere.
  - Aprendo la chat, i messaggi diventano letti anche sul telefono.
  - Puoi rispondere, vedere foto e sticker e votare i sondaggi.

## 10. Spotify dentro JV (/spotify)
**Come si usa**
1. Scrivi **/spotify** (oppure «musica», oppure **☰ → 🎵 Spotify**).
2. Si apre l'elenco delle playlist. Tocca una playlist, poi un brano.
3. Sotto c'è il player: ⏮ ⏯ ⏭ e **📜 Testo**, che mostra le parole. Quando possibile, la riga cantata si illumina.
4. Mentre suona, JV mette le **cuffie blu**, in alto a sinistra gira un **CD** e intorno escono **note** che svaniscono.

In alto a destra c'è il tasto che dice dove suona la musica: **🎧 Qui** o **📻 Dal PC**.

**Se hai Spotify Premium (🎧 Qui)**
- Una sola volta, dal PC, apri http://127.0.0.1:8080/spotify/accedi e rifai l'accesso.
- La musica suona direttamente nel dispositivo dove sei.

**Senza Premium (📻 Dal PC)**
L'app Spotify sul PC suona e JV trasmette la musica al Rabbit, al telefono o al browser, come delle cuffiette. Da fare una volta:
1. Installa **VB-Cable** (gratis): https://vb-audio.com/Cable/. Scarica ed estrai, poi tasto destro su `VBCABLE_Setup_x64.exe` → *Esegui come amministratore* → *Install Driver*. Riavvia il PC.
2. Apri Spotify sul PC e fai partire una canzone.
3. Vai in *Impostazioni di Windows → Sistema → Audio → Mixer volume*. Alla riga **Spotify** metti come uscita **CABLE Input**.
4. Copia i link delle tue playlist: in Spotify ⋯ → *Condividi* → *Copia link*. Devono essere **pubbliche**.
5. Incollali in `config.py`:
   `SPOTIFY_PLAYLIST = ["https://open.spotify.com/playlist/...", "https://open.spotify.com/playlist/..."]`
6. Riavvia Jarvis.

Ora tocca un brano su JV: si apre nell'app Spotify del PC e la musica arriva sul dispositivo dove sei. Se il brano si apre ma non parte, JV te lo dice: premi ▶.

**Limiti della modalità dal PC**
- C'è qualche secondo di ritardo.
- Tutti i dispositivi sentono la stessa canzone.
- Con l'account gratuito senti anche la pubblicità.
- «Brani che ti piacciono» non è disponibile.
- La parte su Windows (finestra di Spotify, tasti, VB-Cable) non l'ho potuta provare sul tuo PC.

**Per risentire la musica sulle casse del PC:** nel Mixer volume rimetti Spotify su «Predefinito».

---
I dettagli completi di ogni funzione sono nella **GUIDA.md**, nelle sezioni con lo stesso nome.
