"""
Jarvis - Crea file di qualunque tipo e immagini.

- Testo di qualsiasi estensione (txt, md, csv, json, html, py, js, xml, ...): scritto cosi' com'e'.
- Word (.docx), PDF (.pdf), Excel (.xlsx): costruiti qui, senza librerie esterne.
- Immagini/foto: generate gratis con Pollinations (servizio online senza chiave), oppure
  disegni semplici fatti in locale se il servizio non risponde.
Il contenuto puo' essere:
  - scritto da te ("crea un file lista.txt con scritto: latte, pane");
  - l'ultima risposta di Jarvis ("salva l'ultima risposta in un pdf");
  - generato dall'IA locale (Ollama) da una descrizione ("crea un documento word su la fotosintesi"),
    segnato come NON verificato.
I file finiscono in dati/creati e si scaricano dal pannello.
"""
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

import config

CARTELLA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dati", "creati")
SINONIMI_TIPO = {
    "word": "docx", "documento word": "docx", "doc": "docx", "docx": "docx",
    "pdf": "pdf", "excel": "xlsx", "foglio di calcolo": "xlsx", "foglio excel": "xlsx", "xlsx": "xlsx", "tabella": "xlsx",
    "testo": "txt", "di testo": "txt", "txt": "txt", "markdown": "md", "md": "md", "csv": "csv", "json": "json",
    "html": "html", "pagina web": "html", "python": "py", "script python": "py", "javascript": "js", "css": "css",
    "xml": "xml", "yaml": "yaml", "ini": "ini", "bat": "bat", "sql": "sql", "java": "java", "c": "c", "c++": "cpp",
}
MIME = {"docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "pdf": "application/pdf",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "png": "image/png", "jpg": "image/jpeg"}


def _nome_sicuro(nome, est):
    base = re.sub(r"[^A-Za-z0-9_\-À-ÿ ]+", "", os.path.splitext(nome or "")[0]).strip().replace(" ", "_")[:50]
    base = base or f"jarvis_{datetime.now():%Y%m%d_%H%M%S}"
    os.makedirs(CARTELLA, exist_ok=True)
    nome_file, n = f"{base}.{est}", 2
    while os.path.exists(os.path.join(CARTELLA, nome_file)):
        nome_file, n = f"{base}_{n}.{est}", n + 1
    return nome_file


# ------------------------------- formati -------------------------------
def _docx(testo):
    paragrafi = []
    for riga in testo.split("\n"):
        stile = ""
        if riga.startswith("# "):
            riga, stile = riga[2:], '<w:pPr><w:pStyle w:val="Titolo1"/></w:pPr>'
        paragrafi.append(f'<w:p>{stile}<w:r><w:t xml:space="preserve">{escape(riga)}</w:t></w:r></w:p>')
    documento = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                 + "".join(paragrafi) + '<w:sectPr/></w:body></w:document>')
    stili = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
             '<w:style w:type="paragraph" w:default="1" w:styleId="Normale"><w:name w:val="Normal"/>'
             '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="24"/></w:rPr></w:style>'
             '<w:style w:type="paragraph" w:styleId="Titolo1"><w:name w:val="heading 1"/>'
             '<w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style></w:styles>')
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                   '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr("word/document.xml", documento)
        z.writestr("word/styles.xml", stili)
    return b.getvalue()


def _xlsx(testo):
    """Righe = righe del testo; colonne separate da ; , o tab."""
    righe = [r for r in testo.strip().split("\n") if r.strip()]
    sep = "\t" if any("\t" in r for r in righe) else ";" if any(";" in r for r in righe) else ","
    celle_xml = []
    for i, r in enumerate(righe, 1):
        celle = []
        for j, v in enumerate(r.split(sep)):
            col = ""
            k = j
            while True:
                col = chr(65 + k % 26) + col
                k = k // 26 - 1
                if k < 0:
                    break
            v = v.strip()
            numero = re.fullmatch(r"-?\d+(?:[.,]\d+)?", v)
            if numero:
                celle.append(f'<c r="{col}{i}"><v>{v.replace(",", ".")}</v></c>')
            else:
                celle.append(f'<c r="{col}{i}" t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>')
        celle_xml.append(f'<row r="{i}">{"".join(celle)}</row>')
    foglio = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
              + "".join(celle_xml) + '</sheetData></worksheet>')
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   '<sheets><sheet name="Foglio1" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", foglio)
    return b.getvalue()


