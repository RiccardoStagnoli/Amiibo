"""
Jarvis - Cartella "info": file personali con informazioni utili (foto, Word, PDF, PowerPoint, Excel, testi).

Si usa SOLO quando lo chiedi esplicitamente, per esempio:
    "usando la cartella info dimmi come si chiama il prof di disegno"
    "cerca nella cartella info il numero di telaio"
    "secondo la cartella info quando scade l'assicurazione?"
Jarvis annuncia prima che sta usando la cartella, poi risponde citando il file da cui ha preso l'informazione.

I file vengono letti una volta sola e il testo viene salvato in dati/info_testo (si rilegge solo se il file cambia).
Le foto: il testo e la descrizione li ricava il modello di IA che vede le immagini (Ollama, MODELLO_VISIONE).
"""

import base64
import glob
import html
import json
import math
import os
import re
import urllib.request
import zipfile
from collections import Counter

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_INFO = os.path.join(CARTELLA, "info")
CARTELLA_TESTI = os.path.join(CARTELLA, "dati", "info_testo")

TESTI = {".txt", ".md", ".csv", ".json", ".log"}
DOCUMENTI = {".pdf", ".docx", ".pptx", ".xlsx"}
FOTO = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VECCHI = {".doc", ".ppt", ".xls"}  # formati vecchi di Office: non leggibili senza Office

# "usando la cartella info ...", "nella cartella info ...", "secondo info ...", "cerca in info ..."
RX_RICHIESTA = re.compile(
    r"^(?P<prima>.*?)\b(usando|usa|utilizzando|utilizza|con|dalla|nella|nelle|dalle|secondo|guardando|guarda|cerca|cercando|"
    r"controlla|controllando|leggi|leggendo|prendi|prendendo|prendilo|prendila|pesca|recupera|tira fuori|in|tra|fra|da)\s+(da |dalla |in |nella )?(la |le |nella |nei |i |dei )?(cartella|file|documenti)?\s*(\"|«)?info(\"|»)?\b"
    r"[,:;.]?\s*(?P<dopo>.*)$", re.I)


def richiesta(frase):
    """Se la frase chiede di usare la cartella info restituisce la domanda vera, altrimenti None."""
    m = RX_RICHIESTA.match(frase.strip())
    if not m:
        return None
    # serve la parola "cartella" oppure un verbo esplicito: "info" da solo e' troppo generico
    if not re.search(r"cartella|file|documenti|usando|usa|utilizz|secondo|cerca|controll|guard|leggi|prend|pesca|recupera|tira fuori",
                     m.group(0), re.I):
        return None
    domanda = (m["prima"] + " " + m["dopo"]).strip(" ,;:.")
    domanda = re.sub(r"^(e|poi|ok|allora)\s+", "", domanda, flags=re.I)
    return domanda


# ------------------------------------------------------------------ lettura file
def _xml_testo(xml, a_capo):
    xml = re.sub(a_capo, "\n", xml)
    return html.unescape(re.sub(r"<[^>]+>", "", xml))


def _testo_pptx(percorso):
    with zipfile.ZipFile(percorso) as z:
        nomi = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                      key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)))
        parti = []
        for i, n in enumerate(nomi, 1):
            xml = z.read(n).decode("utf-8", errors="replace")
            testi = [html.unescape(t) for t in re.findall(r"<a:t>([^<]*)</a:t>", xml)]
            note = f"ppt/notesSlides/notesSlide{i}.xml"
            if note in z.namelist():
                testi += [html.unescape(t) for t in re.findall(r"<a:t>([^<]*)</a:t>", z.read(note).decode("utf-8", "replace"))]
            if testi:
                parti.append(f"DIAPOSITIVA {i}\n\n" + "\n".join(testi))
    return "\n\n".join(parti)


def _testo_xlsx(percorso):
    with zipfile.ZipFile(percorso) as z:
        condivise = []
        if "xl/sharedStrings.xml" in z.namelist():
            xml = z.read("xl/sharedStrings.xml").decode("utf-8", errors="replace")
            for si in re.findall(r"<si>(.*?)</si>", xml, re.S):
                condivise.append(html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si))))
        fogli = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
        parti = []
        for n in fogli:
            xml = z.read(n).decode("utf-8", errors="replace")
            righe = []
            for riga in re.findall(r"<row[^>]*>(.*?)</row>", xml, re.S):
                celle = []
                for attr, corpo in re.findall(r"<c([^>]*)>(.*?)</c>", riga, re.S):
                    v = re.search(r"<v>([^<]*)</v>", corpo)
                    t = re.search(r"<t[^>]*>([^<]*)</t>", corpo)
                    if 't="s"' in attr and v:
                        try:
                            celle.append(condivise[int(v.group(1))])
                        except (ValueError, IndexError):
                            pass
                    elif t:
                        celle.append(html.unescape(t.group(1)))
                    elif v:
                        celle.append(v.group(1))
                if celle:
                    righe.append(" | ".join(celle))
            if righe:
                parti.append(f"FOGLIO {len(parti) + 1}\n\n" + "\n".join(righe))
    return "\n\n".join(parti)


