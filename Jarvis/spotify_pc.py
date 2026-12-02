"""
Jarvis - Spotify "dal PC" (senza Premium).

La musica la suona l'app Spotify sul PC (anche gratuita). L'audio di Spotify va nella scheda audio finta VB-Cable
("CABLE Input"); JV lo registra da "CABLE Output" e lo trasmette in diretta (MP3) a tutte le pagine di JV aperte:
R1, telefono, browser del PC... come delle cuffiette collegate al PC.

- Cosa sta suonando: dal titolo della finestra di Spotify ("Artista - Titolo"); in pausa la finestra si chiama "Spotify...".
- Comandi play/pausa/avanti/indietro: tasti multimediali di Windows.
- Scegliere un brano: JV lo apre nell'app Spotify (link spotify:track:...).
- Playlist: senza Premium Spotify non da' piu' le API (da marzo 2026 serve il Premium anche per leggerle), quindi
  JV legge le playlist che scrivi in config.SPOTIFY_PLAYLIST (link delle playlist, devono essere pubbliche).
"""

import json
import os
import queue
import re
import threading
import time
import urllib.request

import config

TASTI = {"play": 0xB3, "pausa": 0xB3, "avanti": 0xB0, "indietro": 0xB1}
NON_TITOLI = {"", "default ime", "msctfime ui", "gdi+ window", "chrome legacy window"}


class ErroreDiretta(Exception):
    pass


def nome_ingresso():
    return getattr(config, "SPOTIFY_INGRESSO_AUDIO", "") or "CABLE Output"


# ------------------------------------------------------------------ cosa suona (titolo della finestra di Spotify)
def _titoli_spotify():
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes

    import psutil

    u = ctypes.windll.user32
    pid_spotify = {p.pid for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() == "spotify.exe"}
    if not pid_spotify:
        return []
    titoli = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(hwnd, _):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pid_spotify:
            n = u.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.strip().lower() not in NON_TITOLI:
                titoli.append(buf.value.strip())
        return True

    u.EnumWindows(una, 0)
    return titoli or ["Spotify"]  # processo aperto ma senza finestra con titolo: lo considero in pausa


_ultimo = {"chiave": None, "dal": 0.0, "brano": None, "pausa_dal": None, "suonato": 0.0}


def stato():
    """{'aperto', 'in_riproduzione', 'titolo', 'artisti', 'posizione' (secondi, stimata)}"""
    titoli = _titoli_spotify()
    if not titoli:
        return {"aperto": False, "in_riproduzione": False}
    brano = next((t for t in titoli if " - " in t), None)
    ora = time.time()
    if brano:
        artisti, titolo = brano.split(" - ", 1)
        if brano != _ultimo["chiave"]:
            _ultimo.update(chiave=brano, dal=ora, brano={"titolo": titolo.strip(), "artisti": artisti.strip()}, suonato=0.0)
        elif _ultimo["pausa_dal"]:
            _ultimo["dal"] += ora - _ultimo["pausa_dal"]  # ripreso dopo una pausa: la posizione riparte da dove era
        _ultimo["pausa_dal"] = None
        return dict(_ultimo["brano"], aperto=True, in_riproduzione=True, posizione=round(ora - _ultimo["dal"], 1))
    # in pausa: titolo "Spotify Free"/"Spotify Premium"/"Spotify"
    if _ultimo["brano"] and not _ultimo["pausa_dal"]:
        _ultimo["pausa_dal"] = ora
    pos = round((_ultimo["pausa_dal"] or ora) - _ultimo["dal"], 1) if _ultimo["brano"] else 0
    return dict(_ultimo["brano"] or {}, aperto=True, in_riproduzione=False, posizione=pos)


# ------------------------------------------------------------------ comandi
def tasto(azione):
    if os.name != "nt":
        raise ErroreDiretta("La modalità dal PC funziona solo con Jarvis su Windows.")
    import ctypes

    s = stato()
    if azione == "pausa" and not s.get("in_riproduzione"):
        return
    if azione == "play" and s.get("in_riproduzione"):
        return
    k = TASTI[azione]
    ctypes.windll.user32.keybd_event(k, 0, 0, 0)
    ctypes.windll.user32.keybd_event(k, 0, 2, 0)


