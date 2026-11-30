"""
Jarvis - Cosa sa e cosa ha fatto JV, riassunto per l'IA (Ollama/Gemini).

Prima di ogni risposta l'IA riceve questi DATI VERI (solo file locali: nessuna attesa),
cosi' puo' rispondere a "hai aggiornato l'agenda?", "che verifiche ho?", "hai fatto i compiti?"
senza comandi precisi. Se un dato non c'e' qui, l'IA deve dire che non lo sa.
"""

import json
import os
import re
from datetime import date, datetime

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
DATI = os.path.join(CARTELLA, "dati")
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


def _json(nome, base):
    try:
        with open(os.path.join(DATI, nome), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return base


def _quando(iso):
    try:
        d = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return "mai"
    minuti = int((datetime.now() - d).total_seconds() // 60)
    if minuti < 1:
        return "adesso"
    if minuti < 120:
        return f"{minuti} minuti fa"
    return f"{GIORNI[d.weekday()]} {d:%d/%m} alle {d:%H:%M}"


def _giorno(voce):
    try:
        g = date.fromisoformat(voce["giorno"])
    except (KeyError, ValueError):
        return "?"
    diff = (g - date.today()).days
    nome = "oggi" if diff == 0 else "domani" if diff == 1 else f"{GIORNI[g.weekday()]} {g:%d/%m}"
    return nome + (f" alle {voce['ora']}" if voce.get("ora") else "") + (" (passato)" if diff < 0 else "")


def _collegamenti():
    import intelligenza

    righe = []
    try:
        import classeviva

        righe.append("ClasseViva: " + ("collegato" if classeviva.configurato() else "NON collegato"))
    except Exception:
        pass
    google = os.path.exists(os.path.join(CARTELLA, "token.json"))
    righe.append("Google (Gmail, Calendar): " + ("collegato" if google else "NON collegato"))
    righe.append("Teams: " + ("configurato" if getattr(config, "TEAMS_CLIENT_ID", "") else "NON collegato"))
    righe.append("Alexa: " + ("accesso fatto" if os.path.exists(os.path.join(DATI, "alexa_cookie.json")) else "accesso NON fatto"))
    righe.append("WhatsApp: sessione " + ("presente" if os.path.isdir(os.path.join(CARTELLA, "whatsapp", "sessione")) else "assente"))
    righe.append("IA: " + (getattr(config, "MODELLO_OLLAMA", "") if intelligenza._stato_ollama.get("vivo") else "Gemini"))
    return "; ".join(righe)


def riassunto(frase=""):
    """Testo compatto (max ~2500 caratteri) con lo stato vero di JV, scelto in base alla domanda."""
    f = (frase or "").lower()
    adesso = datetime.now()
    parti = [f"Adesso: {GIORNI[adesso.weekday()]} {adesso:%d/%m/%Y} ore {adesso:%H:%M}.",
             "Collegamenti: " + _collegamenti() + "."]

    cal = _json("calendario_auto.json", {})
    esiti = cal.get("esiti", {})
    sc = esiti.get("scuola", {})
    riga = f"Controllo automatico di ClasseViva/Teams per il calendario: ultimo {_quando(sc.get('ora'))}"
    errori = [f"{k}: {v['errore']}" for k, v in esiti.items() if v.get("errore")]
    if errori:
        riga += "; ERRORI all'ultimo controllo: " + "; ".join(errori)
    parti.append(riga + ".")
    aggiunti = cal.get("aggiunti", [])
    futuri = sorted((v for v in aggiunti if v.get("giorno", "") >= date.today().isoformat()), key=lambda v: (v["giorno"], v.get("ora") or ""))
    if futuri:
        parti.append("Messi da JV nel Google Calendar (prossimi): " + "; ".join(
            f"{v['titolo']} – {_giorno(v)} (aggiunto {_quando(v.get('creato'))})" for v in futuri[:10]) + ".")
    elif aggiunti:
        parti.append("Nel calendario JV non ha impegni futuri; l'ultimo messo: " + aggiunti[-1]["titolo"] + ".")
    else:
        parti.append("JV non ha ancora messo niente nel calendario.")

    if re.search(r"compit|eserciz|scuola|prof|consegn|fatto|word|pdf|teams|classe", f) or not f:
        log = _json("compiti_auto.json", [])
        if log:
            parti.append("Compiti trovati da JV: " + "; ".join(
                f"{c['titolo']}: " + (f"FATTO, file {c['file']}" if c.get("fatto") else f"non fatto ({c.get('motivo', '')[:80]})")
                + f" ({_quando(c.get('ora'))})" for c in log[-6:]) + ".")
        else:
            parti.append("Compiti: JV non ne ha ancora trovati di nuovi.")

    if re.search(r"spam|mail|posta|gmail", f):
        sp = _json("gmail_spam.json", {}).get("spostati", [])
        parti.append(f"Email spostate nello spam da JV: {len(sp)} in totale" +
                     ("; ultime: " + "; ".join(f"{x['da'].split('<')[0].strip()} – {x['oggetto'][:40]}" for x in sp[-3:]) if sp else "") + ".")

    try:
        import notifiche

        c = notifiche._cache.get("conteggi", {})
        nuove = [f"{k} {n}" for k, n in c.items() if n]
        parti.append("Notifiche nuove non viste: " + (", ".join(nuove) if nuove else "nessuna") + ".")
    except Exception:
        pass

    try:
        import memoria

        fatti = [x["testo"] for x in memoria.fatti()][-8:]
        if fatti:
            parti.append("Cose che Riccardo ha insegnato a JV: " + "; ".join(fatti) + ".")
    except Exception:
        pass
    testo = "\n".join(parti)
    return testo[:2500]


def per_ia(frase=""):
    """Blocco da mettere nel prompt di sistema."""
    return ("\n\nDATI VERI DI JV (aggiornati adesso; usali per rispondere su cosa JV ha fatto, sul calendario, "
            "sui compiti e sui collegamenti; se un'informazione NON e' qui, di' che non lo sai, non inventarla; "
            "se c'e' un ERRORE non dire che e' tutto fatto):\n" + riassunto(frase))