def _testo_foto(percorso):
    """Testo scritto nella foto + descrizione, con il modello che vede (Ollama). None se non disponibile."""
    modello = getattr(config, "MODELLO_VISIONE", "moondream")
    with open(percorso, "rb") as f:
        dati = base64.b64encode(f.read()).decode()
    risultati = []
    for prompt in ("Transcribe exactly all the text visible in this image (names, numbers, dates). "
                   "If there is no text, answer: NO TEXT.",
                   "Describe this image in 2 short sentences. Only state what you clearly see."):
        corpo = json.dumps({"model": modello, "stream": False, "options": {"temperature": 0}, "keep_alive": "10m",
                            "prompt": prompt, "images": [dati]}).encode()
        try:
            req = urllib.request.Request(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/generate", data=corpo,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as r:
                risultati.append((json.loads(r.read()).get("response") or "").strip())
        except Exception:
            return None
    scritto, descrizione = risultati
    parti = []
    if scritto and "NO TEXT" not in scritto.upper():
        parti.append("TESTO NELLA FOTO\n\n" + scritto)
    if descrizione:
        parti.append("DESCRIZIONE DELLA FOTO\n\n" + descrizione)
    return "\n\n".join(parti) or None


def _estrai(percorso):
    import memoria

    est = os.path.splitext(percorso)[1].lower()
    if est in TESTI:
        return open(percorso, encoding="utf-8", errors="replace").read()
    if est == ".pdf":
        return memoria._testo_pdf(percorso)
    if est == ".docx":
        return memoria._testo_docx(percorso)
    if est == ".pptx":
        return _testo_pptx(percorso)
    if est == ".xlsx":
        return _testo_xlsx(percorso)
    if est in FOTO:
        return _testo_foto(percorso)
    return None


def file_info():
    os.makedirs(CARTELLA_INFO, exist_ok=True)
    return sorted(p for p in glob.glob(os.path.join(CARTELLA_INFO, "**", "*"), recursive=True)
                  if os.path.isfile(p) and not os.path.basename(p).startswith(("_", "~$", ".")))


def aggiorna():
    """Converte in testo i file nuovi o cambiati. Restituisce (letti, problemi)."""
    os.makedirs(CARTELLA_TESTI, exist_ok=True)
    letti, problemi = [], []
    for p in file_info():
        rel = os.path.relpath(p, CARTELLA_INFO)
        est = os.path.splitext(p)[1].lower()
        if est in VECCHI:
            problemi.append(f"{rel}: formato vecchio di Office, salvalo come {est}x")
            continue
        if est not in TESTI | DOCUMENTI | FOTO:
            problemi.append(f"{rel}: tipo di file non supportato")
            continue
        uscita = os.path.join(CARTELLA_TESTI, re.sub(r"[\\/:]+", "__", rel) + ".txt")
        if not os.path.exists(uscita) or os.path.getmtime(uscita) < os.path.getmtime(p):
            try:
                testo = _estrai(p)
            except Exception as e:
                problemi.append(f"{rel}: non leggibile ({e.__class__.__name__})")
                continue
            if not testo or len(testo.strip()) < 3:
                problemi.append(f"{rel}: " + ("per le foto serve Ollama con il modello che vede ("
                                               + getattr(config, "MODELLO_VISIONE", "moondream") + ")" if est in FOTO
                                               else "nessun testo leggibile (forse e' una scansione: mettila come foto)"))
                continue
            with open(uscita, "w", encoding="utf-8") as f:
                f.write(testo)
        letti.append((rel, uscita))
    return letti, problemi


# ------------------------------------------------------------------ ricerca
def _brani(letti, lunghezza=900):
    brani = []
    for rel, uscita in letti:
        testo = open(uscita, encoding="utf-8", errors="replace").read()
        parti, corrente = [], ""
        for par in re.split(r"\n\s*\n", testo):
            par = par.strip()
            if not par:
                continue
            if len(corrente) + len(par) > lunghezza and corrente:
                parti.append(corrente)
                corrente = ""
            corrente = (corrente + "\n" + par).strip()
        if corrente:
            parti.append(corrente)
        brani += [{"file": rel, "testo": t} for t in parti]
    return brani


def _unisci(testo):
    # "Wi-Fi" -> "wifi", "e-mail" -> "email": cosi' si trovano anche scritti in modo diverso
    return re.sub(r"\b(\w{1,3})-(\w{1,4})\b", r"\1\2", testo)


def cerca(domanda, quanti=4):
    from meccanica import _parole as _parole_base

    def _parole(testo, con_sinonimi=False):
        return _parole_base(_unisci(testo), con_sinonimi)

    letti, problemi = aggiorna()
    brani = _brani(letti)
    if not brani:
        return [], problemi, len(letti)
    documenti = [Counter(_parole(os.path.splitext(b["file"])[0].replace("_", " ") + " " + b["testo"])) for b in brani]
    lunghezze = [sum(d.values()) or 1 for d in documenti]
    media = sum(lunghezze) / len(lunghezze)
    n = len(documenti)
    df = Counter()
    for d in documenti:
        df.update(d.keys())
    termini = set(_parole(domanda, con_sinonimi=True))
    punti = []
    for i, d in enumerate(documenti):
        s = 0.0
        for t in termini:
            tf = d.get(t, 0)
            if tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * lunghezze[i] / media))
        if s > 0:
            punti.append((s, i))
    punti.sort(reverse=True)
    return [brani[i] for _, i in punti[:quanti]], problemi, len(letti)


