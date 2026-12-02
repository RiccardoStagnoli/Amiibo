"""
Jarvis - Claude parte da solo sul PC quando JV gli manda qualcosa (idee in PER_CLAUDE.md o file da creare).

Usa Claude Code installato sul PC (comando `claude`, accesso con il tuo account Claude Pro) in modalita' automatica
("claude -p"), dentro C:\\Jarvis, con permessi LIMITATI:
- puo' leggere i file di Jarvis;
- puo' scrivere SOLO in proposte/, richieste_claude/ e PER_CLAUDE.md;
- puo' eseguire solo il controllo del codice (py_compile, node --check) e gli script che crea in richieste_claude/.
Tutto il resto viene negato da Claude Code stesso (in modalita' -p le azioni che richiederebbero un permesso vengono
negate). Le modifiche a Jarvis restano PROPOSTE: le accetti tu su JV.

Da attivare in config.py: CLAUDE_AUTOMATICO = True (se Claude Code non e' installato, JV te lo dice e basta).
"""

import json
import os
import shutil
import subprocess
import threading
import time

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE_LOG = os.path.join(CARTELLA, "dati", "claude_auto.log")
FILE_STATO = os.path.join(CARTELLA, "dati", "claude_auto.json")
MINUTI_MASSIMI = 30

PERMESSI = ",".join([
    "Read", "Glob", "Grep",
    "Edit(proposte/**)", "Edit(richieste_claude/**)", "Edit(PER_CLAUDE.md)",
    "Bash(python -m py_compile *)", "Bash(py -m py_compile *)", "Bash(node --check *)",
    "Bash(python richieste_claude/*)", "Bash(py richieste_claude/*)",
])
VIETATI = "WebFetch,WebSearch"

ISTRUZIONI = (
    "Sei avviato in automatico da Jarvis (JV) nella cartella C:\\Jarvis. Nessuno ti sta guardando: non fare domande.\n"
    "1. Leggi CONTESTO_PER_CLAUDE.md (SOLO LETTURA, non modificarlo) e PER_CLAUDE.md.\n"
    "2. Esegui tutte le richieste non ancora spuntate ([ ]) di PER_CLAUDE.md seguendo esattamente le regole di "
    "CONTESTO_PER_CLAUDE.md: le idee diventano PROPOSTE in proposte/<id>/ (proposta.json + file/ con i file completi), "
    "MAI modifiche dirette ai file di Jarvis; i file da creare vanno in richieste_claude/<id>/risultato.<docx|pdf|xlsx>.\n"
    "3. Per creare un docx/pdf/xlsx scrivi uno script in richieste_claude/<id>/crea.py e lancialo con "
    "`python richieste_claude/<id>/crea.py` (oppure `py ...`). Per controllare il codice Python delle proposte usa "
    "`python -m py_compile proposte/<id>/file/...`.\n"
    "4. Per la grafica del Rabbit R1 (web/r1.*): browser vecchio, niente color-mix() o dvh senza riserva, schermo "
    "240x282, liste che scorrono.\n"
    "5. Alla fine spunta con [x] in PER_CLAUDE.md le richieste fatte e scrivi in 3 righe, in italiano, cosa hai fatto.\n"
    "Se non c'e' niente da fare, rispondi solo: Niente da fare."
)

annuncia = None  # impostato da server.py: annuncia(testo) manda un messaggio a JV
_stato = {"in_corso": False, "ancora": False}
_blocco = threading.Lock()


def attivo():
    return bool(getattr(config, "CLAUDE_AUTOMATICO", False))


def trova_claude():
    trovato = shutil.which("claude")
    if trovato:
        return trovato
    for p in (os.path.expandvars(r"%USERPROFILE%\.local\bin\claude.exe"),
              os.path.expandvars(r"%APPDATA%\npm\claude.cmd")):
        if os.path.isfile(p):
            return p
    return None


def _avvisa(testo):
    if annuncia:
        try:
            annuncia(testo, jv=True)
        except Exception:  # noqa: BLE001
            pass


def _scrivi_stato(**d):
    os.makedirs(os.path.dirname(FILE_STATO), exist_ok=True)
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(dict(d, ora=time.strftime("%Y-%m-%d %H:%M:%S")), f, ensure_ascii=False)


