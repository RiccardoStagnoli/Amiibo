"""JARVIS - Archivio delle conversazioni (usato dalla versione Rabbit R1 e da chiunque passi un id)."""
import json
import os
import secrets
import threading
from datetime import datetime

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "dati", "conversazioni.json")
MASSIMO_CONVERSAZIONI = 200
MASSIMO_MESSAGGI = 400
_blocco = threading.Lock()


def _leggi():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _scrivi(dati):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    os.replace(tmp, FILE)


def _adesso():
    return datetime.now().isoformat(timespec="seconds")


def aggiungi(id_conv, domanda, risposta, esito=""):
    """Salva domanda e risposta. id_conv vuoto o sconosciuto = nuova conversazione. Restituisce l'id."""
    with _blocco:
        tutte = _leggi()
        conv = next((c for c in tutte if c["id"] == id_conv), None) if id_conv else None
        if conv is None:
            titolo = " ".join(domanda.split())[:60] or "Conversazione"
            conv = {"id": secrets.token_hex(6), "titolo": titolo, "creata": _adesso(), "messaggi": []}
            tutte.append(conv)
        conv["messaggi"].append({"ruolo": "io", "testo": domanda, "ora": _adesso()})
        conv["messaggi"].append({"ruolo": "jarvis", "testo": risposta, "esito": esito, "ora": _adesso()})
        conv["messaggi"] = conv["messaggi"][-MASSIMO_MESSAGGI:]
        conv["aggiornata"] = _adesso()
        tutte.sort(key=lambda c: c.get("aggiornata", ""))
        _scrivi(tutte[-MASSIMO_CONVERSAZIONI:])
        return conv["id"]


def elenco():
    """Conversazioni dalla piu' recente, senza i messaggi."""
    return [{"id": c["id"], "titolo": c["titolo"], "aggiornata": c.get("aggiornata", ""),
             "messaggi": len(c["messaggi"])} for c in reversed(_leggi())]


def leggi(id_conv):
    return next((c for c in _leggi() if c["id"] == id_conv), None)


def elimina(id_conv):
    with _blocco:
        tutte = _leggi()
        rimaste = [c for c in tutte if c["id"] != id_conv]
        _scrivi(rimaste)
        return len(rimaste) != len(tutte)
