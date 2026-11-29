"""
Jarvis - Risposte a domande di cultura generale (qualunque argomento).

Ordine delle fonti (si ferma alla prima che basta):
1. notizie recenti (Google News) se la domanda riguarda l'attualita';
2. Wikipedia in italiano, poi in inglese: risposta SOLO dai brani trovati, con la regola
   della certezza (almeno il 90% dei termini della domanda deve comparire nei brani);
   se Ollama e' attivo riassume i brani, altrimenti riporta le frasi piu' pertinenti;
3. ultima spiaggia: l'IA locale (Ollama) con le sue conoscenze, SEMPRE segnalata come
   "non verificata con fonti".
Tutto gratuito, nessuna chiave.
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import config
from meccanica import PAROLE_DOMANDA, PAROLE_VUOTE, _normalizza

AGENTE = {"User-Agent": "Jarvis-assistente/1.0 (uso personale)"}
RX_ATTUALITA = re.compile(r"\b(oggi|ieri|stamattina|stasera|ultim[ei] notizi[ae]|notizi[ae]|attualit[aà]|"
                          r"risultat[oi]|chi ha vinto|partita|in questi giorni|questa settimana|adesso|"
                          r"in questo momento|elezion\w*|meteo)\b", re.I)
_cache = {}


def _get_json(url, tentativi=2):
    req = urllib.request.Request(url, headers=AGENTE)
    for n in range(tentativi):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == tentativi - 1:
                raise
            time.sleep(min(8, int(e.headers.get("Retry-After") or 3)))


def _radice(parola):
    """Radice che ignora singolare/plurale e maschile/femminile (ragno/ragni -> ragn)."""
    p = _normalizza(parola)
    if len(p) > 4 and p[-1] in "aeiou":
        p = p[:-1]
    return p[:7]


def _parole(testo):
    return {_radice(p) for p in re.findall(r"[a-zA-ZÀ-ÿ0-9]+", testo)
            if len(p) >= 3 and _normalizza(p) not in PAROLE_VUOTE}


# parole della domanda -> parole con cui Wikipedia di solito scrive la stessa cosa
SINONIMI = {
    "pesa": ["massa", "peso", "kg", "chilogrammi", "tonnellate"], "peso": ["massa", "kg"],
    "alto": ["altezza", "metri", "quota", "altitudine"], "alta": ["altezza", "metri", "quota"],
    "lungo": ["lunghezza", "km", "chilometri", "metri"], "lunga": ["lunghezza", "km", "metri"],
    "grande": ["superficie", "estensione", "dimensioni", "km"], "abitanti": ["popolazione", "residenti"],
    "nato": ["nacque", "nascita", "nata"], "nata": ["nacque", "nascita", "nato"], "morto": ["mori", "morte", "morta"],
    "inventato": ["invento", "inventore", "invenzione", "brevetto", "brevetto"], "scoperto": ["scopri", "scoperta", "scopritore"],
    "scritto": ["scrisse", "autore", "scrittore", "romanzo"], "fondato": ["fondo", "fondatore", "fondazione"],
    "costruito": ["costruzione", "costrui", "edificato", "realizzato"], "vive": ["vivono", "habitat", "diffuso"],
    "mangia": ["dieta", "alimentazione", "nutre"], "dura": ["durata", "anni", "giorni"], "veloce": ["velocita", "km/h"],
    "caldo": ["temperatura", "gradi"], "lontano": ["distanza", "km", "chilometri"], "vecchio": ["eta", "anni"],
}


def termini(domanda):
    """Parole che contano nella domanda (senza 'chi', 'quanto', articoli...)."""
    out = []
    for p in re.findall(r"[a-zA-ZÀ-ÿ0-9]+", domanda):
        n = _normalizza(p)
        if len(n) < 3 or n in PAROLE_VUOTE or n in PAROLE_DOMANDA:
            continue
        out.append(n)
    return out


def _gruppo(termine):
    return {_radice(termine)} | {_radice(x) for x in SINONIMI.get(termine, [])}


def copertura(domanda, testo):
    t = termini(domanda)
    if not t:
        return 0.0
    presenti = _parole(testo)
    return sum(1 for p in t if _gruppo(p) & presenti) / len(t)


def wikipedia(domanda, lingua="it", massimo=3):
    """Brani delle voci di Wikipedia piu' pertinenti: [{'fonte','url','testo'}]."""
    chiave = (lingua, domanda.lower())
    if chiave in _cache and time.time() - _cache[chiave][0] < 6 * 3600:
        return _cache[chiave][1]
    base = f"https://{lingua}.wikipedia.org/w/api.php?"
    ricerca = " ".join(termini(domanda)) or domanda
    try:
        # 2 richieste in tutto: ricerca + introduzioni delle voci trovate (rispetta i limiti di Wikipedia)
        r = _get_json(base + urllib.parse.urlencode(
            {"action": "query", "list": "search", "srsearch": ricerca, "format": "json", "srlimit": massimo}))
        titoli = [x["title"] for x in r["query"]["search"]]
        brani = []
        if titoli:
            pagine = _get_json(base + urllib.parse.urlencode(
                {"action": "query", "prop": "extracts", "explaintext": 1, "exintro": 1, "exlimit": massimo,
                 "titles": "|".join(titoli), "format": "json", "redirects": 1}))["query"]["pages"].values()
            per_titolo = {p.get("title"): p for p in pagine}
            for titolo in titoli:  # nell'ordine di pertinenza della ricerca
                p = per_titolo.get(titolo)
                if p and p.get("extract"):
                    brani.append({"fonte": f"Wikipedia ({lingua}): {p['title']}",
                                  "url": f"https://{lingua}.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")),
                                  "testo": p["extract"][:8000]})
    except Exception:
        brani = []
    _cache[chiave] = (time.time(), brani)
    return brani