def suona(uri, titolo=""):
    """Apre il brano nell'app Spotify del PC. {'ok': bool, 'avviso': str}"""
    if os.name != "nt":
        raise ErroreDiretta("La modalità dal PC funziona solo con Jarvis su Windows.")
    if not re.fullmatch(r"spotify:(track|playlist|album):[A-Za-z0-9]{10,40}", uri or ""):
        raise ErroreDiretta("Brano non valido.")
    os.startfile(uri)  # noqa: S606 - apre l'app Spotify sul brano
    prima = time.time()
    t = (titolo or "").lower()
    while time.time() - prima < 6:
        time.sleep(0.7)
        s = stato()
        if s.get("in_riproduzione") and (not t or t[:12] in (s.get("titolo") or "").lower()):
            return {"ok": True}
    return {"ok": False, "avviso": "Ho aperto il brano nell'app Spotify del PC ma non è partito da solo: "
                                   "premi ▶ (o fai doppio clic sul brano in Spotify)."}


# ------------------------------------------------------------------ playlist senza API (link pubblici in config)
def _id_playlist(link):
    m = re.search(r"playlist[/:]([A-Za-z0-9]{10,40})", link or "")
    return m.group(1) if m else None


def _scarica_embed(id_p):
    req = urllib.request.Request(f"https://open.spotify.com/embed/playlist/{id_p}",
                                 headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=15) as r:
        html = r.read().decode("utf-8", "ignore")
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        raise ErroreDiretta("Spotify non mi dà i brani di questa playlist (è pubblica?).")
    return json.loads(m.group(1))


def _cerca_brani(nodo, nome=None):
    """Cammina nel JSON della pagina e raccoglie i brani (qualunque sia la struttura)."""
    brani = []

    def giro(x):
        if isinstance(x, dict):
            if nome is not None and not nome[0] and isinstance(x.get("name"), str) and x.get("type") == "playlist":
                nome[0] = x["name"]
            uri = x.get("uri")
            if isinstance(uri, str) and uri.startswith("spotify:track:") and (x.get("title") or x.get("name")):
                brani.append({"uri": uri, "titolo": x.get("title") or x.get("name"),
                              "artisti": x.get("subtitle") or ", ".join(a.get("name", "") for a in x.get("artists", []) if isinstance(a, dict)),
                              "immagine": None, "durata": round((x.get("duration") or x.get("duration_ms") or 0) / 1000)})
                return
            for v in x.values():
                giro(v)
        elif isinstance(x, list):
            for v in x:
                giro(v)

    giro(nodo)
    visti, unici = set(), []
    for b in brani:
        if b["uri"] not in visti:
            visti.add(b["uri"])
            unici.append(b)
    return unici


_cache_pl = {}


def _playlist_da_link(id_p):
    if id_p in _cache_pl and time.time() - _cache_pl[id_p][0] < 1800:
        return _cache_pl[id_p][1]
    dati = _scarica_embed(id_p)
    nome = [None]
    brani = _cerca_brani(dati, nome)
    if not nome[0]:
        m = re.search(r'"name"\s*:\s*"([^"]{1,80})"', json.dumps(dati, ensure_ascii=False))
        nome[0] = m.group(1) if m else "Playlist"
    r = {"nome": nome[0], "brani": brani}
    _cache_pl[id_p] = (time.time(), r)
    return r


def mie_playlist():
    out = []
    for link in getattr(config, "SPOTIFY_PLAYLIST", []) or []:
        id_p = _id_playlist(link)
        if not id_p:
            continue
        try:
            p = _playlist_da_link(id_p)
            out.append({"id": id_p, "nome": p["nome"], "brani": len(p["brani"]), "immagine": None, "uri": f"spotify:playlist:{id_p}"})
        except Exception:
            out.append({"id": id_p, "nome": "Playlist (non riesco a leggerla)", "brani": None, "immagine": None,
                        "uri": f"spotify:playlist:{id_p}"})
    return out


def brani(id_p):
    return {"brani": _playlist_da_link(id_p)["brani"], "altri": False}


# ------------------------------------------------------------------ diretta audio (come delle cuffiette)
_ascoltatori = set()
_blocco = threading.Lock()
_cattura = {"thread": None, "errore": None}


def _trova_ingresso():
    try:
        import sounddevice as sd
    except Exception as e:  # noqa: BLE001
        raise ErroreDiretta(f"Manca la registrazione audio (sounddevice): {e}")
    cerca = nome_ingresso().lower()
    migliori = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0 and cerca in d["name"].lower():
            api = sd.query_hostapis(d["hostapi"])["name"]
            migliori.append((0 if "WASAPI" in api else 1 if "MME" in api else 2, i, d))
    if not migliori:
        raise ErroreDiretta(f"Non trovo l'ingresso audio «{nome_ingresso()}». Installa VB-Cable (gratis) e manda l'audio "
                            "di Spotify su «CABLE Input» (GUIDA: Spotify dal PC).")
    _, i, d = sorted(migliori, key=lambda x: x[0])[0]
    return i, min(2, d["max_input_channels"]), int(d["default_samplerate"])


