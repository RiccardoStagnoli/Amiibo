# JARVIS – Guida di installazione (Windows 11)

Jarvis gira su un **PC che fa da server** (sempre acceso). Funzioni:

1. **Pannello futuristico** nel browser (`http://localhost:8080`), che si apre dicendo **"Jarvis attivazione"** al microfono del PC.
2. **Voce** in stile "vecchio saggio maestro": tono basso, lento, frasi con verbo e soggetto invertiti ("Nuovi messaggi, tre tu hai").
3. **WhatsApp**: legge i messaggi (escluse le chat che scegli), risponde, inoltra, vota nei sondaggi. La **segreteria automatica** risponde solo alle chat che decidi tu.
4. **Gmail** in sola lettura.
5. **Meccanica**: risposte basate **solo** sul manuale nella cartella `manuali`.

Costo: zero. Python, Node.js, Vosk (riconoscimento vocale offline), Gmail API e, facoltativo, Ollama sono gratuiti.

Cartella del progetto: **`C:\Jarvis`**

```
C:\Jarvis\
 ├─ avvia_server_jarvis.bat   AVVIA TUTTO (WhatsApp + pannello + ascolto vocale)
 ├─ installa.bat              installa le librerie Python (una volta sola)
 ├─ installa_whatsapp.bat     installa il servizio WhatsApp (una volta sola)
 ├─ servizio_loop.bat         usato da avvia_server_jarvis.bat (non aprirlo)
 ├─ avvia_jarvis.bat          vecchia versione a menu testuale (facoltativa)
 ├─ config.py                 impostazioni (nome, porta, password, frase di attivazione)
 ├─ server.py                 pannello web
 ├─ ascolto.py                attivazione vocale "Jarvis attivazione"
 ├─ accedi_teams.bat          primo accesso a Teams (Fase 12)
 ├─ comandi.py, personalita.py, gmail_reader.py, gmail_pulizia.py, teams_reader.py,
 │  meccanica.py, whatsapp_reader.py, voce.py, jarvis.py
 ├─ msi\                       agente da copiare sul PC Msi (Fase 13)
 ├─ web\                      grafica del pannello
 ├─ whatsapp\                 servizio WhatsApp
 ├─ manuali\                  manuale di meccanica
 ├─ modelli\                  modello vocale italiano (scaricato da solo, ~50 MB)
 ├─ dati\                     messaggi, vocali, impostazioni (creata da sola)
 └─ credentials.json          lo scarichi tu da Google (Fase 3)
```

---

## Fase 1 – Installare Python

1. Apri <https://www.python.org/downloads/windows/> e scarica l'ultima versione di Python 3 per Windows (64-bit).
2. Avvia il file scaricato.
3. Se compare la casella **"Add python.exe to PATH"**, **spuntala**. Poi clicca **Install Now**.
   (Le schermate dell'installer possono cambiare tra una versione e l'altra: accetta le opzioni predefinite.)
4. Verifica: premi `Win + R`, scrivi `cmd`, premi Invio. Nella finestra nera scrivi:
   ```
   py --version
   ```
   Deve comparire `Python 3.x.x`. Se compare un errore, prova `python --version`. Se nessuno dei due funziona, reinstalla Python spuntando "Add python.exe to PATH".

## Fase 2 – Scaricare Jarvis

1. Vai sulla pagina GitHub del repository `riccardostagnoli/amiibo`.
2. In alto a sinistra, nel selettore dei branch, scegli **`claude/jarvis-gmail-reader-k8f67k`**.
3. Clicca il pulsante verde **Code** → **Download ZIP**.
4. Apri lo ZIP scaricato (cartella `Download`) → clic destro → **Estrai tutto**.
5. Dentro la cartella estratta trovi la cartella **`Jarvis`**. Copiala in `C:\` in modo da avere `C:\Jarvis\jarvis.py`.

Per vedere le estensioni dei file (serve nella Fase 3): in Esplora file → **Visualizza** → **Mostra** → spunta **Estensioni nomi file**.

## Fase 3 – Collegare l'account Google (Google Cloud, gratuito)

Jarvis chiede **accesso completo** a Gmail (leggere, archiviare, spam, cestino, eliminazione definitiva), Google Calendar e Google Drive. Non serve carta di credito.

1. Apri <https://console.cloud.google.com/> e accedi con **lo stesso account Gmail** che Jarvis deve leggere. Accetta i termini se richiesto.
2. **Crea il progetto**: in alto clicca il selettore dei progetti → **Nuovo progetto** → Nome: `Jarvis` → **Crea**. Assicurati che in alto sia selezionato il progetto `Jarvis`.
3. **Abilita le tre API** (apri ogni link e premi **Abilita**):
   - Gmail: <https://console.cloud.google.com/apis/library/gmail.googleapis.com>
   - Calendar: <https://console.cloud.google.com/apis/library/calendar-json.googleapis.com>
   - Drive: <https://console.cloud.google.com/apis/library/drive.googleapis.com>
4. **Configura la schermata di consenso**: apri <https://console.cloud.google.com/auth/overview> → **Inizia** (Get started):
   - Nome app: `Jarvis` – Email di assistenza: la tua → Avanti
   - Pubblico (Audience): **Esterno** (External) → Avanti
   - Dati di contatto: la tua email → Avanti
   - Accetta le norme → **Crea**
5. **Aggiungi te stesso come utente di test**: menu a sinistra **Pubblico** (Audience) → sezione **Utenti di test** → **Aggiungi utenti** → scrivi il tuo indirizzo Gmail → **Salva**.
6. **Crea la chiave per Jarvis**: menu a sinistra **Client** (Clients) → **Crea client**:
   - Tipo di applicazione: **App desktop** (Desktop app)
   - Nome: `Jarvis` → **Crea**
   - Nella finestra che compare clicca **Scarica JSON** (Download JSON).
7. Il file scaricato ha un nome tipo `client_secret_123...json`. **Rinominalo in `credentials.json`** e spostalo in `C:\Jarvis`.
   Controlla che non si chiami `credentials.json.json`.

> **Non condividere mai `credentials.json` e `token.json`.** Il file `.gitignore` impedisce che finiscano su GitHub.

## Fase 4 – Installare le librerie

Doppio clic su **`C:\Jarvis\installa.bat`**. Attendi il messaggio `Installazione completata.` e premi un tasto.

Se Windows mostra "Windows ha protetto il PC": **Ulteriori informazioni** → **Esegui comunque**.

## Fase 5 – Primo accesso a Gmail

1. Doppio clic su **`C:\Jarvis\avvia_jarvis.bat`** (menu testuale, serve solo per il primo accesso a Gmail).
2. Scegli `1` e premi Invio.
3. Si apre il browser:
   - scegli il tuo account Gmail;
   - compare "**Google non ha verificato questa app**": è normale, l'app è tua. Clicca **Continua** (oppure **Avanzate** → **Vai a Jarvis**);
   - spunta **tutti** i permessi richiesti (Gmail, Calendar, Drive) → **Continua**;
   - compare `The authentication flow has completed`: chiudi la scheda e torna alla finestra di Jarvis.
4. Jarvis mostra le email. Scrivi il numero di un'email per leggerla, Invio vuoto per tornare al menu.

Jarvis salva l'accesso in `C:\Jarvis\token.json`. **Se avevi già fatto l'accesso con la versione precedente**, Jarvis lo chiede di nuovo da solo perché i permessi sono cambiati. Con l'app in modalità "Test", Google fa scadere l'accesso dopo **7 giorni**: Jarvis riapre il browser da solo e ripeti il punto 3.

### Menu

| Tasto | Funzione |
|---|---|
| 1 | Email non lette (Posta in arrivo) |
| 2 | Ultime email (Posta in arrivo) |
| 3 | Ricerca in tutta la casella. Usa la stessa sintassi di Gmail: `from:amazon`, `subject:fattura`, `after:2026/11/01`, `has:attachment` |
| 4 | Domande di meccanica |
| 5 | Rileggi i messaggi WhatsApp di oggi |
| 0 | Esci |

Leggere un'email con Jarvis **non** la segna come letta.

## Fase 6 (opzionale) – Risposte discorsive con Ollama

Senza Ollama, alla domanda di meccanica Jarvis mostra i 4 passaggi del manuale più pertinenti, testuali.
Con Ollama, Jarvis scrive una risposta in italiano **usando solo quei passaggi** e indica le fonti `[1]`, `[2]`...

1. Scarica e installa Ollama da <https://ollama.com/download> (versione Windows).
2. Apri il Prompt dei comandi (`Win + R` → `cmd` → Invio) e scrivi:
   ```
   ollama pull gemma2:2b
   ```
   Scarica il modello (circa 1,6 GB). Va fatto una volta sola.
3. Ollama resta attivo in background (icona vicino all'orologio). Riavvia Jarvis.

Per usare un altro modello, modifica `MODELLO_OLLAMA` in `C:\Jarvis\config.py` con il Blocco note.
Requisiti hardware indicativi: almeno 8 GB di RAM. Su PC lenti la risposta può richiedere decine di secondi.

## Fase 7 – Servizio WhatsApp

> **Rischio da conoscere prima:** il servizio usa `whatsapp-web.js`, una libreria **non ufficiale** che collega il tuo WhatsApp come se fosse WhatsApp Web. È gratuita, ma **viola i termini di servizio di WhatsApp**: il tuo numero può essere **sospeso o bannato**. Usala a tuo rischio.

1. Installa **Node.js** (gratuito): <https://nodejs.org/> → versione **LTS** per Windows → opzioni predefinite.
2. Doppio clic su **`C:\Jarvis\installa_whatsapp.bat`** e attendi `Installazione completata.` (alcuni minuti).

## Fase 8 – Avviare Jarvis come server

1. Doppio clic su **`C:\Jarvis\installa.bat`** (di nuovo: aggiunge pannello e riconoscimento vocale).
2. Doppio clic su **`C:\Jarvis\avvia_server_jarvis.bat`**. Si aprono 3 finestre ridotte a icona: **WhatsApp**, **Pannello**, **Ascolto**. Non chiuderle: se un servizio si ferma, riparte da solo dopo 15 secondi.
   Al primo avvio la finestra "Ascolto" scarica il modello vocale italiano (~50 MB).
3. Apri **<http://localhost:8080>** → sezione **Impostazioni** → compare il **codice QR**. Sul telefono: WhatsApp → **Dispositivi collegati** → **Collega un dispositivo** → inquadralo. Va fatto una volta sola.
4. Se Windows chiede di consentire l'accesso alla rete a Python o Node.js, consenti solo le **reti private**.

### Attivazione vocale

- Di' chiaramente **"Jarvis attivazione"** vicino al microfono del PC: si apre il pannello a tutto schermo e Jarvis ti fa il **rapporto**:
  1. saluto;
  2. messaggi lasciati in segreteria, letti uno per uno;
  3. chat WhatsApp con messaggi non letti (fino a 5 chat, ultimi 5 messaggi ciascuna), escluse le chat escluse;
  4. numero di email non lette.
- Il riconoscimento avviene **sul PC, senza internet**: l'audio non viene inviato a nessuno.
- Per cambiare la frase: `FRASE_ATTIVAZIONE` in `config.py` (solo parole italiane comuni o "jarvis").
- Il pannello si apre con Microsoft Edge (o Chrome: `BROWSER = "chrome"` in `config.py`) in una finestra dedicata.
- Se il browser blocca la voce compare la scritta *"Tocca lo schermo per attivare la voce"*: cliccala una volta.
- Con il pannello aperto, i nuovi messaggi in segreteria vengono annunciati a voce appena arrivano (controllo ogni 20 secondi).

### La voce "da saggio maestro"

Jarvis parla con frasi invertite ("Inviato, il messaggio è") e con tono basso e lento. **Non** è la voce originale di Yoda: quella appartiene ai suoi doppiatori e a Lucasfilm e non è disponibile gratis né legalmente clonabile. È un effetto ottenuto con le voci italiane di Windows.

In **Impostazioni → Voce** puoi:
- scegliere la voce. Per l'effetto migliore usa una voce **non "Natural"** (es. Microsoft Elsa o Cosimo): le voci "Natural" ignorano il tono;
- regolare **tono** (più a sinistra = più profondo) e **velocità**;
- attivare o spegnere la parlata da saggio maestro;
- premere **Prova voce**.

Mancano voci italiane? Impostazioni di Windows → **Ora e lingua** → **Voce** → **Aggiungi voci** → Italiano.

### WhatsApp dal pannello

| Azione | Dove |
|---|---|
| Leggere una chat | Sezione WhatsApp → clic sulla chat |
| Rispondere | Scrivi in basso e premi **Invia**. Con **Rispondi** sotto un messaggio rispondi citandolo. **Mic** = dettatura (in Edge/Chrome, usa il servizio vocale online del browser) |
| Inoltrare | **Inoltra** sotto il messaggio → spunta le chat → **Inoltra** (funziona verso chat con cui hai già scritto) |
| Votare un sondaggio | Seleziona l'opzione sotto il sondaggio → **Vota** |
| Escludere una chat | Apri la chat → **Escludi chat**. Jarvis non la legge, non la annuncia e non le risponde. Per riammetterla: Impostazioni → Chat escluse → **Rimuovi** |
| Farsi ascoltare un messaggio | **Leggi** sotto il messaggio |

### Segreteria automatica (solo dove decidi tu)

In **Impostazioni → Segreteria automatica** scegli:
- **Solo le chat che scelgo io** (predefinito): attivala per una chat aprendola e spuntando **Risposta automatica**;
- **Tutte le chat private** (tranne le escluse);
- **Nessuna**.

Nelle chat con risposta automatica Jarvis scrive:
*"Riccardo non è al momento raggiungibile, cosa volevi dirgli? Scrivi il tuo messaggio (anche più messaggi o vocali) e poi invia 1 per finire il messaggio."*
Registra tutto fino al messaggio `1`, poi ringrazia. Senza `1`, chiude dopo 15 minuti di silenzio. Alla stessa persona l'avviso viene ripetuto al massimo ogni 3 ore. Le **chiamate WhatsApp** di quelle chat vengono rifiutate con un messaggio che invita a scrivere. I gruppi non ricevono mai risposte automatiche.
Testi e tempi: sezione `IMPOSTAZIONI` all'inizio di `C:\Jarvis\whatsapp\servizio_whatsapp.js`.

## Fase 9 – Il PC server

1. **Non far andare in sospensione il PC:** Impostazioni → **Sistema** → **Alimentazione** → *Schermo e sospensione* → sospensione **Mai** (lo schermo può spegnersi).
2. **Avvio automatico all'accensione:** `Win + R` → `shell:startup` → Invio. Nella cartella che si apre crea un collegamento a `C:\Jarvis\avvia_server_jarvis.bat` (clic destro sul file → *Mostra altre opzioni* → *Crea collegamento*, poi sposta il collegamento lì).
3. **Accesso automatico a Windows** (facoltativo, perché i programmi partono solo dopo il login): se il PC ha una password, l'avvio automatico funziona solo dopo che hai effettuato l'accesso.
4. **Usare il pannello dal telefono o da un altro PC della stessa rete Wi-Fi** (facoltativo):
   - in `config.py` imposta `HOST_PANNELLO = "0.0.0.0"` e una password lunga in `PASSWORD_PANNELLO` (senza password il server non parte);
   - scopri l'indirizzo del server: Prompt dei comandi → `ipconfig` → riga *Indirizzo IPv4* (es. `192.168.1.20`);
   - dal telefono apri `http://192.168.1.20:8080`.
   - **Non** aprire la porta 8080 sul router verso internet: il collegamento non è cifrato.
