"""
Jarvis - Spotify (Web API ufficiale, gratuita).

- Cosa sto ascoltando, cerca e riproduci, pausa, avanti, indietro, volume.
- ATTENZIONE: Spotify permette di COMANDARE la riproduzione solo con account Premium.
  Senza Premium Jarvis apre Spotify sul PC Msi con la ricerca (poi premi play).
- Accesso: una volta, dal browser del PC SERVER: http://127.0.0.1:8080/spotify/accedi
  (Spotify accetta come indirizzo di ritorno solo 127.0.0.1, non "localhost" ne' altri dispositivi).
"""

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE_TOKEN = os.path.join(CARTELLA, "dati", "spotify_token.json")
API = "https://api.spotify.com/v1"
CONTI = "https://accounts.spotify.com"
PERMESSI = ("user-read-playback-state user-modify-playback-state user-read-currently-playing playlist-read-private "
            "playlist-read-collaborative user-library-read user-top-read user-read-recently-played "
            "streaming user-read-email user-read-private")  # streaming: per suonare dentro JV (player web, serve Premium)
_attesa = {}  # state -> code_verifier


class ErroreSpotify(Exception):
    pass


def indirizzo_ritorno():
    return f"http://127.0.0.1:{config.PORTA_PANNELLO}/spotify/callback"


def configurato():
    return bool(getattr(config, "SPOTIFY_CLIENT_ID", "")) and os.path.exists(FILE_TOKEN)


def url_accesso():
    if not getattr(config, "SPOTIFY_CLIENT_ID", ""):
        raise ErroreSpotify("Manca SPOTIFY_CLIENT_ID in config.py (GUIDA, Fase 27).")
    verifier = secrets.token_urlsafe(64)[:100]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    stato = secrets.token_urlsafe(16)
    _attesa[stato] = verifier
    q = urllib.parse.urlencode({"client_id": config.SPOTIFY_CLIENT_ID, "response_type": "code",
                                "redirect_uri": indirizzo_ritorno(), "code_challenge_method": "S256",
                                "code_challenge": challenge, "scope": PERMESSI, "state": stato})
    return f"{CONTI}/authorize?{q}"