def frasi_migliori(domanda, brani, quante=3):
    """Le frasi che contengono piu' termini della domanda (risposta senza IA)."""
    t = set().union(*[_gruppo(p) for p in termini(domanda)]) if termini(domanda) else set()
    candidate = []
    for b in brani:
        for i, f in enumerate(re.split(r"(?<=[.!?])\s+|\n+", b["testo"])):
            f = f.strip()
            if len(f) < 25 or f.startswith("=="):
                continue
            punti = len(t & _parole(f)) + (0.5 if i < 3 else 0)  # l'inizio della voce e' il riassunto
            if punti:
                candidate.append((punti, f, b))
    candidate.sort(key=lambda x: -x[0])
    return candidate[:quante]


def _pref_ia():
    try:
        import preferenze

        return preferenze.per_ia()
    except Exception:
        return ""


def _ollama(messaggi, timeout=240):
    if not getattr(config, "MODELLO_OLLAMA", ""):
        return None
    corpo = {"model": config.MODELLO_OLLAMA, "stream": False, "options": {"temperature": 0.1}, "messages": messaggi,
             "keep_alive": "30m"}
    req = urllib.request.Request(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/chat", data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (json.loads(r.read().decode("utf-8")).get("message", {}).get("content") or "").strip() or None
    except (urllib.error.URLError, OSError, ValueError):
        return None


def _con_brani(domanda, brani):
    """Risposta basata solo sui brani, oppure None se non bastano."""
    soglia = getattr(config, "SOGLIA_CERTEZZA", 0.90)
    utili = frasi_migliori(domanda, brani, quante=8)
    if not utili:
        return None
    contesto = " ".join(f for _, f, _ in utili)
    if copertura(domanda, contesto) < soglia:
        return None
    usate = []
    for _, _, b in utili:
        if b not in usate:
            usate.append(b)
    estratti = "\n\n".join(f"[{n}] ({b['fonte']})\n" + " ".join(f for _, f, bb in utili if bb is b)
                           for n, b in enumerate(usate, 1))
    testo = _ollama([
        {"role": "system", "content": (
            "Sei Jarvis. Rispondi in italiano, serio e preciso, senza complimenti. " + _pref_ia() + " "
            "Usa SOLO gli ESTRATTI. Se non contengono la risposta scrivi esattamente 'Dati insufficienti per verificare.' "
            "Cita la fonte tra parentesi quadre, es. [1].")},
        {"role": "user", "content": f"ESTRATTI:\n{estratti}\n\nDOMANDA: {domanda}"},
    ])
    if testo and not testo.startswith("Dati insufficienti"):
        return testo, usate
    if testo:  # l'IA dice che i brani non bastano: mi fido
        return None
    # senza IA: le frasi piu' pertinenti, cosi' come sono scritte nella fonte
    import preferenze

    migliori = utili[:preferenze.frasi_risposta()]
    return " ".join(f for _, f, _ in migliori), [b for b in usate if any(bb is b for _, _, bb in migliori)]


def rispondi(domanda):
    """Restituisce {'testo', 'esito', 'fonti'}: esito 'ok' se verificato, 'incerto' altrimenti."""
    domanda = domanda.strip()
    # 1) attualita'
    if RX_ATTUALITA.search(domanda):
        try:
            import scoperte

            notizie = scoperte.notizie(" ".join(termini(domanda)) or domanda, giorni=3, massimo=5)
        except Exception:
            notizie = []
        if notizie:
            righe = "; ".join(f"{n['titolo']} ({n['fonte']})" for n in notizie[:4])
            return {"testo": f"Notizie degli ultimi 3 giorni: {righe}.", "esito": "ok",
                    "fonti": [{"manuale": n["fonte"] or "Google News", "sezione": n["link"]} for n in notizie[:4]]}
    # 2) Wikipedia italiana, poi inglese
    for lingua in ("it", "en"):
        brani = wikipedia(domanda, lingua)
        if not brani:
            continue
        r = _con_brani(domanda, brani)
        if r:
            testo, usate = r
            nomi = ", ".join(b["fonte"] for b in usate)
            return {"testo": f"{testo}\nFonte: {nomi}.", "esito": "ok",
                    "fonti": [{"manuale": b["fonte"], "sezione": b["url"]} for b in usate]}
    # 3) IA locale, segnalata come non verificata
    testo = _ollama([
        {"role": "system", "content": (
            "Sei Jarvis. Rispondi in italiano, serio. " + _pref_ia() + " Se non sei sicuro almeno al 90%, "
            "rispondi solo 'Dati insufficienti per verificare.' Non inventare nomi, numeri o date.")},
        {"role": "user", "content": domanda},
    ])
    if testo and not testo.startswith("Dati insufficienti"):
        return {"testo": "Non verificato con fonti (risposta dell'IA locale, può sbagliare): " + testo,
                "esito": "incerto", "fonti": []}
    return {"testo": "Dati insufficienti per verificare: non ho trovato fonti affidabili per questa domanda.",
            "esito": "incerto", "fonti": []}