5. Il microfono per l'attivazione vocale deve essere collegato al **PC server**.

## Fase 10 – Chiamate normali al cellulare (Vodafone): NON automatizzabili gratis

Non esiste un servizio gratuito che risponda al tuo numero di cellulare, faccia ascoltare un messaggio, registri e si fermi premendo `1`.

- **Segreteria Vodafone:** puoi registrare tu il saluto (*"Riccardo non è al momento raggiungibile..."*) chiamando il **42020**. Però non ho trovato una funzione Vodafone che mandi i messaggi via email, quindi Jarvis **non** può leggerli. Le fonti consultate indicano anche un possibile costo di 1,50 €/giorno quando la segreteria viene usata, salvo offerte che la includono. Verifica al 190.
- **Alternativa che fa esattamente quello che vuoi (a pagamento):** inoltrare le chiamate senza risposta verso un numero Twilio che legge il messaggio, registra, si ferma con `1` e manda la registrazione a Jarvis. Ha un costo mensile più i minuti e per un numero italiano servono documenti d'identità.

## Fase 11 – Google: pulizia spam e spazio

Sezione **Google** del pannello:
- **Spazio account**: quanto occupano Gmail, Drive e Foto.
- **Analizza posta in arrivo**: Jarvis assegna a ogni email un punteggio da 0 a 100%.
  - **≥ 90%**: preselezionata (bordo rosso): pubblicità o spam quasi certi.
  - **60–89%**: mostrata ma **non** selezionata (dubbia).
  - sotto 60%: ignorata.
  - Non tocca **mai**: email con stella o importanti, mittenti a cui hai scritto almeno una volta, mittenti in `MITTENTI_PROTETTI` (`config.py`, es. `["scuola.it", "banca.it"]`).
  - Il punteggio è calcolato con regole (categoria Promozioni di Gmail, link di disiscrizione, mittenti noreply/newsletter, parole tipo "sconto", "-50%"). **Non è una probabilità misurata**: controlla la lista prima di confermare.
- Pulsanti: **Archivia** (toglie dalla posta in arrivo), **Segna come spam**, **Sposta nel cestino**.
- **Email pesanti**: email oltre 5 MB e più vecchie di un anno (di solito allegati), per liberare spazio.
- **Svuota cestino Gmail**: elimina **definitivamente** tutto il cestino. Irreversibile; Jarvis chiede conferma. Senza svuotarlo, Gmail lo svuota da solo dopo 30 giorni.

