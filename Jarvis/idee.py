"""
Jarvis - Idee e miglioramenti: la lista delle cose da migliorare in JV (o qualsiasi idea), con "fatto" / "da fare".
Si usa dal menu ☰ → 📝 Idee e miglioramenti, oppure scrivendo "idea: ..." / "miglioramento: ...".
"""

import json
import os
import threading
import time

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "dati", "idee.json")
_blocco = threading.Lock()


def elenco():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _salva(lista):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)


def aggiungi(testo):
    testo = " ".join((testo or "").split())[:500]
    if not testo:
        return None
    voce = {"id": str(int(time.time() * 1000)), "testo": testo, "fatto": False, "creata": time.strftime("%Y-%m-%d %H:%M")}
    with _blocco:
        lista = elenco()
        lista.append(voce)
        _salva(lista)
    return voce


def modifica(id_voce, fatto=None, elimina=False):
    with _blocco:
        lista = elenco()
        if elimina:
            lista = [x for x in lista if x["id"] != id_voce]
        else:
            for x in lista:
                if x["id"] == id_voce and fatto is not None:
                    x["fatto"] = bool(fatto)
        _salva(lista)
    return lista
