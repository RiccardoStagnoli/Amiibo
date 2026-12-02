"""
Jarvis - Cartella "libri di scuola": una sottocartella per materia con PDF e foto dei libri e del materiale.

Con /compiti JV prepara UN PDF con:
  1. l'elenco di tutti i compiti futuri di ClasseViva (materia, prof, consegna, testo);
  2. le PAGINE DEL LIBRO citate nei compiti ("pag. 40 es. 3-5", "pagg. 40-42"), prese dai PDF o dalle foto
     della cartella di quella materia;
e allega anche i compiti che JV ha gia' svolto in Word/Excel/PDF.

Foto delle pagine: chiamale col numero di pagina (es. "pag 40.jpg", "40.jpg", "pagine 40-41.jpg").
PDF dei libri: JV trova da solo il numero stampato sulla pagina (in alto o in basso); se non ci riesce
usa la posizione nel PDF. Per correggere: aggiungi al nome del file "+N" o "-N" (es. "Matematica +2.pdf"
se la pagina 1 del libro e' la pagina 3 del PDF).
"""

import io
import json
import os
import re
from collections import Counter
from datetime import date, datetime

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_LIBRI = os.path.join(CARTELLA, "libri di scuola")
FILE_INDICE = os.path.join(CARTELLA, "dati", "libri_indice.json")
MATERIE_BASE = ["Italiano", "Storia", "Inglese", "Matematica", "Meccanica", "Tecnologia Meccanica", "Disegno e Progettazione",
                "Sistemi e Automazione", "Scienze Motorie", "Religione", "Educazione Civica", "Altro"]
FOTO = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
LEGGIMI = """LIBRI DI SCUOLA

Metti in ogni cartella i PDF e le foto dei libri di quella materia (e il materiale: dispense, schemi, appunti).
Puoi creare altre cartelle: il nome deve contenere il nome della materia come lo scrive ClasseViva
(es. "Tecnologia Meccanica" per "TECNOLOGIE MECCANICHE DI PROCESSO E PRODOTTO" va bene).

FOTO delle pagine: chiamale con il numero di pagina, es. "pag 40.jpg" oppure "40.jpg" oppure "pagine 40-41.jpg".
PDF dei libri: JV cerca da solo il numero stampato sulle pagine. Se sbaglia, aggiungi al nome del file
"+N" o "-N", es. "Matematica +2.pdf" se la pagina 1 del libro e' la pagina 3 del PDF.

Scrivi /compiti a JV: ti manda un PDF con tutti i compiti e le pagine del libro da fare.
"""


def crea_cartelle():
    os.makedirs(CARTELLA_LIBRI, exist_ok=True)
    if not any(os.path.isdir(os.path.join(CARTELLA_LIBRI, x)) for x in os.listdir(CARTELLA_LIBRI)):
        for m in MATERIE_BASE:
            os.makedirs(os.path.join(CARTELLA_LIBRI, m), exist_ok=True)
    leggimi = os.path.join(CARTELLA_LIBRI, "_LEGGIMI.txt")
    if not os.path.exists(leggimi):
        with open(leggimi, "w", encoding="utf-8") as f:
            f.write(LEGGIMI)


def _norm(t):
    import unicodedata

    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def cartella_materia(materia):
    """La sottocartella che corrisponde meglio alla materia di ClasseViva."""
    crea_cartelle()
    parole_m = {p[:6] for p in re.findall(r"[a-z]{3,}", _norm(materia))} - {"di", "del", "della", "e"}
    migliore, punti = None, 0
    for nome in os.listdir(CARTELLA_LIBRI):
        percorso = os.path.join(CARTELLA_LIBRI, nome)
        if not os.path.isdir(percorso):
            continue
        parole_c = {p[:6] for p in re.findall(r"[a-z]{3,}", _norm(nome))}
        comuni = len(parole_m & parole_c)
        if comuni > punti:
            migliore, punti = percorso, comuni
    return migliore


# ------------------------------------------------------------------ pagine citate nei compiti
RX_PAGINE = re.compile(
    r"\b(?:pag(?:ina|ine|g)?\.?|p\.|pp\.)\s*(\d{1,4})(?:\s*(?:-|–|/|a|al|fino a)\s*(?:pag\.?\s*)?(\d{1,4}))?"
    r"((?:\s*(?:,|e)\s*\d{1,4}(?!\s*(?:es|n)))*)", re.I)