Comandi utili nella barra: `pulisci la posta`, `spazio account`, `agenda`, `aggiungi al calendario: dentista domani alle 15` (data e ora le interpreta Google: verifica sempre l'evento creato), `cerca su drive verifica di storia`.

## Fase 12 – Teams (messaggi dei professori)

Jarvis usa Microsoft Graph (gratuito) con il **tuo** account della scuola. Limiti reali, da sapere prima:
- Molte scuole **impediscono** agli studenti di autorizzare app esterne. Se al punto 5 compare "Approvazione dell'amministratore necessaria", Teams via Jarvis non è possibile senza il permesso della scuola: usa l'alternativa in fondo.
- Jarvis legge sicuramente solo le **chat** (private e di gruppo). I **post nei canali** dei corsi richiedono un permesso che solo l'amministratore della scuola può concedere (`TEAMS_LEGGI_CANALI`, lasciato a `False`).

1. Vai su <https://entra.microsoft.com> (o <https://portal.azure.com>) e accedi con un account Microsoft **personale** (es. Outlook/Hotmail). Se ti chiede di creare una directory o un abbonamento gratuito, segui la procedura. *Dati insufficienti per verificare se per tutti gli account è richiesta una carta: alcuni utenti la vedono chiesta per l'abbonamento Azure gratuito.*
2. **Registrazioni app** (App registrations) → **Nuova registrazione**:
   - Nome: `Jarvis`
   - Tipi di account supportati: **Account in qualsiasi directory organizzativa e account Microsoft personali** (multi-tenant)
   - URI di reindirizzamento: lascia vuoto → **Registra**.
3. Copia l'**ID applicazione (client)** e incollalo in `config.py` → `TEAMS_CLIENT_ID = "..."`.
4. Menu **Autenticazione** → in fondo **Consenti flussi client pubblici** → **Sì** → **Salva**.
5. In `config.py`, in `TEAMS_PROFESSORI` scrivi i cognomi dei prof, es. `["Rossi", "Bianchi"]` (lista vuota = tutti i messaggi).
6. Doppio clic su **`C:\Jarvis\accedi_teams.bat`**: compare un codice. Apri <https://microsoft.com/devicelogin>, inserisci il codice, accedi con l'**account della scuola** e accetta.
7. Riavvia `avvia_server_jarvis.bat`. Da ora i nuovi messaggi dei prof vengono letti nel **rapporto** all'attivazione e nella sezione **Teams**.

**Alternativa se la scuola blocca l'accesso:** in Teams → Impostazioni → Notifiche, attiva le **notifiche via email** per i messaggi persi. Se l'email della scuola è inoltrabile, inoltra quelle notifiche al tuo Gmail: Jarvis le leggerà come email (comando `leggi la posta`).

## Fase 13 – Controllo del PC "Msi"

Sul PC Msi gira un piccolo **agente** che si collega al server e riceve i comandi. Sul PC Msi non serve aprire porte.

**Sul PC server:**
1. Inventa un token lungo e casuale (almeno 30 caratteri, lettere e numeri) e scrivilo in `config.py` → `TOKEN_AGENTE_MSI = "..."`.
2. Imposta `HOST_PANNELLO = "0.0.0.0"` e una `PASSWORD_PANNELLO` di almeno 12 caratteri (il PC Msi deve raggiungere il server in rete).
3. Prendi nota dell'indirizzo IP del server: Prompt dei comandi → `ipconfig` → *Indirizzo IPv4* (es. `192.168.1.20`).
   Consiglio: nel router assegna al server un **IP fisso** (DHCP statico), altrimenti l'indirizzo può cambiare.
4. Riavvia `avvia_server_jarvis.bat`.

**Sul PC Msi:**
1. Installa Python (Fase 1) anche sul Msi.
2. Copia la cartella `C:\Jarvis\msi` del server sul Msi, ad esempio in `C:\JarvisMsi`.
3. Apri `C:\JarvisMsi\msi_agente.py` con il Blocco note e modifica:
   - `SERVER = "http://192.168.1.20:8080"` (l'IP del server)
   - `TOKEN = "..."` (lo stesso token del server)
   - `COMANDI_LIBERI = False` (lascia così: con `True` Jarvis può eseguire qualsiasi comando del Prompt sul Msi; pericoloso se qualcuno entra nel pannello).
4. Doppio clic su `installa_msi.bat`, poi su `avvia_msi.bat`. Se Windows chiede l'accesso alla rete, consenti le reti private.
5. Avvio automatico: `Win + R` → `shell:startup` → crea un collegamento ad `avvia_msi.bat`.

Nel pannello, il widget **Msi** diventa **ONLINE**. Comandi (barra in alto, oppure a voce):

| Esempio | Cosa fa sul Msi |
|---|---|
| `apri chrome e cerca youtube` | Chrome con la ricerca Google "youtube" |
| `cerca su youtube musica lofi` | Ricerca su YouTube |
| `apri youtube.com` | Apre il sito |
| `apri steam e scarica Portal 2` | Cerca il gioco su Steam e apre la finestra di installazione (va confermata in Steam; i giochi non posseduti vanno prima comprati) |
| `apri discord` / `apri spotify` / `apri <qualsiasi programma del menu Start>` | Apre il programma |
| `screenshot msi` | Mostra nel pannello lo schermo del Msi |
| `blocca msi` / `spegni msi` / `riavvia msi` / `annulla spegnimento` | Spegnimento e riavvio con 60 secondi di preavviso |

Regola del 90%: se il nome del programma o del gioco non corrisponde almeno al 90%, Jarvis **non** apre nulla e propone i nomi simili.

## Fase 14 – Usare Jarvis da qualsiasi dispositivo (anche fuori casa) e Rabbit R1

**In casa (stessa rete Wi-Fi):** Fase 9, punto 4 (`HOST_PANNELLO = "0.0.0.0"` + password), poi apri `http://IP-DEL-SERVER:8080` dal telefono.

**Fuori casa – Tailscale (gratuito per uso personale):** crea una rete privata tra i tuoi dispositivi, senza aprire porte sul router.
1. Crea un account su <https://tailscale.com> e installa Tailscale sul **server**, sul **telefono** e (se vuoi) sul **Msi**, accedendo sempre con lo stesso account.
2. In `config.py` del server: `ACCESSO_REMOTO = True` e `PASSWORD_PANNELLO` di almeno 12 caratteri.
3. Nell'app Tailscale del server leggi l'indirizzo `100.x.y.z`. Dal telefono, con Tailscale attivo, apri `http://100.x.y.z:8080`.
4. Sul telefono: menu del browser → **Aggiungi a schermata Home**: Jarvis si apre come un'app.

**Rabbit R1:** sul R1 non si può installare Tailscale, quindi serve un indirizzo pubblico HTTPS:
1. Sul server, nel Prompt dei comandi: `tailscale funnel --bg 8080`. La prima volta Tailscale può mostrare un link per abilitare HTTPS/Funnel nel pannello di amministrazione: aprilo e conferma, poi ripeti il comando. Tailscale mostra un indirizzo tipo `https://nome-pc.tuo-nome.ts.net`. Con `ACCESSO_REMOTO = True` e la password, chi apre quell'indirizzo deve fare l'accesso. Dopo 5 password sbagliate l'IP viene bloccato per 10 minuti.
2. Indirizzo da usare sul R1: `https://nome-pc.tuo-nome.ts.net/r1`. È una versione dedicata chiamata **JV** (nome corto per lo schermo piccolo; colori caldi con tasto arancio, in stile Claude; va bene anche sul telefono):
   - **faccina**: due occhi che sbattono le palpebre e si guardano intorno. **Bianchi** normale, **verdi** quando ascolta o ha fatto, **rossi** errore, **rossi arrabbiati** quando sbagli tu, **dubbiosi** quando non è sicuro (sotto il 90%), **socchiusi** dopo 3 minuti di inattività. Ogni tanto cambia espressione da sola;
   - comandi per gli occhi: `occhi rossi`, `occhi verdi`, `occhi bianchi`, `occhi arrabbiati`, `occhi felici`, `occhi tristi` (resta così finché non lo cambi);
   - **barra in basso**: `+` allega foto/video (serve una descrizione di almeno 2 parole), campo di testo (risposta scritta), microfono (domanda a voce → risposta a voce), tasto blu = conversazione a voce continua (di' "basta" o "grazie" per chiudere);
   - **menu ☰ in alto a sinistra**: vecchie conversazioni (salvate sul server in `dati/conversazioni.json`, massimo 200), apri, continua o elimina;
   - **carattere da robottino**: voce dolce da piccolo robot, più acuta e veloce ma chiara (`VOCE_R1 = "robottino"` e `VOCE_PIPER_R1 = "it_IT-paola-medium"` in `config.py`, scaricata da sola la prima volta, 63 MB; per una voce maschile metti `"it_IT-riccardo-x_low"`; `VOCE_R1 = "jarvis"` per la voce normale); **quando è arrabbiato la voce cambia**: livello 1 (primo errore) più robotica e secca, livello 2 (irritato) metallica con interferenze, livello 3 (furioso) disturbata con scariche e un pezzetto che "salta" come un disco rotto; intanto gli occhi tremolano come un segnale disturbato. Si calma da solo col tempo o con comandi giusti, bip diversi per felice/arrabbiato/ascolto/sonno; **toccalo sulla faccia** per una carezza (se esageri si arrabbia e resta offeso qualche secondo); `balla` fa un balletto (ogni tanto lo fa da solo); dopo 3 minuti sbadiglia e va in pausa, un tocco lo sveglia; **non sta mai fermo**: anche quando non fai niente la faccia ondeggia e "respira", gli occhi fanno piccoli scatti dello sguardo e si stringono/allargano un po' (micro-movimenti), e anche le facce-meme ondeggiano mentre sono sullo schermo; `occhi azzurri` per il colore da robottino;
   - **insulti composti**: quando sbagli, l'insulto viene costruito in base a cosa hai sbagliato (comando vuoto, incompleto, orario sbagliato, nome inesistente, password...), a cosa hai scritto (lo cita), al suo stato d'animo (se dormiva, se era già nervoso) e a quanti errori hai fatto negli ultimi 30 minuti: più sbagli, più diventa cattivo e dagli occhi rossi passa a restare rosso finché non si calma. Non ripete gli stessi pezzi di seguito. Con `INSULTI_CON_IA = True` li inventa anche l'IA locale (Ollama), ma è più lento. Prende in giro l'errore, mai chi sei;
   - **meme**: nei momenti adatti (non a ogni risposta) la faccia diventa un meme disegnato in stile JV, con il suo suono e, dove c'è, il suo "verso" detto a voce. Le immagini e gli audio originali (protetti da diritto d'autore) non sono usati: disegni, effetti e sottofondi sono rifatti da zero al momento dal browser. Mentre il meme è sullo schermo suona il suo sottofondo (fiamme che scoppiettano, violino triste, allarme, tamburi, folla, ritmo da ballo, grilli...). Il colore della faccia del meme è quello dello stato d'animo che JV aveva prima: bianco normale, verde contento, rosso arrabbiato, azzurro chiaro triste, azzurro robottino, grigio assonnato. Quando li usa:

     | Meme | Quando |
     |---|---|
     | Questo va bene (cane tra le fiamme) | più errori del sistema di fila, server non raggiungibile |
     | Oof | un servizio è spento/offline (es. Msi) |
     | Criceto triste (occhioni + violino) | lo insulti tu ("sei stupido", "fai schifo"...) |
     | Risata con i dentoni, faccia schifata, gatto che urla, occhiata di lato | sbagli più volte di fila (più sbagli, più forte) |
     | Ci risiamo ("ah merda, ci risiamo") | ripeti lo stesso comando sbagliato |
     | Faccia strizzata | "ti amo", "sei bellissimo", tastiera a caso ("asdfgh") |
     | ??? / gatto Huh | comando non capito |
     | Sopracciglio sospetto / sopracciglio + vine boom | non è sicuro al 90%, oppure "davvero?", "sei sicuro?" |
     | Riunione d'emergenza (Among Us) | "ho finito i compiti", "non sono stato io", "giuro" |
     | Occhiata di lato | "dopo", "più tardi", "non ho voglia" |
     | No (Spider-Man) | quando rifiuta qualcosa (es. merge senza "confermo") |
     | Noot noot (Pingu) | quando lo saluti ("ciao", "ehi") |
     | Kowalski, analisi (pinguini di Madagascar) | mentre lavora a comandi lunghi (riepilogo, compiti, guide) |
     | Siuuu | dopo "manda esercizio" andato a buon fine, ogni tanto dopo tanti comandi giusti |
     | Awesome face | "bravo", "grazie mille", "sei un grande" |
     | Momento drammatico (dun dun duuun) | una verifica o interrogazione nuova o vicina |
     | Gatto che balla | quando metti musica su Spotify |
     | Esplosione | quando svuota il cestino o elimina qualcosa |

     Comandi: `meme <nome>` (es. `meme siuuu`), `mostra i meme` (li fa vedere tutti), `fammi ridere` o `barzelletta` (uno a caso).
   - se il browser del R1 non ha il riconoscimento vocale, l'audio viene trascritto **offline dal server** con Vosk (nessun dato esce da casa). *Dati insufficienti per verificare* quale dei due metodi usi il R1.
3. **Installare JV come "creation"** (app web del R1, schermo 240×282):
   - in `config.py` metti `INDIRIZZO_R1 = "https://nome-pc.tuo-nome.ts.net"` (l'indirizzo del punto 1) e controlla che ci sia `PASSWORD_PANNELLO`; riavvia il server;
   - sul PC apri `http://localhost:8080/r1/installa` (Impostazioni → *Installa JV sul Rabbit R1*). Il QR contiene: nome `JV`, indirizzo con una chiave di accesso, icona e colore della scheda (arancio);
   - sul R1 apri la fotocamera e inquadra il QR, poi conferma l'installazione. JV si apre ed entra **senza password** grazie alla chiave;
   - sul R1 JV usa il **microfono del R1** (riconoscimento vocale del dispositivo). **Tasto laterale**: clic = conversazione a voce on/off; tieni premuto = parla, rilascia = invia. **Rotella**: scorre il testo, il menu e le conversazioni;
   - il R1 ricorda l'indirizzo installato: per aggiornare, apri di nuovo la pagina di installazione (il QR cambia da solo) e riscansiona;
   - **sicurezza**: chi ha il QR entra in Jarvis. Non condividerlo; se serve, *Nuova chiave* annulla tutti i QR vecchi.
   - *Non verificato su un R1 reale*: il formato del QR (`title`, `url`, `description`, `iconUrl`, `themeColor`) e i comandi del R1 (`CreationVoiceHandler`, `sideClick`, `longPressStart`, `scrollUp/scrollDown`) vengono da un progetto della comunità (github.com/andr3w-hilton/rabbit-r1-creations-public), non dalla documentazione ufficiale di Rabbit. Dati insufficienti per verificare se la riproduzione audio della voce di JV funziona dentro il R1: se non senti la voce, dimmelo.
4. Per spegnere l'accesso pubblico: `tailscale funnel reset`.

## Fase 15 – Personalità e regole di Jarvis

- **Serio e diretto**: niente saluti di cortesia né complimenti.
- **Regola del 90%** (`SOGLIA_CERTEZZA` in `config.py`):
  - meccanica: risponde solo se il manuale contiene almeno il 90% dei termini della domanda, altrimenti dice *"Dati insufficienti per verificare"*;
  - WhatsApp, programmi, giochi: agisce solo se il nome corrisponde almeno al 90%;
  - pulizia Gmail: preseleziona solo punteggi ≥ 90%.
- **Insulti** (`INSULTI_ATTIVI`): solo quando sbagli tu (comando vuoto o incompleto, chat inesistente, password errata, messaggio vuoto, nessuna opzione selezionata). Mai per errori di Jarvis (servizio spento, rete, ecc.). Per disattivarli: `INSULTI_ATTIVI = False`.
- **Comandi a voce dal PC server**: dopo "Jarvis attivazione" hai 7 secondi per dire il comando. Il modello vocale leggero sbaglia spesso le parole straniere (Chrome, YouTube, Steam). Se capita, in `config.py` imposta `MODELLO_VOSK = "vosk-model-it-0.22"` (più preciso, 1,3 GB da scaricare, usa molta più RAM). Il pulsante **Mic** del pannello usa invece il riconoscimento vocale del browser (online), che di solito è più preciso.
- **Aspetto** (Impostazioni → Aspetto): 4 temi colore, effetti sonori, particelle animate, sequenza di avvio. Pulsante ⛶ in alto per lo schermo intero.

## Fase 16 – Funzioni extra

| Comando | Cosa fa |
|---|---|
| `ricordami tra 20 minuti di studiare storia` | Promemoria. Accetta anche `fra`, `tra un'ora`, `tra mezz'ora`, `alle 18:30 di ...`, `domani alle 8 di ...` |
| `promemoria` / `cancella promemoria` | Elenca o cancella i promemoria |
| `annota comprare olio motore` / `leggi le note` / `cancella le note` | Note veloci |
| `non disturbare per 2 ore` / `fine non disturbare` | La segreteria risponde a **tutte** le chat private per il tempo indicato, poi torna da sola come prima |
| `riepilogo` | Data, meteo, agenda, email non lette, WhatsApp, segreteria, Teams, promemoria di oggi |
| `accendi msi` | Accende il PC Msi tramite la rete (vedi sotto) |
| `modalita gioco`, `modalita studio`, `buonanotte` | **Macro**: più comandi con una frase. Le modifichi in `config.py` → `MACRO` |

- I **promemoria** vengono detti a voce dal pannello aperto e arrivano anche come **messaggio WhatsApp a te stesso** (la chat "Tu" / "Messaggi a te stesso"), quindi li ricevi anche fuori casa. Per disattivarlo: `PROMEMORIA_SU_WHATSAPP = False`.
- Il **riepilogo automatico** arriva ogni giorno all'ora `ORA_RIEPILOGO` (predefinita `"07:00"`), a voce e su WhatsApp. `""` lo disattiva.
- Il **registro attività** (Impostazioni) mostra i comandi eseguiti, gli accessi al pannello e le **password sbagliate** con l'indirizzo IP: se vedi accessi che non riconosci, cambia subito `PASSWORD_PANNELLO`.

**Accendere il Msi dalla rete (Wake-on-LAN).** Funziona di solito solo se il Msi è collegato al router **via cavo**; via Wi-Fi quasi mai.
1. Sul Msi: Prompt dei comandi → `ipconfig /all` → nella scheda **Ethernet** copia l'**Indirizzo fisico** (es. `1C-2B-3D-4E-5F-60`) in `config.py` del server → `MAC_MSI`.
2. Sul Msi: Gestione dispositivi → Schede di rete → la scheda Ethernet → Proprietà:
   - scheda **Risparmio energia**: spunta "Consenti al dispositivo di riattivare il computer";
   - scheda **Avanzate**: imposta "Wake on Magic Packet" su **Abilitato**.
3. Nel BIOS del Msi attiva la riattivazione da rete. Il nome dell'opzione cambia da scheda madre a scheda madre (es. "Wake On LAN", "Resume by PCI-E Device"): *dati insufficienti per indicarti il nome esatto sul tuo modello.*
4. Se non si accende da spento, disattiva l'**Avvio rapido** di Windows: Pannello di controllo → Opzioni risparmio energia → Specifica comportamento pulsanti di alimentazione → togli "Attiva avvio rapido".

## Fase 17 – Jarvis impara da te (sezione Memoria)

Jarvis non "riaddestra" un'intelligenza artificiale: **salva** le informazioni che gli dai (sul server, cartella `C:\Jarvis\dati`) e le **usa** per rispondere, sempre con la regola del 90%. Più gli insegni, più risponde.

**1. Fatti** – barra comandi, a voce o sezione Memoria:
- `ricorda che la mia moto è una Honda CB500 del 2019` → poi `qual è la mia moto?` risponde *"Dalla memoria: ..."*.
- `impara: il prof di matematica si chiama Rossi` · `cosa sai del prof di matematica` · `cosa hai imparato` · `dimentica moto`.
- Le domande **personali** (con *mio, mia, me, io, ho, sono*) cercano **solo** nella memoria, mai nei manuali: Jarvis non risponde "la tua moto" leggendo il libro del 1907.

**2. Documenti** – sezione Memoria → **Carica**: PDF, Word (.docx), .txt, .md, fino a 25 MB.
- Esempi: libretto d'uso e manutenzione della tua moto o auto, appunti, programma delle verifiche.
- Da quel momento le domande (che finiscono con `?`, oppure `domanda: ...`) cercano anche lì e citano la fonte (nome del file e pagina).
- I PDF fatti di **sole immagini** (scansioni) non contengono testo leggibile: Jarvis lo segnala.

**3. Comandi nuovi** – `quando dico buongiorno mamma intendi scrivi a Mamma: buongiorno!`
- Da allora basta dire "buongiorno mamma".
- Jarvis accetta solo comandi che esistono davvero; se sbagli, te lo dice a modo suo.
- Per cancellarlo: `dimentica il comando buongiorno mamma`, oppure **Elimina** nel pannello.

**4. Comandi non capiti** – ogni frase che Jarvis non capisce finisce nella lista *"Comandi e domande che non ho capito"*. Premi **Insegna** e scrivi a quale comando corrisponde. Così Jarvis si adatta al tuo modo di parlare.

Per fare una copia di sicurezza di tutto ciò che Jarvis ha imparato, copia la cartella `C:\Jarvis\dati` su una chiavetta o su Google Drive.

## Fase 18 – Voce di Jarvis e risposte a voce o per iscritto

**Voce.** Jarvis usa **Piper**, una sintesi vocale neurale open source presa da GitHub (`github.com/OHF-Voice/piper1-gpl`). Funziona offline sul PC server e manda l'audio al browser, quindi hai **la stessa voce su PC, telefono e Rabbit R1**.
- Al primo utilizzo il server scarica la voce (28 MB) nella cartella `C:\Jarvis\modelli\voci`.
- In `config.py`:
  - `VOCE_PIPER` = voce: `it_IT-riccardo-x_low` (maschile, predefinita), `it_IT-paola-medium`, `it_IT-serena-medium`, `it_IT-serena-high` (femminili, qualità migliore);
  - `EFFETTO_VOCE = "jarvis"` aggiunge un leggero effetto metallico da assistente (`"nessuno"` per voce pulita);
  - `VELOCITA_PIPER`: 1.0 normale, 1.15 più lenta.
- Pannello → Impostazioni → Voce → **Motore**: "Voce di Jarvis" oppure "Voce del browser" (quella di prima, con tono regolabile).
- **Non è la voce del Jarvis dei film.** Quella è la voce dell'attore Paul Bettany: copiarla con un modello "clonato" significa imitare una persona reale senza il suo consenso, quindi non l'ho usata.

**Risposte.**
- Domande **a voce** (pulsante **Mic**, oppure "Jarvis attivazione" + comando sul PC server) → risposta **a voce** (e anche scritta).
- Domande **scritte** (barra comandi, moduli) → risposta **solo scritta**, senza parlare. Se non sei nella sezione Centrale, compare in una notifica.
- Rapporto, promemoria, riepilogo e pulsanti **Leggi** usano sempre la voce.

## Fase 19 – Foto e video

Sezione **Media** del pannello:
1. Scrivi una **descrizione** (almeno due parole, es. "targa della moto", "lavagna di fisica 26/11").
2. Poi scegli come aggiungere:
   - **Scegli file**: foto (jpg, png, webp, gif, heic, max 25 MB) o video (mp4, webm, mov, max 200 MB);
   - **Scatta foto (telefono)** / **Registra video (telefono)**: apre direttamente la fotocamera del telefono;
   - **Fotocamera / webcam**: anteprima live con **Scatta** e **Registra video** (sul PC con webcam e sul telefono). Funziona solo da `localhost` o da un indirizzo **https** (es. Tailscale, Fase 20); da un indirizzo `http://192.168...` il browser la blocca, ma i due pulsanti "(telefono)" funzionano lo stesso.
3. Nella **Galleria** ogni file ha i pulsanti **WhatsApp** (invia a una chat; oltre 16 MB viene mandato come documento), **Scarica**, **Elimina**.
4. Comandi: `mostrami la foto della targa` (cerca nelle descrizioni con la regola del 90%), `mostra la galleria`.

I file restano sul PC server in `C:\Jarvis\dati\media`.

## Fase 20 – App sul telefono

Jarvis si installa sul telefono come un'**app** (icona nella schermata Home, apertura a schermo intero). Non è un file .apk: è un'app web installabile, ed è il modo gratuito per averla sia su Android sia su iPhone. **Funziona solo se il PC server è acceso**, perché tutte le funzioni girano lì.

**Metodo consigliato (funziona anche fuori casa, con https):**
1. Installa **Tailscale** sul server e sul telefono, con lo stesso account (Fase 14).
2. Sul server, nel Prompt dei comandi: `tailscale serve --bg 8080`. La prima volta può chiederti di abilitare HTTPS nel pannello di Tailscale: apri il link e conferma. Tailscale mostra un indirizzo tipo `https://nome-pc.tuo-nome.ts.net`, visibile **solo** dai tuoi dispositivi.
3. In `config.py`:
   - `ACCESSO_REMOTO = True`;
   - `PASSWORD_PANNELLO` di almeno 12 caratteri;
   - `INDIRIZZO_TELEFONO = "https://nome-pc.tuo-nome.ts.net"`.
   Poi riavvia `avvia_server_jarvis.bat`.
4. Sul PC: pannello → **Impostazioni → App per telefono** → compare un **codice QR**. Inquadralo con la fotocamera del telefono.
5. Installa:
   - **Android (Chrome):** menu **⋮** → **Installa app** (oppure "Aggiungi a schermata Home"). Se compare il pulsante **Installa Jarvis su questo dispositivo** nelle Impostazioni, puoi usare quello.
   - **iPhone (Safari):** pulsante **Condividi** → **Aggiungi alla schermata Home**.
6. Apri l'app dall'icona **Jarvis** e fai l'accesso con la password.

**Solo in casa (senza Tailscale):** `HOST_PANNELLO = "0.0.0.0"` + password. Nel QR compare `http://IP-DEL-SERVER:8080`. Su Android diventa un collegamento nella Home invece di un'app completa (serve https per l'installazione vera), e la webcam live non funziona; tutto il resto sì.

Con il server spento, l'app mostra *"Server non raggiungibile"* con il pulsante **Riprova**.

## Fase 21 – Controllo completo di Chrome (PC Msi)

Jarvis controlla Chrome sul Msi: apre e chiude schede, naviga, legge le pagine, clicca pulsanti e link, scrive nei campi, scorre, mette in pausa i video e mostra lo schermo di Chrome.

**Come funziona.** Usa il Chrome DevTools Protocol, lo stesso degli strumenti di automazione. Da Chrome 136 Google **non permette** questo controllo sul profilo normale di Chrome. Jarvis apre quindi il **"Chrome di Jarvis"**, un profilo separato (cartella `C:\JarvisMsi\chrome_jarvis`).

**Preparazione (una volta):**
1. Sul Msi esegui di nuovo `installa_msi.bat` (aggiunge la libreria `websocket-client`).
2. Riavvia `avvia_msi.bat`.
3. Dal pannello o a voce: `apri chrome`. Si apre una finestra di Chrome nuova.
4. In quella finestra accedi con il tuo **account Google** e attiva la **sincronizzazione**: arrivano segnalibri, password salvate, cronologia ed estensioni. Da quel momento Jarvis lavora con i tuoi siti già loggati.
5. Usa quella finestra come Chrome principale sul Msi (puoi fissarla sulla barra delle applicazioni).

**Comandi** (barra in alto, Mic, o pulsanti nella sezione Msi):

| Comando | Cosa fa |
|---|---|
| `apri chrome` | Apre il Chrome di Jarvis |
| `apri chrome e cerca ...` / `cerca su google ...` / `cerca su youtube ...` | Ricerca in una nuova scheda |
| `nuova scheda youtube.com` / `apri youtube.com` | Apre un sito |
| `schede` | Elenca le schede aperte |
| `passa alla scheda gmail` / `chiudi scheda` / `chiudi la scheda youtube` / `chiudi tutte le schede` | Gestione schede |
| `indietro` / `avanti` / `ricarica la pagina` | Navigazione |
| `scorri giù` / `scorri su` / `vai in fondo` / `vai in cima` | Scorrimento |
| `leggi la pagina` | Ti legge il testo della pagina (a voce se l'hai chiesto a voce) |
| `clicca su iscriviti` | Clicca il pulsante o link con quel testo |
| `digita motori a scoppio e premi invio` / `premi invio` | Scrive nel campo selezionato (o nel primo campo di testo) |
| `pausa` / `riproduci` / `muto` / `a schermo intero` | Video (YouTube e simili) |
| `screenshot chrome` | Mostra nel pannello cosa c'è nella scheda |

**Regola del 90%:** se nessun pulsante o scheda corrisponde almeno al 90% a quello che hai detto, Jarvis non clicca nulla e ti elenca i nomi simili.

**Sicurezza:**
- La porta di controllo di Chrome (9222) è aperta solo sul PC Msi stesso (127.0.0.1), non in rete.
- Qualsiasi programma installato sul Msi però potrebbe usarla mentre il Chrome di Jarvis è aperto: non installare programmi di dubbia provenienza.
- Per disattivare il controllo: `CHROME_CONTROLLO = False` in `msi_agente.py`.

## Fase 22 – GitHub

Jarvis usa l'API ufficiale di GitHub con un **token personale** che crei tu. Il token vale come una password: resta solo sul PC server (`C:\Jarvis\dati\.github_token`) e il pannello non lo mostra mai.

**Creare il token (una volta):**
1. Su github.com: foto profilo in alto a destra → **Settings** → in fondo **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Token name: `Jarvis`. Expiration: a scelta (es. 1 anno; alla scadenza ne crei uno nuovo).
3. Repository access: **All repositories**.
4. Permissions → Repository permissions, imposta **Read and write** su: **Contents**, **Issues**, **Pull requests**; **Read-only** su: **Actions**, **Metadata**.
5. **Generate token** e copialo subito (inizia con `github_pat_`): GitHub non lo mostra più.
6. Pannello Jarvis → sezione **GitHub** → incolla il token → **Collega**. Se il token è sbagliato, Jarvis non lo salva.
7. Per creare repository e leggere le notifiche: le notifiche richiedono un token "classic". *Dati insufficienti per verificare* se i token fine-grained le permettono nel tuo account: se nella sezione compare un errore sulle notifiche, crea invece un token **classic** (stessa pagina → Tokens (classic)) con gli ambiti `repo`, `workflow`, `notifications`.

**Sezione GitHub del pannello:**
- profilo, notifiche (con "segna come lette"), pull request e issue aperte che ti riguardano;
- elenco dei repository con lo stato dell'ultima **build** (GitHub Actions);
- apertura e **modifica di file** con salvataggio (commit) su GitHub;
- nuove issue, commenti, chiusura issue, **unione di pull request** (con conferma).

**Comandi:** `github`, `i miei repository`, `pull request`, `issue aperte`, `stato build jarvis`, `crea issue su jarvis: il microfono non va`, `commenta la pr 5 di jarvis: testato`, `chiudi issue 7 di jarvis`, `leggi il file README.md di Amiibo`, `crea repository privato prova`, `stella a owner/repo`, `cerca su github piper tts`.
- Unire una pull request a voce o per iscritto richiede la parola **confermo**: `unisci la pr 5 di jarvis confermo`.
- Nomi dei repository: regola del 90%. "jarvs" trova "jarvis"; un nome che non corrisponde non fa nulla.

Il rapporto all'attivazione e il riepilogo quotidiano includono le notifiche GitHub non lette. Ogni operazione su GitHub finisce nel **Registro attività**.

## Fase 23 – Esercizi di matematica, meccanica e tecnologia

Jarvis risolve gli esercizi con **calcoli esatti** (libreria SymPy, gratuita): non "indovina" come un'intelligenza artificiale generica. Se un dato è ambiguo o l'esercizio non è riconosciuto, lo dice invece di dare un risultato sbagliato. Mostra sempre i **passaggi**.

**Matematica** (scrivi o detta):
- `risolvi x^2 - 5x + 6 = 0` (mostra Δ e le soluzioni) · `risolvi 2x + 3 = 11` · sistemi: `risolvi x + y = 5; x - y = 1`
- `deriva x^3*sin(x)` · `integra x^2 da 0 a 3` · `integra 1/x` · `limite di sin(x)/x per x che tende a 0`
- `scomponi x^2 - 9` · `espandi (x+1)^3` · `semplifica ...` · `calcola 3/4 + 2^5 * sqrt(2)`
- Si possono usare `sen`, `tg`, `radice di`, `π`, `²`, la virgola decimale.

**Fisica, meccanica, elettrotecnica, tecnologia**: scrivi l'esercizio come sul libro, con i dati e le unità di misura. Esempi provati:
- "Un'auto parte da ferma e accelera a 2 m/s² per 10 s. Che velocità raggiunge?" → 20 m/s
- "Un'auto a 72 km/h frena fino a fermarsi in 4 s. Calcola l'accelerazione." → -5 m/s²
- "Una lampadina da 60 W è alimentata a 230 V. Quale corrente assorbe?" → 0,26 A
- "Due resistenze da 10 ohm e 20 ohm in parallelo. Calcola la resistenza equivalente." → 6,67 Ω
- "Una ruota dentata motrice da 20 denti gira a 1500 giri/min ... ruota condotta da 60 denti. Quanti giri fa la ruota condotta?" → 500 giri/min
- "Un motore eroga una coppia di 50 Nm a 3000 giri/min. Calcola la potenza." → 15708 W
- Forma rapida: `m=10 kg, a=3 m/s^2, F=?`
- Conversioni: `converti 120 km/h in m/s`

Argomenti coperti: moto uniforme e accelerato, caduta libera, dinamica, lavoro/energia/potenza/rendimento, moto circolare, leve e momenti, trasmissioni a ingranaggi, pressione e fluidi, legge di Ohm, potenza ed energia elettrica, resistenze in serie e in parallelo, calorimetria. Jarvis concatena più formule quando serve (es. coppia + giri → frequenza → velocità angolare → potenza).

**Limiti:**
- se due dati hanno la stessa unità e non dici quale è quale (es. due velocità senza "iniziale/finale"), te lo chiede;
- esercizi fuori da questi argomenti, o con figure e grafici, non li risolve: risponde "Dati insufficienti per verificare".

## Fase 24 – Riconoscimento della scrittura a mano

Sezione **Scrittura** del pannello: scrivi col dito o col mouse sulla lavagna, oppure carica/scatta la **foto di un foglio**, poi **Riconosci**.

**Come funziona:**
1. divide l'immagine in righe, parole e **lettere**;
2. riconosce ogni lettera confrontando la forma, la direzione dei tratti, quanto sale e scende rispetto alla riga (è ciò che distingue l da i, d da a, p da o) e la presenza del puntino o degli accenti;
3. se due lettere si toccano, prova i punti di taglio possibili e sceglie la divisione più sicura;
4. ogni parola ha una **certezza**: sotto il 90% prova a correggerla con le parole che conosce. Se resta in dubbio, la evidenzia in arancione e **te la chiede**;
5. quando premi **Conferma e impara**, ogni lettera diventa un nuovo esempio della **tua** calligrafia. Funziona anche se le lettere erano attaccate: Jarvis trova i tagli che corrispondono alla parola giusta. I pattern che si ripetono vengono riconosciuti sempre meglio.

**Per iniziare bene:**
- **Allenamento**: Jarvis ti mostra una lettera alla volta (a–z, 0–9). Scrivila 3–5 volte staccata sulla lavagna e premi **Salva e passa alla prossima**. Bastano 10 minuti per un grosso miglioramento.
- All'inizio Jarvis usa esempi creati dai caratteri "scritti a mano" di Windows (Ink Free, Segoe Print, Comic Sans).

**Risultati delle mie prove** (su caratteri diversi da quelli di partenza, usati come "calligrafia sconosciuta"):
- lettere staccate, tratto normale: dal 51–98% di lettere giuste;
- dopo **3 sole correzioni**, nella maggior parte delle prove si sale fino al 90–96%.
- **Lettere molto spesse e fuse tra loro** (corsivo tutto attaccato): resta debole (20–58%) e chiede spesso.

Una calligrafia vera **non l'ho potuta provare**.

**Limiti:**
- riconosce solo lettere e numeri (non simboli come + = ^);
- foto storte o scure peggiorano il risultato;
- scrivi su sfondo chiaro e uniforme.

Il pulsante **Esegui come comando** manda il testo letto a Jarvis, come se lo avessi scritto nella barra.

## Fase 25 – Compiti dai professori (Teams e posta)

Jarvis controlla ogni 15 minuti (`COMPITI_OGNI_MINUTI`) le chat di Teams, i compiti di Teams, la posta della scuola e Gmail. Quando un professore chiede degli esercizi:
1. ti avvisa (a voce, nel pannello e con un WhatsApp a te stesso) e crea una **bozza** nella sezione **Compiti**;
2. per ogni esercizio prepara **soluzione con i passaggi** (quelli che sa risolvere, Fase 23), **consigli** (formule, metodo, errori da evitare) e **cosa devi fare** (scadenza, pagine del libro, consegna);
3. se è un esercizio **su foglio/quaderno** te lo spiega e ti dà i consigli; la soluzione è nascosta sotto "Soluzione per controllo", così puoi farlo tu e poi verificare;
4. se è da consegnare **in digitale** (chat di Teams, email) prepara la risposta, che puoi modificare.

**Niente viene inviato da solo.** Per inviare:
- prima devi **vedere** la bozza: `mostra esercizio 1` oppure "Vedi bozza" nel pannello. Senza questo passaggio Jarvis rifiuta;
- poi devi dire o scrivere chiaramente **`manda esercizio 1`**. Nel pannello, il pulsante "Manda esercizio" chiede di scrivere esattamente "manda esercizio".

I compiti di **Teams (Assignments)** non si possono consegnare da Jarvis: apri il link "Apri su Teams" e carica la foto o il file.

Comandi: `controlla i compiti`, `compiti`, `mostra esercizio 1`, `consigli 1`, `manda esercizio 1`, `scarta esercizio 1`.

**Impostazioni** (`config.py`):
- `COMPITI_MITTENTI = ["scuola.edu.it"]`: domini o indirizzi dei professori su Gmail.
- `TEAMS_POSTA_SCUOLA = True`: posta della scuola (Outlook).
- `TEAMS_LEGGI_COMPITI = True`: compiti di Teams. *Dati insufficienti per verificare* se la tua scuola concede questi permessi: se dopo averli attivati `accedi_teams.bat` dà errore di approvazione, rimettili a `False`.
- Dopo aver cambiato queste impostazioni esegui di nuovo `accedi_teams.bat`: Jarvis ora chiede anche il permesso di scrivere nelle chat (per "manda esercizio").

**Nota:** consegnare come proprio un lavoro preparato da Jarvis può essere contro le regole della scuola. Usa soluzioni e consigli per capire e verificare.

## Fase 26 – ClasseViva e agenda

**ClasseViva** (registro Spaggiari): nella sezione **Compiti** inserisci codice utente (o email) e password → **Collega ClasseViva**. Se la password è sbagliata, Jarvis non salva niente.
- Le credenziali restano solo sul PC server (`C:\Jarvis\dati\.classeviva.json`).
- ClasseViva **non ha un'interfaccia ufficiale**: Jarvis usa quella delle app, documentata dalla community. Funzionamento con il tuo account **non verificato**; se Spaggiari la cambia potrebbe smettere di funzionare (impostazioni `CLASSEVIVA_*` in `config.py`).
- I **compiti** di ClasseViva diventano bozze nella sezione Compiti, come per Teams: spiegazione, consigli, soluzione per controllo. **Non si inviano**: ClasseViva non lo permette, e Jarvis rifiuta anche "manda esercizio".

**Agenda unificata** (Google Calendar + ClasseViva: compiti, verifiche, interrogazioni, annotazioni):
- ogni giorno, nel **riepilogo** delle `ORA_RIEPILOGO`, Jarvis ti dice per prime le **novità** in agenda e poi i **prossimi impegni dei 7 giorni**;
- ogni volta che compare un **impegno nuovo** ti avvisa subito (a voce dal pannello e con un WhatsApp a te stesso; controllo ogni `COMPITI_OGNI_MINUTI`). Nel **rapporto** dell'attivazione le novità vengono dette **prima di tutto il resto**;
- quando colleghi una fonte per la prima volta, gli impegni già presenti non vengono segnalati come nuovi (niente valanga di avvisi);
- widget **Agenda** nella Centrale con l'etichetta **NUOVO**;
- comandi: `agenda`, `cosa ho in agenda`, `verifiche`.

## Fase 27 – Spotify

1. Vai su <https://developer.spotify.com/dashboard> → accedi → **Create app**:
   - nome `Jarvis`;
   - Redirect URI: **`http://127.0.0.1:8080/spotify/callback`** (esattamente così: Spotify non accetta "localhost");
   - API: **Web API** → **Save**.
2. Copia il **Client ID** in `config.py` → `SPOTIFY_CLIENT_ID = "..."` e riavvia il server.
3. **Dal PC server** apri <http://127.0.0.1:8080/spotify/accedi> e autorizza.
4. Comandi: `metti bohemian rhapsody su spotify`, `metti playlist chill su spotify`, `pausa spotify`, `riprendi spotify`, `prossima canzone`, `canzone precedente`, `volume spotify 40`, `cosa sto ascoltando`. Pulsanti nella sezione **Casa**.

**Limite:** Spotify permette di comandare la riproduzione solo con **Premium**. Senza Premium, `metti ... su spotify` apre Spotify sul PC Msi con la ricerca, e premi play tu. Deve essere aperto un dispositivo Spotify (PC o telefono).

## Fase 28 – Discord

Jarvis usa un **bot** (ufficiale e gratuito), che legge e scrive solo nei server dove lo aggiungi. Controllare il tuo account personale con un programma ("self-bot") è vietato da Discord e può far chiudere l'account: Jarvis non lo fa, quindi non legge i tuoi messaggi privati.
1. <https://discord.com/developers/applications> → **New Application** `Jarvis` → **Bot** → **Reset Token** → copia il token in `config.py` → `DISCORD_BOT_TOKEN`.
2. Nella stessa pagina attiva **Message Content Intent** (serve per leggere il testo dei messaggi).
3. **OAuth2 → URL Generator**: spunta `bot`, poi i permessi **View Channels**, **Send Messages**, **Read Message History**. Apri il link generato e aggiungi il bot al tuo server.
4. In Discord: Impostazioni utente → Avanzate → **Modalità sviluppatore**. Poi tasto destro sul canale → **Copia ID canale**.
5. In `config.py`: `DISCORD_CANALI = {"generale": "123...", "compiti": "456..."}` e riavvia.
6. Comandi: `messaggi discord`, `messaggi discord compiti`, `scrivi su discord compiti: domani porto gli appunti`. Sezione **Casa** del pannello.

## Fase 29 – Alexa, dispositivi di casa e Amazon Music

Amazon **non offre un modo ufficiale** per comandare Alexa da un programma personale. Jarvis usa la libreria open source **alexa-remote2** (non ufficiale): manda ad Alexa comandi scritti, **come se glieli dicessi a voce**. Così controlla tutto quello che controlla la tua Alexa: luci, prese, TV, termostato, tapparelle, robot aspirapolvere e **Amazon Music**, che non ha un'interfaccia pubblica.
1. Esegui di nuovo `installa_whatsapp.bat` (installa anche alexa-remote2). `avvia_server_jarvis.bat` ora apre una quarta finestra "JARVIS - Alexa".
2. **Dal PC server** apri <http://127.0.0.1:3456> e accedi con il tuo account Amazon (anche con il codice di verifica). L'accesso viene salvato in `C:\Jarvis\dati\alexa_cookie.json` e rinnovato da solo.
3. Comandi:
   - `accendi la luce del salotto`, `spegni la tv`, `abbassa le tapparelle`, `imposta il termostato a 21 gradi`;
   - `alexa <qualsiasi cosa>` (es. `alexa, che tempo fa domani`);
   - `metti musica rilassante su amazon music`;
   - `dispositivi`, `annuncia su alexa: la cena è pronta`.
   I nomi dei dispositivi sono quelli che usi con Alexa. "spegni il pc" resta invece un comando del PC Msi.
4. Per usare un Echo preciso invece del primo trovato: variabile di sistema `ALEXA_DISPOSITIVO` con il nome dell'Echo.

**Limiti:** non ufficiale, Amazon può cambiarlo. L'accesso ogni tanto potrebbe essere da rifare (pagina 3456). Funzionamento con il tuo account **non verificato**.

## Fase 30 – Per te: gusti, scoperte, guide e ritratto

Jarvis impara chi sei dai **dati che vede**: cosa ascolti, cosa cerchi, quali giochi scarichi, che domande fai, che guide chiedi, che documenti e foto carichi, a che ora fai le cose, cosa hai in agenda. Tutto resta sul PC server (`C:\Jarvis\dati`). Nella sezione **Per te** puoi vederlo, correggerlo o cancellarlo con un clic.

**Gusti**
- Li impara da solo. Ogni interesse perde peso col tempo se non torna: i gusti cambiano.
- Puoi dirli tu: `mi piace la MotoGP`, `non mi piace il calcio` (non te lo proporrà più), `i miei gusti`.
- 👍 / 👎 sulle scoperte affinano il profilo.

**Scoperte** (Google News, gratuito):
- `novità per me`: notizie sui tuoi interessi più forti. Ogni scoperta dice **perché** te la propone.
- `tienimi d'occhio Honda CB500`: ogni 3 ore controlla le novità su quell'oggetto (uscite, recensioni, prezzi annunciati) e ti avvisa a voce e su WhatsApp.
- `cerca offerte per Honda CB500`: Jarvis **non ha accesso ai prezzi dei negozi** (le loro API non sono gratuite). Prepara i link di ricerca su Amazon, eBay, Subito e Idealo, e apre Idealo sul Msi se è acceso.
- Il **riepilogo quotidiano** include 3 scoperte "Per te".

**Costruiscilo con me** (guide passo passo):
- `come si costruisce un aquilone`, `spiegami come costruire una mensola`, `come si fa un forno solare`.
- Jarvis cerca fonti nei **tuoi documenti** (sezione Memoria) e su **Wikipedia**, poi **Ollama** (Fase 6) scrive la guida: materiali, attrezzi, sicurezza, passi, consigli. Quello che non è nelle fonti viene marcato *(da verificare)*.
- Per guide migliori: `MODELLO_GUIDE = "qwen2.5:7b"` in `config.py` (circa 5 GB; *dati insufficienti per indicarti la RAM minima esatta*, su PC con 8 GB può essere molto lento). Senza Ollama Jarvis ti mostra le fonti invece della guida.
- Poi segui un passo alla volta, anche a voce: `passo successivo`, `passo precedente`, `ripeti il passo`, `materiali`.
- Lavori pericolosi (230 V, gas, saldatura, freni…): avviso di sicurezza in cima. Guide su armi, esplosivi o sostanze pericolose: **rifiutate**.

**Ritratto e abitudini**
- `chi sono` / `cosa sai di me`: interessi principali, cosa ti interessa di più ultimamente, orari in cui sei più attivo, cosa chiedi più spesso, abitudini, materie con più impegni, artisti più ascoltati su Spotify (dopo aver ricollegato Spotify).
- **Abitudini**: un comando ripetuto nella stessa fascia oraria in almeno 3 giorni diversi diventa un'abitudine. A quell'ora Jarvis te lo propone: *"Di solito a quest'ora fai ... Vuoi che lo faccia?"*. Rispondi `sì, fallo` oppure `no grazie`; dopo 3 rifiuti smette di proportelo. Per disattivare: `SUGGERIMENTI_ABITUDINI = False`.

**Limite onesto:** Jarvis non può "conoscerti più di quanto ti conosci tu". Vede solo ciò che fai con lui e ciò che gli dici, e lo riassume con statistiche. Più lo usi e più gli dici, più è preciso.

## Fase 31 – "Jarvis attivazione" come Alexa

**Sul PC server** (sempre attivo, offline, finestra "JARVIS - Ascolto"):
1. Di' **"Jarvis attivazione"** → bip → Jarvis risponde **"Sì?"** dalle casse.
2. Di' il comando o la domanda (es. "che ore sono", "accendi la luce del salotto", "metti i Queen su Spotify", "novità per me").
3. Jarvis **risponde a voce dalle casse** (voce Piper), senza aprire finestre.
4. Dopo la risposta c'è un bip corto: per 6 secondi puoi fare **un'altra domanda senza ripetere** "Jarvis attivazione". Di' "grazie" o "basta" per chiudere.
5. `rapporto` a voce ti legge il riepilogo (agenda nuova per prima, posta, WhatsApp, compiti…).
6. Il pannello si apre da solo solo se la risposta va guardata (foto, guide, compiti). Per aprirlo sempre: `APRI_PANNELLO_CON_ATTIVAZIONE = True`.

Impostazioni in `config.py`: `RISPOSTA_VOCALE_SERVER`, `RISPONDI_SI`, `CONVERSAZIONE_CONTINUA`, `SECONDI_CONVERSAZIONE`, `FRASE_ATTIVAZIONE`, `MODELLO_VOSK` (con `"vosk-model-it-0.22"` capisce meglio i comandi).
Il microfono va collegato al PC server e le casse devono essere accese. Se Jarvis capisce male i comandi, parla vicino al microfono o usa il modello vocale grande.

**Su telefono, PC e Rabbit R1** (con il pannello aperto):
1. Impostazioni → Voce → spunta **"Ascolto sempre attivo su questo dispositivo"** e consenti il microfono.
2. Di' **"Jarvis attivazione"** → "Sì?" → il comando → risposta a voce. Funziona anche tutto insieme: "Jarvis attivazione, che tempo fa".
3. In alto compare la pillola **"In ascolto"** (diventa "Ti ascolto…" dopo l'attivazione).

**Limiti** (diversi da un Echo):
- Sul telefono funziona solo con l'app/pagina **aperta e in primo piano**: i browser non permettono di ascoltare in sottofondo o a schermo spento.
- Il riconoscimento del browser (Chrome/Edge) **invia l'audio ai server di Google/Microsoft**. Quello sul PC server invece resta tutto in locale.
- Sul Rabbit R1: *dati insufficienti per verificare* che il suo browser supporti il riconoscimento vocale.

## Il manuale di meccanica

- **Titolo:** *La Vettura Automobile – Sue parti, suo funzionamento*
- **Autore:** Ing. Alamanno De Maria – Torino, S. Lattes & C., **1907**
- **Fonte:** Project Gutenberg, eBook n. 44067 – <https://www.gutenberg.org/ebooks/44067> – pubblico dominio
- **Contenuto:** carburazione e carburatori, motore a quattro tempi, accensione (magnete, accumulatori, bobine), raffreddamento e radiatori, motori policilindrici, regolazione, innesto (frizione), cambio di velocità, differenziale, trasmissione, freni, sterzo, sospensioni, ruote e pneumatici, telai, automobili a vapore ed elettriche, camion, vetture da corsa.

**Limite importante:** il manuale è del 1907. Non contiene tecnologia moderna (iniezione elettronica, centraline, ABS, turbo moderni, auto ibride ecc.). Su questi argomenti Jarvis risponde che il manuale non contiene l'informazione.

**Aggiungere altri manuali:** copia qualsiasi file di testo `.txt` (codifica UTF-8) nella cartella `C:\Jarvis\manuali`. Jarvis lo legge automaticamente al successivo avvio.

## Problemi frequenti

| Messaggio | Soluzione |
|---|---|
| `'py' non è riconosciuto...` | Python non installato o non nel PATH: ripeti la Fase 1. |
| `File credentials.json non trovato` | Ripeti la Fase 3, punto 7. Controlla il nome esatto del file. |
| `librerie Google mancanti` | Doppio clic su `installa.bat`. |
| `Errore 403: access_denied` nel browser | Non hai aggiunto la tua email come utente di test (Fase 3, punto 5). |
| `Gmail API has not been used in project...` | Gmail API non abilitata (Fase 3, punto 3). |
| Gmail nel pannello dà errore di accesso | Cancella `C:\Jarvis\token.json` e riavvia Jarvis. |
| "Ollama non attivo o modello non scaricato" | Fase 6. Verifica con `ollama list` nel Prompt dei comandi. |
| `Node.js non installato` | Fase 7, punto 1. Dopo l'installazione riavvia il PC. |
| WhatsApp non funziona più | WhatsApp aggiorna spesso il suo sito e la libreria smette di funzionare. Chiudi le finestre di Jarvis ed esegui di nuovo `installa_whatsapp.bat` per scaricare l'ultima versione. Se non basta, cancella `C:\Jarvis\whatsapp\sessione` e ricollega col QR. |
| "Jarvis attivazione" non viene riconosciuto | Controlla nella finestra "JARVIS - Ascolto" che non ci siano errori. Impostazioni di Windows → Sistema → Audio → Input: scegli il microfono giusto e alza il volume. Parla vicino al microfono, scandendo. |
| La finestra "Ascolto" dà errore sul microfono | Impostazioni → Privacy e sicurezza → Microfono → attiva "Consenti alle app desktop di accedere al microfono". |
| Il pannello dice "Servizio WhatsApp spento" | La finestra "JARVIS - WhatsApp" è chiusa o in errore: riavvia `avvia_server_jarvis.bat`. |
| Pagina `localhost:8080` non raggiungibile | La finestra "JARVIS - Pannello" è chiusa o in errore: leggi il messaggio e riavvia `avvia_server_jarvis.bat`. |
| Jarvis non parla | La voce usa la sintesi vocale di Windows. Per una voce italiana: Impostazioni → Ora e lingua → Voce → Aggiungi voci → Italiano. Per spegnere la voce: `VOCE_ATTIVA = False` in `config.py`. |


## Insegnare a Jarvis molti libri insieme (cartella da_importare)

1. Crea la cartella **`C:\Jarvis\da_importare`** (Jarvis la crea da solo al primo uso).
2. Copiaci dentro i PDF, DOCX, TXT o MD che hai il diritto di usare (libri tuoi, dispense della scuola, manuali gratuiti con licenza aperta). I file **.rar/.zip** vanno prima estratti con 7-Zip (gratuito).
3. Di' o scrivi **`importa i libri`**. Jarvis li legge in sottofondo, uno alla volta (un libro intero può richiedere alcuni minuti sul PC server).
4. **`stato importazione`** dice a che punto è e quali file non è riuscito a leggere.
5. Gli originali finiscono in `da_importare\importati`; il testo estratto in `dati\documenti` (vedi sezione **Memoria** del pannello, dove puoi anche eliminarli).

Da quel momento le domande di meccanica cercano anche in quei libri, con la stessa regola del 90%: se le fonti non coprono la domanda, Jarvis lo dice invece di inventare.

Limiti: i PDF fatti di sole scansioni (immagini, senza testo selezionabile) non si possono leggere. Con decine di libri interi la ricerca diventa più lenta e usa più memoria: sul PC del 2015 *dati insufficienti per verificare* quanto; parti da pochi libri.


## Domande su qualunque argomento

Quando fai una domanda che non è un comando, Jarvis cerca la risposta in quest'ordine:
1. **memoria** (cose che gli hai insegnato) — le domande su di te ("la mia moto", "il mio prof") usano SOLO la memoria;
2. **manuali e documenti** tuoi (cartella `manuali`, sezione Memoria, cartella `da_importare`);
3. **notizie recenti** (Google News) se chiedi di attualità: "oggi", "ultime notizie", "chi ha vinto", "risultato"...;
4. **Wikipedia** in italiano, poi in inglese: risponde **solo** con quello che c'è scritto nelle voci trovate e indica la fonte ("Fonte: Wikipedia (it): Gioconda"). Vale la regola del 90%: se le voci non contengono quasi tutte le parole importanti della domanda, non risponde;
5. **IA locale (Ollama)**, se l'hai installata (PARTE 11 di DA_FARE): per domande senza una voce di enciclopedia (consigli, ragionamenti, "come faccio a..."). Queste risposte iniziano sempre con **"Non verificato con fonti"**, perché l'IA può sbagliare.

Se nessuna fonte basta risponde "Dati insufficienti per verificare" invece di inventare. Senza Ollama, da Wikipedia riporta le frasi più pertinenti così come sono scritte; con Ollama le riassume in poche righe (sul PC del 2015 può richiedere 10-30 secondi).


## JV sul Rabbit R1: testi, meteo, coda e fotocamera

- **Testi**: le frasi corte che non stanno nello schermo scorrono piano verso l'alto. Le risposte lunghe (più di 30 parole), con calcoli, formule o elenchi aprono la **modalità videochiamata**: JV va in un riquadro piccolo in alto a destra e il testo occupa tutto lo schermo, come una conversazione. La rotella lo fa scorrere. **Il riquadro si trascina col dito** (come la videochiamata di WhatsApp): lo sposti dove non copre il testo e quando lo lasci si aggancia all'angolo più vicino; JV ricorda l'angolo per le volte dopo. Un tocco senza trascinare torna alla faccia grande.
- **Meteo animato**: `che tempo fa oggi a Idro BS`, `come sarà il tempo domani a Idro (Brescia)`, `piove a Roma?`. Funziona con qualunque località (la sigla della provincia aiuta a scegliere quella giusta). JV diventa sole, luna, sole con nuvole, nuvola, pioggia, temporale (con fulmini e tuoni), neve o nebbia, con i suoni (uccellini, pioggia, tuoni, vento, campanelli).
- **Freccia per inviare**: appena scrivi, il tasto arancio diventa la freccia ↑ (come su Claude); con il campo vuoto torna il tasto della conversazione a voce.
- **Coda**: se fai una domanda mentre JV sta ancora rispondendo, finisce in coda (si vede sopra la barra) e viene eseguita dopo; ✕ svuota la coda.
- **Foto dalla galleria**: `+` → **Galleria**: scegli una foto già fatta e JV propone le stesse azioni della fotocamera (leggi la scritta, risolvi l'esercizio, cos'è, salva, un'altra). I video vanno salvati con una descrizione.
- **Fotocamera**: `+` → **Fotocamera**. Scatta con il cerchio o con il **tasto laterale** del R1; poi: **Leggi la scritta**, **Risolvi l'esercizio** (legge e risolve), **Cos'è?** (serve Ollama con un modello che vede: sul server `ollama pull moondream`; risposta segnata come non verificata), **Salva**, **Rifai**. Se il R1 non permette l'accesso diretto alla fotocamera, si apre la fotocamera del sistema. *Dati insufficienti per verificare* che la fotocamera del R1 sia accessibile alle creations: va provato sul dispositivo.
- La lettura della scrittura è quella della sezione **Scrittura** del pannello: più la correggi, più impara la tua grafia.


## Impostazioni di JV (menu ☰ → ⚙ Impostazioni)

**Aspetto** (vale solo sul dispositivo dove lo cambi): tema scuro / chiaro / nero, colore dei tasti (arancio, blu, verde, viola), grandezza del testo, animazioni complete o ridotte (risparmio batteria), colore degli occhi.

**Risposte** (vale ovunque: PC, telefono, R1):
- lunghezza: breve / normale / lunga;
- stile: normale, conciso, spiega (passo per passo, come a uno studente), formale;
- voce: risponde a voce solo se parli tu, oppure sempre;
- **istruzioni personali**: scrivi come vuoi che ti risponda (es. "usa esempi di moto"), come nelle preferenze di Claude. Le usa l'IA locale (Ollama); le regole di precisione (90%, niente invenzioni) restano più importanti.

**Carattere**: insulti spenti / leggeri (prese in giro senza parolacce) / normali / pesanti (cattivo da subito); meme mai / a volte / spesso.

**Cosa so di te**: l'elenco delle cose che JV ricorda di te. Puoi aggiungerne o toccare ✕ per fargliele dimenticare.

**Altre funzioni in stile Claude**:
- sotto le risposte lunghe: **Copia**, **Riprova** (rifà la stessa domanda), **Modifica** (rimette la domanda nella barra per correggerla; anche toccando la domanda);
- **tasto stop** ■: mentre JV parla, il tasto arancio diventa stop e lo zittisce;
- **suggerimenti** sopra la barra in una conversazione nuova (che tempo fa, che giorno è, fammi ridere, rapporto);
- **ricerca** nel menu delle conversazioni.


## Minigiochi di JV (scrivi `/gioco`, oppure menu ☰ → 🎮 Giochi)

Tutti si giocano col dito (il R1 non ha frecce); la rotella serve nel 2048 (su/giù).

| Gioco | Modalità | Come |
|---|---|---|
| **Scacchi** | contro JV | prima scegli l'ELO di JV (da 400 a 2000, passo 200) e il colore (bianco, nero, casuale). Tocca un pezzo: i puntini mostrano le mosse possibili; tocca la casa. Promozione sempre a donna. Annulla, abbandona, nuova partita. JV pensa in sottofondo (fino a ~5 s a 2000). L'ELO è **indicativo**: la forza viene da profondità di calcolo e "errori umani" voluti, non è misurata contro giocatori veri. Regole complete (arrocco, en passant, patta) grazie a chess.js (licenza BSD) |
| **Tris** | contro JV | facile, medio, imbattibile; scegli chi inizia |
| **Forza 4** | contro JV | facile, medio, difficile; tocca una colonna |
| **Sasso carta forbici** | contro JV | al meglio di 5; JV impara le tue abitudini e prova a prevederti |
| **Impiccato** | contro JV | JV pensa una parola (motori, scuola, scienza, cibo...), tu tocchi le lettere |
| **Memory** | da solo | 8 coppie; record delle mosse |
| **2048** | da solo | trascina il dito sulla griglia; record dei punti |
| **Campo minato** | da solo | 8×8, 10 mine; tasto "Bandierine" per segnarle; la prima casella non esplode mai; record del tempo |

Durante le partite JV commenta (e prende in giro) dalla riga in alto, con la sua faccina che cambia colore.


## JV è Jarvis: stesse funzioni, anche WhatsApp

JV (la versione per Rabbit R1) manda ogni richiesta allo **stesso cervello** del pannello di Jarvis (`/api/comando` → `comandi.py`). Quindi **tutte** le funzioni di Jarvis, comprese quelle che verranno aggiunte in futuro, funzionano anche da JV senza fare niente: Gmail, Teams, compiti, ClasseViva, agenda, Spotify, Alexa, Msi, GitHub, memoria, meteo, esercizi...

**WhatsApp da JV** (serve il servizio WhatsApp collegato, Fase 8):
- `leggimi i messaggi` / `chi mi ha scritto` → chi ti ha scritto **e cosa** (ultimi messaggi di ogni chat non letta; non li segna come letti);
- `cosa mi ha scritto Marco` / `leggi i messaggi di Classe 4B` → ultimi messaggi di quella chat;
- `scrivi a Marco: arrivo` / `rispondi a Marco: sì alle 18` → invia. Basta una parte del nome ("Marco" per "Marco Rossi") se è l'unica chat che corrisponde; se ce n'è più d'una JV chiede il nome esatto (regola del 90%);
- `<qualunque domanda> e rispondimi su whatsapp` (o `..., mandamelo su whatsapp`) → risponde qui **e** ti manda la risposta su WhatsApp, nella chat con te stesso;
- `mandami l'ultima risposta su whatsapp` → manda l'ultima risposta.

Su JV, quando legge i messaggi diventa una **nuvoletta di chat verde con i suoi occhi** che scorrono le righe (con suono di notifica e messaggi che spuntano); quando invia, la nuvoletta sorride, parte un aeroplanino e compaiono le spunte blu. È una nuvoletta generica, non il logo ufficiale di WhatsApp (marchio registrato).


## JV per PC (il "gemello" del Rabbit R1)

Aprendo **http://localhost:8080** (o l'app installata) ora si apre **JV per PC**: stessa estetica, stessa faccina, stessi meme, voce, giochi e impostazioni della versione R1, ma con lo **schermo diviso**: JV sempre visibile da un lato, la **chat** (come su Claude) dall'altro.
- **⇄** in alto: sposta JV a destra o a sinistra (lo ricorda).
- **⚙** in alto (o menu ☰ → Impostazioni): le impostazioni del R1 più la sezione **Computer**: lato di JV, **"Jarvis attivazione" sempre in ascolto** (come Alexa), link al **pannello avanzato** e alla versione R1.
- Nella chat: le tue domande a destra (clic per modificarle e rimandarle), le risposte di JV con **Copia** e **Riprova**; i file creati compaiono come schede da scaricare, le immagini direttamente.
- Menu ☰: le conversazioni salvate si aprono nella chat. Invio manda il messaggio, Esc chiude le finestre.
- Il **pannello classico** con tutte le sezioni (QR di WhatsApp, Teams, Google, Msi, GitHub, compiti, documenti...) è su **http://localhost:8080/pannello**.
- La versione R1 (`/r1`) è invariata.

## Creare file e immagini

- `crea un file lista.txt con scritto: latte / pane / uova` → file di testo (" / " = a capo). Funziona con **qualunque estensione di testo**: .md, .csv, .json, .html, .py, .js, .xml, .ini, .sql...
- `crea un documento word chiamato appunti con scritto: # Titolo / testo...` → **Word (.docx)** (le righe che iniziano con "# " diventano titoli).
- `crea un excel chiamato voti con scritto: materia;voto / matematica;8 / storia;7,5` → **Excel (.xlsx)** (colonne separate da ; , o tab; i numeri restano numeri).
- `fammi un pdf chiamato prova con scritto: ...` → **PDF**.
- `salva l'ultima risposta in un pdf` (o word, txt...) → salva quello che JV ha appena risposto.
- `crea un pdf sulla fotosintesi` → il contenuto lo scrive l'**IA locale** (serve Ollama): segnato come **non verificato**.
- `crea un'immagine di una moto rossa al tramonto` → **immagine generata dall'IA** con Pollinations (gratis, senza chiave; la descrizione viene mandata a quel servizio online). È inventata, non una foto vera. Se il servizio è occupato riprova da solo un paio di volte.
- I file finiscono in `C:\Jarvis\dati\creati` e si scaricano dalla chat. Per sicurezza non crea .exe, .dll, .msi, .ps1, .vbs e simili.
- Non crea presentazioni PowerPoint (.pptx).


## JV capisce le richieste "a modo tuo"

Non serve più dire i comandi esatti. JV prova in quest'ordine:
1. **Comandi esatti** (quelli di `aiuto`).
2. **Frasi simili, senza IA**: "mi dici l'ora?", "che data abbiamo", "devo prendere l'ombrello?", "fa freddo a Idro?" e poi "e domani?", "mi ha scritto qualcuno?", "cosa ho da fare domani", "aggiornami", "cosa sai fare"...
3. **Con un'IA** capisce richieste qualunque e risponde anche a cose che non sono comandi (consigli, chiacchiere, ragionamenti): "di' a Marco che arrivo tardi", "metti un po' di musica tosta", "mi consigli un film?", "sono stanco morto". Se manca un'informazione te la chiede ("A chi lo mando e cosa scrivo?").
4. **Domande** di cultura: cerca nelle fonti (memoria, manuali, Wikipedia, notizie) con la regola del 90%.
5. Se proprio non capisce: "Non ho capito. Forse intendevi: …?".

**Sicurezza**: le azioni importanti capite "a intuito" (mandare messaggi, spegnere, cancellare, svuotare...) JV le fa solo dopo che rispondi **«sì»** ("Ho capito: «scrivi a Marco: arrivo tardi». Lo faccio?"); «no» annulla.

**Quale IA** (`config.py`), entrambe gratuite:
- **Ollama** (PARTE 11 di DA_FARE): gira sul PC, offline e privata. Sul PC del 2015 è lenta (10-30 s); sul Msi va meglio.
- **Gemini di Google**: veloce anche su un PC vecchio. Crea una chiave gratuita su **aistudio.google.com/apikey** (accedi con Google → *Create API key*), poi in `config.py` scrivi `GEMINI_API_KEY = "la-tua-chiave"` e, se vuoi che la usi per prima, `IA_PREFERITA = "gemini"`. Le tue frasi vengono mandate a Google. *Dati insufficienti per verificare* i limiti attuali del piano gratuito di Gemini: se smette di rispondere, JV passa a Ollama o ai livelli senza IA.
- Senza nessuna IA funzionano comunque i livelli 1, 2, 4 e 5.


## Ollama dentro Jarvis (installazione automatica)

1. Doppio clic su **`C:\Jarvis\installa_ollama.bat`** sul PC dove gira Jarvis (es. il Msi).
   Installa Ollama, sceglie il modello in base alla RAM (**qwen2.5:7b** con 16 GB o più, altrimenti **qwen2.5:3b**), lo scarica e lo scrive da solo in `config.py`. Alla fine chiede se vuoi anche **moondream** (per "Cos'è?" sulle foto).
2. Riavvia `avvia_server_jarvis.bat`.
3. Se Jarvis gira su un PC e Ollama su un altro (es. Jarvis sull'HP, Ollama sul Msi): sul Msi imposta la variabile di sistema `OLLAMA_HOST = 0.0.0.0` (Impostazioni di Windows → cerca "variabili d'ambiente"), riavvia Ollama, e in `config.py` del server metti `INDIRIZZO_OLLAMA = "http://IP-DEL-MSI:11434"`.

**L'IA ha la personalità di JV**: risponde col suo carattere (sarcastico, citazioni, insulti secondo l'impostazione "Insulti"), e per ogni risposta decide anche come reagisce la faccia:
- **capisce se lo insulti** (anche con frasi che non conosce) e si arrabbia: occhi rossi, voce più disturbata, meme tipo "gatto che urla";
- **sceglie il meme** adatto all'argomento (Siuuu per un bel voto, sospetto per una scusa poco credibile, drammatico per una brutta notizia...), solo quando ci sta;
- cambia **emozione** (contento, triste, dubbioso...).

## WhatsApp: messaggi con un compito dentro

JV esegue il compito e manda il **risultato**:
- `scrivi su whatsapp a Marco conta tutti i numeri da uno a cento` → manda "1, 2, 3, ..., 100" (anche con i numeri scritti in lettere; massimo 5000 numeri);
- `manda a Marco la tabellina del 7`, `scrivi a Marco quanto fa 12 per 7`, `manda a Marco che tempo fa domani a Idro` → calcola o esegue e manda la risposta;
- `scrivi a Marco una poesia di natale`, `manda a mamma una scusa perché arrivo tardi` → lo scrive l'IA; JV ti mostra il testo e chiede «sì» prima di mandarlo (si può togliere: Impostazioni → *Azioni capite dall'IA* → *Fai subito*);
- `scrivi a Marco che arrivo tardi`, `di' a mamma di comprare il pane`, `scrivi a Marco: ciao` → testo normale, parte subito.


## JV capisce anche quando sbagli (tutti i comandi)

Senza IA, prima di dire "non ho capito" JV prova a:
- **togliere i giri di parole**: "mi dici che ore sono?", "puoi aprire chrome?", "vorrei sapere che tempo fa domani", "ehi jv per favore controllare i compiti";
- **correggere gli errori di battitura** nella parte "comando" della frase (non tocca nomi e testi): "lggimi la psota", "conrtolla i compti", "che ore sonno", "agneda", "crea un fle word...";
- **capire i sinonimi**: "suona Vasco" → Spotify, "googla ..." → ricerca, "segnati che ..." → nota, "non farmi dimenticare di ... tra 10 minuti" → promemoria, "quanto 12 per 7" → calcolo, "giochiamo a scacchi" → giochi.
Con l'IA attiva capisce anche tutto il resto.

## Microfono e conversazione a voce

- **🎤 Microfono**: ascolta tutta la frase anche se fai delle pause; mentre parli il testo compare nella barra; si ferma dopo circa 2 secondi di silenzio (o toccandolo di nuovo) e manda la richiesta.
- **Tasto con le onde**: conversazione continua. Quando è attiva la barra diventa rossa e sopra compare "Ti ascolto…"; quando JV pensa compare "Ci penso…". Di' "basta" (o "grazie", "a dopo") oppure tocca il tasto rosso per chiudere. Si chiude da sola se non senti niente per un po'.

## Manuali divisi per argomento

All'avvio Jarvis legge tutti i manuali della cartella `manuali` e divide ogni brano per argomento: motore, alimentazione, accensione ed elettrico, trasmissione, freni, telaio e sospensioni, ruote e pneumatici, lubrificazione e raffreddamento, scarico, materiali, lavorazioni, disegno tecnico, fisica e termodinamica, guida e manutenzione.
- La lettura avviene una volta sola: il risultato è salvato in `dati/indice_manuali.json` e rifatto solo se aggiungi o cambi un manuale.
- A una domanda Jarvis riconosce l'argomento dalle parole chiave e cerca solo in quella parte; se lì non trova niente, cerca in tutti i manuali.
- Le domande di meccanica vanno direttamente ai manuali, senza passare prima dall'IA. Le altre domande le risponde l'IA in una sola chiamata.
- Il modello di Ollama resta in memoria per 30 minuti, così dopo la prima domanda le risposte partono subito.
- Comando: `di cosa parlano i manuali?` mostra ogni manuale con i suoi argomenti.

## Cartella info (file personali, usati solo su richiesta)

In `C:\Jarvis\info` puoi mettere foto, Word, PDF, PowerPoint, Excel e testi con informazioni utili. JV non li usa mai da solo: devi chiederlo nella frase, per esempio "usando la cartella info dimmi come si chiama il prof di disegno" oppure "cerca nella cartella info il numero di telaio".
- JV prima annuncia "Guardo nella cartella info…" (anche a voce, se gli parli), poi risponde indicando il file da cui ha preso l'informazione.
- Se nei file la risposta non c'è, lo dice: non inventa niente.
- I file sono letti una volta sola (testo salvato in `dati/info_testo`) e riletti solo se li modifichi.
- Dettagli e limiti: `info/_LEGGIMI.md`.

## Notifiche: il "!" di JV

Quando arriva qualcosa di nuovo compare un **!** in alto a destra di JV (anche su PC e nella modalità videochiamata), con un piccolo "ding":
- **bianco** Gmail, **rosso** ClasseViva, **verde** WhatsApp, **blu** Teams;
- se le app sono più di una, il "!" si divide in fasce di più colori.

Toccalo per vedere cosa è arrivato (es. "WhatsApp: 2 nuovi (Marco, Giulia)"): il "!" si spegne. Si spegne da solo anche quando chiedi a JV di leggere quella cosa (es. "leggimi i messaggi" spegne il verde). Controllo ogni 30 secondi; Teams ogni 3 minuti.

## Gmail: smistamento automatico nello spam

Ogni 10 minuti Jarvis sposta nello **spam** tutte le email che non arrivano da persone vere (pubblicità, Temu, Shein, newsletter, social, notifiche automatiche).
Restano nella Posta in arrivo:
- le email scritte da persone, e quelle di chi hai già scritto almeno una volta;
- le email della **banca** (le principali banche italiane e online; se la tua manca aggiungi il dominio in `config.py` → `GMAIL_BANCHE_EXTRA = ["miabanca.it"]`);
- le email di **Amazon** che parlano dei tuoi ordini (ordine, spedizione, consegna, reso, rimborso, pagamento). Le pubblicità di Amazon vanno nello spam;
- **codici di verifica e avvisi di sicurezza** (altrimenti non potresti più accedere ai tuoi account);
- le email con la stella e i mittenti in `MITTENTI_PROTETTI` (es. il dominio della scuola).
Le email che imitano una banca o Amazon (es. `intesasanpaolo.com.truffa.xyz`) vanno nello spam.

Comandi: "che mail hai messo nello spam" (elenco numerato), "non è spam 3" (la rimette in arrivo e non tocca più quel mittente), "smista la posta" (lo fa subito).
Lo spam di Gmail si svuota da solo dopo 30 giorni. Per spegnere tutto: `GMAIL_SPAM_AUTOMATICO = False`.

## Sondaggi del gruppo 5AM: voto automatico

Quando nel gruppo WhatsApp **5AM** arriva un sondaggio, JV vota subito l'**ultimo giorno**:
- se le opzioni hanno date (es. "5/12", "venerdì 5 dicembre") sceglie la data più lontana;
- se hanno solo i nomi dei giorni ("lunedì", "venerdì") sceglie l'ultimo giorno dell'elenco;
- se non ci sono giorni sceglie l'ultima opzione.
Poi ti scrive nella chat "Tu" di WhatsApp cosa ha votato. Per cambiare gruppo o regola modifica `sondaggi_auto` in `dati/impostazioni_whatsapp.json`, es. `[{"gruppo": "5AM", "scelta": "ultimo_giorno"}]` (`"ultima"` = sempre l'ultima opzione).

## Compiti fatti da JV

Ogni 15 minuti JV controlla Teams e ClasseViva. Per ogni compito nuovo:
- se si può fare su un documento (esercizi, domande, riassunti, temi, ricerche, relazioni) lo svolge con l'IA, crea il file **Word** (o **PDF** se il prof chiede il PDF) e te lo manda su WhatsApp (chat "Tu") e nella chat di JV;
- se non si può (disegni tecnici, laboratorio, orali, studio, esercizi sul libro di cui non ha il testo) ti scrive perché. Per gli esercizi del libro mandagli una foto della pagina.
JV non consegna niente al professore: lo controlli e lo consegni tu. Serve Ollama acceso. Per spegnere: `COMPITI_SVOLGI_DA_SOLO = False`.

## Calendario automatico

- Compiti e verifiche di **ClasseViva** e le consegne di **Teams** vanno da soli nel Google Calendar (senza doppioni).
- Quando dici a JV qualcosa che devi fare con un giorno, anche solo accennato ("domani alle 15 ho il dentista", "venerdì sera esco con Giulia", "il 12 dicembre c'è il compleanno di Giulia"), lo mette nel calendario e te lo dice. Non conta le domande ("domani ho verifica?") e le cose passate ("oggi ho studiato").
- "togli dal calendario dentista" / "togli dal calendario l'ultimo"; "cosa hai messo nel calendario".
Per spegnere: `CALENDARIO_AUTOMATICO = False`.

## JV e l'IA lavorano insieme

Prima di ogni risposta JV passa a Ollama i suoi **dati veri**: cosa ha messo nel calendario e quando ha controllato ClasseViva/Teams (con eventuali errori), compiti trovati e svolti, collegamenti attivi, notifiche, email messe nello spam, cose che gli hai insegnato. Così puoi chiedere in modo libero ("hai aggiornato l'agenda?", "che verifiche ho questa settimana?", "hai fatto i compiti di italiano?") e Ollama risponde con quei dati. Se un dato non c'è, deve dire che non lo sa.

## Calendario con i dettagli

Verifiche, interrogazioni e compiti finiscono in calendario con **materia, argomenti e prof**, es. "📝 Verifica Meccanica – ingranaggi e cinghie, cap. 5-6 (prof. Rossi)". Gli argomenti li prende solo da quello che è scritto (ClasseViva, Teams, WhatsApp): se non ci sono scrive "argomenti non indicati". Quando arrivano dettagli nuovi (il prof aggiunge gli argomenti, qualcuno scrive il capitolo nel gruppo) l'evento già in calendario viene **aggiornato**, non duplicato.

## Libri di scuola e /compiti

All'avvio Jarvis crea la cartella **`C:\Jarvis\libri di scuola`** con una sottocartella per materia (Italiano, Storia, Inglese, Matematica, Meccanica, Tecnologia Meccanica, Disegno e Progettazione, Sistemi e Automazione, …). Mettici i PDF e le foto dei libri e il materiale scolastico; puoi rinominare o aggiungere cartelle (il nome deve contenere la materia come la scrive ClasseViva).
- **Foto** delle pagine: chiamale col numero di pagina (`pag 40.jpg`, `40.jpg`, `pagine 40-41.jpg`).
- **PDF** dei libri: JV trova da solo il numero stampato sulle pagine (anche se il PDF ha copertina e indice). Se sbaglia, aggiungi al nome `+N`/`-N` (es. `Matematica +2.pdf`).

Scrivi **/compiti** a JV: ti manda nella chat un **PDF** con tutti i compiti futuri di ClasseViva (materia, prof, consegna) seguito dalle **pagine del libro** citate ("pag. 40 e 41"), più i compiti che ha già svolto in **Word/Excel/PDF**. Se una pagina manca nella cartella te lo dice.
Quando un compito chiede esercizi del libro e il PDF del libro c'è, JV ne legge il testo e prova a svolgerli; se il prof chiede Excel crea un file Excel.

## Novità: libri, foto, idee, show, aiuto tecnico, Alexa di famiglia
- **Domande col libro**: "spiegami la frizione usando il libro di meccanica" → JV cerca nelle pagine dei PDF in `libri di scuola\Meccanica` e risponde citando file e pagina. Con una **foto** (fotocamera o galleria) premi **❓ Chiedi** e scrivi es. "rispondi alla domanda 2 usando il libro di meccanica": JV legge il testo della foto e risponde col libro.
- **Foto della galleria**: le foto HEIC (telefoni Samsung/iPhone) vengono convertite dal PC (serve rieseguire `installa.bat` una volta per il supporto HEIC).
- **Foto descritte con Ollama**: usa il modello che vede che hai scaricato (moondream, llava, llama3.2-vision, qwen2.5vl…) e fa scrivere la risposta in italiano a qwen. Senza modello che vede ti dice comunque cosa riesce (dimensioni, colori, testo).
- **📝 Idee e miglioramenti** (menu ☰): la tua lista delle cose da migliorare, con spunta "fatto". Anche a voce: "idea: …", "idee".
- **intrattienimi**: show di battute a raffica con i meme (tocca la faccia o scrivi qualcosa per fermarlo). "battuta" per una sola.
- **Aiuto tecnico**: "come collego…", "non funziona…", "come installo…": JV cerca nella guida di Jarvis e risponde a passaggi; per cose fuori da Jarvis usa l'IA e lo segnala come non verificato.
- **Alexa in famiglia**: JV manda i comandi dall'Echo di Riccardo (preferisce l'Echo Pop), come se parlassi tu ad Alexa. Per sceglierne uno preciso: `ALEXA_ECHO = "Echo Pop di Riccardo"` in `config.py` (il nome esatto lo vedi con "dispositivi").

## Claude migliora JV (con la tua approvazione)
1. Scrivi le idee in **☰ → 📝 Idee e miglioramenti** e premi **🤖 Manda a Claude le idee nuove**: finiscono in `C:\Jarvis\PER_CLAUDE.md`.
2. Su Claude (app desktop con la cartella `C:\Jarvis` collegata) scrivi «fai le richieste in PER_CLAUDE.md». Claude **non modifica Jarvis**: prepara una **proposta** nella cartella `proposte`.
3. JV ti avvisa su ogni dispositivo (e su WhatsApp): **🤖 Claude propone…** → **Vedi la proposta**: descrizione e tutte le righe cambiate (verde aggiunte, rosso tolte).
4. **✅ Accetta**: Jarvis applica le modifiche (con copia di sicurezza) e, se serve, si riavvia da solo (circa 20 secondi). **❌ Rifiuta**: scrivi il perché, Claude lo legge e rifà. **↩ Annulla**: rimette tutto com'era.
Claude non può mai toccare `config.py`, la cartella `dati`, credenziali e sessioni.

## 📚 Materiale scolastico e ℹ️ Info (caricare file da JV)
Dal menu ☰ di JV (PC, telefono e Rabbit):
- **📚 Materiale scolastico**: scegli la materia (o crea una cartella con ＋) e carica PDF, Word, PowerPoint, foto… Finiscono in `C:\Jarvis\libri di scuola\<materia>` e servono per **/compiti**, per «… usando il libro di …» e per i compiti fatti da JV. Per le **foto delle pagine del libro** scrivi prima il **numero di pagina**: il file diventa `pag 40.jpg`.
- **ℹ️ Info**: carica documenti e foto con informazioni personali; finiscono in `C:\Jarvis\info` e JV li usa solo quando dici «prendi da info …».
- **📷 Scatta foto** usa la fotocamera di JV, quindi funziona anche sul Rabbit. Le foto HEIC dei telefoni vengono convertite in JPG. ✕ elimina un file.

## Compiti e file Word in pochi minuti
- Ollama ha fino a **8 minuti** per ogni compito (prima solo 90 secondi: i compiti lunghi venivano interrotti e non rifatti).
- Se Ollama non ce la fa, JV scrive la richiesta completa per **Claude** (`richieste_claude\<id>\richiesta.md`, segnalata in `PER_CLAUDE.md`). Con Claude collegato a `C:\Jarvis` scrivi «fai le richieste in PER_CLAUDE.md»: appena Claude salva il file, Jarvis te lo manda nella chat di JV e su WhatsApp (entro 20 secondi).
- **«fammi i compiti»**: JV svolge subito i compiti nuovi senza aspettare il controllo automatico.
- Per accorgersi prima dei compiti nuovi: in `config.py` metti `COMPITI_OGNI_MINUTI = 2`.
- **/compiti istantaneo**: a ogni controllo (ogni `COMPITI_OGNI_MINUTI` minuti e all'avvio) JV svolge in anticipo **tutti** i compiti non ancora fatti e prepara il PDF di /compiti. Quando scrivi /compiti arriva subito l'ultimo preparato (con l'ora), e se c'è qualcosa di nuovo lo riaggiorna in sottofondo; se un compito è ancora in lavorazione te lo dice.

## File su JV e nel gruppo WhatsApp "Jarvis"
- Ogni file creato da JV (compiti in Word/Excel/PDF, /compiti, «crea un file …», file fatti da Claude) compare **nella chat di JV** con il pulsante per **scaricarlo** (sul PC la scheda del file, sul Rabbit il pulsante ⬇️).
- Lo stesso file arriva su **WhatsApp nel gruppo "Jarvis"**. Se il gruppo non c'è, arriva nella chat "Tu". Nel gruppo arrivano anche gli avvisi di Jarvis (promemoria, compiti, calendario, sondaggi votati…).
- Il nome del gruppo si cambia in `dati/impostazioni_whatsapp.json` → `"gruppo_jarvis"`. Per non mandare i file su WhatsApp: `FILE_SU_WHATSAPP = False` in `config.py`.

## Smistamento spam aggiornato (ogni ora)
Ogni ora (`GMAIL_SPAM_OGNI_MINUTI = 60`) vanno nello spam tutte le email di organizzazioni che non riguardano la banca o i pacchi. Restano: persone vere, **banche** (anche **Revolut** e **Trade Republic**), **pacchi e ordini** da qualsiasi negozio (ordine spedito, in consegna, tracking, reso, rimborso) e dai **corrieri** (Poste, SDA, BRT, GLS, DHL, UPS, FedEx, InPost…), codici di sicurezza, email con la stella e mittenti protetti. Le pubblicità dei negozi ("ordina ora", "spedizione gratuita") vanno nello spam.

## Vocali di WhatsApp su JV
Quando leggi i messaggi («leggi whatsapp», «leggi SIMONI») i vocali compaiono con il lettore ▶ sotto il testo; nella schermata WhatsApp (☰ → 💬 WhatsApp o «Leggi tutta la chat») ogni vocale ha il suo lettore, e quelli vecchi si scaricano toccando «🎤 Vocale: tocca per ascoltarlo». Quando premi ▶, JV smette di parlare.
- Aprendo una chat nella schermata WhatsApp di JV si parte, come su WhatsApp, dall'**ultimo messaggio già visto**: sotto c'è la riga verde «N messaggi non letti» e i nuovi da scorrere. Aprendola i messaggi diventano letti (anche sul telefono).

## Spotify dentro JV (/spotify)
Scrivi **/spotify** (o «musica», «le mie playlist», oppure ☰ → 🎵 Spotify): si aprono tutte le tue playlist più «❤️ Brani che ti piacciono». Tocca una playlist per vedere tutti i brani («Carica altri brani» per le playlist lunghe), tocca un brano e suona **dentro JV** (sul PC o sull'R1), senza aprire l'app Spotify. Sotto c'è il player: ⏮ ⏯ ⏭ e **📜 Testo**, che mostra il testo della canzone (se disponibile sincronizzato, con la riga che si illumina mentre la canzone va). I testi arrivano da LRCLIB, archivio gratuito.
Mentre la musica suona JV mette le **cuffie 🎧**, in alto a sinistra gira un **CD** e intorno a lui escono **note musicali** che svaniscono; con la musica non si addormenta.
- **Una volta sola**: rifai l'accesso a Spotify dal PC aprendo <http://127.0.0.1:8080/spotify/accedi> (servono i nuovi permessi per suonare dentro JV). Se manca, JV te lo scrive in alto nella schermata Spotify.
- **Con Premium** la musica suona direttamente nel dispositivo (🎧 Qui). Il player di Spotify funziona in Chrome/Edge; sull'R1 dipende dal suo browser: se non ci riesce JV passa da solo alla modalità dal PC.
- **Senza Premium** JV usa la **modalità dal PC** (📻 Dal PC), vedi sotto. Da marzo 2026 Spotify chiede il Premium anche solo per leggere le playlist con le sue API.

### Spotify dal PC (senza Premium): il PC suona, gli altri dispositivi sono le "cuffiette"
L'app Spotify sul PC suona la musica (va bene anche l'account gratuito, con la pubblicità); JV registra quell'audio e lo trasmette in diretta a ogni pagina di JV aperta (R1, telefono, browser). Tutti sentono la stessa canzone, con 2-5 secondi di ritardo.
Da fare una volta sul PC:
1. Installa **VB-Cable** (gratis): <https://vb-audio.com/Cable/> → scarica, estrai, tasto destro su `VBCABLE_Setup_x64.exe` → *Esegui come amministratore* → *Install Driver* → riavvia il PC.
2. Apri Spotify e fai partire una canzone. Poi *Impostazioni di Windows → Sistema → Audio → Mixer volume*: alla riga **Spotify** metti come uscita **CABLE Input**. Così la musica non esce più dalle casse del PC ma va a JV (per risentirla sulle casse rimetti "Predefinito").
3. Nel prompt dei comandi, nella cartella di Jarvis: `pip install lameenc` (comprime la musica in MP3 per la diretta).
4. In `config.py` aggiungi i link delle tue playlist (devono essere **pubbliche**: in Spotify ⋯ → *Condividi* → *Copia link*):
   `SPOTIFY_PLAYLIST = ["https://open.spotify.com/playlist/....", "https://open.spotify.com/playlist/...."]`
   e, se serve, `SPOTIFY_INGRESSO_AUDIO = "CABLE Output"`.
Uso: /spotify → tocca un brano: JV lo apre nell'app Spotify del PC e la musica arriva sul dispositivo dove sei. «📻 Ascolta quello che suona sul PC» ti collega alla musica che sta già andando. ⏮ ⏯ ⏭ funzionano con i tasti multimediali di Windows. Il testo si sincronizza in modo stimato (JV vede quando cambia canzone dal titolo della finestra di Spotify).
Limiti: «Brani che ti piacciono» non si può leggere senza API; se il brano si apre in Spotify ma non parte da solo, JV te lo dice e premi ▶; i termini di Spotify vietano di trasferire i contenuti, per uso personale il rischio è basso ma non zero.

## Claude parte da solo (senza scrivergli in chat)
Quando premi **🤖 Manda a Claude le idee nuove** su JV, o quando JV passa a Claude un compito che Ollama non riesce a fare, Jarvis avvia da solo **Claude Code** sul PC, nella cartella `C:\Jarvis`. Claude lavora in sottofondo e, quando ha finito, JV ti avvisa su PC, Rabbit e telefono. Le proposte le approvi come sempre su JV.
Claude in questa modalità può solo leggere i file e scrivere in `proposte\`, `richieste_claude\` e `PER_CLAUDE.md`, più il controllo del codice. Tutto il resto Claude Code lo nega da solo. Il riepilogo di ogni giro è in `dati\claude_auto.log`.
Da fare una volta sul PC:
1. Installa Claude Code: apri **PowerShell** e scrivi `irm https://claude.ai/install.ps1 | iex` (non serve essere amministratore).
2. Chiudi e riapri PowerShell, scrivi `claude`, accedi con il tuo account Claude (Pro) dal browser, poi scrivi `/exit`.
3. In `config.py` aggiungi `CLAUDE_AUTOMATICO = True` e riavvia `avvia_server_jarvis.bat`.
In più, **ogni 10 minuti** Jarvis controlla se in `PER_CLAUDE.md` o in `richieste_claude\` c'è qualcosa ancora da fare (anche file messi a mano) e solo in quel caso avvia Claude. Se non è cambiato niente dall'ultimo giro non lo riavvia; dopo un errore riprova al massimo ogni ora.
Usa i limiti di utilizzo del tuo abbonamento Claude. Per spegnerlo: `CLAUDE_AUTOMATICO = False`.

## Riavviare il server: riavvia_server_jarvis.bat e la domanda su JV
- **`riavvia_server_jarvis.bat`**: spegne tutto Jarvis (WhatsApp e Alexa salvano prima la sessione), chiude le finestre dei servizi e lo riaccende con `avvia_server_jarvis.bat`. Doppio clic quando vuoi.
- **Domanda automatica**: dopo ogni modifica JV ti chiede su ogni dispositivo (PC, Rabbit, telefono) «Vuoi riavviare il server di Jarvis adesso?» con i pulsanti **🔄 Riavvia ora** e **Più tardi**. Succede quando:
  - accetti o annulli una proposta di Claude;
  - JV trova file di Jarvis aggiornati sul PC (per esempio dopo aver estratto uno zip): aspetta 30 secondi che l'estrazione finisca e poi chiede una volta sola.
- Se sono cambiate solo le pagine (`web\`), non serve riavviare: JV propone **🔄 Ricarica adesso**.
- Dopo «Riavvia ora» la pagina si ricarica da sola appena Jarvis è di nuovo acceso.
