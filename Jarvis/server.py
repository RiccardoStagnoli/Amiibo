"""
JARVIS - Server centrale.

Pannello web su http://localhost:8080 (porta in config.py), raggiungibile da
qualsiasi dispositivo autorizzato (telefono, Rabbit R1, altri PC) se configurato.
Collega: WhatsApp, Google (Gmail/Calendario/Drive), Teams, PC Msi, meccanica.
"""

import json
import os
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from functools import wraps

from flask import Flask, Response, abort, jsonify, redirect, request, send_from_directory, session

import config
import extra
import memoria
import whatsapp_reader
from comandi import Interprete
from meccanica import EspertoMeccanica
from personalita import errore_utente

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_WEB = os.path.join(CARTELLA, "web")
CARTELLA_DATI = os.path.join(CARTELLA, "dati")
API_WHATSAPP = "http://127.0.0.1:3010"
FILE_WEB = ("pc.css", "pc.js", "r1.css", "r1.js", "r1_meme.js", "r1_giochi.js", "r1_scacchi_motore.js", "chess.js", "style.css", "app.js", "manifest.json", "icona.svg", "icona-192.png", "icona-512.png")

os.makedirs(CARTELLA_DATI, exist_ok=True)


def _segreto(nome):
    percorso = os.path.join(CARTELLA_DATI, nome)
    if not os.path.exists(percorso):
        with open(percorso, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    with open(percorso, encoding="utf-8") as f:
        return f.read().strip()


app = Flask(__name__, static_folder=None)
app.secret_key = _segreto(".chiave_sessione")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30)
TOKEN_INTERNO = _segreto(".token_interno")  # usato da ascolto.py sullo stesso PC
FILE_TOKEN_R1 = ".token_r1"  # chiave contenuta nel QR di installazione del Rabbit R1

esperto = EspertoMeccanica()


# =============================== ACCESSO ===============================
_tentativi = {}  # ip -> [timestamp falliti]


def _bloccato(ip):
    recenti = [t for t in _tentativi.get(ip, []) if time.time() - t < 600]
    _tentativi[ip] = recenti
    return len(recenti) >= 5


def _interno():
    return (request.remote_addr in ("127.0.0.1", "::1")
            and secrets.compare_digest(request.headers.get("X-Token-Interno", ""), TOKEN_INTERNO))


def richiede_accesso(funzione):
    @wraps(funzione)
    def controllata(*args, **kwargs):
        inoltrata = request.headers.get("X-Forwarded-For") or request.headers.get("Forwarded")
        if not config.PASSWORD_PANNELLO and (inoltrata or getattr(config, "ACCESSO_REMOTO", False)):
            # Richiesta arrivata da internet (es. Tailscale Funnel) senza password impostata: blocca.
            return jsonify(errore="Accesso remoto bloccato: imposta PASSWORD_PANNELLO in config.py."), 403
        if config.PASSWORD_PANNELLO and not session.get("autorizzato") and not _interno():
            if request.path.startswith("/api/"):
                return jsonify(errore="Accesso richiesto"), 401
            session["dopo"] = request.path  # dopo la password torna alla pagina giusta (es. /r1)
            return redirect("/accesso")
        return funzione(*args, **kwargs)

    return controllata


@app.route("/accesso", methods=["GET", "POST"])
def accesso():
    messaggio = ""
    ip = request.remote_addr
    if request.method == "POST":
        if _bloccato(ip):
            messaggio = "Troppi tentativi sbagliati. Riprova tra 10 minuti."
        elif config.PASSWORD_PANNELLO and secrets.compare_digest(
                request.form.get("password", ""), config.PASSWORD_PANNELLO):
            session.permanent = True
            session["autorizzato"] = True
            extra.registra("accesso", "riuscito", ip)
            dopo = session.pop("dopo", "")
            return redirect(dopo if dopo in ("/r1", "/r1/installa", "/pannello", "/whatsapp-qr") else "/")
        else:
            _tentativi.setdefault(ip, []).append(time.time())
            extra.registra("accesso", "PASSWORD ERRATA", ip)
            messaggio = errore_utente("Password errata.")
    with open(os.path.join(CARTELLA_WEB, "accesso.html"), encoding="utf-8") as f:
        pagina = f.read()
    if messaggio:
        from html import escape

        pagina = pagina.replace("<!--ERRORE-->", f'<p class="errore">{escape(messaggio)}</p>')
    return pagina, (401 if messaggio else 200)


# ================================ PAGINE ================================
@app.route("/")
@richiede_accesso
def pagina():
    """JV per PC: stessa estetica del Rabbit R1, JV da un lato e la chat dall'altro."""
    return send_from_directory(CARTELLA_WEB, "pc.html")


@app.route("/pannello")
@richiede_accesso
def pannello_avanzato():
    """Il pannello classico con tutte le sezioni (QR WhatsApp, Teams, Google, Msi, GitHub, compiti...)."""
    return send_from_directory(CARTELLA_WEB, "index.html")


@app.route("/r1")
def pagina_r1():
    """Versione per Rabbit R1 (va bene anche su telefono): faccina, barra in basso, conversazioni.
    ?k=<chiave> (dal QR di installazione) fa l'accesso senza scrivere la password sul R1."""
    chiave = request.args.get("k", "")
    if chiave and config.PASSWORD_PANNELLO and secrets.compare_digest(chiave, _segreto(FILE_TOKEN_R1)):
        session.permanent = True
        session["autorizzato"] = True
        extra.registra("accesso", "Rabbit R1 (chiave del QR)", request.remote_addr)
    return _pagina_r1_protetta()


@richiede_accesso
def _pagina_r1_protetta():
    return send_from_directory(CARTELLA_WEB, "r1.html")


def _indirizzo_r1():
    return (getattr(config, "INDIRIZZO_R1", "") or getattr(config, "INDIRIZZO_TELEFONO", "")).rstrip("/")


@app.route("/whatsapp-qr")
@richiede_accesso
def pagina_qr_whatsapp():
    """QR di WhatsApp a tutto schermo, si aggiorna da solo (il QR di WhatsApp cambia ogni ~20 secondi)."""
    return """<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>QR WhatsApp</title>
<style>body{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;
gap:14px;background:#03080f;color:#e6f6ff;font-family:system-ui,sans-serif;text-align:center;padding:16px;box-sizing:border-box}
img{width:min(86vw,420px);background:#fff;border-radius:14px;padding:8px}#stato{font-size:18px;max-width:560px}
.ok{color:#3dff6e}.ko{color:#ff8a7a}ol{text-align:left;max-width:520px;line-height:1.5}</style></head><body>
<h1>Collega WhatsApp a Jarvis</h1><div id="qr"></div><p id="stato">Controllo il servizio WhatsApp...</p>
<ol><li>Sul telefono apri WhatsApp.</li><li>Tocca i tre puntini in alto a destra, poi <b>Dispositivi collegati</b>.</li>
<li>Tocca <b>Collega un dispositivo</b> e inquadra il QR qui sopra.</li></ol>
<script>
async function aggiorna(){const st=document.getElementById('stato'),q=document.getElementById('qr');
try{const r=await fetch('/api/wa/stato');if(r.status===401){location.href='/accesso';return}
const s=await r.json();if(!r.ok)throw new Error(s.errore||r.status);
if(s.pronto){q.innerHTML='';st.className='ok';st.textContent='WhatsApp collegato. Puoi chiudere questa pagina.';return}
if(s.qr){q.innerHTML='<img alt="QR WhatsApp" src="'+s.qr+'">';st.className='';st.textContent='Inquadra il QR. Si rinnova da solo.'}
else{q.innerHTML='';st.className=s.errore?'ko':'';st.textContent=s.errore?('Errore: '+s.errore):'Avvio di WhatsApp in corso (fino a 1-2 minuti)...'}}
catch(e){q.innerHTML='';st.className='ko';st.textContent='Servizio WhatsApp spento. Avvia avvia_server_jarvis.bat e guarda la finestra "JARVIS - WhatsApp".'}}
aggiorna();setInterval(aggiorna,4000);
</script></body></html>"""


@app.route("/r1/installa")
@richiede_accesso
def pagina_installa_r1():
    """Pagina con il QR da inquadrare con il Rabbit R1 per installare JV come 'creation'."""
    from html import escape

    base = _indirizzo_r1()
    problemi = []
    if not base.startswith("https://"):
        problemi.append("Manca l'indirizzo pubblico https: metti INDIRIZZO_R1 in config.py (Tailscale Funnel, Fase 14).")
    if not config.PASSWORD_PANNELLO:
        problemi.append("Manca PASSWORD_PANNELLO in config.py: senza password l'accesso da internet è bloccato.")
    qr = ""
    if not problemi:
        import segno

        versione = int(time.time()) // 60  # cambia a ogni nuovo QR: il R1 tiene in memoria l'indirizzo
        dati = json.dumps({
            "title": "JV",
            "url": f"{base}/r1?k={_segreto(FILE_TOKEN_R1)}&v={versione}",
            "description": "JV, l'assistente di Jarvis",
            "iconUrl": f"{base}/web/icona-192.png",
            "themeColor": "#C96442",
        }, ensure_ascii=False)
        qr = segno.make(dati, error="m").png_data_uri(scale=6, border=3, dark="#000000", light="#ffffff")
    corpo = "".join(f"<p class='ko'>{escape(p)}</p>" for p in problemi) or f"<img src='{qr}' alt='QR di installazione per Rabbit R1'>"
    return f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Installa JV</title>
