# JARVIS / JV — Installazione completa (versione nuova)

Segui i passaggi in ordine. Tutto è gratuito.

## 1. Programmi (una volta sola)
1. **Python 3** da python.org → durante l'installazione spunta **"Add python.exe to PATH"**.
2. **Node.js LTS** da nodejs.org (opzioni predefinite).
3. Libera almeno **10 GB** sul disco (20 GB se installi anche l'IA).

## 2. Jarvis
1. Estrai `Jarvis.zip` (tasto destro → Estrai tutto).
2. Copia la cartella **`Jarvis`** in **`C:\Jarvis`** (non sul Desktop, non in OneDrive).
3. Doppio clic su **`C:\Jarvis\installa.bat`** → aspetta "Installazione completata".
4. Doppio clic su **`C:\Jarvis\installa_whatsapp.bat`** → aspetta "Installazione completata".
   Se dice "file bloccati": riavvia il PC e rilancialo.

## 3. Google (Gmail, Calendar, Drive)
1. **console.cloud.google.com/auth/clients** → controlla in alto il progetto ("My First Project").
2. **+ Crea client** → **App desktop** → nome `Jarvis` → **Crea** → **Scarica JSON**.
3. Rinomina il file in **`credentials.json`** e mettilo in **`C:\Jarvis`**.
4. Doppio clic su **`avvia_jarvis.bat`** → scrivi `1` → nel browser scegli l'account, "Continua", **spunta tutto**.
   (Errore 403: aggiungi il tuo Gmail in console.cloud.google.com/auth/audience → Utenti di test.)

## 4. Impostazioni
Apri **`C:\Jarvis\config.py`** con il Blocco note e scrivi almeno:
- `NOME_UTENTE = "Riccardo"`
- `CITTA_METEO = "Idro"`
- `PASSWORD_PANNELLO = "una-password-lunga-almeno-12"`
Salva (Ctrl+S).

## 5. IA (per capire tutto quello che dici)
- Doppio clic su **`C:\Jarvis\installa_ollama.bat`** (sul PC dove gira Jarvis, es. il Msi): installa Ollama, sceglie e scarica il modello giusto, lo imposta da solo.
- In alternativa (PC lento): chiave gratuita da **aistudio.google.com/apikey** → in `config.py`: `GEMINI_API_KEY = "..."` e `IA_PREFERITA = "gemini"`.
- Anche senza IA JV capisce errori di battitura, sinonimi e frasi dette a modo tuo.

## 6. Manuali
Copia i tuoi **PDF** (o Word, .txt) in **`C:\Jarvis\manuali`**. JV li legge da solo entro 30 secondi e li usa per rispondere, citando la fonte. Molti libri insieme: cartella `C:\Jarvis\da_importare` + comando `importa i libri`.

## 7. Avvio
1. Doppio clic su **`C:\Jarvis\avvia_server_jarvis.bat`** (4 finestre nere ridotte a icona: non chiuderle).
2. Apri Chrome o Edge su **localhost:8080** → password → **JV per PC**.
3. Icona **Installa** nella barra dell'indirizzo → JV diventa un'app.
4. Avvio automatico: Win+R → `shell:startup` → collegamento a `avvia_server_jarvis.bat`.

## 8. WhatsApp
In JV: **⚙ → 🟢 Collega WhatsApp (QR code)** → sul telefono WhatsApp → ⋮ → Dispositivi collegati → Collega un dispositivo → inquadra.

## 9. Usare JV
- Scrivi e premi Invio, oppure **🎤 microfono**: detti la frase (le parole compaiono nella barra mentre parli), poi controlli e premi ↑. Se non va: scrivi `prova microfono`.
- **Tasto arancio con le onde**: conversazione a voce continua. Quando è accesa la barra diventa **rossa** con la scritta "Ti ascolto…"; parli e JV risponde a voce; di' **"basta"** o tocca di nuovo il tasto per chiudere.
- **⇄** sposta JV a destra/sinistra, **⚙** impostazioni, **☰** conversazioni e giochi (`/gioco`).

## 9b. Scuola
- **ClasseViva**: localhost:8080/pannello → Compiti → codice e password → Collega ClasseViva.
- **Libri**: metti PDF e foto dei libri in `C:\Jarvis\libri di scuola\<materia>` (la cartella si crea al primo avvio). Scrivi `/compiti` per il PDF con compiti e pagine del libro.
- **Info personali**: file in `C:\Jarvis\info`, usati solo quando dici "prendi da info ...".

## 10. Rabbit R1 (quando vuoi)
1. Installa **Tailscale** sul PC → nel Prompt dei comandi: `tailscale funnel --bg 8080` → copia l'indirizzo `https://....ts.net`.
2. In `config.py`: `INDIRIZZO_R1 = "https://....ts.net"` → riavvia Jarvis.
3. Sul PC apri **localhost:8080/r1/installa** → sul R1 inquadra il QR con la fotocamera.

## Altro
- Pannello classico (Teams, ClasseViva, Spotify, Alexa, Discord, GitHub, Msi, compiti): **localhost:8080/pannello**. Dettagli: `DA_FARE.md` e `GUIDA.md`.
- Se qualcosa non va: foto della finestra nera "JARVIS - Pannello" o "JARVIS - WhatsApp".
