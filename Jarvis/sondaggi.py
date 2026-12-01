"""
Jarvis - Sondaggi WhatsApp da proporre a Riccardo.

Il gruppo 5AM vota da solo (servizio WhatsApp). Per tutti gli altri sondaggi JV ti mostra domanda e
risposte; tu tocchi una risposta (o scrivi "vota 2" / "vota venerdi'") e JV la vota su WhatsApp.
"""

import difflib
import json
import os
import re
import threading
from datetime import datetime, timedelta

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "dati", "sondaggi_in_attesa.json")
_blocco = threading.Lock()


def _leggi():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _scrivi(lista):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(lista[-30:], f, ensure_ascii=False)


def in_attesa(giorni=3):
    """Sondaggi non ancora votati, degli ultimi giorni (il piu' recente per ultimo)."""
    limite = datetime.now().astimezone() - timedelta(days=giorni)
    out = []
    for s in _leggi():
        if s.get("votato"):
            continue
        try:
            if datetime.fromisoformat(s["ora"].replace("Z", "+00:00")) < limite:
                continue
        except (KeyError, ValueError):
            pass
        out.append(s)
    return out


def da_annunciare():
    """Sondaggi nuovi da mostrare a JV (ognuno una volta sola)."""
    with _blocco:
        lista = _leggi()
        nuovi = [s for s in lista if not s.get("annunciato") and not s.get("votato")]
        for s in nuovi:
            s["annunciato"] = True
        if nuovi:
            _scrivi(lista)
    return nuovi


def testo(s):
    righe = [f"🗳️ Sondaggio da {s.get('autore') or s.get('chat_nome')}"
             + (f" nel gruppo {s['chat_nome']}" if s.get("chat_nome") and s.get("chat_nome") != s.get("autore") else "")
             + f": «{s.get('domanda', '')}»"]
    righe += [f"{i}. {o}" for i, o in enumerate(s.get("opzioni", []), 1)]
    righe.append("Tocca una risposta, oppure scrivi «vota 1»" + (" (anche più di una: «vota 1 e 3»)" if s.get("multipla") else "") + ".")
    return "\n".join(righe)


def trova_scelte(s, frase):
    """'2', '1 e 3', 'venerdi'', 'la seconda' -> elenco di opzioni valide."""
    opzioni = s.get("opzioni", [])
    f = frase.strip().lower()
    ordinali = {"prima": 1, "primo": 1, "seconda": 2, "secondo": 2, "terza": 3, "terzo": 3, "quarta": 4, "quarto": 4,
                "quinta": 5, "quinto": 5, "sesta": 6, "ultima": len(opzioni), "ultimo": len(opzioni)}
    numeri = [int(n) for n in re.findall(r"\b\d{1,2}\b", f)] + [v for k, v in ordinali.items() if re.search(rf"\b{k}\b", f)]
    scelte = [opzioni[n - 1] for n in numeri if 1 <= n <= len(opzioni)]
    if not scelte:
        esatte = [o for o in opzioni if o.lower() in f or f in o.lower()]
        if esatte:
            scelte = esatte[:1] if not s.get("multipla") else esatte
        else:
            simili = difflib.get_close_matches(f, [o.lower() for o in opzioni], n=1, cutoff=0.6)
            scelte = [o for o in opzioni if simili and o.lower() == simili[0]]
    unici = []
    for o in scelte:
        if o not in unici:
            unici.append(o)
    return unici if s.get("multipla") else unici[:1]


def vota(id_sondaggio, scelte, wa):
    """Vota su WhatsApp (wa = funzione del server) e segna il sondaggio come fatto."""
    wa("vota", {"messaggio": id_sondaggio, "opzioni": scelte})
    with _blocco:
        lista = _leggi()
        for s in lista:
            if s["id"] == id_sondaggio:
                s["votato"] = scelte
        _scrivi(lista)
    try:
        with open(os.path.join(CARTELLA, "dati", "azioni_jv.jsonl"), "a", encoding="utf-8") as f:
            s = next((x for x in lista if x["id"] == id_sondaggio), {})
            f.write(json.dumps({"ora": datetime.now().isoformat(timespec="seconds"), "tipo": "whatsapp",
                                "dettaglio": f"votato «{', '.join(scelte)}» nel sondaggio «{s.get('domanda', '')}» "
                                             f"({s.get('chat_nome', '')}), scelto da Riccardo"}, ensure_ascii=False) + "\n")
    except OSError:
        pass