<style>body{{margin:0;padding:24px 16px;background:#262624;color:#f5f4ef;font-family:system-ui,sans-serif;text-align:center}}
img{{width:min(80vw,360px);border-radius:12px;background:#fff}}ol{{text-align:left;max-width:460px;margin:16px auto;line-height:1.5}}
.ko{{color:#f0a58c}}button{{padding:10px 16px;border-radius:10px;border:0;background:#c96442;color:#fff;font-size:15px}}
small{{color:#a6a39a}}</style></head><body>
<h1 style="font-family:Georgia,serif">Installa JV sul Rabbit R1</h1>{corpo}
<ol><li>Sul R1 apri la fotocamera e inquadra questo QR.</li><li>Conferma l'installazione: JV compare tra le creations.</li>
<li>Aprilo: entra da solo, senza password.</li></ol>
<form method="post" action="/api/r1/nuova_chiave"><button>Nuova chiave (annulla i QR vecchi)</button></form>
<p><small>Il QR contiene la chiave di accesso: non mostrarlo e non fotografarlo per altri.</small></p></body></html>"""


@app.route("/api/r1/nuova_chiave", methods=["POST"])
@richiede_accesso
def api_r1_nuova_chiave():
    """Cambia la chiave del QR: il R1 (e chiunque abbia un QR vecchio) dovrà reinstallare JV."""
    with open(os.path.join(CARTELLA_DATI, FILE_TOKEN_R1), "w", encoding="utf-8") as f:
        f.write(secrets.token_hex(32))
    extra.registra("accesso", "nuova chiave per il Rabbit R1", request.remote_addr)
    return redirect("/r1/installa")


@app.route("/web/<nome>")
def risorse(nome):
    if nome not in FILE_WEB:
        abort(404)
    return send_from_directory(CARTELLA_WEB, nome)


@app.route("/sw.js")
def service_worker():
    """Service worker dell'app per telefono: deve stare nella radice del sito."""
    r = send_from_directory(CARTELLA_WEB, "sw.js")
    r.headers["Cache-Control"] = "no-cache"
    r.headers["Service-Worker-Allowed"] = "/"
    return r


@app.route("/vocali/<nome>")
@richiede_accesso
def vocale(nome):
    nome = os.path.basename(nome)
    tipo = {"ogg": "audio/ogg", "mp3": "audio/mpeg", "m4a": "audio/mp4", "opus": "audio/ogg"}.get(nome.rsplit(".", 1)[-1].lower())
    return send_from_directory(whatsapp_reader.CARTELLA_VOCALI, nome, mimetype=tipo)


# =============================== ANNUNCI ===============================
# Frasi che il pannello deve dire ad alta voce (es. esiti di comandi vocali).
_annunci, _blocco_annunci = [], threading.Lock()


def annuncia(testo, **extra):
    with _blocco_annunci:
        _annunci.append({"id": len(_annunci) + 1, "testo": testo, "ora": time.time(), **extra})
        del _annunci[:-100]


try:  # Claude avviato da solo sul PC: i suoi avvisi arrivano a JV
    import claude_auto as _claude_auto

    _claude_auto.annuncia = annuncia
except Exception:  # noqa: BLE001
    pass


# galleria di JV: foto scattate con la fotocamera di JV (+ foto ricevute su WhatsApp)
CARTELLA_FOTO_JV = os.path.join(CARTELLA_DATI, "foto_jv")


@app.route("/api/foto_jv", methods=["GET", "POST"])
@richiede_accesso
def api_foto_jv():
    import base64

    if request.method == "POST":
        immagine = (request.get_json(silent=True) or {}).get("immagine", "")
        dati = immagine.split(",", 1)[1] if immagine.startswith("data:") else immagine
        try:
            grezzi = base64.b64decode(dati)
        except Exception:
            return jsonify(errore="Foto non valida."), 400
        if not grezzi or len(grezzi) > 15 * 1024 * 1024:
            return jsonify(errore="Foto vuota o troppo grande."), 400
        os.makedirs(CARTELLA_FOTO_JV, exist_ok=True)
        nome = time.strftime("%Y%m%d_%H%M%S") + f"_{secrets.token_hex(2)}.jpg"
        with open(os.path.join(CARTELLA_FOTO_JV, nome), "wb") as f:
            f.write(grezzi)
        return jsonify(nome=nome)
    foto = []
    for cartella, prefisso, fonte in ((CARTELLA_FOTO_JV, "/api/foto_jv/", "JV"),
                                       (os.path.join(CARTELLA_DATI, "whatsapp_foto"), "/api/wa_foto/", "WhatsApp")):
        try:
            for n in os.listdir(cartella):
                if re.fullmatch(r"[A-Za-z0-9_]{1,60}\.(jpg|png|webp|gif)", n):
                    foto.append({"url": prefisso + n, "fonte": fonte, "ora": os.path.getmtime(os.path.join(cartella, n))})
        except OSError:
            pass
    foto.sort(key=lambda x: -x["ora"])
    return jsonify(foto[:120])


@app.route("/api/foto_jv/<nome>")
@richiede_accesso
def api_foto_jv_file(nome):
    if not re.fullmatch(r"[A-Za-z0-9_]{1,60}\.jpg", nome):
        abort(404)
    return send_from_directory(CARTELLA_FOTO_JV, nome)


@app.route("/api/battuta")
@richiede_accesso
def api_battuta():
    import intrattenimento

    return jsonify(testo=intrattenimento.battuta())


@app.route("/api/idee", methods=["GET", "POST"])
@richiede_accesso
def api_idee():
    import idee

    if request.method == "POST":
        idee.aggiungi((request.get_json(silent=True) or {}).get("testo", ""))
    return jsonify(idee.elenco())


# Materiale scolastico e Info: caricare file da JV nelle cartelle giuste di Jarvis
@app.route("/api/archivio/<sezione>")
@richiede_accesso
def api_archivio(sezione):
    import archivio

    try:
        return jsonify(archivio.elenco(sezione))
    except ValueError as e:
        return jsonify(errore=str(e)), 400


@app.route("/api/archivio/<sezione>/<azione>", methods=["POST"])
@richiede_accesso
def api_archivio_azione(sezione, azione):
    import archivio

    try:
        if azione == "carica":
            caricati = []
            for f in request.files.getlist("file"):
                caricati.append(archivio.carica(sezione, request.form.get("cartella", ""), f.filename, f.read(),
                                                request.form.get("pagina", "")))
            # foto scattata con la fotocamera di JV (dataURL)
            immagine = request.form.get("immagine", "")
            if immagine:
                import base64

                dati = base64.b64decode(immagine.split(",", 1)[1] if immagine.startswith("data:") else immagine)
                caricati.append(archivio.carica(sezione, request.form.get("cartella", ""),
                                                time.strftime("foto_%Y%m%d_%H%M%S.jpg"), dati, request.form.get("pagina", "")))
            if not caricati:
                return jsonify(errore="Nessun file ricevuto."), 400
            extra.registra("archivio", f"{sezione}: caricati {', '.join(caricati)}", request.remote_addr)
            return jsonify(ok=True, caricati=caricati, **archivio.elenco(sezione))
        d = request.get_json(silent=True) or {}
        if azione == "elimina":
            archivio.elimina(sezione, d.get("cartella", ""), d.get("nome", ""))
        elif azione == "nuova_cartella":
            archivio.nuova_cartella(sezione, d.get("nome", ""))
        else:
            abort(404)
        return jsonify(ok=True, **archivio.elenco(sezione))
    except ValueError as e:
        return jsonify(errore=str(e)), 400


@app.route("/api/proposte")
@richiede_accesso
def api_proposte():
    import proposte

    return jsonify([{k: d.get(k) for k in ("id", "titolo", "descrizione", "stato", "file", "decisa", "motivo")}
                    for d in proposte.elenco()])


@app.route("/api/proposte/<id_p>")
@richiede_accesso
def api_proposta(id_p):
    import proposte

    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,60}", id_p):
        abort(404)
    d = proposte.dettaglio(id_p)
    return jsonify(d) if d else (jsonify(errore="Proposta non trovata."), 404)


def _riavvia_jarvis():
    """Dopo una proposta accettata: i servizi si chiudono e le loro finestre li fanno ripartire (circa 15 secondi)."""
    time.sleep(2)
    for f in (lambda: wa("esci", {}), lambda: alexa("esci", {})):
        try:
            f()
        except Exception:
            pass
    os._exit(0)


def riavvia_server():
    """Spegne e riaccende tutto Jarvis con riavvia_server_jarvis.bat (su Windows). Il .bat parte staccato da
    Jarvis (tramite "start"), cosi' non viene chiuso insieme alle finestre dei servizi."""
    bat = os.path.join(os.path.dirname(os.path.abspath(__file__)), "riavvia_server_jarvis.bat")
    if os.name == "nt" and os.path.exists(bat):
        import subprocess

        subprocess.Popen(["cmd", "/c", "start", "Riavvio di Jarvis", "/min", "cmd", "/c", bat],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        threading.Thread(target=_riavvia_jarvis, daemon=True).start()


DOMANDA_RIAVVIO = "Vuoi riavviare il server di Jarvis adesso per usare le novità? (circa 30 secondi)"


def chiedi_riavvio(perche):
    """Seconda richiesta su tutti i dispositivi: riavviare ora o piu' tardi."""
    annuncia(f"🔄 {perche}\n{DOMANDA_RIAVVIO}", jv=True, riavvio=True)


@app.route("/api/riavvia", methods=["POST"])
@richiede_accesso
def api_riavvia():
    extra.registra("sistema", "riavvio del server chiesto da JV", request.remote_addr)
    threading.Timer(1.5, riavvia_server).start()  # prima rispondo alla pagina, poi riavvio
    return jsonify(ok=True, testo="🔄 Riavvio Jarvis: torno fra circa 30 secondi.")


@app.route("/api/proposte/<id_p>/<azione>", methods=["POST"])
@richiede_accesso
def api_proposta_azione(id_p, azione):
    import proposte

    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,60}", id_p) or azione not in ("accetta", "rifiuta", "annulla"):
        abort(404)
    if azione == "accetta":
        ok, msg, riavvio = proposte.accetta(id_p)
        extra.registra("claude", f"proposta {id_p} accettata: {msg}", request.remote_addr)
        if ok and riavvio:
            msg += " Per usare il codice nuovo serve riavviare il server."
            chiedi_riavvio(f"Proposta «{id_p}» applicata.")
            _file_codice["noti"] = _firma_codice()  # questi cambiamenti li ho gia' chiesti io
        elif ok:
            msg += " Ricarica la pagina (o riapri JV sul Rabbit) per vedere le novità."
        return jsonify(ok=ok, testo=msg, riavvio=bool(ok and riavvio))
    if azione == "rifiuta":
        motivo = (request.get_json(silent=True) or {}).get("motivo", "")
        proposte.rifiuta(id_p, motivo)
        extra.registra("claude", f"proposta {id_p} rifiutata: {motivo}", request.remote_addr)
        return jsonify(ok=True, testo="Rifiutata. Claude leggerà il motivo e ne farà una nuova.")
    ok, msg = proposte.annulla(id_p)
    if ok:
        chiedi_riavvio(f"Proposta «{id_p}» annullata: file rimessi com'erano.")
        _file_codice["noti"] = _firma_codice()
    return jsonify(ok=ok, testo=msg + (" Per tornare davvero alla versione di prima serve riavviare il server." if ok else ""),
                   riavvio=ok)


# ---- file di Jarvis cambiati sul disco (aggiornamento estratto da uno zip, ecc.): chiedo se riavviare
_CARTELLA_JARVIS = os.path.dirname(os.path.abspath(__file__))


def _firma_codice():
    """Data di modifica dei file che servono al server (Python e servizi Node) e delle pagine."""
    firma = {}
    for base, est in ((_CARTELLA_JARVIS, (".py",)), (os.path.join(_CARTELLA_JARVIS, "whatsapp"), (".js",)),
                      (os.path.join(_CARTELLA_JARVIS, "web"), (".js", ".css", ".html"))):
        try:
            for n in os.listdir(base):
                if n.endswith(est):
                    try:
                        firma[os.path.relpath(os.path.join(base, n), _CARTELLA_JARVIS)] = os.path.getmtime(os.path.join(base, n))
                    except OSError:
                        pass
        except OSError:
            pass
    return firma


_file_codice = {"noti": _firma_codice(), "cambiati": set(), "da": 0.0}


def _controlla_file_cambiati():
    """Ogni 20 secondi. Aspetta che i file smettano di cambiare (estrazione dello zip) e poi chiede una volta sola."""
    adesso = _firma_codice()
    nuovi = {k for k, v in adesso.items() if _file_codice["noti"].get(k) != v}
    if nuovi - _file_codice["cambiati"]:
        _file_codice["cambiati"] |= nuovi
        _file_codice["da"] = time.time()
        return
    if not _file_codice["cambiati"] or time.time() - _file_codice["da"] < 30:
        return
    cambiati = sorted(_file_codice["cambiati"])
    _file_codice.update(noti=adesso, cambiati=set())
    server = [f for f in cambiati if not f.replace("\\", "/").startswith("web/")]
    elenco = ", ".join(os.path.basename(f) for f in cambiati[:6]) + (f" e altri {len(cambiati) - 6}" if len(cambiati) > 6 else "")
    if server:
        chiedi_riavvio(f"Ho trovato file di Jarvis aggiornati ({elenco}).")
    else:
        annuncia(f"🔄 Pagine di JV aggiornate ({elenco}): ricarica la pagina (o riapri JV sul Rabbit) per vederle.",
                 jv=True, ricarica=True)


@app.route("/api/idee/claude", methods=["POST"])
@richiede_accesso
def api_idee_claude():
    import idee

    n, testo = idee.manda_a_claude()
    avvio = ""
    if n:
        import claude_auto

        avvio = claude_auto.avvia("idee mandate da JV")
    return jsonify(quante=n, testo=testo, elenco=idee.elenco(), claude=avvio)


@app.route("/api/claude/stato")
@richiede_accesso
def api_claude_stato():
    import claude_auto

    return jsonify(claude_auto.stato())


@app.route("/api/idee/modifica", methods=["POST"])
@richiede_accesso
def api_idee_modifica():
    import idee

    d = request.get_json(silent=True) or {}
    return jsonify(idee.modifica(str(d.get("id", "")), d.get("fatto"), bool(d.get("elimina"))))


@app.route("/api/foto/converti", methods=["POST"])
@richiede_accesso
def api_foto_converti():
    """Foto che il browser non sa aprire (HEIC dei telefoni, TIFF...): la converte in JPEG."""
    import base64
    import io

    dati = request.get_data(cache=False)
    if not dati or len(dati) > 40 * 1024 * 1024:
        return jsonify(errore="Foto vuota o troppo grande (max 40 MB)."), 400
    try:
        from PIL import Image, ImageOps

        try:
            import pillow_heif

            pillow_heif.register_heif_opener()
        except ImportError:
            pass
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(dati))).convert("RGB")
        img.thumbnail((1600, 1600))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=85)
    except Exception as e:
        return jsonify(errore=f"Formato non leggibile ({e.__class__.__name__}). Se è HEIC: esegui installa.bat per "
                              "aggiungere il supporto, oppure sul telefono imposta la fotocamera su JPEG."), 415
    return jsonify(immagine="data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode())


@app.route("/api/wa_foto/<nome>")
@richiede_accesso
def api_wa_foto(nome):
    """Foto ricevute su WhatsApp, scaricate quando chiedi i messaggi a JV."""
    if not re.fullmatch(r"[A-Za-z0-9]{1,40}\.(jpg|png|webp|gif)", nome):
        abort(404)
    return send_from_directory(os.path.join(CARTELLA_DATI, "whatsapp_foto"), nome)


@app.route("/api/sondaggi/vota", methods=["POST"])
@richiede_accesso
def api_sondaggi_vota():
    import sondaggi

    d = request.get_json(silent=True) or {}
    s = next((x for x in sondaggi.in_attesa(7) if x["id"] == d.get("id")), None)
    if not s:
        return jsonify(testo="Sondaggio non trovato o già votato.", esito="errore")
    scelte = [o for o in (d.get("opzioni") or []) if o in s.get("opzioni", [])]
    if not scelte:
        return jsonify(testo="Risposta non valida.", esito="errore")
    try:
        sondaggi.vota(s["id"], scelte, wa)
    except Exception as e:
        return jsonify(testo=f"Non sono riuscito a votare: {e}", esito="errore")
    return jsonify(testo=f"🗳️ Votato «{', '.join(scelte)}» su WhatsApp.", esito="ok", whatsapp="invia")


@app.route("/api/notifiche")
@richiede_accesso
def api_notifiche():
    import notifiche

    notifiche._wa = wa
    return jsonify(notifiche.conteggi())


@app.route("/api/notifiche/visto", methods=["POST"])
@richiede_accesso
def api_notifiche_visto():
    import notifiche

    return jsonify(conteggi=notifiche.segna_visto((request.get_json(silent=True) or {}).get("fonti")))


def _smista_gmail():
    import gmail_spam

    try:
        spostati = gmail_spam.smista()
        if spostati:
            extra.registra("auto", f"messe nello spam {len(spostati)} email automatiche")
            print(f"Gmail: {len(spostati)} email spostate nello spam.")
    except Exception as e:
        print("Smistamento Gmail:", e)


@app.route("/api/annunci")
@richiede_accesso
def annunci():
    dopo = int(request.args.get("dopo", 0))
    with _blocco_annunci:
        ultimo = _annunci[-1]["id"] if _annunci else 0
        return jsonify(ultimo=ultimo, annunci=[a for a in _annunci if a["id"] > dopo])


# ============================== AGENTE MSI ==============================
class AgenteMsi:
    def __init__(self):
        self.coda = []
        self.esiti = {}
        self.cond = threading.Condition()
        self.ultimo_contatto = 0
        self.stato = {}

    def online(self):
        return time.time() - self.ultimo_contatto < 60

    def invia(self, azione, parametri, attesa=25):
        if not getattr(config, "TOKEN_AGENTE_MSI", ""):
            return {"testo": "PC Msi non configurato (TOKEN_AGENTE_MSI in config.py).", "esito": "errore"}
        if not self.online():
            return {"testo": "Msi spento, fuori rete o agente non avviato.", "esito": "errore"}
        cid = secrets.token_hex(6)
        with self.cond:
            self.coda.append({"id": cid, "azione": azione, "parametri": parametri})
            self.cond.notify_all()
            fine = time.time() + attesa
            while cid not in self.esiti and time.time() < fine:
                self.cond.wait(timeout=fine - time.time())
            esito = self.esiti.pop(cid, None)
        if esito is None:
            return {"testo": "Comando inviato a Msi, nessuna conferma entro 25 secondi.", "esito": "incerto"}
        return {"esito": "ok", **esito}

    def attendi_comando(self, stato):
        with self.cond:
            self.ultimo_contatto = time.time()
            self.stato = stato or {}
            fine = time.time() + 25
            while not self.coda and time.time() < fine:
                self.cond.wait(timeout=fine - time.time())
                self.ultimo_contatto = time.time()
            return self.coda.pop(0) if self.coda else None

    def registra_esito(self, dati):
        with self.cond:
            self.esiti[dati.get("id")] = {k: v for k, v in dati.items() if k != "id"}
            self.cond.notify_all()


msi = AgenteMsi()


def _token_agente_valido():
    atteso = getattr(config, "TOKEN_AGENTE_MSI", "")
    return bool(atteso) and secrets.compare_digest(request.headers.get("X-Token-Agente", ""), atteso)


@app.route("/api/agente/attesa", methods=["POST"])
def agente_attesa():
    if not _token_agente_valido():
        abort(403)
    return jsonify(comando=msi.attendi_comando(request.get_json(silent=True)))


@app.route("/api/agente/esito", methods=["POST"])
def agente_esito():
    if not _token_agente_valido():
        abort(403)
    msi.registra_esito(request.get_json(silent=True) or {})
    return jsonify(ok=True)


# =============================== WHATSAPP ===============================
def wa(percorso, dati=None):
    corpo = json.dumps(dati).encode("utf-8") if dati is not None else None
    req = urllib.request.Request(f"{API_WHATSAPP}/{percorso}", data=corpo,
                                 method="POST" if dati is not None else "GET",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(json.loads(e.read().decode("utf-8") or "{}").get("errore", f"WhatsApp: errore {e.code}"))
    except (urllib.error.URLError, OSError):
        raise RuntimeError("Servizio WhatsApp spento.")


@app.route("/api/wa/<percorso>", methods=["GET", "POST"])
@richiede_accesso
def whatsapp(percorso):
    if percorso not in ("stato", "impostazioni", "chat", "messaggi", "invia", "inoltra", "vota", "letta", "foto", "vocale"):
        abort(404)
    url = f"{API_WHATSAPP}/{percorso}"
    if request.query_string:
        url += "?" + request.query_string.decode()
    dati = request.get_data() if request.method == "POST" else None
    req = urllib.request.Request(url, data=dati, method=request.method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return app.response_class(r.read(), status=r.status, mimetype="application/json")
    except urllib.error.HTTPError as e:
        return app.response_class(e.read(), status=e.code, mimetype="application/json")
    except (urllib.error.URLError, OSError):
        return jsonify(errore="Servizio WhatsApp spento. Avvialo con avvia_server_jarvis.bat"), 503


# ============================== SEGRETERIA ==============================
@app.route("/api/segreteria")
@richiede_accesso
def segreteria():
    id_nuovi = {r.get("id") for r in whatsapp_reader.nuovi()}
    regs = whatsapp_reader.tutti()
    regs = [r for r in regs if r.get("id") in id_nuovi] if request.args.get("solo_nuovi") == "1" else regs[-50:]
    risultato = []
    for r in regs:
        contenuti = []
        for c in r.get("contenuti", []):
            v = c.get("contenuto")
            if isinstance(v, dict) and v.get("vocale"):
                contenuti.append({"vocale": "/vocali/" + v["vocale"]})
            else:
                contenuti.append({"testo": str(v)})
        risultato.append({"id": r.get("id"), "contatto": r.get("contatto"), "inizio": r.get("inizio"),
                          "stato": r.get("stato"), "chiuso_con": r.get("chiuso_con"),
                          "origine": r.get("origine"), "contenuti": contenuti, "nuovo": r.get("id") in id_nuovi})
    return jsonify(risultato)


@app.route("/api/segreteria/letti", methods=["POST"])
@richiede_accesso
def segreteria_letti():
    ids = set((request.get_json(silent=True) or {}).get("ids", []))
    whatsapp_reader.segna_letti([r for r in whatsapp_reader.tutti() if r.get("id") in ids])
    return jsonify(ok=True)


# ================================ GOOGLE ================================
def _google(funzione):
    """Esegue una funzione Google e trasforma gli errori in JSON."""
    try:
        return jsonify(funzione())
    except Exception as e:
        return jsonify(errore=str(e)), 400


@app.route("/api/gmail/lista")
@richiede_accesso
def gmail_lista():
    import gmail_reader

    q = request.args.get("q", "is:unread")
    return _google(lambda: gmail_reader.elenca_email(q, config.EMAIL_DA_MOSTRARE, request.args.get("tutta") != "1"))


@app.route("/api/gmail/email/<id_messaggio>")
@richiede_accesso
def gmail_email(id_messaggio):
    import gmail_reader

    return _google(lambda: gmail_reader.leggi_email(id_messaggio))


@app.route("/api/gmail/pulizia")
@richiede_accesso
def gmail_pulizia():
    import gmail_pulizia as gp

    return _google(gp.analizza)


@app.route("/api/gmail/pesanti")
@richiede_accesso
def gmail_pesanti():
    import gmail_pulizia as gp

    return _google(gp.email_pesanti)


@app.route("/api/gmail/azione", methods=["POST"])
@richiede_accesso
def gmail_azione():
    import gmail_reader

    d = request.get_json(silent=True) or {}
    ids = [str(i) for i in d.get("ids", [])][:500]
    azioni = {"archivia": gmail_reader.archivia, "spam": gmail_reader.segna_spam, "cestina": gmail_reader.cestina}
    if d.get("azione") == "svuota_cestino":
        if d.get("conferma") is not True:
            return jsonify(errore="Serve conferma esplicita."), 400
        return _google(lambda: {"eliminate": gmail_reader.svuota_cestino()})
    if d.get("azione") not in azioni:
        return jsonify(errore="Azione non valida"), 400
    if not ids:
        return jsonify(errore=errore_utente("Non hai selezionato nessuna email.")), 400
    return _google(lambda: {"fatte": azioni[d["azione"]](ids)})


@app.route("/api/google/spazio")
@richiede_accesso
def google_spazio():
    import gmail_reader

    return _google(gmail_reader.spazio_account)


@app.route("/api/calendario/oggi")
@richiede_accesso
def calendario_oggi():
    import gmail_reader

    return _google(gmail_reader.eventi_oggi)


# ================================ TEAMS ================================
@app.route("/api/teams/nuovi")
@richiede_accesso
def teams_nuovi():
    import teams_reader

    if not teams_reader.configurato():
        return jsonify(configurato=False, messaggi=[], avvisi=[])
    return _google(lambda: {"configurato": True, **teams_reader.nuovi_messaggi()})


@app.route("/api/teams/visti", methods=["POST"])
@richiede_accesso
def teams_visti():
    import teams_reader

    teams_reader.segna_visti((request.get_json(silent=True) or {}).get("ids", []))
    return jsonify(ok=True)


# ============================= METEO / SISTEMA =============================
_cache_meteo = {}  # (citta, giorno) -> (ora, dati)
CODICI_METEO = {
    0: "sereno", 1: "quasi sereno", 2: "parzialmente nuvoloso", 3: "coperto", 45: "nebbia", 48: "nebbia",
    51: "pioviggine", 53: "pioviggine", 55: "pioviggine", 61: "pioggia debole", 63: "pioggia", 65: "pioggia forte",
    71: "neve debole", 73: "neve", 75: "neve forte", 80: "rovesci", 81: "rovesci", 82: "rovesci forti",
    95: "temporale", 96: "temporale con grandine", 99: "temporale con grandine",
}


def _json_url(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def tipo_meteo(codice, di_giorno=True):
    """Categoria per l'animazione di JV."""
    if codice in (0, 1):
        return "sole" if di_giorno else "luna"
    if codice == 2:
        return "parziale"
    if codice == 3:
        return "nuvole"
    if codice in (45, 48):
        return "nebbia"
    if codice in (71, 73, 75, 77, 85, 86):
        return "neve"
    if codice in (95, 96, 99):
        return "temporale"
    if codice in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return "pioggia"
    return "nuvole"


def _sigla_compatibile(sigla, provincia):
    """'BS' -> 'Brescia': le lettere della sigla compaiono in ordine nel nome, la prima e' l'iniziale."""
    sigla, provincia = sigla.lower(), (provincia or "").lower()
    if not provincia or provincia[0] != sigla[0]:
        return False
    i = 0
    for c in provincia:
        if i < len(sigla) and c == sigla[i]:
            i += 1
    return i == len(sigla)


def _trova_luogo(nome):
    """Geocodifica 'Idro BS', 'Idro (Brescia)', 'Roma'. Preferisce l'Italia e la provincia indicata."""
    nome = re.sub(r"[()]", " ", nome).strip()
    sigla = None
    m = re.match(r"^(.+?)[\s,]+([A-Za-z]{2})$", nome)
    if m and len(m.group(1)) > 2:
        nome, sigla = m.group(1).strip(), m.group(2)
    nome = re.sub(r"\s+", " ", nome)
    cerca = lambda n: _json_url("https://geocoding-api.open-meteo.com/v1/search?count=10&language=it&name="
                                + urllib.parse.quote(n)).get("results") or []
    risultati = cerca(nome)
    if not risultati and " " in nome:  # "Idro Brescia": paese + provincia scritta per intero
        paese, provincia = nome.rsplit(" ", 1)
        risultati = [r for r in cerca(paese) if provincia.lower() in (r.get("admin2") or "").lower()] or cerca(paese)
    if not risultati:
        raise ValueError(f"luogo '{nome}' non trovato")
    if sigla:
        con_sigla = [r for r in risultati if r.get("country_code") == "IT" and _sigla_compatibile(sigla, r.get("admin2"))]
        if con_sigla:
            return con_sigla[0]
    italiani = [r for r in risultati if r.get("country_code") == "IT"]
    return (italiani or risultati)[0]


def meteo(citta=None, giorno=0):
    """Meteo di oggi (giorno=0) o domani (giorno=1) per una localita' (di base CITTA_METEO)."""
    citta = (citta or getattr(config, "CITTA_METEO", "Milano")).strip()
    chiave = (citta.lower(), giorno)
    vecchio = _cache_meteo.get(chiave)
    if vecchio and time.time() - vecchio[0] < 900:
        return vecchio[1]
    g = _trova_luogo(citta)
    m = _json_url(
        "https://api.open-meteo.com/v1/forecast?timezone=auto&forecast_days=2"
        f"&latitude={g['latitude']}&longitude={g['longitude']}"
        "&current=temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m,is_day"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max")
    c, d = m["current"], m["daily"]
    if giorno == 0:
        codice, di_giorno = c["weather_code"], bool(c.get("is_day", 1))
    else:
        codice, di_giorno = d["weather_code"][giorno], True
    provincia = re.sub(r"^(Provincia|Citt[aà] metropolitana) d[i']\s*", "", g.get("admin2") or "").strip()
    luogo = g["name"] + (f" ({provincia})" if provincia and provincia != g["name"] and g.get("country_code") == "IT" else "")
    dati = {"citta": luogo, "temperatura": round(c["temperature_2m"]),
            "descrizione": CODICI_METEO.get(codice, "n.d."), "codice": codice, "tipo": tipo_meteo(codice, di_giorno),
            "vento": round(c["wind_speed_10m"]), "umidita": c["relative_humidity_2m"], "giorno": giorno,
            "minima": round(d["temperature_2m_min"][giorno]), "massima": round(d["temperature_2m_max"][giorno]),
            "pioggia": (d.get("precipitation_probability_max") or [None, None])[giorno]}
    _cache_meteo[chiave] = (time.time(), dati)
    return dati


@app.route("/api/meteo")
@richiede_accesso
def api_meteo():
    try:
        return jsonify(meteo())
    except Exception as e:
        return jsonify(errore=f"Meteo non disponibile: {e}"), 503


_avvio = time.time()


@app.route("/api/sistema")
@richiede_accesso
def sistema():
    dati = {"uptime_ore": round((time.time() - _avvio) / 3600, 1), "msi": {"online": msi.online(), **msi.stato}}
    try:
        import psutil

        disco = psutil.disk_usage(os.path.abspath(os.sep))
        dati.update(cpu=psutil.cpu_percent(interval=None), ram=psutil.virtual_memory().percent,
                    disco=round(disco.percent))
    except Exception:
        pass
    return jsonify(dati)


# ================================ COMANDI ================================
def _servizi():
    import gmail_pulizia
    import gmail_reader
    import teams_reader

    return {
        "msi": msi.invia, "wa": wa, "meccanica": esperto.rispondi, "chiedi": esperto.rispondi, "ricarica": esperto.ricarica, "meteo": meteo,
        "gmail_lista": lambda q: gmail_reader.elenca_email(q, config.EMAIL_DA_MOSTRARE),
        "gmail_analizza": gmail_pulizia.analizza, "spazio": gmail_reader.spazio_account,
        "eventi_oggi": gmail_reader.eventi_oggi, "evento": gmail_reader.aggiungi_evento_rapido,
        "drive_cerca": gmail_reader.cerca_drive, "teams": teams_reader.nuovi_messaggi,
        "accendi_msi": accendi_msi, "non_disturbare": non_disturbare,
        "fine_non_disturbare": fine_non_disturbare, "riepilogo": riepilogo, "alexa": alexa, "esperto": esperto,
        "svolgi_compiti": lambda bozze: threading.Thread(target=_svolgi_compiti, args=(bozze,), daemon=True).start(),
    }


interprete = None


@app.route("/api/comando", methods=["POST"])
@richiede_accesso
def comando():
    global interprete
    if interprete is None:
        interprete = Interprete(_servizi())
    d = request.get_json(silent=True) or {}
    import insulti

    insulti.imposta_contesto(d.get("testo", ""), d.get("umore", ""), d.get("irritazione", 0))
    r = interprete.esegui(d.get("testo", ""))
    try:
        import gusti

        gusti.osserva_comando(d.get("testo", ""), r.get("esito"))  # impara i tuoi gusti dai comandi
    except Exception:
        pass
    # i file creati (/compiti, "crea un file word...") vanno anche nel gruppo WhatsApp "Jarvis"
    file_wa = [f for f in ([r.get("file")] + list(r.get("altri_file") or [])) if isinstance(f, dict) and f.get("nome")]
    if file_wa and getattr(config, "FILE_SU_WHATSAPP", True):
        threading.Thread(target=_file_su_whatsapp, args=(file_wa,), daemon=True).start()
    extra.registra("comando", f"{d.get('testo', '')} -> {r['esito']}: {str(r.get('testo', ''))[:120]}",
                   "server (voce)" if _interno() else request.remote_addr)
    if d.get("annuncia"):
        annuncia(r["testo"], **{k: v for k, v in r.items() if k in ("azione_pannello", "immagine")})
    if "conversazione" in d:  # la versione R1 salva lo storico
        import conversazioni

        r = dict(r, conversazione=conversazioni.aggiungi(str(d.get("conversazione") or ""), d.get("testo", ""),
                                                         r.get("testo", ""), r.get("esito", "")))
    return jsonify(r)


# ============================== PREFERENZE ==============================
@app.route("/api/preferenze", methods=["GET", "POST"])
@richiede_accesso
def api_preferenze():
    import preferenze

    if request.method == "POST":
        return jsonify(preferenze.aggiorna(request.get_json(silent=True) or {}))
    return jsonify(preferenze.leggi())


# ============================ FILE CREATI ============================
@app.route("/api/file/<path:nome>")
@richiede_accesso
def api_file_creato(nome):
    """Scarica (o mostra, se e' un'immagine) un file creato da Jarvis."""
    import creatore

    nome = os.path.basename(nome)
    immagine = nome.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))
    return send_from_directory(creatore.CARTELLA, nome, as_attachment=not immagine)


# ============================ CONVERSAZIONI ============================
@app.route("/api/conversazioni")
@richiede_accesso
def api_conversazioni():
    import conversazioni

    return jsonify(conversazioni.elenco())


@app.route("/api/conversazioni/<id_conv>")
@richiede_accesso
def api_conversazione(id_conv):
    import conversazioni

    c = conversazioni.leggi(id_conv)
    return jsonify(c) if c else (jsonify(errore="Conversazione non trovata"), 404)


@app.route("/api/conversazioni/<id_conv>/elimina", methods=["POST"])
@richiede_accesso
def api_conversazione_elimina(id_conv):
    import conversazioni

    return jsonify(ok=conversazioni.elimina(id_conv))


# ================== TRASCRIZIONE OFFLINE (Vosk, per Rabbit R1) ==================
_vosk = {"modello": None}
_blocco_vosk = threading.Lock()


def _correggi_trascrizione(t):
    """Vosk non sente la 'h': 'domani o il dentista' -> 'domani ho il dentista'."""
    t = re.sub(r"^(o|a|anno)\s+(?=(il|la|lo|l'|un|una|uno|i|gli|le|fame|sete|sonno|freddo|caldo|finito|fatto|visto|detto|"
               r"bisogno|voglia|paura|ragione|torto|capito|preso|messo|scritto|letto|mangiato|studiato|perso|vinto)\b)",
               lambda m: {"o": "ho ", "a": "ha ", "anno": "hanno "}[m.group(1)], t)
    t = re.sub(r"\b(oggi|domani|dopodomani|stasera|stamattina|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|"
               r"alle \w+|io|non|gi[aà]|anche|che|poi)\s+o\s+(?=(il|la|lo|l'|un|una|uno|i|gli|le|fame|sete|sonno|bisogno|voglia|paura|"
               r"finito|fatto|visto|capito|preso|messo|scritto|letto|studiato|la verifica|l'interrogazione)\b)", r"\1 ho ", t)
    return t


@app.route("/api/trascrivi", methods=["POST"])
@richiede_accesso
def api_trascrivi():
    """Riceve audio PCM 16 bit mono 16 kHz (grezzo) e restituisce il testo. Nessun dato esce dal server."""
    dati = request.get_data(cache=False)
    if not dati or len(dati) < 3200:
        return jsonify(testo="")
    if len(dati) > 16000 * 2 * 30:
        return jsonify(errore="Audio troppo lungo (massimo 30 secondi)."), 400
    try:
        from vosk import KaldiRecognizer, Model, SetLogLevel

        with _blocco_vosk:
            if _vosk["modello"] is None:
                import ascolto

                SetLogLevel(-1)
                _vosk["modello"] = Model(ascolto.prepara_modello())
        ric = KaldiRecognizer(_vosk["modello"], 16000)
        ric.AcceptWaveform(dati)
        testo = json.loads(ric.FinalResult()).get("text", "")
        return jsonify(testo=_correggi_trascrizione(testo))
    except Exception as e:
        return jsonify(errore=f"Trascrizione non disponibile: {e}"), 503


# ============================ FUNZIONI EXTRA ============================
FILE_ND = os.path.join(CARTELLA_DATI, "non_disturbare.json")


def accendi_msi():
    mac = getattr(config, "MAC_MSI", "")
    if not mac:
        return {"testo": "Accensione Msi non configurata: manca MAC_MSI in config.py (GUIDA, Fase 16).", "esito": "errore"}
    if msi.online():
        return {"testo": "Msi è già acceso.", "esito": "ok"}
    extra.wake_on_lan(mac, getattr(config, "BROADCAST_RETE", "255.255.255.255"))
    return {"testo": "Segnale di accensione inviato a Msi. Serve circa un minuto.", "esito": "ok"}


def non_disturbare(ore):
    imp = wa("impostazioni")
    stato = {"fino": time.time() + ore * 3600, "modo_precedente": imp.get("risposta_automatica", "scelte")}
    if os.path.exists(FILE_ND):  # gia' attivo: conserva la modalita' originale
        with open(FILE_ND, encoding="utf-8") as f:
            stato["modo_precedente"] = json.load(f).get("modo_precedente", stato["modo_precedente"])
    wa("impostazioni", {"risposta_automatica": "tutti"})
    with open(FILE_ND, "w", encoding="utf-8") as f:
        json.dump(stato, f)
    fine = time.strftime("%H:%M", time.localtime(stato["fino"]))
    return {"testo": f"Non disturbare attivo fino alle {fine}: la segreteria risponde a tutte le chat private.", "esito": "ok"}


def fine_non_disturbare():
    if not os.path.exists(FILE_ND):
        return {"testo": "Non disturbare non era attivo.", "esito": "ok"}
    with open(FILE_ND, encoding="utf-8") as f:
        precedente = json.load(f).get("modo_precedente", "scelte")
    wa("impostazioni", {"risposta_automatica": precedente})
    os.remove(FILE_ND)
    return {"testo": "Non disturbare terminato. Segreteria ripristinata.", "esito": "ok"}


def riepilogo():
    """Riepilogo della giornata: data, meteo, agenda, posta, WhatsApp, Teams, promemoria."""
    import gmail_reader
    import teams_reader

    giorni = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
    mesi = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
            "settembre", "ottobre", "novembre", "dicembre"]
    oggi = time.localtime()
    parti = [f"Riepilogo di {giorni[oggi.tm_wday]} {oggi.tm_mday} {mesi[oggi.tm_mon - 1]}."]
    try:
        import agenda

        nuovi = agenda.nuovi_da_riferire()
        if nuovi:
            parti.append("NUOVO IN AGENDA: " + "; ".join(agenda.frase(i) for i in nuovi[:6]) + ".")
        prossimi, _ = agenda.prossimi(7)
        if prossimi:
            parti.append("Prossimi impegni: " + "; ".join(agenda.frase(i) for i in prossimi[:8]) + ".")
        else:
            parti.append("Nessun impegno nei prossimi 7 giorni.")
    except Exception:
        pass
    try:
        m = meteo()
        parti.append(f"Meteo {m['citta']}: {m['descrizione']}, da {m['minima']} a {m['massima']} gradi.")
    except Exception:
        pass
    try:
        parti.append(f"Email non lette: {gmail_reader.conta('is:unread in:inbox')}.")
    except Exception:
        pass
    try:
        chat = [c for c in wa("chat") if c["non_letti"] > 0]
        parti.append(f"WhatsApp: messaggi non letti in {len(chat)} chat.")
    except Exception:
        pass
    nuovi = [r for r in whatsapp_reader.nuovi() if r.get("stato") == "completato"]
    if nuovi:
        parti.append(f"Segreteria: {len(nuovi)} messaggi da " + ", ".join(sorted({r['contatto'] for r in nuovi})) + ".")
    if teams_reader.configurato():
        try:
            parti.append(f"Teams: {len(teams_reader.nuovi_messaggi()['messaggi'])} nuovi messaggi dei professori.")
        except Exception:
            pass
    try:
        import github_jarvis

        if github_jarvis.configurato():
            n = [x for x in github_jarvis.notifiche() if x["non_letta"]]
            parti.append(f"GitHub: {len(n)} notifiche non lette.")
    except Exception:
        pass
    try:
        import scoperte

        per_te, _ = scoperte.per_te(3)
        if per_te:
            parti.append("Per te: " + " ".join(f"{x['titolo']} ({x['fonte']})." for x in per_te))
    except Exception:
        pass
    oggi_iso = time.strftime("%Y-%m-%d")
    prom = [p for p in extra.promemoria() if p["quando"][:10] == oggi_iso]
    if prom:
        parti.append("Promemoria di oggi: " + "; ".join(f"{p['quando'][11:16]} {p['testo']}" for p in prom) + ".")
    return " ".join(parti)


def _file_su_whatsapp(lista):
    """Manda i file nel gruppo WhatsApp "Jarvis" (o nella chat "Tu" se il gruppo non c'e')."""
    for f in lista:
        try:
            wa("invia_file_a_me", {"file": f["nome"], "didascalia": f["nome"]})
        except Exception:
            pass


def _a_me(testo):
    """Messaggio WhatsApp a se stessi (se il servizio e' attivo)."""
    try:
        wa("invia_a_me", {"testo": testo})
    except Exception:
        pass


def _svolgi_compiti(bozze):
    """Compiti nuovi: JV li fa in Word/PDF e li manda in chat, oppure dice perche' non puo'."""
    import compiti_auto

    for b in bozze:
        if b.get("fonte") not in ("teams_chat", "teams_compito", "classeviva", "posta_scuola"):
            continue  # solo i compiti della scuola (Teams e ClasseViva)
        try:
            r = compiti_auto.svolgi(b)
        except Exception as e:
            r = {"fatto": False, "file": None, "messaggio": f"📚 Compito «{b.get('titolo', '')}»: non riuscito ({e})."}
        annuncia(r["messaggio"], jv=True, **({"file": r["file"]} if r["file"] else {}))
        extra.registra("auto", r["messaggio"][:200])
        _a_me(r["messaggio"])
        if r["file"]:
            try:
                wa("invia_file_a_me", {"file": r["file"]["nome"], "didascalia": r["file"]["nome"]})
            except Exception:
                pass


_preparazione = threading.Lock()


def _prepara_compiti_in_anticipo():
    """Cosi' /compiti e' istantaneo: svolge i compiti non ancora fatti (anche quelli vecchi) e rifa' il PDF."""
    if not _preparazione.acquire(blocking=False):
        return  # sta gia' lavorando
    try:
        import compiti
        import compiti_auto
        import libri_scuola

        if getattr(config, "COMPITI_SVOLGI_DA_SOLO", True):
            fatti = compiti_auto.gia_fatti()
            da_fare = [b for b in compiti.bozze() if b.get("fonte") in ("teams_chat", "teams_compito", "classeviva", "posta_scuola")
                       and b["id"] not in fatti and b["id"] not in compiti_auto._in_lavorazione]
            if da_fare:
                _svolgi_compiti(da_fare)
        try:
            libri_scuola.prepara_in_anticipo()
        except RuntimeError:
            pass  # ClasseViva non collegato
    except Exception as e:
        print("Preparazione compiti:", e)
    finally:
        _preparazione.release()


def _calendario_scuola():
    import calendario_auto

    for v in calendario_auto.sincronizza_scuola():
        testo = f"📅 Messo in calendario: {v['titolo']} – {calendario_auto.quando_leggibile(v)}."
        annuncia(testo, jv=True)
        extra.registra("auto", testo)
    for v in calendario_auto.interrogazioni():
        verbo = "Spostata in calendario" if v.get("spostata") else "Messa in calendario"
        testo = f"🎤 Tocca a te! {verbo}: {v['titolo']} – {calendario_auto.quando_leggibile(v)}."
        annuncia(testo, jv=True)
        extra.registra("auto", testo)
        _a_me(testo)


def pianificatore():
    """Ogni 20 secondi: promemoria scaduti, fine non disturbare, riepilogo quotidiano."""
    ultimo_riepilogo = None
    ultimo_controllo_compiti = 0.0
    ultima_ora_suggerita = None
    ultimo_controllo_oggetti = 0.0
    ultimo_spam = time.time() - 9 * 60  # primo smistamento circa 1 minuto dopo l'avvio
    while True:
        try:
            ora_corrente = time.strftime("%Y-%m-%d %H")
            if ora_corrente != ultima_ora_suggerita and int(time.strftime("%M")) >= 2:
                ultima_ora_suggerita = ora_corrente
                import ritratto

                try:
                    a = ritratto.suggerimento_adesso()
                    if a:
                        annuncia(f"Di solito a quest'ora fai \"{a['comando']}\". Vuoi che lo faccia? Di' 'sì, fallo' oppure 'no grazie'.")
                except Exception as e:
                    print("Suggerimenti:", e)
            if time.time() - ultimo_controllo_oggetti > 3 * 3600:
                ultimo_controllo_oggetti = time.time()
                import scoperte

                try:
                    for n in scoperte.novita_oggetti()[:5]:
                        testo = f"Novità su {n['oggetto']}: {n['titolo']} ({n['fonte']})."
                        annuncia(testo)
                        _a_me("🔎 " + testo + " " + n["link"])
                except Exception as e:
                    print("Oggetti seguiti:", e)
            minuti = getattr(config, "COMPITI_OGNI_MINUTI", 15)
            if minuti and time.time() - ultimo_controllo_compiti > minuti * 60:
                import agenda

                try:
                    for i in agenda.da_notificare():
                        testo = "Nuovo in agenda: " + agenda.frase(i)
                        annuncia(testo)
                        _a_me("🗓️ " + testo)
                except Exception as e:
                    print("Agenda:", e)
                ultimo_controllo_compiti = time.time()
                import compiti
                import teams_reader

                if teams_reader.configurato() or os.path.exists(os.path.join(CARTELLA, "token.json")):
                    nuove, _ = compiti.scansiona()
                    for b in nuove:
                        testo = (f"Nuova richiesta di esercizi da {b['da']}: {len(b['esercizi'])} esercizi, "
                                 f"{'su foglio' if b['tipo'] == 'foglio' else 'da consegnare in digitale'}. "
                                 "Bozza pronta nella sezione Compiti.")
                        annuncia(testo, azione_pannello="compiti")
                        _a_me("📚 " + testo)
                if getattr(config, "CALENDARIO_AUTOMATICO", True):
                    threading.Thread(target=_calendario_scuola, daemon=True).start()
                threading.Thread(target=_prepara_compiti_in_anticipo, daemon=True).start()
            try:  # file creati da Claude su richiesta di JV (compiti che Ollama non ha fatto in tempo)
                import richieste_claude

                for c in richieste_claude.consegne():
                    testo = f"📚 Compito «{c['titolo']}» fatto da Claude: {c['file']['nome']}. Controllalo e consegnalo tu."
                    annuncia(testo, jv=True, file=c["file"])
                    _a_me(testo)
                    try:
                        wa("invia_file_a_me", {"file": c["file"]["nome"], "didascalia": c["file"]["nome"]})
                    except Exception:
                        pass
                    extra.registra("auto", testo)
            except Exception as e:
                print("Richieste a Claude:", e)
            try:  # file di Jarvis cambiati (aggiornamento): chiedo se riavviare
                _controlla_file_cambiati()
            except Exception as e:
                print("Controllo aggiornamenti:", e)
            try:  # ogni 10 minuti: se ci sono richieste per Claude ancora da fare, lo avvio (altrimenti non consuma niente)
                import claude_auto

                claude_auto.controllo_periodico()
            except Exception as e:
                print("Claude automatico:", e)
            try:  # proposte di Claude da approvare: JV te le mostra su ogni dispositivo
                import proposte

                for pr in proposte.da_annunciare():
                    testo = f"🤖 Claude propone: «{pr.get('titolo', 'modifica')}» ({len(pr.get('file', []))} file). Guardala e decidi."
                    annuncia(testo, jv=True, proposta={"id": pr["id"], "titolo": pr.get("titolo", "")})
                    _a_me(testo + " Aprila su JV: menu ☰ → 📝 Idee → 🤖 Proposte di Claude.")
            except Exception as e:
                print("Proposte:", e)
            try:  # sondaggi WhatsApp (non 5AM): JV propone le risposte
                import sondaggi

                for so in sondaggi.da_annunciare():
                    annuncia(sondaggi.testo(so), jv=True, sondaggio={k: so.get(k) for k in ("id", "domanda", "opzioni", "multipla", "chat_nome")})
            except Exception as e:
                print("Sondaggi:", e)
            ogni_spam = getattr(config, "GMAIL_SPAM_OGNI_MINUTI", 10) * 60
            if getattr(config, "GMAIL_SPAM_AUTOMATICO", False) and time.time() - ultimo_spam > ogni_spam:
                ultimo_spam = time.time()
                threading.Thread(target=_smista_gmail, daemon=True).start()
            for p in extra.promemoria_scaduti():
                annuncia("Promemoria: " + p["testo"])
                extra.registra("promemoria", p["testo"])
                if getattr(config, "PROMEMORIA_SU_WHATSAPP", True):
                    _a_me("⏰ Promemoria Jarvis: " + p["testo"])
            if os.path.exists(FILE_ND):
                with open(FILE_ND, encoding="utf-8") as f:
                    fino = json.load(f).get("fino", 0)
                if time.time() >= fino:
                    annuncia(fine_non_disturbare()["testo"])
            ora_r = getattr(config, "ORA_RIEPILOGO", "")
            oggi = time.strftime("%Y-%m-%d")
            if ora_r and time.strftime("%H:%M") >= ora_r and ultimo_riepilogo != oggi:
                ultimo_riepilogo = oggi
                testo = riepilogo()
                annuncia(testo)
                if getattr(config, "RIEPILOGO_SU_WHATSAPP", True):
                    _a_me("📋 " + testo)
        except Exception as e:
            print("Pianificatore:", e)
        time.sleep(20)


# ================================ MEMORIA ================================
app.config["MAX_CONTENT_LENGTH"] = 210 * 1024 * 1024  # video fino a 200 MB


@app.route("/api/memoria")
@richiede_accesso
def api_memoria():
    return jsonify(fatti=memoria.fatti(), comandi=memoria.alias(), documenti=memoria.documenti(),
                   non_capiti=memoria.non_capiti())


@app.route("/api/memoria/fatto", methods=["POST"])
@richiede_accesso
def api_memoria_fatto():
    testo = ((request.get_json(silent=True) or {}).get("testo") or "").strip()
    if len(testo.split()) < 2:
        return jsonify(errore=errore_utente("Scrivi un fatto intero, non una parola.")), 400
    f = memoria.aggiungi_fatto(testo)
    esperto.ricarica()
    extra.registra("memoria", f"fatto: {testo}", request.remote_addr)
    return jsonify(ok=True, nuovo=f is not None)


@app.route("/api/memoria/comando", methods=["POST"])
@richiede_accesso
def api_memoria_comando():
    global interprete
    d = request.get_json(silent=True) or {}
    frase, comando = (d.get("frase") or "").strip(), (d.get("comando") or "").strip()
    if interprete is None:
        interprete = Interprete(_servizi())
    if not frase or not comando:
        return jsonify(errore=errore_utente("Servono sia la frase sia il comando.")), 400
    if not interprete.riconosce(comando):
        return jsonify(errore=errore_utente(f"Il comando '{comando}' non esiste. Scrivi 'aiuto' per l'elenco.")), 400
    memoria.aggiungi_alias(frase, comando)
    extra.registra("memoria", f"comando: {frase} -> {comando}", request.remote_addr)
    return jsonify(ok=True)


@app.route("/api/memoria/documento", methods=["POST"])
@richiede_accesso
def api_memoria_documento():
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(errore=errore_utente("Non hai scelto nessun file.")), 400
    try:
        nome, caratteri = memoria.aggiungi_documento(f.filename, f.read())
    except ValueError as e:
        return jsonify(errore=str(e)), 400
    except Exception as e:
        return jsonify(errore=f"Impossibile leggere il file: {e}"), 400
    esperto.ricarica()
    extra.registra("memoria", f"documento: {nome}", request.remote_addr)
    import gusti

    gusti.registra(nome.replace("_", " "), "documento", 1.0)
    return jsonify(ok=True, nome=nome, caratteri=caratteri)


@app.route("/api/memoria/elimina", methods=["POST"])
@richiede_accesso
def api_memoria_elimina():
    d = request.get_json(silent=True) or {}
    tipo, chiave = d.get("tipo"), str(d.get("id", ""))
    azioni = {"fatto": memoria.elimina_fatto, "comando": memoria.elimina_alias,
              "documento": memoria.elimina_documento, "non_capito": memoria.elimina_non_capito}
    if tipo not in azioni:
        return jsonify(errore="Tipo non valido"), 400
    azioni[tipo](chiave)
    if tipo in ("fatto", "documento"):
        esperto.ricarica()
    return jsonify(ok=True)


# ================================= VOCE =================================
@app.route("/api/voce", methods=["POST"])
@richiede_accesso
def api_voce():
    """Audio WAV con la voce di Jarvis (Piper), riprodotto dal browser di qualsiasi dispositivo."""
    import io

    import voce_jarvis

    d = request.get_json(silent=True) or {}
    testo = (d.get("testo") or "").strip()
    if not testo:
        return jsonify(errore="Testo vuoto"), 400
    effetto = None  # quello di config.py
    if d.get("stile") == "r1":
        effetto = getattr(config, "VOCE_R1", "robottino")
    try:
        dati = voce_jarvis.sintetizza(testo, effetto, d.get("rabbia", 0) if d.get("stile") == "r1" else 0)
    except Exception as e:
        return jsonify(errore=f"Voce di Jarvis non disponibile: {e}"), 503
    from flask import send_file

    return send_file(io.BytesIO(dati), mimetype="audio/wav", max_age=86400)


# ============================== FOTO E VIDEO ==============================
@app.route("/media/<file>")
@richiede_accesso
def file_media(file):
    import media

    try:
        p = media.percorso(file)
    except ValueError:
        abort(404)
    return send_from_directory(os.path.dirname(p), os.path.basename(p), conditional=True)


@app.route("/api/media", methods=["GET", "POST"])
@richiede_accesso
def api_media():
    import media

    if request.method == "GET":
        return jsonify(media.elenco())
    f = request.files.get("file")
    descrizione = (request.form.get("descrizione") or "").strip()
    if not f or not f.filename:
        return jsonify(errore=errore_utente("Non hai scelto nessuna foto o video.")), 400
    if len(descrizione.split()) < 2:
        return jsonify(errore=errore_utente("Scrivi una descrizione di almeno due parole, o non la ritroverai mai.")), 400
    try:
        m = media.aggiungi(f.filename, f.stream, descrizione)
    except ValueError as e:
        return jsonify(errore=str(e)), 400
    extra.registra("media", f"{m['tipo']}: {descrizione}", request.remote_addr)
    import gusti

    gusti.registra(descrizione, "foto", 0.8)
    return jsonify(m)


@app.route("/api/media/elimina", methods=["POST"])
@richiede_accesso
def api_media_elimina():
    import media

    m = media.elimina(str((request.get_json(silent=True) or {}).get("id", "")))
    return jsonify(ok=bool(m))


@app.route("/api/media/invia", methods=["POST"])
@richiede_accesso
def api_media_invia():
    import media

    d = request.get_json(silent=True) or {}
    m = media.trova(str(d.get("id", "")))
    if not m:
        return jsonify(errore="Foto o video non trovato."), 404
    if not d.get("chat"):
        return jsonify(errore=errore_utente("A chi lo mando? Non hai scelto la chat.")), 400
    try:
        r = wa("invia_media", {"chat": d["chat"], "file": m["file"], "didascalia": d.get("didascalia", "")})
    except RuntimeError as e:
        return jsonify(errore=str(e)), 503
    return jsonify(r)


# ============================ ALEXA (casa) ============================
API_ALEXA = "http://127.0.0.1:3011"


def alexa(percorso, dati=None):
    corpo = json.dumps(dati).encode("utf-8") if dati is not None else None
    req = urllib.request.Request(f"{API_ALEXA}/{percorso}", data=corpo, method="POST" if dati is not None else "GET",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(json.loads(e.read().decode("utf-8") or "{}").get("errore", f"Alexa: errore {e.code}"))
    except (urllib.error.URLError, OSError):
        raise RuntimeError("Servizio Alexa spento.")


@app.route("/api/alexa/<percorso>", methods=["GET", "POST"])
@richiede_accesso
def api_alexa(percorso):
    if percorso not in ("stato", "dispositivi", "comando", "parla"):
        abort(404)
    try:
        return jsonify(alexa(percorso, request.get_json(silent=True) if request.method == "POST" else None))
    except RuntimeError as e:
        return jsonify(errore=str(e)), 503


# =============================== SPOTIFY ===============================
@app.route("/spotify/accedi")
@richiede_accesso
def spotify_accedi():
    import spotify_jarvis

    if request.host.split(":")[0] != "127.0.0.1":
        return redirect(f"http://127.0.0.1:{config.PORTA_PANNELLO}/spotify/accedi")
    try:
        return redirect(spotify_jarvis.url_accesso())
    except spotify_jarvis.ErroreSpotify as e:
        return str(e), 400


@app.route("/spotify/callback")
@richiede_accesso
def spotify_callback():
    import spotify_jarvis

    if request.args.get("error"):
        return "Accesso a Spotify annullato.", 400
    try:
        spotify_jarvis.completa_accesso(request.args.get("code", ""), request.args.get("state", ""))
    except spotify_jarvis.ErroreSpotify as e:
        return str(e), 400
    return redirect("/?spotify=ok")


def _sp(f):
    import spotify_jarvis

    try:
        return jsonify(f(spotify_jarvis))
    except spotify_jarvis.ErroreSpotify as e:
        testo = str(e)
        if testo == "PREMIUM":
            testo = "Per suonare le canzoni da JV Spotify richiede l'account Premium."
        return jsonify(errore=testo), 400


@app.route("/api/spotify/playlist")
@richiede_accesso
def api_sp_playlist():
    import spotify_jarvis
    import spotify_pc

    motivo = ""
    if request.args.get("modo") != "pc":
        try:
            return jsonify(playlist=spotify_jarvis.mie_playlist(), modo="api",
                           rifare_accesso=spotify_jarvis.manca_permesso_streaming())
        except spotify_jarvis.ErroreSpotify as e:
            motivo = str(e)
        except Exception as e:  # noqa: BLE001
            motivo = f"Spotify non risponde ({e})"
    # senza Premium (o Spotify non collegato): playlist dai link in config.SPOTIFY_PLAYLIST, musica dall'app sul PC
    return jsonify(playlist=spotify_pc.mie_playlist(), modo="pc", motivo=motivo)


@app.route("/api/spotify/playlist/<id_p>")
@richiede_accesso
def api_sp_brani(id_p):
    if not re.fullmatch(r"[A-Za-z0-9]{1,64}", id_p):
        abort(404)
    if request.args.get("modo") == "pc":
        import spotify_pc

        try:
            return jsonify(spotify_pc.brani(id_p))
        except Exception as e:  # noqa: BLE001
            return jsonify(errore=f"Non riesco a leggere la playlist: {e}"), 400
    return _sp(lambda sp: sp.brani(id_p, int(request.args.get("offset", 0) or 0)))


# ---- Spotify dal PC: l'app Spotify suona sul PC e JV trasmette l'audio a R1/telefono/browser (senza Premium)
def _sp_pc(f):
    import spotify_pc

    try:
        return jsonify(f(spotify_pc))
    except spotify_pc.ErroreDiretta as e:
        return jsonify(errore=str(e)), 400


@app.route("/api/spotify/diretta")
@richiede_accesso
def api_sp_diretta():
    import spotify_pc

    try:
        tipo, flusso = spotify_pc.ascolta()
    except spotify_pc.ErroreDiretta as e:
        return jsonify(errore=str(e)), 503
    return Response(flusso, mimetype=tipo, headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.route("/api/spotify/pc/verifica")
@richiede_accesso
def api_sp_pc_verifica():
    return _sp_pc(lambda s: (s.verifica(), {"ok": True})[1])


@app.route("/api/spotify/pc/stato")
@richiede_accesso
def api_sp_pc_stato():
    return _sp_pc(lambda s: s.stato())


@app.route("/api/spotify/pc/suona", methods=["POST"])
@richiede_accesso
def api_sp_pc_suona():
    d = request.get_json(silent=True) or {}
    return _sp_pc(lambda s: s.suona(d.get("uri", ""), d.get("titolo", "")))


@app.route("/api/spotify/pc/comando", methods=["POST"])
@richiede_accesso
def api_sp_pc_comando():
    azione = (request.get_json(silent=True) or {}).get("azione")
    if azione not in ("play", "pausa", "avanti", "indietro"):
        abort(400)
    return _sp_pc(lambda s: (s.tasto(azione), {"ok": True})[1])


@app.route("/api/spotify/token")
@richiede_accesso
def api_sp_token():
    return _sp(lambda sp: {"token": sp.token_per_player()})


@app.route("/api/spotify/dispositivi")
@richiede_accesso
def api_sp_dispositivi():
    return _sp(lambda sp: {"dispositivi": sp.dispositivi()})


@app.route("/api/spotify/suona", methods=["POST"])
@richiede_accesso
def api_sp_suona():
    d = request.get_json(silent=True) or {}
    return _sp(lambda sp: (sp.suona(d.get("device_id"), d.get("uri"), d.get("contesto"), d.get("uris")), {"ok": True})[1])


@app.route("/api/spotify/comando", methods=["POST"])
@richiede_accesso
def api_sp_comando():
    azione = (request.get_json(silent=True) or {}).get("azione")
    percorsi = {"pausa": ("PUT", "/me/player/pause"), "play": ("PUT", "/me/player/play"),
                "avanti": ("POST", "/me/player/next"), "indietro": ("POST", "/me/player/previous")}
    if azione not in percorsi:
        abort(400)
    return _sp(lambda sp: (sp._api(*percorsi[azione]), {"ok": True})[1])


@app.route("/api/spotify/testo")
@richiede_accesso
def api_sp_testo():
    import spotify_jarvis

    t = spotify_jarvis.testo_canzone(request.args.get("titolo", ""), request.args.get("artista", ""),
                                     int(float(request.args.get("durata", 0) or 0)))
    return jsonify(t or {"errore": "Testo non trovato per questa canzone."})


@app.route("/api/spotify/stato")
@richiede_accesso
def api_spotify_stato():
    import spotify_jarvis

    if not spotify_jarvis.configurato():
        return jsonify(collegato=False, client_id=bool(getattr(config, "SPOTIFY_CLIENT_ID", "")))
    try:
        return jsonify(collegato=True, in_ascolto=spotify_jarvis.in_ascolto())
    except spotify_jarvis.ErroreSpotify as e:
        return jsonify(collegato=True, errore=str(e))


# =============================== DISCORD ===============================
@app.route("/api/discord/messaggi")
@richiede_accesso
def api_discord_messaggi():
    import discord_jarvis

    try:
        nome, msgs = discord_jarvis.ultimi_messaggi(request.args.get("canale"))
        return jsonify(canale=nome, messaggi=msgs, canali=list(getattr(config, "DISCORD_CANALI", {})))
    except discord_jarvis.ErroreDiscord as e:
        return jsonify(errore=str(e), canali=list(getattr(config, "DISCORD_CANALI", {}))), 400


@app.route("/api/discord/scrivi", methods=["POST"])
@richiede_accesso
def api_discord_scrivi():
    import discord_jarvis

    d = request.get_json(silent=True) or {}
    if not (d.get("testo") or "").strip():
        return jsonify(errore=errore_utente("Messaggio vuoto.")), 400
    try:
        return jsonify(canale=discord_jarvis.scrivi(d.get("canale"), d["testo"]))
    except discord_jarvis.ErroreDiscord as e:
        return jsonify(errore=str(e)), 400


# ========================= CLASSEVIVA E AGENDA =========================
@app.route("/api/classeviva/<azione>", methods=["GET", "POST"])
@richiede_accesso
def api_classeviva(azione):
    import classeviva

    try:
        if azione == "stato":
            return jsonify(collegato=classeviva.configurato())
        if azione == "accedi" and request.method == "POST":
            d = request.get_json(silent=True) or {}
            r = classeviva.salva_credenziali(d.get("utente"), d.get("password"))
            extra.registra("classeviva", "collegato", request.remote_addr)
            return jsonify(r)
        if azione == "scollega" and request.method == "POST":
            classeviva.elimina_credenziali()
            return jsonify(ok=True)
    except classeviva.ErroreClasseViva as e:
        return jsonify(errore=str(e)), 400
    abort(404)


@app.route("/api/agenda")
@richiede_accesso
def api_agenda():
    import agenda

    impegni, avvisi = agenda.prossimi(int(request.args.get("giorni", 7)))
    return jsonify(impegni=impegni, avvisi=avvisi)


@app.route("/api/agenda/nuovi")
@richiede_accesso
def api_agenda_nuovi():
    import agenda

    nuovi = agenda.nuovi_da_riferire(segna=request.args.get("segna", "1") == "1")
    return jsonify([{**i, "frase": agenda.frase(i)} for i in nuovi])


# ============================== PER TE ==============================
@app.route("/api/pertete")
@richiede_accesso
def api_pertete():
    import gusti
    import guide
    import ritratto
    import scoperte

    testo, dati = ritratto.ritratto()
    return jsonify(ritratto=testo, abitudini=dati.get("abitudini", []), profilo=gusti.profilo(),
                   oggetti=scoperte.oggetti(), guide=guide.elenco())


@app.route("/api/pertete/scoperte")
@richiede_accesso
def api_pertete_scoperte():
    import scoperte

    lista, avvisi = scoperte.per_te(15)
    oggetti = {o["nome"]: scoperte.link_negozi(o["nome"]) for o in scoperte.oggetti()}
    return jsonify(scoperte=lista, avvisi=avvisi, negozi=oggetti)


@app.route("/api/pertete/<azione>", methods=["POST"])
@richiede_accesso
def api_pertete_azione(azione):
    import gusti
    import scoperte

    d = request.get_json(silent=True) or {}
    testo = (d.get("testo") or "").strip()
    if azione == "feedback":
        gusti.feedback(d.get("link", ""), d.get("titolo", ""), 1 if d.get("voto", 0) > 0 else -1)
    elif azione in ("piace", "non_piace", "dimentica", "segui", "smetti") and not testo:
        return jsonify(errore=errore_utente("Scrivi qualcosa, non il vuoto.")), 400
    elif azione == "piace":
        gusti.mi_piace(testo)
    elif azione == "non_piace":
        gusti.non_mi_piace(testo)
    elif azione == "dimentica":
        gusti.dimentica_interesse(testo)
    elif azione == "segui":
        scoperte.segui(testo)
    elif azione == "smetti":
        scoperte.smetti_di_seguire(testo)
    elif azione == "cancella_tutto":
        if d.get("conferma") is not True:
            return jsonify(errore="Serve conferma."), 400
        gusti.cancella_tutto()
        extra.registra("gusti", "profilo cancellato", request.remote_addr)
    else:
        abort(404)
    return jsonify(ok=True)


@app.route("/api/guide/<id_guida>")
@richiede_accesso
def api_guida(id_guida):
    import guide

    try:
        g = guide.carica(id_guida)
    except guide.ErroreGuida as e:
        return jsonify(errore=str(e)), 404
    guide.imposta_attuale(g["id"])
    return jsonify(g)


@app.route("/api/guide/muovi", methods=["POST"])
@richiede_accesso
def api_guida_muovi():
    import guide

    try:
        g, testo = guide.muovi((request.get_json(silent=True) or {}).get("direzione", "avanti"))
    except guide.ErroreGuida as e:
        return jsonify(errore=str(e)), 400
    return jsonify(guida=g, testo=testo)


# ================================ COMPITI ================================
@app.route("/api/compiti")
@richiede_accesso
def api_compiti():
    import compiti

    tutte = compiti.bozze(tutte=True)
    return jsonify(sorted(tutte, key=lambda b: b["creata"], reverse=True)[:40])


@app.route("/api/compiti/scansiona", methods=["POST"])
@richiede_accesso
def api_compiti_scansiona():
    import compiti

    nuove, avvisi = compiti.scansiona()
    return jsonify(nuove=len(nuove), avvisi=avvisi)


@app.route("/api/compiti/<azione>", methods=["POST"])
@richiede_accesso
def api_compiti_azione(azione):
    import compiti

    d = request.get_json(silent=True) or {}
    b = compiti.trova(str(d.get("id", "")))
    if not b:
        return jsonify(errore="Bozza non trovata."), 404
    if azione == "mostrata":
        compiti.segna_mostrata(b["id"])
    elif azione == "modifica":
        compiti.modifica_risposta(b["id"], str(d.get("risposta", "")))
    elif azione == "scarta":
        compiti.scarta(b["id"])
    elif azione == "invia":
        # conferma esplicita: l'utente deve scrivere/dire "manda esercizio"
        if re.sub(r"\s+", " ", str(d.get("conferma", "")).strip().lower()) not in ("manda esercizio", "manda l'esercizio"):
            return jsonify(errore=errore_utente("Per inviare devi scrivere esattamente: manda esercizio.")), 400
        try:
            dove = compiti.invia(b["id"])
        except ValueError as e:
            return jsonify(errore=str(e)), 400
        except Exception as e:
            return jsonify(errore=f"Invio non riuscito: {e}"), 502
        extra.registra("compiti", f"inviato: {b['titolo']} -> {dove}", request.remote_addr)
        return jsonify(ok=True, dove=dove)
    else:
        abort(404)
    return jsonify(ok=True)


# ============================ SCRITTURA A MANO ============================
def _immagine_richiesta():
    f = request.files.get("file")
    if f and f.filename:
        return f.read()
    return (request.get_json(silent=True) or {}).get("immagine") or ""


@app.route("/api/scrittura/riconosci", methods=["POST"])
@richiede_accesso
def api_scrittura_riconosci():
    import scrittura

    dati = _immagine_richiesta()
    if not dati:
        return jsonify(errore=errore_utente("Non hai scritto niente.")), 400
    try:
        return jsonify(scrittura.riconosci(dati))
    except ValueError as e:
        return jsonify(errore=str(e)), 400
    except Exception as e:
        return jsonify(errore=f"Immagine non leggibile: {e}"), 400


@app.route("/api/foto/analizza", methods=["POST"])
@richiede_accesso
def api_foto_analizza():
    """Foto dalla fotocamera (R1/telefono): leggi la scritta, risolvi l'esercizio scritto, oppure 'cos'e''?'."""
    global interprete
    d = request.get_json(silent=True) or {}
    immagine, azione = d.get("immagine") or "", d.get("azione") or "scritta"
    if not immagine:
        return jsonify(errore=errore_utente("Non c'è nessuna foto.")), 400
    import scrittura

    if azione in ("scritta", "esercizio"):
        import vista

        # prima il modello di Ollama che vede (legge molto meglio), poi il riconoscitore di Jarvis
        testo_ia = vista.leggi_testo_ia(immagine)
        try:
            letto = {"testo": testo_ia, "dubbi": 0} if testo_ia else scrittura.riconosci(immagine)
        except ValueError as e:
            letto = {"testo": "", "dubbi": 0, "errore": str(e)}
        if not (letto.get("testo") or "").strip():
            consiglio = ("" if vista.modello_visione() and "qwen2.5vl" in (vista.modello_visione() or "") else
                         " Per leggere meglio scarica il modello che legge il testo: nel Prompt dei comandi "
                         "«ollama pull qwen2.5vl:3b» (circa 3 GB).")
            r = {"testo": "Non riesco a leggere niente in questa foto: avvicinati, metti più luce e inquadra solo il testo."
                          + consiglio, "esito": "incerto"}
        else:
            testo = letto["testo"].strip()
            dubbi = f" ({letto['dubbi']} parole incerte: correggile nella sezione Scrittura del pannello)" if letto["dubbi"] else ""
            if azione == "scritta":
                r = {"testo": f"Ho letto: {testo}{dubbi}", "esito": "incerto" if letto["dubbi"] else "ok"}
            else:
                if interprete is None:
                    interprete = Interprete(_servizi())
                ris = interprete.esegui(testo.replace("\n", " "))
                r = {"testo": f"Ho letto: {testo}{dubbi}\n\n{ris['testo']}", "esito": ris["esito"]}
    elif azione == "descrivi":
        import vista

        r = vista.descrivi(immagine)
    elif azione == "domanda":  # "rispondi alla domanda 2 usando il libro di meccanica", "cos'e' questo pezzo?"
        import libri_scuola
        import vista

        richiesta = (d.get("testo") or "").strip()
        materia = libri_scuola.materia_da_frase(richiesta)
        if materia:
            testo_foto = vista.leggi_testo(immagine)
            r = libri_scuola.rispondi_con_libro(richiesta, materia, testo_foto)
            if testo_foto:
                r["testo"] = r["testo"] + f"\n\n(Testo che ho letto nella foto: {testo_foto[:300]}{'…' if len(testo_foto) > 300 else ''})"
        else:
            r = vista.descrivi(immagine, richiesta)
        azione = "domanda: " + richiesta[:60]
    else:
        return jsonify(errore="Azione sconosciuta"), 400
    if "conversazione" in d:
        import conversazioni

        r["conversazione"] = conversazioni.aggiungi(str(d.get("conversazione") or ""), f"[foto] {azione}",
                                                    r["testo"], r["esito"])
    return jsonify(r)


def _descrivi_foto(immagine):
    """Descrizione con un modello di IA locale che vede le immagini (Ollama, es. moondream). Gratis e offline."""
    import base64

    modello = getattr(config, "MODELLO_VISIONE", "moondream")
    dati = immagine.split(",", 1)[1] if immagine.startswith("data:") else immagine
    try:
        base64.b64decode(dati[:100] + "==", validate=False)
    except Exception:
        return {"testo": "Foto non leggibile.", "esito": "errore"}
    corpo = json.dumps({"model": modello, "stream": False, "options": {"temperature": 0.2},
                        "prompt": "Describe this photo in 2 short sentences. Only state what you clearly see.",
                        "images": [dati]}).encode()
    try:
        req = urllib.request.Request(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/generate", data=corpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=240) as risposta_http:
            descr = (json.loads(risposta_http.read()).get("response") or "").strip()
    except (urllib.error.URLError, OSError, ValueError):
        return {"testo": f"Per descrivere le foto serve Ollama con un modello che vede: sul server esegui "
                         f"'ollama pull {modello}' (gratis). Intanto posso leggere scritte ed esercizi.", "esito": "errore"}
    if not descr:
        return {"testo": "Dati insufficienti per verificare: non riesco a capire cosa c'è nella foto.", "esito": "incerto"}
    return {"testo": "Non verificato (IA locale, può sbagliare): " + descr, "esito": "incerto"}


@app.route("/api/scrittura/correggi", methods=["POST"])
@richiede_accesso
def api_scrittura_correggi():
    import scrittura

    d = request.get_json(silent=True) or {}
    try:
        r = scrittura.correggi(str(d.get("sessione", "")), d.get("correzioni") or {})
    except ValueError as e:
        return jsonify(errore=str(e)), 400
    extra.registra("scrittura", f"imparate {r['lettere_imparate']} lettere", request.remote_addr)
    return jsonify(r)


@app.route("/api/scrittura/allena", methods=["POST"])
@richiede_accesso
def api_scrittura_allena():
    import scrittura

    d = request.get_json(silent=True) or {}
    try:
        return jsonify(scrittura.allena(d.get("immagine") or "", str(d.get("lettera", ""))))
    except ValueError as e:
        return jsonify(errore=str(e)), 400


@app.route("/api/scrittura/stato")
@richiede_accesso
def api_scrittura_stato():
    import scrittura

    return jsonify(scrittura.stato())


# ================================ GITHUB ================================
def _gh(funzione):
    import github_jarvis

    try:
        return jsonify(funzione(github_jarvis))
    except github_jarvis.ErroreGitHub as e:
        return jsonify(errore=str(e)), 400


@app.route("/api/github")
@richiede_accesso
def api_github():
    import github_jarvis as g

    if not g.configurato():
        return jsonify(configurato=False)
    dati = {"configurato": True}
    for chiave, funzione in (("profilo", g.profilo), ("notifiche", g.notifiche), ("pr", g.pr_aperte),
                             ("issue", g.issue_aperte), ("repository", lambda: g.repository(30))):
        try:
            dati[chiave] = funzione()
        except g.ErroreGitHub as e:
            dati.setdefault("errori", []).append(str(e))
    return jsonify(dati)


@app.route("/api/github/token", methods=["POST"])
@richiede_accesso
def api_github_token():
    valore = (request.get_json(silent=True) or {}).get("token", "")
    r = _gh(lambda g: g.salva_token(valore))
    rifiutato = isinstance(r, tuple)  # (risposta, 400) in caso di errore
    extra.registra("github", "token rifiutato" if rifiutato else "token collegato", request.remote_addr)
    return r


@app.route("/api/github/scollega", methods=["POST"])
@richiede_accesso
def api_github_scollega():
    import github_jarvis

    github_jarvis.elimina_token()
    extra.registra("github", "scollegato", request.remote_addr)
    return jsonify(ok=True)


@app.route("/api/github/file", methods=["POST"])
@richiede_accesso
def api_github_file():
    d = request.get_json(silent=True) or {}
    return _gh(lambda g: g.leggi_file(g.trova_repo(d.get("repo", "")), d.get("percorso", "")))


@app.route("/api/github/salva_file", methods=["POST"])
@richiede_accesso
def api_github_salva_file():
    d = request.get_json(silent=True) or {}
    if not d.get("percorso") or d.get("testo") is None:
        return jsonify(errore=errore_utente("Servono percorso e contenuto del file.")), 400
    r = _gh(lambda g: g.scrivi_file(g.trova_repo(d.get("repo", "")), d["percorso"], d["testo"], d.get("messaggio", "")))
    extra.registra("github", f"file {d.get('repo')}/{d['percorso']}", request.remote_addr)
    return r


@app.route("/api/github/build", methods=["POST"])
@richiede_accesso
def api_github_build():
    d = request.get_json(silent=True) or {}
    return _gh(lambda g: g.stato_build(g.trova_repo(d.get("repo", ""))))


@app.route("/api/github/unisci", methods=["POST"])
@richiede_accesso
def api_github_unisci():
    d = request.get_json(silent=True) or {}
    if d.get("conferma") is not True:
        return jsonify(errore="Serve conferma esplicita."), 400
    r = _gh(lambda g: g.unisci_pr(d.get("repo", ""), d.get("numero", 0)))
    extra.registra("github", f"unione PR {d.get('repo')}#{d.get('numero')}", request.remote_addr)
    return r


@app.route("/api/github/notifiche_lette", methods=["POST"])
@richiede_accesso
def api_github_lette():
    return _gh(lambda g: (g.segna_notifiche_lette(), {"ok": True})[1])


# ============================ APP PER TELEFONO ============================
@app.route("/api/telefono")
@richiede_accesso
def api_telefono():
    """Indirizzi da aprire sul telefono e relativo codice QR."""
    import socket

    indirizzi = []
    if getattr(config, "INDIRIZZO_TELEFONO", ""):
        indirizzi.append(config.INDIRIZZO_TELEFONO)
    if config.HOST_PANNELLO not in ("127.0.0.1", "localhost"):
        try:
            s_udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s_udp.connect(("10.255.255.255", 1))
            indirizzi.append(f"http://{s_udp.getsockname()[0]}:{config.PORTA_PANNELLO}")
            s_udp.close()
        except OSError:
            pass
    qr = None
    if indirizzi:
        try:
            import segno

            qr = segno.make(indirizzi[0], error="m").svg_data_uri(scale=6, dark="#00e0ff", light="#03080f", border=2)
        except ImportError:
            qr = None
    return jsonify(indirizzi=indirizzi, qr=qr, solo_locale=config.HOST_PANNELLO in ("127.0.0.1", "localhost"))


@app.route("/api/promemoria")
@richiede_accesso
def api_promemoria():
    return jsonify(promemoria=extra.promemoria(), note=extra.note())


@app.route("/api/registro")
@richiede_accesso
def api_registro():
    return jsonify(extra.registro(150))


@app.route("/api/profilo")
@richiede_accesso
def profilo():
    import voce_jarvis

    voce_server = getattr(config, "VOCE_MOTORE", "piper") == "piper" and voce_jarvis.disponibile()
    import intelligenza

    return jsonify(nome=config.NOME_UTENTE, stile_saggio=config.STILE_SAGGIO, voce_server=voce_server,
                   ia=intelligenza.ia_disponibile(),
                   manuali=esperto.manuali_caricati(), insulti=getattr(config, "INSULTI_ATTIVI", True))


def avvia():
    host = config.HOST_PANNELLO
    remoto = host not in ("127.0.0.1", "localhost") or getattr(config, "ACCESSO_REMOTO", False)
    if remoto and not config.PASSWORD_PANNELLO:
        print("ERRORE: per rendere Jarvis raggiungibile da altri dispositivi devi impostare\n"
              "PASSWORD_PANNELLO in config.py. Avvio annullato.")
        sys.exit(1)
    if config.PASSWORD_PANNELLO and len(config.PASSWORD_PANNELLO) < 12:
        print("ERRORE: PASSWORD_PANNELLO troppo corta (minimo 12 caratteri). Avvio annullato.")
        sys.exit(1)
    print(f"Pannello Jarvis attivo su http://localhost:{config.PORTA_PANNELLO}")
    threading.Thread(target=pianificatore, daemon=True).start()
    try:
        import libri_scuola

        libri_scuola.crea_cartelle()
    except OSError as e:
        print("Cartella libri di scuola:", e)
    try:
        from waitress import serve

        # clear_untrusted_proxy_headers=False: serve per riconoscere le richieste inoltrate da internet
        serve(app, host=host, port=config.PORTA_PANNELLO, threads=24, channel_timeout=60,
              clear_untrusted_proxy_headers=False)
    except ImportError:
        app.run(host=host, port=config.PORTA_PANNELLO, threaded=True)


if __name__ == "__main__":
    avvia()