def _token_richiesta(dati):
    req = urllib.request.Request(f"{CONTI}/api/token", data=urllib.parse.urlencode(dati).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            t = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise ErroreSpotify(f"Spotify ha rifiutato l'accesso (errore {e.code}).")
    t["scade"] = time.time() + t.get("expires_in", 3600) - 60
    vecchio = _leggi()
    if "refresh_token" not in t and vecchio:
        t["refresh_token"] = vecchio.get("refresh_token")
    os.makedirs(os.path.dirname(FILE_TOKEN), exist_ok=True)
    with open(FILE_TOKEN, "w", encoding="utf-8") as f:
        json.dump(t, f)
    return t


def completa_accesso(codice, stato):
    verifier = _attesa.pop(stato, None)
    if not verifier:
        raise ErroreSpotify("Richiesta di accesso scaduta: riprova da /spotify/accedi.")
    _token_richiesta({"grant_type": "authorization_code", "code": codice, "redirect_uri": indirizzo_ritorno(),
                      "client_id": config.SPOTIFY_CLIENT_ID, "code_verifier": verifier})


def _leggi():
    try:
        with open(FILE_TOKEN, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _token():
    t = _leggi()
    if not t:
        raise ErroreSpotify("Spotify non collegato: dal PC server apri http://127.0.0.1:8080/spotify/accedi (GUIDA, Fase 27).")
    if time.time() > t.get("scade", 0):
        t = _token_richiesta({"grant_type": "refresh_token", "refresh_token": t["refresh_token"],
                              "client_id": config.SPOTIFY_CLIENT_ID})
    return t["access_token"]


def _api(metodo, percorso, dati=None):
    corpo = json.dumps(dati).encode() if dati is not None else (b"" if metodo in ("PUT", "POST") else None)
    req = urllib.request.Request(API + percorso, data=corpo, method=metodo,
                                 headers={"Authorization": "Bearer " + _token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            testo = r.read().decode()
            return json.loads(testo) if testo else {}
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors="ignore")
        if e.code == 403 and "PREMIUM" in corpo.upper():
            raise ErroreSpotify("PREMIUM")
        if e.code == 404:
            raise ErroreSpotify("Nessun dispositivo Spotify attivo: apri Spotify su PC o telefono e riprova.")
        raise ErroreSpotify(f"Spotify: errore {e.code}.")


def in_ascolto():
    r = _api("GET", "/me/player/currently-playing")
    if not r or not r.get("item"):
        return None
    brano = r["item"]
    return {"titolo": brano.get("name"), "artisti": ", ".join(a["name"] for a in brano.get("artists", [])),
            "in_riproduzione": r.get("is_playing", False)}


def cerca(testo, tipo="track"):
    r = _api("GET", "/search?" + urllib.parse.urlencode({"q": testo, "type": tipo, "limit": 1, "market": "from_token"}))
    elementi = (r.get(tipo + "s") or {}).get("items") or []
    return elementi[0] if elementi else None


def riproduci(testo):
    """Cerca un brano (o una playlist se contiene 'playlist') e lo fa partire."""
    tipo = "playlist" if "playlist" in testo.lower() else "track"
    query = testo.lower().replace("playlist", "").strip()
    trovato = cerca(query, tipo)
    if not trovato:
        return f"Su Spotify non ho trovato '{testo}'."
    dati = {"context_uri": trovato["uri"]} if tipo == "playlist" else {"uris": [trovato["uri"]]}
    _api("PUT", "/me/player/play", dati)
    nome = trovato.get("name")
    artisti = ", ".join(a["name"] for a in trovato.get("artists", [])) if tipo == "track" else ""
    return f"Su Spotify: {nome}" + (f" di {artisti}" if artisti else "") + "."


def comando(azione, valore=None):
    if azione == "pausa":
        _api("PUT", "/me/player/pause")
        return "Spotify in pausa."
    if azione == "riprendi":
        _api("PUT", "/me/player/play")
        return "Spotify riprende."
    if azione == "avanti":
        _api("POST", "/me/player/next")
        return "Brano successivo."
    if azione == "indietro":
        _api("POST", "/me/player/previous")
        return "Brano precedente."
    if azione == "volume":
        _api("PUT", f"/me/player/volume?volume_percent={max(0, min(100, int(valore)))}")
        return f"Volume Spotify al {int(valore)}%."
    raise ErroreSpotify("Comando Spotify sconosciuto.")


def artisti_preferiti(quanti=10):
    """Artisti piu' ascoltati nelle ultime settimane (permesso user-top-read)."""
    r = _api("GET", f"/me/top/artists?time_range=short_term&limit={quanti}")
    return [a["name"] for a in r.get("items", [])]


def generi_preferiti(quanti=20):
    r = _api("GET", f"/me/top/artists?time_range=medium_term&limit={quanti}")
    from collections import Counter

    return [g for g, _ in Counter(g for a in r.get("items", []) for g in a.get("genres", [])).most_common(8)]


# ------------------------------------------------------------------ /spotify in JV: playlist, brani, player, testi
def manca_permesso_streaming():
    t = _leggi() or {}
    return "streaming" not in (t.get("scope") or "")


def token_per_player():
    """Token per il player web di Spotify dentro JV (resta sul tuo dispositivo)."""
    return _token()


def _brano(t):
    if not t or not t.get("uri") or t.get("is_local"):
        return None
    album = t.get("album") or {}
    immagini = album.get("images") or []
    return {"uri": t["uri"], "titolo": t.get("name", ""), "artisti": ", ".join(a.get("name", "") for a in t.get("artists", [])),
            "album": album.get("name", ""), "immagine": (immagini[-1] if immagini else {}).get("url"),
            "durata": round((t.get("duration_ms") or 0) / 1000)}


def mie_playlist():
    """Tutte le playlist dell'account + 'Brani che ti piacciono'."""
    out = [{"id": "preferiti", "nome": "❤️ Brani che ti piacciono", "brani": None, "immagine": None, "uri": None}]
    url = "/me/playlists?limit=50"
    while url and len(out) < 300:
        r = _api("GET", url)
        for p in r.get("items", []) or []:
            if not p:
                continue
            img = (p.get("images") or [{}])
            out.append({"id": p["id"], "nome": p.get("name", ""), "brani": (p.get("tracks") or {}).get("total"),
                        "immagine": (img[-1] if img else {}).get("url"), "uri": p.get("uri")})
        nxt = r.get("next")
        url = nxt.replace(API, "") if nxt else None
    return out


def brani(id_playlist, offset=0):
    """100 brani della playlist (o dei preferiti) a partire da offset. {'brani': [...], 'altri': bool}"""
    if id_playlist == "preferiti":
        r = _api("GET", f"/me/tracks?limit=50&offset={int(offset)}")
    else:
        r = _api("GET", f"/playlists/{urllib.parse.quote(id_playlist)}/tracks?limit=100&offset={int(offset)}"
                        "&fields=items(track(uri,name,duration_ms,is_local,artists(name),album(name,images))),next")
    lista = [b for b in (_brano(x.get("track")) for x in r.get("items", []) or []) if b]
    return {"brani": lista, "altri": bool(r.get("next"))}


def dispositivi():
    return [{"id": d["id"], "nome": d.get("name"), "tipo": d.get("type"), "attivo": d.get("is_active")}
            for d in _api("GET", "/me/player/devices").get("devices", [])]


def suona(device_id, uri=None, contesto=None, uris=None):
    """Fa partire un brano su un dispositivo (il player di JV o un altro). contesto = playlist: continua con le altre."""
    corpo = {}
    if uris:
        corpo = {"uris": [u for u in uris if isinstance(u, str) and u.startswith("spotify:")][:100]}
    elif contesto and uri:
        corpo = {"context_uri": contesto, "offset": {"uri": uri}}
    elif uri:
        corpo = {"uris": [uri]}
    q = "?device_id=" + urllib.parse.quote(device_id) if device_id else ""
    _api("PUT", "/me/player/play" + q, corpo or None)


def testo_canzone(titolo, artista, durata=0):
    """Testo da LRCLIB (archivio gratuito di testi, anche sincronizzati). {'testo','sincronizzato'} o None."""
    import re as _re

    artista1 = (artista or "").split(",")[0].strip()
    titolo_pulito = _re.sub(r"\s*[-(\[].*?(remaster|version|live|feat|edit|mix)[^)\]]*[)\]]?", "", titolo or "", flags=_re.I).strip() or titolo
    def chiedi(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Jarvis-JV/1.0 (assistente personale)"})
        with urllib.request.urlopen(req, timeout=12) as r:
            return json.loads(r.read().decode())
    try:
        q = {"artist_name": artista1, "track_name": titolo_pulito}
        if durata:
            q["duration"] = int(durata)
        d = chiedi("https://lrclib.net/api/get?" + urllib.parse.urlencode(q))
    except Exception:
        try:
            ris = chiedi("https://lrclib.net/api/search?" + urllib.parse.urlencode({"q": f"{artista1} {titolo_pulito}"}))
            d = ris[0] if ris else None
        except Exception:
            d = None
    if not d or not (d.get("plainLyrics") or d.get("syncedLyrics")):
        return None
    return {"testo": d.get("plainLyrics") or "", "sincronizzato": d.get("syncedLyrics") or ""}
