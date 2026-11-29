"""
Jarvis - Voce neurale offline con Piper (progetto open source su GitHub:
github.com/OHF-Voice/piper1-gpl, licenza GPL).

- Gira sul PC server, senza internet (tranne il primo download della voce).
- La voce viene scaricata da sola al primo uso nella cartella modelli/voci.
- L'audio e' mandato al browser (PC, telefono, Rabbit R1), che lo riproduce:
  stessa voce su tutti i dispositivi.
- EFFETTO_VOCE = "jarvis" aggiunge un leggero effetto metallico da assistente.
- "robottino" (usato da JV sul Rabbit R1): voce dolce da piccolo robot, piu' acuta e
  piu' veloce ma chiara (tono alzato, leggero luccichio metallico, niente distorsioni).
  JV usa una sua voce (config.VOCE_PIPER_R1, di base it_IT-paola-medium).

Voci italiane disponibili (config.VOCE_PIPER):
  it_IT-riccardo-x_low  maschile, qualita' bassa (28 MB)
  it_IT-paola-medium    femminile, qualita' media (63 MB)
  it_IT-serena-medium   femminile, qualita' media (64 MB)
  it_IT-serena-high     femminile, qualita' alta (114 MB)
"""

import hashlib
import io
import os
import threading
import wave

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_VOCI = os.path.join(CARTELLA, "modelli", "voci")
CARTELLA_CACHE = os.path.join(CARTELLA, "dati", "cache_voce")
MAX_CACHE = 300  # file audio tenuti in cache

_voci = {}  # nome -> voce Piper caricata
_blocco = threading.Lock()


def disponibile():
    import importlib.util

    return importlib.util.find_spec("piper") is not None


def _carica(nome=None):
    from piper import PiperVoice

    nome = nome or getattr(config, "VOCE_PIPER", "it_IT-riccardo-x_low")
    if nome in _voci:
        return _voci[nome]
    modello = os.path.join(CARTELLA_VOCI, nome + ".onnx")
    if not os.path.exists(modello) or not os.path.exists(modello + ".json"):
        os.makedirs(CARTELLA_VOCI, exist_ok=True)
        from pathlib import Path

        from piper.download_voices import download_voice

        print(f"Scarico la voce {nome} (solo la prima volta)...")
        download_voice(nome, Path(CARTELLA_VOCI))
    _voci[nome] = PiperVoice.load(modello)
    return _voci[nome]


def _effetto_jarvis(campioni, frequenza):
    """Leggero effetto metallico: due eco brevissimi (filtro a pettine) + normalizzazione."""
    import numpy as np

    x = campioni.astype(np.float32)
    y = x.copy()
    for ritardo_ms, guadagno in ((7, 0.35), (19, 0.18)):
        d = int(frequenza * ritardo_ms / 1000)
        y[d:] += guadagno * x[:-d]
    picco = float(np.max(np.abs(y))) or 1.0
    return (y / picco * 30000).astype(np.int16)


ALTEZZA_ROBOTTINO = 1.22  # quanto alzare il tono (1.0 = voce normale)
DURATA_ROBOTTINO = 0.82   # durata finale rispetto alla voce normale (minore = piu' veloce)


def _effetto_robottino(campioni, frequenza):
    """Voce dolce da piccolo robot: tono alzato ricampionando, un velo metallico
    leggerissimo e alti ammorbiditi (niente tremolo forte ne' distorsione: resta chiara)."""
    import numpy as np

    x = campioni.astype(np.float32)
    n = int(len(x) / ALTEZZA_ROBOTTINO)
    x = np.interp(np.arange(n) * ALTEZZA_ROBOTTINO, np.arange(len(x)), x)
    y = x.copy()
    d = max(1, int(frequenza * 0.0025))
    y[d:] += 0.18 * x[:-d]  # velo metallico, appena percettibile
    t = np.arange(n) / frequenza
    y = y * (0.95 + 0.05 * np.sin(2 * np.pi * 24 * t))  # vibrazione elettronica minima
    y = np.convolve(y, np.ones(3) / 3, mode="same")  # ammorbidisce le frequenze aspre
    picco = float(np.max(np.abs(y))) or 1.0
    return (y / picco * 27000).astype(np.int16)


def sintetizza(testo, effetto=None):
    """Restituisce i byte di un file WAV con il testo detto dalla voce di Jarvis.
    effetto: None = quello di config.EFFETTO_VOCE; "jarvis", "robottino" o "" (nessuno)."""
    testo = (testo or "").strip()[:1500]
    if not testo:
        raise ValueError("Testo vuoto")
    import re

    testo = re.sub(r"\bJV\b", "Gei Vi", testo)  # pronuncia del nome
    if effetto is None:
        effetto = getattr(config, "EFFETTO_VOCE", "jarvis")
    nome = getattr(config, "VOCE_PIPER", "it_IT-riccardo-x_low")
    if effetto == "robottino":
        nome = getattr(config, "VOCE_PIPER_R1", "it_IT-paola-medium") or nome
    velocita = float(getattr(config, "VELOCITA_PIPER", 1.0))
    chiave = hashlib.sha1(f"{nome}|{effetto}|{velocita}|{ALTEZZA_ROBOTTINO}|{DURATA_ROBOTTINO}|{testo}"
                          .encode("utf-8")).hexdigest()
    os.makedirs(CARTELLA_CACHE, exist_ok=True)
    in_cache = os.path.join(CARTELLA_CACHE, chiave + ".wav")
    if os.path.exists(in_cache):
        with open(in_cache, "rb") as f:
            return f.read()

    import numpy as np
    from piper import SynthesisConfig

    with _blocco:
        voce = _carica(nome)
        grezzo = io.BytesIO()
        with wave.open(grezzo, "wb") as w:
            lunghezza = velocita * (ALTEZZA_ROBOTTINO * DURATA_ROBOTTINO if effetto == "robottino" else 1.0)
            voce.synthesize_wav(testo, w, syn_config=SynthesisConfig(length_scale=lunghezza))
    grezzo.seek(0)
    with wave.open(grezzo, "rb") as r:
        frequenza = r.getframerate()
        campioni = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16)
    if effetto == "jarvis":
        campioni = _effetto_jarvis(campioni, frequenza)
    elif effetto == "robottino":
        campioni = _effetto_robottino(campioni, frequenza)
    uscita = io.BytesIO()
    with wave.open(uscita, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(frequenza)
        w.writeframes(campioni.tobytes())
    dati = uscita.getvalue()
    with open(in_cache, "wb") as f:
        f.write(dati)
    _pulisci_cache()
    return dati


def _pulisci_cache():
    file = sorted((os.path.join(CARTELLA_CACHE, n) for n in os.listdir(CARTELLA_CACHE)), key=os.path.getmtime)
    for p in file[:-MAX_CACHE]:
        try:
            os.remove(p)
        except OSError:
            pass