def pagine_richieste(testo):
    """'es. 3-5 pag. 40 e 41', 'pagg. 40-42' -> [40, 41, 42] (al massimo 15 pagine per compito)."""
    pagine = []
    for m in RX_PAGINE.finditer(testo or ""):
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        if b < a or b - a > 14:
            b = a
        pagine += list(range(a, b + 1))
        for extra in re.findall(r"\d{1,4}", m.group(3) or ""):
            pagine.append(int(extra))
    visti = []
    for p in pagine:
        if p not in visti and 0 < p < 2000:
            visti.append(p)
    return visti[:15]


# ------------------------------------------------------------------ dove sono quelle pagine
def _indice():
    try:
        with open(FILE_INDICE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _scostamento_pdf(percorso):
    """Indice PDF = pagina stampata + scostamento. Cercato leggendo i numeri in alto/in basso delle pagine."""
    m = re.search(r"([+-]\d{1,3})\s*\.pdf$", percorso, re.I)
    if m:
        return int(m.group(1)), None  # scritto nel nome del file: comanda lui
    indice = _indice()
    chiave = f"{percorso}|{os.path.getmtime(percorso)}"
    if chiave in indice:
        return indice[chiave]["scostamento"], indice[chiave]["pagine"]
    from pypdf import PdfReader

    lettore = PdfReader(percorso)
    candidati = Counter()
    for i, pagina in enumerate(lettore.pages[:400]):
        try:
            righe = [r.strip() for r in (pagina.extract_text() or "").splitlines() if r.strip()]
        except Exception:
            continue
        for r in righe[:3] + righe[-3:]:
            n = re.fullmatch(r"(?:\D{0,25}\s)?(\d{1,4})(?:\s\D{0,25})?", r)
            if n and 0 < int(n.group(1)) < 2000:
                candidati[i - int(n.group(1))] += 1
    scostamento = -1  # di base: pagina 1 = prima pagina del PDF
    if candidati:
        valore, volte = candidati.most_common(1)[0]
        if volte >= 3:
            scostamento = valore
    indice[chiave] = {"scostamento": scostamento, "pagine": len(lettore.pages)}
    os.makedirs(os.path.dirname(FILE_INDICE), exist_ok=True)
    with open(FILE_INDICE, "w", encoding="utf-8") as f:
        json.dump(indice, f)
    return scostamento, len(lettore.pages)


def _pagine_foto(nome):
    """'pag 40.jpg' -> [40]; 'pagine 40-41.jpg' -> [40, 41]; 'IMG_20241005.jpg' -> []."""
    base = os.path.splitext(nome)[0]
    m = re.search(r"(?:^|[^\d])(\d{1,4})\s*(?:-|–|_)\s*(\d{1,4})(?:[^\d]|$)", base)
    if m and 0 <= int(m.group(2)) - int(m.group(1)) <= 4:
        return list(range(int(m.group(1)), int(m.group(2)) + 1))
    numeri = re.findall(r"(?<!\d)(\d{1,4})(?!\d)", base)
    if re.search(r"pag", base, re.I) and numeri:
        return [int(numeri[0])]
    return [int(numeri[0])] if len(numeri) == 1 else []


def trova_pagine(cartella, pagine, testo=""):
    """Per ogni pagina: ('pdf', percorso, indice) o ('foto', percorso, None). Restituisce (trovate, mancanti)."""
    trovate, mancanti = [], []
    if not cartella:
        return [], list(pagine)
    pdf, foto = [], {}
    for radice, _, files in os.walk(cartella):
        for n in sorted(files):
            p = os.path.join(radice, n)
            if n.lower().endswith(".pdf"):
                pdf.append(p)
            elif n.lower().endswith(FOTO):
                for numero in _pagine_foto(n):
                    foto.setdefault(numero, p)
    # se il compito nomina un libro ("dal libro Amaldi"), quel PDF va per primo
    t = _norm(testo)
    pdf.sort(key=lambda p: -sum(w in t for w in re.findall(r"[a-z]{4,}", _norm(os.path.basename(p)))))
    for numero in pagine:
        if numero in foto:
            trovate.append(("foto", foto[numero], None, numero))
            continue
        for p in pdf:
            try:
                scost, totale = _scostamento_pdf(p)
            except Exception:
                continue
            i = numero + scost
            if totale is None:
                from pypdf import PdfReader

                totale = len(PdfReader(p).pages)
            if 0 <= i < totale:
                trovate.append(("pdf", p, i, numero))
                break
        else:
            mancanti.append(numero)
    return trovate, mancanti


# ------------------------------------------------------------------ il PDF dei compiti
def _compiti_futuri():
    import classeviva

    if not classeviva.configurato():
        raise RuntimeError("ClasseViva non è collegato (pannello → Compiti → Collega ClasseViva).")
    oggi = date.today().isoformat()
    return [e for e in classeviva.agenda(giorni=30) if e["tipo"] == "compito" and (e.get("inizio") or "")[:10] >= oggi]


def file_digitali(giorni=14):
    """Compiti gia' svolti da JV in Word/Excel/PDF negli ultimi giorni (file ancora presenti)."""
    import creatore

    try:
        with open(os.path.join(CARTELLA, "dati", "compiti_auto.json"), encoding="utf-8") as f:
            log = json.load(f)
    except (OSError, ValueError):
        return []
    out, visti = [], set()
    for c in reversed(log):
        nome = c.get("file")
        if not c.get("fatto") or not nome or nome in visti:
            continue
        try:
            if (datetime.now() - datetime.fromisoformat(c["ora"])).days > giorni:
                continue
        except (KeyError, ValueError):
            pass
        percorso = os.path.join(creatore.CARTELLA, nome)
        if os.path.exists(percorso):
            visti.add(nome)
            out.append({"nome": nome, "url": "/api/file/" + nome.replace(" ", "%20"), "tipo": os.path.splitext(nome)[1][1:],
                        "byte": os.path.getsize(percorso), "titolo": c.get("titolo", "")})
    return out


def crea_pdf_compiti(compiti=None):
    """Restituisce (file_pdf | None, riepilogo testo, file_digitali, avvisi)."""
    import creatore
    from pypdf import PdfReader, PdfWriter

    compiti = _compiti_futuri() if compiti is None else compiti
    digitali = file_digitali()
    if not compiti:
        return None, "Nessun compito futuro su ClasseViva.", digitali, []
    crea_cartelle()
    blocchi, allegati, avvisi = [], [], []
    for n, e in enumerate(sorted(compiti, key=lambda x: (x.get("inizio") or "", x.get("materia") or "")), 1):
        consegna = (e.get("inizio") or "")[:10]
        try:
            d = date.fromisoformat(consegna)
            consegna = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"][d.weekday()] + f" {d:%d/%m}"
        except ValueError:
            pass
        materia = (e.get("materia") or "Materia non indicata").title()
        prof = (e.get("docente") or "").split(" ")[0].title()
        testo = re.sub(r"\s+", " ", e.get("testo") or "").strip()
        pagine = pagine_richieste(testo)
        cartella = cartella_materia(e.get("materia") or "")
        trovate, mancanti = trova_pagine(cartella, pagine, testo) if pagine else ([], [])
        righe = [f"{n}. {materia}" + (f" (prof. {prof})" if prof else "") + f" - per {consegna}", f"   {testo}"]
        if pagine:
            if trovate:
                righe.append("   Pagine del libro incluse in questo PDF: " + ", ".join(str(t[3]) for t in trovate))
            if mancanti:
                dove = "libri di scuola\\" + (os.path.basename(cartella) if cartella else materia)
                righe.append(f"   Pagine NON trovate: {', '.join(map(str, mancanti))} (metti il PDF o le foto in '{dove}')")
                avvisi.append(f"{materia}: pagine {', '.join(map(str, mancanti))} non trovate")
        blocchi.append("\n".join(righe))
        allegati += [(materia, t) for t in trovate]
    oggi = datetime.now()
    riepilogo = f"COMPITI - preparato da JV il {oggi:%d/%m/%Y alle %H:%M}\n\n" + "\n\n".join(blocchi)
    if digitali:
        riepilogo += "\n\nCompiti gia' svolti da JV (file a parte nella chat):\n" + "\n".join(f"- {f['nome']}" for f in digitali)
    scrittore = PdfWriter()
    for p in PdfReader(io.BytesIO(creatore._pdf(riepilogo, "Compiti"))).pages:
        scrittore.add_page(p)
    for materia, (tipo, percorso, indice, numero) in allegati:
        try:
            if tipo == "pdf":
                scrittore.add_page(PdfReader(percorso).pages[indice])
            else:
                from PIL import Image

                img = Image.open(percorso)
                img = img.convert("RGB")
                buf = io.BytesIO()
                img.save(buf, format="PDF", resolution=150)
                for p in PdfReader(io.BytesIO(buf.getvalue())).pages:
                    scrittore.add_page(p)
        except Exception as ex:
            avvisi.append(f"{materia} pag. {numero}: non leggibile ({ex.__class__.__name__})")
    nome = f"Compiti_{oggi:%Y-%m-%d_%H%M}.pdf"
    os.makedirs(creatore.CARTELLA, exist_ok=True)
    percorso = os.path.join(creatore.CARTELLA, nome)
    with open(percorso, "wb") as f:
        scrittore.write(f)
    file_pdf = {"nome": nome, "url": "/api/file/" + nome, "tipo": "pdf", "byte": os.path.getsize(percorso)}
    return file_pdf, riepilogo, digitali, avvisi


def testo_pagine(materia, testo, massimo=6000):
    """Testo delle pagine del libro citate nel compito (solo dai PDF: dalle foto non si legge il testo)."""
    from pypdf import PdfReader

    pagine = pagine_richieste(testo)
    if not pagine:
        return ""
    trovate, _ = trova_pagine(cartella_materia(re.sub(r"\(.*?\)", "", materia or "")), pagine, testo)
    parti = []
    for tipo, percorso, indice, numero in trovate:
        if tipo != "pdf":
            continue
        try:
            t = (PdfReader(percorso).pages[indice].extract_text() or "").strip()
        except Exception:
            continue
        if t:
            parti.append(f"[Pagina {numero}]\n{t}")
    return "\n\n".join(parti)[:massimo]


# ------------------------------------------------------------------ cercare dentro i libri (per rispondere alle domande)
CARTELLA_TESTI = os.path.join(CARTELLA, "dati", "libri_testo")


def _pagine_testo(percorso):
    """Testo di ogni pagina del PDF (letto una volta, poi salvato). [(pagina_stampata, testo)]."""
    import hashlib
    from pypdf import PdfReader

    os.makedirs(CARTELLA_TESTI, exist_ok=True)
    chiave = hashlib.sha1(f"{percorso}|{os.path.getmtime(percorso)}".encode()).hexdigest()[:16]
    cache = os.path.join(CARTELLA_TESTI, chiave + ".json")
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    try:
        scost, _ = _scostamento_pdf(percorso)
    except Exception:
        scost = -1
    pagine = []
    for i, p in enumerate(PdfReader(percorso).pages):
        try:
            t = (p.extract_text() or "").strip()
        except Exception:
            t = ""
        if t:
            pagine.append([i - scost, t])
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(pagine, f, ensure_ascii=False)
    return pagine


def materia_da_frase(frase):
    """'usando il libro di meccanica' -> 'meccanica' (None se non c'e' un libro nella frase)."""
    m = re.search(r"\b(?:libro|libri|manuale|testo)\s+(?:di|del|della|dello|dei|delle)\s+([a-zà-ù' ]{3,40}?)(?=[,.;:!?]|\s+(?:e|per|a|alla|al|sulla|sul)\s|$)",
                  frase or "", re.I)
    return m.group(1).strip() if m else None


def cerca(materia, domanda, quanti=4):
    """Le pagine dei libri di quella materia piu' pertinenti alla domanda: [{'file','pagina','testo','punti'}]."""
    from meccanica import _parole
    import math

    cartella = cartella_materia(materia)
    if not cartella:
        return []
    pagine = []
    for radice, _, files in os.walk(cartella):
        for n in files:
            if n.lower().endswith(".pdf"):
                try:
                    pagine += [{"file": n, "pagina": num, "testo": t} for num, t in _pagine_testo(os.path.join(radice, n))]
                except Exception:
                    continue
    if not pagine:
        return []
    documenti = [Counter(_parole(p["testo"])) for p in pagine]
    df = Counter()
    for d in documenti:
        df.update(d.keys())
    n = len(documenti)
    media = sum(sum(d.values()) for d in documenti) / n or 1
    termini = set(_parole(domanda, con_sinonimi=True))
    punti = []
    for i, d in enumerate(documenti):
        lung = sum(d.values()) or 1
        s = sum(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) * d[t] * 2.5 / (d[t] + 1.5 * (0.25 + 0.75 * lung / media))
                for t in termini if d.get(t))
        if s > 0:
            punti.append((s, i))
    punti.sort(reverse=True)
    return [dict(pagine[i], punti=round(s, 2)) for s, i in punti[:quanti]]