def stato():
    try:
        with open(FILE_STATO, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    d["in_corso"] = _stato["in_corso"]
    d["attivo"] = attivo()
    d["installato"] = bool(trova_claude())
    return d


def _esegui(motivo):
    eseguibile = trova_claude()
    # una sola riga: se Claude Code e' installato con npm (claude.cmd) gli "a capo" negli argomenti si rompono
    comando = [eseguibile, "-p", " ".join(ISTRUZIONI.split("\n")), "--allowedTools", PERMESSI, "--disallowedTools", VIETATI]
    inizio = time.time()
    os.makedirs(os.path.dirname(FILE_LOG), exist_ok=True)
    try:
        r = subprocess.run(comando, cwd=CARTELLA, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=MINUTI_MASSIMI * 60, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        uscita, errori, codice = r.stdout or "", r.stderr or "", r.returncode
    except subprocess.TimeoutExpired:
        uscita, errori, codice = "", f"Fermato dopo {MINUTI_MASSIMI} minuti.", -1
    except OSError as e:
        uscita, errori, codice = "", str(e), -1
    minuti = round((time.time() - inizio) / 60, 1)
    with open(FILE_LOG, "a", encoding="utf-8") as f:
        f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M')} ({motivo}) codice {codice}, {minuti} min =====\n"
                f"{uscita}\n{errori}\n")
    _scrivi_stato(codice=codice, minuti=minuti, motivo=motivo, risposta=uscita[-1500:], errore=errori[-800:],
                  impronta=impronta())
    if codice == 0:
        testo = uscita.strip()
        if testo and "niente da fare" not in testo.lower():
            _avvisa(f"🤖 Claude ha finito ({minuti} min): {testo[:400]}\nLe proposte te le mostro qui per approvarle.")
    else:
        spiegazione = errori.strip() or uscita.strip() or "errore sconosciuto"
        if any(x in spiegazione.lower() for x in ("login", "log in", "authenticat", "not logged", "/login")):
            spiegazione = ("Claude Code non ha l'accesso: apri il prompt dei comandi, scrivi «claude», fai il login con "
                           "il tuo account e chiudi.")
        _avvisa(f"⚠️ Claude non è riuscito a fare le richieste: {spiegazione[:300]}")


def _giro(motivo):
    try:
        while True:
            _esegui(motivo)
            with _blocco:
                if not _stato["ancora"]:
                    _stato["in_corso"] = False
                    return
                _stato["ancora"] = False  # mentre lavorava e' arrivata un'altra richiesta: rifaccio un giro
                motivo = "richieste arrivate nel frattempo"
    except Exception as e:  # noqa: BLE001
        with _blocco:
            _stato["in_corso"] = False
        _avvisa(f"⚠️ Avvio automatico di Claude non riuscito: {e}")


def avvia(motivo="richieste di JV"):
    """Fa partire Claude in sottofondo. Restituisce un messaggio per Riccardo (o '' se l'avvio automatico e' spento)."""
    if not attivo():
        return ""
    if not trova_claude():
        return ("Avvio automatico di Claude: non trovo Claude Code sul PC. Installalo (GUIDA: «Claude parte da solo») "
                "oppure scrivi tu a Claude «fai le richieste in PER_CLAUDE.md».")
    with _blocco:
        if _stato["in_corso"]:
            _stato["ancora"] = True
            return "🤖 Claude sta già lavorando: appena finisce fa anche queste."
        _stato["in_corso"] = True
    threading.Thread(target=_giro, args=(motivo,), daemon=True, name="claude-auto").start()
    return "🤖 Ho avviato Claude sul PC: lavora da solo e ti avviso qui quando ha finito (di solito qualche minuto)."


# ------------------------------------------------------------------ controllo ogni 10 minuti
_ultimo_controllo = {"ora": 0.0}


def richieste_in_sospeso():
    """True se in PER_CLAUDE.md c'e' una richiesta non spuntata o in richieste_claude/ un file non ancora creato."""
    try:
        with open(os.path.join(CARTELLA, "PER_CLAUDE.md"), encoding="utf-8") as f:
            if "- [ ]" in f.read():
                return True
    except OSError:
        pass
    cartella = os.path.join(CARTELLA, "richieste_claude")
    if os.path.isdir(cartella):
        for id_r in os.listdir(cartella):
            c = os.path.join(cartella, id_r)
            if os.path.isfile(os.path.join(c, "richiesta.md")) and not any(n.startswith("risultato.") for n in os.listdir(c)):
                return True
    return False


def impronta():
    """Riassunto di cosa c'e' da fare: se dopo un giro di Claude non cambia, non lo rifaccio partire a vuoto."""
    import hashlib

    h = hashlib.sha1()
    try:
        with open(os.path.join(CARTELLA, "PER_CLAUDE.md"), "rb") as f:
            h.update(f.read())
    except OSError:
        pass
    cartella = os.path.join(CARTELLA, "richieste_claude")
    if os.path.isdir(cartella):
        for id_r in sorted(os.listdir(cartella)):
            c = os.path.join(cartella, id_r)
            if os.path.isdir(c):
                h.update((id_r + "|" + ",".join(sorted(os.listdir(c)))).encode())
    return h.hexdigest()


def controllo_periodico():
    """Chiamato dal pianificatore di Jarvis ogni 20 secondi: agisce al massimo ogni 10 minuti
    (ogni ora se l'ultimo giro di Claude e' finito con un errore, per non sprecare i limiti dell'abbonamento)."""
    if not attivo() or _stato["in_corso"] or not trova_claude():
        return
    attesa = 10 * 60
    try:
        with open(FILE_STATO, encoding="utf-8") as f:
            ultimo = json.load(f)
        if ultimo.get("codice") not in (0, None):
            attesa = 60 * 60
        fine = time.mktime(time.strptime(ultimo.get("ora", ""), "%Y-%m-%d %H:%M:%S"))
        if time.time() - fine < attesa:
            return
        if ultimo.get("impronta") == impronta():
            return  # niente di nuovo dall'ultimo giro: quello che resta Claude non l'ha potuto fare, non insisto
    except (OSError, ValueError, TypeError):
        pass
    if time.time() - _ultimo_controllo["ora"] < attesa:
        return
    _ultimo_controllo["ora"] = time.time()
    if richieste_in_sospeso():
        msg = avvia("controllo ogni 10 minuti: richieste ancora da fare")
        if msg:
            _avvisa(msg)