def _chiedi_ia(domanda, brani):
    import intelligenza

    estratti = "\n\n".join(f"[{n}] (File: {b['file']})\n{b['testo']}" for n, b in enumerate(brani, 1))
    return intelligenza.chiedi_ia([
        {"role": "system", "content": (
            "Rispondi in italiano, breve e preciso, usando SOLO gli ESTRATTI dei file dell'utente. "
            "Non aggiungere niente che non ci sia scritto. Indica il file usato tra parentesi quadre, es. [1]. "
            "Se gli estratti non contengono la risposta rispondi esattamente: 'Dati insufficienti per verificare.'")},
        {"role": "user", "content": f"ESTRATTI:\n{estratti}\n\nDOMANDA: {domanda}"},
    ])


def rispondi(domanda):
    """{'testo', 'esito', 'fonti'}; il testo inizia sempre annunciando che si usa la cartella info."""
    annuncio = "📁 Uso la cartella info. "
    if not domanda:
        letti, problemi = aggiorna()
        elenco = ", ".join(r for r, _ in letti) or "nessuno"
        return {"testo": annuncio + f"Cosa devo cercare? File leggibili: {elenco}.", "esito": "incerto", "fonti": []}
    brani, problemi, quanti_file = cerca(domanda)
    avviso = (" (Non letti: " + "; ".join(problemi[:3]) + ")") if problemi else ""
    if not quanti_file:
        return {"testo": annuncio + "La cartella è vuota: metti i file in " + CARTELLA_INFO + "." + avviso,
                "esito": "incerto", "fonti": []}
    tutti_i_file = False
    if not brani:
        # nessuna parola in comune: se i file sono pochi li faccio leggere tutti all'IA (capisce "password" = "codice")
        tutti = _brani(aggiorna()[0])
        if tutti and sum(len(b["testo"]) for b in tutti) <= 12000:
            brani, tutti_i_file = tutti, True
    if not brani:
        return {"testo": annuncio + f"Ho guardato {quanti_file} file ma non c'è niente su questo." + avviso,
                "esito": "incerto", "fonti": []}
    fonti = [{"manuale": "info/" + b["file"], "sezione": b["testo"][:60]} for b in brani]
    testo = _chiedi_ia(domanda, brani)
    if testo and not testo.startswith("Dati insufficienti"):
        for n, b in enumerate(brani, 1):
            testo = testo.replace(f"[{n}]", f"[{b['file']}]")
        return {"testo": annuncio + testo, "esito": "ok", "fonti": fonti}
    if testo or tutti_i_file:  # l'IA dice che negli estratti non c'e' (o, senza IA, nessuna parola in comune)
        return {"testo": annuncio + f"Dati insufficienti per verificare: nei {quanti_file} file non trovo la risposta."
                + avviso, "esito": "incerto", "fonti": []}
    # senza IA: mostro il pezzo piu' pertinente cosi' com'e'
    b = brani[0]
    return {"testo": annuncio + f"Il pezzo più pertinente è in «{b['file']}»:\n{b['testo'][:700]}" + avviso,
            "esito": "incerto", "fonti": fonti[:1]}
