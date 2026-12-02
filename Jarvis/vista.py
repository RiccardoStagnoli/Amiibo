"""
Jarvis - Vedere le foto con l'IA (Ollama): descrizione, testo scritto nella foto, domande sulla foto.

Usa il modello "che vede" scaricato in Ollama (quello di config.MODELLO_VISIONE, altrimenti qualunque altro: llava,
llama3.2-vision, qwen2.5vl, minicpm-v, moondream, gemma3). La risposta poi la riscrive in italiano il modello
normale (qwen), cosi' anche quando non e' sicuro di cosa c'e' almeno ti risponde.
"""

import base64
import io
import json
import re
import urllib.request

import config

VISIONE = ("qwen2.5vl", "llama3.2-vision", "minicpm-v", "llava", "gemma3", "moondream", "bakllava", "llava-phi3")


def _dati(immagine):
    return immagine.split(",", 1)[1] if immagine.startswith("data:") else immagine


def modello_visione():
    voluto = getattr(config, "MODELLO_VISIONE", "moondream")
    try:
        with urllib.request.urlopen(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/tags", timeout=2) as r:
            modelli = [m.get("name", "") for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return None
    if any(m == voluto or m.split(":")[0] == voluto.split(":")[0] for m in modelli):
        return next(m for m in modelli if m == voluto or m.split(":")[0] == voluto.split(":")[0])
    for nome in VISIONE:
        for m in modelli:
            if m.startswith(nome):
                return m
    return None


def chiedi_visione(immagine, domanda, timeout=240):
    modello = modello_visione()
    if not modello:
        return None
    corpo = json.dumps({"model": modello, "stream": False, "options": {"temperature": 0.1}, "keep_alive": "10m",
                        "prompt": domanda, "images": [_dati(immagine)]}).encode()
    try:
        req = urllib.request.Request(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/generate", data=corpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (json.loads(r.read()).get("response") or "").strip() or None
    except Exception:
        return None


def leggi_testo_ia(immagine):
    """Solo il modello che vede (None/"" se non c'e' o non trova testo)."""
    t = chiedi_visione(immagine, "Transcribe exactly all the text in this image (handwritten or printed), line by line, "
                                 "keeping numbers, formulas and the numbering of exercises. Keep the original language. "
                                 "If there is no text answer exactly: NO TEXT.")
    return "" if not t or "NO TEXT" in t.upper() else t


def leggi_testo(immagine):
    """Testo scritto nella foto: prima il modello che vede, poi il riconoscimento della scrittura di Jarvis."""
    t = chiedi_visione(immagine, "Transcribe exactly all the text in this image, keeping the numbering of questions and "
                                 "exercises. Keep the original language. If there is no text answer: NO TEXT.")
    if t and "NO TEXT" not in t.upper():
        return t
    try:
        import scrittura

        return scrittura.riconosci(immagine)["testo"].strip()
    except Exception:
        return ""


def _dati_base(immagine):
    """Quando nessun modello vede: almeno dimensioni, luce e colori principali."""
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(base64.b64decode(_dati(immagine)))).convert("RGB")
        piccola = img.resize((64, 64))
        pixel = list(piccola.getdata())
        luce = sum(sum(p) for p in pixel) / (len(pixel) * 3)
        colori = piccola.quantize(colors=3).convert("RGB").getcolors(4096) or []
        colori.sort(reverse=True)
        nomi = [f"rgb{c[1]}" for c in colori[:3]]
        return (f"foto {img.width}×{img.height}, " + ("luminosa" if luce > 160 else "scura" if luce < 70 else "luce media")
                + ", colori principali " + ", ".join(nomi))
    except Exception:
        return "foto non leggibile"


def descrivi(immagine, domanda=""):
    """Risposta in italiano su cosa c'e' nella foto (o alla domanda sulla foto). Sempre una risposta."""
    import intelligenza

    richiesta = domanda or "Describe this photo in detail: objects, people, text, setting."
    visto = chiedi_visione(immagine, richiesta if not domanda else f"{domanda}\nAnswer about this image.")
    scritto = ""
    if not visto:
        try:
            import scrittura

            scritto = scrittura.riconosci(immagine)["testo"].strip()
        except Exception:
            scritto = ""
    base = _dati_base(immagine)
    if not intelligenza.ia_disponibile():
        if visto:
            return {"testo": "Non verificato (IA locale): " + visto, "esito": "incerto"}
        return {"testo": f"Non ho un modello che vede le foto (nel Prompt dei comandi: ollama pull moondream). "
                         f"Intanto: {base}" + (f". Testo letto: {scritto}" if scritto else "."), "esito": "incerto"}
    r = intelligenza.chiedi_ia([
        {"role": "system", "content": (
            intelligenza.personalita_jv() + " Rispondi in italiano. Ti passo quello che ha visto il modello che guarda le foto "
            "(puo' essere in inglese e sbagliare) e dati tecnici della foto. Rispondi a Riccardo su cosa c'e' nella foto o alla "
            "sua domanda. Se le informazioni sono poche, dillo, ma prova comunque a dire cosa potrebbe essere.")},
        {"role": "user", "content": (f"Domanda di Riccardo: {domanda or 'cosa c e in questa foto?'}\n"
                                     f"Visto dal modello: {visto or 'nessun modello che vede disponibile'}\n"
                                     f"Testo letto nella foto: {scritto or '-'}\nDati della foto: {base}")},
    ])
    if r:
        nota = "" if visto else "\n(Non ho un modello che vede le foto: per vederle meglio, nel Prompt dei comandi: ollama pull moondream)"
        return {"testo": r + nota, "esito": "incerto"}
    return {"testo": "Non verificato (IA locale): " + (visto or base), "esito": "incerto"}