def rispondi_con_libro(domanda, materia, testo_foto=""):
    """Risponde alla domanda usando SOLO le pagine del libro (con l'IA). Restituisce {'testo','esito','fonti'}."""
    import intelligenza

    cartella = cartella_materia(materia)
    nome_cartella = os.path.basename(cartella) if cartella else materia
    ricerca = domanda + " " + (testo_foto or "")
    trovate = cerca(materia, ricerca, quanti=4)
    if not trovate:
        return {"testo": f"Nel libro di {materia} non trovo niente (cartella «libri di scuola\\{nome_cartella}»: "
                         "servono PDF con testo, non scansioni).", "esito": "incerto", "fonti": []}
    estratti = "\n\n".join(f"[{p['file']} – pag. {p['pagina']}]\n{p['testo'][:2200]}" for p in trovate)
    fonti = [{"manuale": f"{p['file']}", "sezione": f"pag. {p['pagina']}"} for p in trovate]
    if not intelligenza.ia_disponibile():
        p = trovate[0]
        return {"testo": f"(IA spenta: ti mostro la pagina più pertinente) {p['file']}, pag. {p['pagina']}:\n{p['testo'][:900]}",
                "esito": "incerto", "fonti": fonti[:1]}
    r = intelligenza.chiedi_ia([
        {"role": "system", "content": (
            "Sei JV, aiuti uno studente di quinta superiore (meccanica). Rispondi in italiano, chiaro e completo, usando "
            "SOLO gli ESTRATTI DEL LIBRO. Cita tra parentesi quadre il file e la pagina usati, es. [Meccanica.pdf – pag. 40]. "
            "Se nella foto ci sono piu' domande, rispondi solo a quella richiesta (es. 'domanda 2'). "
            "Se gli estratti non bastano scrivi 'Nel libro non ho trovato abbastanza per rispondere a questo.'")},
        {"role": "user", "content": (f"RICHIESTA: {domanda}\n\n" + (f"TESTO LETTO NELLA FOTO:\n{testo_foto[:2500]}\n\n" if testo_foto else "")
                                     + f"ESTRATTI DEL LIBRO DI {materia.upper()}:\n{estratti}")},
    ])
    if not r:
        return {"testo": "L'IA non ha risposto in tempo: riprova tra poco.", "esito": "errore", "fonti": fonti}
    return {"testo": r, "esito": "ok", "fonti": fonti}


