"""
Jarvis - Notifiche per il "!" di JV: quante cose NUOVE ci sono su WhatsApp, Gmail, ClasseViva e Teams
da quando le hai guardate l'ultima volta.

Il conteggio gira in sottofondo (non rallenta JV) e si aggiorna ogni minuto (Teams ogni 3 minuti).
"""

import json
import os
import threading
import time

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE_STATO = os.path.join(CARTELLA, "dati", "notifiche.json")
FONTI = ("whatsapp", "gmail", "classeviva", "teams")

_blocco = threading.Lock()
_cache = {"conteggi": {f: 0 for f in FONTI}, "dettagli": {}, "ora": 0.0, "ora_teams": 0.0, "in_corso": False}


def _stato():
    try:
        with open(FILE_STATO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _salva(s):
    os.makedirs(os.path.dirname(FILE_STATO), exist_ok=True)
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(s, f)


def _visto(s, fonte):
    # la prima volta si parte da "adesso": non conta tutto lo storico
    v = s.setdefault("visto", {})
    if fonte not in v:
        v[fonte] = time.time()
    return v[fonte]


# ------------------------------------------------------------------ singole fonti
_wa = None  # funzione del server per parlare col servizio WhatsApp (impostata da server.py)


def _whatsapp(s):
    if not _wa:
        return 0, []
    try:
        chat = _wa("chat?n=60")
    except Exception:
        return 0, []
    da = _visto(s, "whatsapp")
    nuove = []
    for c in chat:
        if not c.get("non_letti") or not c.get("ora"):
            continue
        try:
            from datetime import datetime

            quando = datetime.fromisoformat(c["ora"].replace("Z", "+00:00")).timestamp()
        except ValueError:
            continue
        if quando > da:
            nuove.append((c.get("nome") or "?", c["non_letti"]))
    return sum(n for _, n in nuove), [f"{nome} ({n})" for nome, n in nuove[:5]]


def _gmail(s):
    import gmail_reader

    if not os.path.exists(gmail_reader.FILE_TOKEN):
        return 0, []
    da = int(_visto(s, "gmail"))
    srv = gmail_reader._servizio()
    r = srv.users().messages().list(userId="me", q=f"is:unread in:inbox after:{da}", maxResults=50).execute()
    ids = [m["id"] for m in r.get("messages", [])]
    mittenti = []
    for i in ids[:5]:
        try:
            d = srv.users().messages().get(userId="me", id=i, format="metadata", metadataHeaders=["From"]).execute()
            da_chi = gmail_reader._intestazione(d.get("payload", {}).get("headers", []), "From")
            mittenti.append(da_chi.split("<")[0].strip(' "') or da_chi)
        except Exception:
            pass
    return len(ids), mittenti


def _classeviva(s):
    import classeviva

    if not classeviva.configurato():
        return 0, []
    impegni = classeviva.agenda(giorni=30)
    ids = {str(i.get("id")) for i in impegni}
    if "classeviva_noti" not in s:  # prima volta: quello che c'e' gia' non e' "nuovo"
        s["classeviva_noti"] = sorted(ids)
    noti = set(s["classeviva_noti"])
    nuovi = [i for i in impegni if str(i.get("id")) not in noti]
    return len(nuovi), [(i.get("testo") or i.get("tipo") or "impegno")[:40] for i in nuovi[:5]]


def _teams(s):
    import teams_reader

    if not teams_reader.configurato():
        return 0, []
    try:
        dati = teams_reader.nuovi_messaggi()
    except Exception:
        return 0, []
    msg = dati.get("messaggi", []) if isinstance(dati, dict) else []
    s["teams_ultimi"] = [m["id"] for m in msg]
    return len(msg), [m.get("da", "?") for m in msg[:5]]


# ------------------------------------------------------------------ aggiornamento
def _aggiorna():
    try:
        with _blocco:
            s = _stato()
        conteggi, dettagli = dict(_cache["conteggi"]), dict(_cache["dettagli"])
        fonti = [("whatsapp", _whatsapp), ("gmail", _gmail), ("classeviva", _classeviva)]
        if time.time() - _cache["ora_teams"] > 180:
            fonti.append(("teams", _teams))
            _cache["ora_teams"] = time.time()
        for nome, f in fonti:
            try:
                conteggi[nome], dettagli[nome] = f(s)
            except Exception as e:  # una fonte rotta non blocca le altre
                print(f"Notifiche {nome}:", e)
                conteggi[nome], dettagli[nome] = 0, []
        with _blocco:
            attuale = _stato()
            for k in ("visto", "classeviva_noti", "teams_ultimi"):
                if k in s and k not in attuale:
                    attuale[k] = s[k]
            if "visto" in s:
                for f, v in s["visto"].items():
                    attuale.setdefault("visto", {}).setdefault(f, v)
            if "teams_ultimi" in s:
                attuale["teams_ultimi"] = s["teams_ultimi"]
            _salva(attuale)
        _cache.update(conteggi=conteggi, dettagli=dettagli, ora=time.time())
    finally:
        _cache["in_corso"] = False


def conteggi(max_eta=60):
    """Restituisce subito l'ultimo conteggio; se e' vecchio lo ricalcola in sottofondo."""
    if time.time() - _cache["ora"] > max_eta and not _cache["in_corso"]:
        _cache["in_corso"] = True
        threading.Thread(target=_aggiorna, daemon=True).start()
    return {"conteggi": _cache["conteggi"], "dettagli": _cache["dettagli"]}


def segna_visto(fonti=None):
    """Le notifiche di queste fonti (tutte se None) sono state viste: il "!" si spegne."""
    fonti = [f for f in (fonti or FONTI) if f in FONTI]
    with _blocco:
        s = _stato()
        for f in fonti:
            s.setdefault("visto", {})[f] = time.time()
            if f == "classeviva":
                try:
                    import classeviva

                    if classeviva.configurato():
                        s["classeviva_noti"] = sorted(set(s.get("classeviva_noti", []))
                                                      | {str(i.get("id")) for i in classeviva.agenda(giorni=30)})
                except Exception:
                    pass
            if f == "teams" and s.get("teams_ultimi"):
                try:
                    import teams_reader

                    teams_reader.segna_visti(s["teams_ultimi"])
                except Exception:
                    pass
                s["teams_ultimi"] = []
        _salva(s)
    for f in fonti:
        _cache["conteggi"][f] = 0
        _cache["dettagli"][f] = []
    return _cache["conteggi"]