def _codificatore(frequenza, canali):
    try:
        import lameenc
    except ImportError:
        return "audio/wav", (lambda b: b), None
    e = lameenc.Encoder()
    e.set_bit_rate(160)
    e.set_in_sample_rate(frequenza)
    e.set_channels(canali)
    e.set_quality(5)
    return "audio/mpeg", e.encode, e


def _intestazione_wav(frequenza, canali):
    import struct

    return (b"RIFF" + struct.pack("<I", 0xFFFFFFFF) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, canali, frequenza,
            frequenza * canali * 2, canali * 2, 16) + b"data" + struct.pack("<I", 0xFFFFFFFF))


def _registra(indice, canali, frequenza):
    import sounddevice as sd

    _, codifica, _e = _codificatore(frequenza, canali)
    try:
        with sd.RawInputStream(device=indice, channels=canali, samplerate=frequenza, dtype="int16", blocksize=2048) as flusso:
            senza_da = None
            while True:
                dati, _ = flusso.read(2048)
                with _blocco:
                    lista = list(_ascoltatori)
                if not lista:
                    senza_da = senza_da or time.time()
                    if time.time() - senza_da > 20:  # nessuno ascolta da 20 secondi: mi fermo
                        return
                    continue
                senza_da = None
                pezzo = codifica(bytes(dati))
                if not pezzo:
                    continue
                for q in lista:
                    try:
                        q.put_nowait(bytes(pezzo))
                    except queue.Full:  # chi ha la connessione lenta perde un pezzetto invece di accumulare ritardo
                        pass
    except Exception as e:  # noqa: BLE001
        _cattura["errore"] = str(e)
    finally:
        with _blocco:
            _cattura["thread"] = None
            for q in list(_ascoltatori):
                try:
                    q.put_nowait(None)
                except queue.Full:
                    pass


_KBPS = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
_HZ = [44100, 48000, 32000, 0]


def _inizio_fotogramma(buf):
    """Posizione del primo fotogramma MP3 intero (MPEG1 Layer III) seguito da un altro: chi si collega a diretta
    gia' iniziata deve partire da li', altrimenti il browser non riconosce l'audio."""
    i = buf.find(b"\xff")
    while 0 <= i <= len(buf) - 4:
        b1, b2 = buf[i + 1], buf[i + 2]
        if b1 & 0xFE == 0xFA:  # MPEG1, Layer III
            kbps, hz = _KBPS[b2 >> 4], _HZ[(b2 >> 2) & 3]
            if kbps and hz:
                n = 144000 * kbps // hz + ((b2 >> 1) & 1)
                if i + n + 2 <= len(buf) and buf[i + n] == 0xFF and buf[i + n + 1] & 0xFE == 0xFA:
                    return i
                if i + n + 2 > len(buf):
                    return -1  # serve ancora qualche byte per esserne sicuri
        i = buf.find(b"\xff", i + 1)
    return -1


def verifica():
    """Controlla che l'ingresso audio esista. Solleva ErroreDiretta con la spiegazione."""
    return _trova_ingresso()


def ascolta():
    """(tipo_mime, generatore di byte) per un nuovo ascoltatore."""
    indice, canali, frequenza = _trova_ingresso()
    tipo = _codificatore(frequenza, canali)[0]
    def flusso():
        q = queue.Queue(maxsize=120)
        with _blocco:  # mi registro solo quando la pagina comincia davvero ad ascoltare
            _ascoltatori.add(q)
            if not _cattura["thread"]:
                _cattura["errore"] = None
                t = threading.Thread(target=_registra, args=(indice, canali, frequenza), daemon=True, name="diretta-spotify")
                _cattura["thread"] = t
                t.start()
        try:
            if tipo == "audio/wav":
                yield _intestazione_wav(frequenza, canali)
            allineato = tipo != "audio/mpeg"
            attesa = b""
            while True:
                try:
                    pezzo = q.get(timeout=20)
                except queue.Empty:
                    if not _cattura["thread"]:
                        return
                    continue
                if pezzo is None:
                    return
                if not allineato:
                    attesa = (attesa + pezzo)[-65536:]
                    k = _inizio_fotogramma(attesa)
                    if k < 0:
                        continue
                    allineato, pezzo, attesa = True, attesa[k:], b""
                yield pezzo
        finally:
            with _blocco:
                _ascoltatori.discard(q)

    return tipo, flusso()