# ------------------------------------------------------------------ /compiti istantaneo: PDF preparato in anticipo
FILE_PRONTO = os.path.join(CARTELLA, "dati", "compiti_pronti.json")


def _firma_cartelle():
    tot = 0
    for radice, _, files in os.walk(CARTELLA_LIBRI):
        for n in files:
            try:
                tot += int(os.path.getmtime(os.path.join(radice, n)))
            except OSError:
                pass
    return tot


def prepara_in_anticipo():
    """Rifà il PDF di /compiti solo se qualcosa e' cambiato (compiti, libri, file svolti). Chiamata dal pianificatore."""
    import hashlib

    compiti = _compiti_futuri()
    digitali = file_digitali()
    firma = hashlib.sha1(json.dumps([[c.get("id"), c.get("testo"), c.get("inizio")] for c in compiti] +
                                    [f["nome"] for f in digitali] + [_firma_cartelle()]).encode()).hexdigest()[:16]
    try:
        with open(FILE_PRONTO, encoding="utf-8") as f:
            pronto = json.load(f)
        import creatore

        if pronto.get("firma") == firma and (not pronto.get("pdf") or os.path.exists(os.path.join(creatore.CARTELLA, pronto["pdf"]["nome"]))):
            return pronto  # gia' pronto e aggiornato
    except (OSError, ValueError):
        pass
    pdf, riepilogo, digitali, avvisi = crea_pdf_compiti(compiti)
    pronto = {"firma": firma, "pdf": pdf, "riepilogo": riepilogo, "digitali": digitali, "avvisi": avvisi,
              "ora": datetime.now().isoformat(timespec="minutes"), "quanti": len(compiti)}
    os.makedirs(os.path.dirname(FILE_PRONTO), exist_ok=True)
    with open(FILE_PRONTO, "w", encoding="utf-8") as f:
        json.dump(pronto, f, ensure_ascii=False)
    return pronto


def pronto():
    """L'ultimo PDF preparato (None se non c'e' ancora)."""
    try:
        with open(FILE_PRONTO, encoding="utf-8") as f:
            d = json.load(f)
        import creatore

        if d.get("pdf") and not os.path.exists(os.path.join(creatore.CARTELLA, d["pdf"]["nome"])):
            return None
        return d
    except (OSError, ValueError):
        return None