def _pdf(testo, titolo="Jarvis"):
    """PDF A4 semplice (Helvetica), con a capo automatico e piu' pagine."""
    def pulisci(s):
        s = s.encode("cp1252", "replace").decode("cp1252")
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    righe = []
    for par in testo.split("\n"):
        parole, riga = par.split(" "), ""
        for w in parole:
            if len(riga) + len(w) + 1 > 90:
                righe.append(riga)
                riga = w
            else:
                riga = (riga + " " + w).strip()
        righe.append(riga)
    pagine = [righe[i:i + 52] for i in range(0, len(righe), 52)] or [[""]]
    oggetti = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    figli = []
    for p in pagine:
        flusso = "BT /F1 11 Tf 56 790 Td 14 TL " + " ".join(f"({pulisci(r)}) Tj T*" for r in p) + " ET"
        dati = flusso.encode("cp1252", "replace")
        oggetti.append(f"<< /Length {len(dati)} >>\nstream\n" + dati.decode("cp1252") + "\nendstream")
        n_contenuto = len(oggetti)
        oggetti.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {n_contenuto} 0 R "
                       "/Resources << /Font << /F1 3 0 R >> >> >>")
        figli.append(len(oggetti))
    oggetti[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in figli)}] /Count {len(figli)} >>"
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    posizioni = []
    for i, o in enumerate(oggetti, 1):
        posizioni.append(out.tell())
        out.write(f"{i} 0 obj\n{o}\nendobj\n".encode("cp1252", "replace"))
    xref = out.tell()
    out.write(f"xref\n0 {len(oggetti) + 1}\n0000000000 65535 f \n".encode())
    for p in posizioni:
        out.write(f"{p:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(oggetti) + 1} /Root 1 0 R /Info << /Title ({pulisci(titolo)}) >> >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def scrivi_file(tipo, contenuto, nome=""):
    """Crea il file e restituisce {'nome','url','tipo','byte'}."""
    tipo = tipo.lower().lstrip(".")
    if not re.fullmatch(r"[a-z0-9+]{1,8}", tipo):
        raise ValueError("Tipo di file non valido.")
    if tipo in ("exe", "dll", "msi", "scr", "com", "vbs", "ps1"):
        raise ValueError("Per sicurezza non creo file eseguibili di questo tipo.")
    nome_file = _nome_sicuro(nome, tipo)
    if tipo == "docx":
        dati = _docx(contenuto)
    elif tipo == "xlsx":
        dati = _xlsx(contenuto)
    elif tipo == "pdf":
        dati = _pdf(contenuto, os.path.splitext(nome_file)[0])
    else:
        dati = contenuto.encode("utf-8")
    with open(os.path.join(CARTELLA, nome_file), "wb") as f:
        f.write(dati)
    return {"nome": nome_file, "url": "/api/file/" + urllib.parse.quote(nome_file), "tipo": tipo, "byte": len(dati)}


# ------------------------------- immagini -------------------------------
def crea_immagine(descrizione, larghezza=1024, altezza=768):
    """Immagine generata dall'IA (Pollinations, gratis, senza chiave). La descrizione viene mandata a quel servizio."""
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(descrizione)
           + f"?width={larghezza}&height={altezza}&nologo=true&seed={int(time.time()) % 100000}")
    req = urllib.request.Request(url, headers={"User-Agent": "Jarvis-assistente/1.0"})
    for tentativo in range(3):  # il servizio gratuito a volte e' occupato (errore 5xx): riprova
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                dati = r.read()
                tipo = r.headers.get("Content-Type", "")
            break
        except urllib.error.HTTPError as e:
            if e.code < 500 or tentativo == 2:
                raise
            time.sleep(4)
    if not tipo.startswith("image/") or len(dati) < 2000:
        raise ValueError("il servizio di immagini non ha restituito un'immagine")
    est = "png" if "png" in tipo else "jpg"
    nome_file = _nome_sicuro(re.sub(r"\s+", "_", descrizione)[:40], est)
    with open(os.path.join(CARTELLA, nome_file), "wb") as f:
        f.write(dati)
    return {"nome": nome_file, "url": "/api/file/" + urllib.parse.quote(nome_file), "tipo": est, "byte": len(dati), "immagine": True}


