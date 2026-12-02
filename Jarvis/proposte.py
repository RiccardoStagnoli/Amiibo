"""
Jarvis - Proposte di Claude: le modifiche al codice arrivano come PROPOSTA, JV te le mostra (su PC, telefono, Rabbit)
con tutto quello che cambia, e solo se tocchi "Accetta" Jarvis le applica. Puoi anche annullarle dopo.

Come le prepara Claude (istruzioni anche in PER_CLAUDE.md):
    proposte/<id>/proposta.json   {"titolo": "...", "descrizione": "...", "idee": ["<id idea>", ...], "elimina": ["file", ...]}
    proposte/<id>/file/<percorso dentro C:\\Jarvis>   la versione NUOVA di ogni file da cambiare o creare
Claude NON modifica direttamente i file di Jarvis: scrive solo dentro proposte/.
"""

import difflib
import json
import os
import re
import shutil
import threading
import time

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_PROPOSTE = os.path.join(CARTELLA, "proposte")
CARTELLA_BACKUP = os.path.join(CARTELLA, "dati", "backup_proposte")
VIETATI = re.compile(r"(^|/)(dati|proposte|\.git|node_modules|whatsapp/sessione)(/|$)|(^|/)(config\.py|credentials\.json|token\.json)$")
_blocco = threading.Lock()


def _sicuro(rel):
    """Percorso dentro C:\\Jarvis, mai fuori, mai dati personali o config."""
    rel = rel.replace("\\", "/").lstrip("/")
    if not rel or ".." in rel.split("/") or VIETATI.search(rel):
        return None
    pieno = os.path.normpath(os.path.join(CARTELLA, rel))
    return pieno if pieno.startswith(os.path.normpath(CARTELLA) + os.sep) else None