# ------------------------------- contenuto con IA -------------------------------
def genera_testo(descrizione, tipo):
    """Testo scritto dall'IA locale (Ollama). None se non disponibile."""
    forma = {"xlsx": "una tabella: righe separate da a capo, colonne separate da punto e virgola, prima riga intestazioni",
             "csv": "un CSV con intestazioni", "json": "un JSON valido", "html": "una pagina HTML completa",
             "py": "codice Python commentato", "js": "codice JavaScript commentato"}.get(tipo, "un testo in italiano ben organizzato con titoli che iniziano con '# '")
    corpo = {"model": config.MODELLO_OLLAMA, "stream": False, "options": {"temperature": 0.3},
             "messages": [{"role": "system", "content": f"Scrivi SOLO il contenuto del file, senza commenti prima o dopo. Formato: {forma}. "
                           "Se non sei sicuro di un dato, scrivi [da verificare]."},
                          {"role": "user", "content": descrizione}]}
    try:
        req = urllib.request.Request(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/chat", data=json.dumps(corpo).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=480) as r:
            testo = (json.loads(r.read()).get("message", {}).get("content") or "").strip()
    except Exception:
        return None
    testo = re.sub(r"^```\w*\n|\n```$", "", testo)
    return testo or None


def tipo_da_parole(parole):
    p = (parole or "").lower().strip().lstrip(".")
    if p in SINONIMI_TIPO:
        return SINONIMI_TIPO[p]
    return p if re.fullmatch(r"[a-z0-9]{1,6}", p) else None


# ------------------------------- capire la richiesta -------------------------------
RX_ESTENSIONE = re.compile(r"\b([\w\-À-ÿ]+)\.([a-z0-9]{1,6})\b", re.I)
RX_LETTERALE = re.compile(r"\s*(?:,\s*)?(?:con scritto|che contiene|con dentro|con il testo|contenente|con questo testo|scrivendo)\s*:?\s*(?P<t>.+)$|:\s*(?P<t2>.+)$", re.I | re.S)
RX_ARGOMENTO = re.compile(r"\s(?:su|sul|sulla|sullo|sugli|sulle|sui|riguardo(?: a| al| alla)?|che parla di|che spiega|con una relazione su|per)\s+(?P<a>.+)$", re.I | re.S)


def interpreta(frase):
    """Da 'crea un file word chiamato relazione su la fotosintesi' a (tipo, nome, testo_letterale, argomento)."""
    f = frase.strip()
    letterale = None
    m = RX_LETTERALE.search(f)
    if m:
        letterale = (m.group("t") or m.group("t2") or "").strip()
        f = f[:m.start()].strip()
    nome, tipo = "", None
    m = RX_ESTENSIONE.search(f)
    if m:
        nome, tipo = m.group(1), m.group(2).lower()
    m = re.search(r"\b(?:chiamat[oa]|di nome|con nome|nome)\s+([\w\-À-ÿ]+)", f, re.I)
    if m and not nome:
        nome = m.group(1)
    if not tipo:
        basso = f.lower()
        for parola in sorted(SINONIMI_TIPO, key=len, reverse=True):
            if re.search(r"\b" + re.escape(parola) + r"\b", basso):
                tipo = SINONIMI_TIPO[parola]
                break
    argomento = None
    if letterale is None:
        m = RX_ARGOMENTO.search(f)
        if m:
            argomento = m.group("a").strip()
    return tipo or "txt", nome, letterale, argomento