def _leggi(id_p):
    try:
        with open(os.path.join(CARTELLA_PROPOSTE, id_p, "proposta.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    d["id"] = id_p
    return d


def _scrivi(id_p, d):
    with open(os.path.join(CARTELLA_PROPOSTE, id_p, "proposta.json"), "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in d.items() if k != "id"}, f, ensure_ascii=False, indent=1)


def _file_proposti(id_p):
    base = os.path.join(CARTELLA_PROPOSTE, id_p, "file")
    out = []
    for radice, _, files in os.walk(base):
        for n in files:
            p = os.path.join(radice, n)
            out.append(os.path.relpath(p, base).replace("\\", "/"))
    return sorted(out)


def elenco():
    """Tutte le proposte (le nuove prima)."""
    if not os.path.isdir(CARTELLA_PROPOSTE):
        return []
    lista = []
    for id_p in os.listdir(CARTELLA_PROPOSTE):
        d = _leggi(id_p)
        if d:
            d.setdefault("stato", "da_decidere")
            d["file"] = _file_proposti(id_p) + [f"(elimina) {x}" for x in d.get("elimina", [])]
            lista.append(d)
    lista.sort(key=lambda d: (d["stato"] != "da_decidere", -os.path.getmtime(os.path.join(CARTELLA_PROPOSTE, d["id"]))))
    return lista


def dettaglio(id_p):
    """La proposta con le differenze file per file (righe tolte '-' e aggiunte '+')."""
    d = _leggi(id_p)
    if not d:
        return None
    d.setdefault("stato", "da_decidere")
    modifiche = []
    for rel in _file_proposti(id_p):
        nuovo_p = os.path.join(CARTELLA_PROPOSTE, id_p, "file", rel)
        vero = _sicuro(rel)
        if not vero:
            modifiche.append({"file": rel, "vietato": True, "diff": "File non modificabile (dati personali, config o fuori da Jarvis)."})
            continue
        try:
            nuovo = open(nuovo_p, encoding="utf-8").read().splitlines()
        except UnicodeDecodeError:
            modifiche.append({"file": rel, "binario": True, "diff": "(file non di testo)"})
            continue
        vecchio = open(vero, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(vero) else []
        diff = "\n".join(difflib.unified_diff(vecchio, nuovo, f"prima/{rel}", f"dopo/{rel}", lineterm="", n=2))
        piu = sum(1 for r in diff.splitlines() if r.startswith("+") and not r.startswith("+++"))
        meno = sum(1 for r in diff.splitlines() if r.startswith("-") and not r.startswith("---"))
        modifiche.append({"file": rel, "nuovo": not os.path.exists(vero), "aggiunte": piu, "tolte": meno,
                          "diff": diff[:60000] or "(nessuna differenza)"})
    for rel in d.get("elimina", []):
        modifiche.append({"file": rel, "elimina": True, "diff": f"Il file {rel} verrebbe eliminato."})
    d["modifiche"] = modifiche
    return d


def accetta(id_p):
    """Applica la proposta (con copia di sicurezza). Restituisce (ok, messaggio, riavvio_necessario)."""
    with _blocco:
        d = dettaglio(id_p)
        if not d:
            return False, "Proposta non trovata.", False
        if d["stato"] != "da_decidere":
            return False, f"Questa proposta è già «{d['stato']}».", False
        if any(m.get("vietato") for m in d["modifiche"]):
            return False, "La proposta tocca file protetti (dati, config, credenziali): non la applico.", False
        backup = os.path.join(CARTELLA_BACKUP, id_p)
        os.makedirs(backup, exist_ok=True)
        toccati = []
        for rel in _file_proposti(id_p) + list(d.get("elimina", [])):
            vero = _sicuro(rel)
            if not vero:
                continue
            if os.path.exists(vero):
                dest = os.path.join(backup, rel)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy2(vero, dest)
            toccati.append(rel)
        for rel in _file_proposti(id_p):
            vero = _sicuro(rel)
            os.makedirs(os.path.dirname(vero), exist_ok=True)
            shutil.copy2(os.path.join(CARTELLA_PROPOSTE, id_p, "file", rel), vero)
        for rel in d.get("elimina", []):
            vero = _sicuro(rel)
            if vero and os.path.exists(vero):
                os.remove(vero)
        dati = _leggi(id_p)
        dati.update(stato="accettata", decisa=time.strftime("%Y-%m-%d %H:%M"), toccati=toccati)
        _scrivi(id_p, dati)
    # le idee realizzate diventano "fatte"
    try:
        import idee

        for i in d.get("idee", []):
            idee.modifica(str(i), fatto=True)
    except Exception:
        pass
    riavvio = any(r.endswith((".py", ".js")) and not r.startswith("web/") for r in toccati)
    return True, f"Applicata: {len(toccati)} file cambiati.", riavvio


def rifiuta(id_p, motivo=""):
    d = _leggi(id_p)
    if not d:
        return False
    d.update(stato="rifiutata", decisa=time.strftime("%Y-%m-%d %H:%M"), motivo=(motivo or "")[:500])
    _scrivi(id_p, d)
    return True


def annulla(id_p):
    """Rimette i file com'erano prima di accettare la proposta."""
    with _blocco:
        d = _leggi(id_p)
        if not d or d.get("stato") != "accettata":
            return False, "Si possono annullare solo le proposte accettate."
        backup = os.path.join(CARTELLA_BACKUP, id_p)
        for rel in d.get("toccati", []):
            vero = _sicuro(rel)
            copia = os.path.join(backup, rel)
            if not vero:
                continue
            if os.path.exists(copia):
                shutil.copy2(copia, vero)
            elif os.path.exists(vero):
                os.remove(vero)  # era un file nuovo
        d.update(stato="annullata", decisa=time.strftime("%Y-%m-%d %H:%M"))
        _scrivi(id_p, d)
    return True, "Annullata: i file sono tornati come prima."


def da_annunciare():
    """Proposte nuove da far vedere a JV (una volta sola)."""
    nuove = []
    for d in elenco():
        if d["stato"] == "da_decidere" and not d.get("annunciata"):
            dati = _leggi(d["id"])
            dati["annunciata"] = True
            _scrivi(d["id"], dati)
            nuove.append(d)
    return nuove


ISTRUZIONI_CLAUDE = """
## Come applicare le modifiche (IMPORTANTE)
Non modificare direttamente i file di Jarvis. Prepara una PROPOSTA che Riccardo approva da JV:
1. crea la cartella `proposte/<id>` (id = data e ora, es. `20261202-1530`);
2. dentro, `proposta.json` con: {"titolo": "breve", "descrizione": "cosa cambia e perché, in italiano semplice",
   "idee": ["<id delle idee realizzate>"], "elimina": []};
3. in `proposte/<id>/file/` copia la versione NUOVA completa di ogni file cambiato o creato, con lo stesso percorso
   che ha dentro C:\\Jarvis (es. `proposte/<id>/file/web/r1.js`);
4. non toccare mai `config.py`, `dati/`, credenziali, sessioni.
JV mostra la proposta con le differenze; se Riccardo accetta, Jarvis la applica da solo e si riavvia; può anche
annullarla. Se la rifiuta, il motivo è in `proposta.json` ("motivo"): leggilo e fai una proposta nuova.
"""
