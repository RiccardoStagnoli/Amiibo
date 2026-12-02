"""
Jarvis - Caricare file da JV (PC, telefono, Rabbit R1) nelle cartelle giuste di Jarvis, per dargli piu' informazioni.

Sezioni:
  "scuola" -> C:\\Jarvis\\libri di scuola\\<materia>\\   (libri, dispense, foto delle pagine: usati da /compiti,
                                                       "usando il libro di ...", compiti fatti da JV)
  "info"   -> C:\\Jarvis\\info\\[<cartella>\\]          (documenti personali: usati solo con "prendi da info ...")
"""

import os
import re
import time
import unicodedata

CARTELLA = os.path.dirname(os.path.abspath(__file__))
RADICI = {"scuola": os.path.join(CARTELLA, "libri di scuola"), "info": os.path.join(CARTELLA, "info")}
ESTENSIONI = {".pdf", ".docx", ".pptx", ".xlsx", ".txt", ".md", ".csv", ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif",
              ".gif", ".bmp", ".odt", ".rtf", ".json"}
MAX_MB = 150


def _pulisci(nome, predefinito="file"):
    nome = unicodedata.normalize("NFKC", os.path.basename(nome or "")).strip()
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", nome).strip(" ._")
    return nome[:90] or predefinito


def _cartella(sezione, sotto=""):
    radice = RADICI.get(sezione)
    if not radice:
        raise ValueError("Sezione sconosciuta.")
    os.makedirs(radice, exist_ok=True)
    if sezione == "scuola":
        import libri_scuola

        libri_scuola.crea_cartelle()
    sotto = _pulisci(sotto, "") if sotto else ""
    if sotto.startswith("_"):
        sotto = sotto.lstrip("_")
    percorso = os.path.join(radice, sotto) if sotto else radice
    if not os.path.normpath(percorso).startswith(os.path.normpath(radice)):
        raise ValueError("Cartella non valida.")
    return percorso


def elenco(sezione):
    """{'cartelle': [{'nome', 'file': [{'nome','kb','data'}]}]} (per info la cartella '' e' quella principale)."""
    radice = _cartella(sezione)
    cartelle = [""] if sezione == "info" else []
    cartelle += sorted(n for n in os.listdir(radice) if os.path.isdir(os.path.join(radice, n)) and not n.startswith((".", "_")))
    out = []
    for c in cartelle:
        p = os.path.join(radice, c) if c else radice
        files = []
        for n in sorted(os.listdir(p)):
            f = os.path.join(p, n)
            if os.path.isfile(f) and not n.startswith(("_", ".", "~$")):
                files.append({"nome": n, "kb": round(os.path.getsize(f) / 1024), "data": time.strftime("%d/%m/%Y", time.localtime(os.path.getmtime(f)))})
        out.append({"nome": c, "file": files})
    return {"cartelle": out}


def carica(sezione, sotto, nome_file, dati, pagina=""):
    """Salva il file nella cartella giusta. 'pagina' (per le foto del libro) diventa il nome: 'pag 40.jpg'."""
    base, est = os.path.splitext(_pulisci(nome_file))
    est = est.lower()
    if est not in ESTENSIONI:
        raise ValueError(f"Tipo di file non supportato ({est or 'senza estensione'}).")
    if len(dati) > MAX_MB * 1024 * 1024:
        raise ValueError(f"File troppo grande (massimo {MAX_MB} MB).")
    if est in {".heic", ".heif"}:  # foto dei telefoni: le converto in JPG, cosi' tutto Jarvis le sa leggere
        try:
            import io

            import pillow_heif
            from PIL import Image, ImageOps

            pillow_heif.register_heif_opener()
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(dati))).convert("RGB")
            uscita = io.BytesIO()
            img.save(uscita, "JPEG", quality=88)
            dati, est = uscita.getvalue(), ".jpg"
        except Exception:
            pass  # resta HEIC: almeno il file e' salvato
    cartella = _cartella(sezione, sotto)
    os.makedirs(cartella, exist_ok=True)
    pagina = re.sub(r"[^0-9\-]", "", str(pagina or ""))[:9]
    if pagina and est in {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".gif", ".bmp"}:
        base = f"pag {pagina}"  # cosi' /compiti trova la pagina giusta del libro
    nome = base + est
    n = 2
    while os.path.exists(os.path.join(cartella, nome)):
        nome = f"{base} ({n}){est}"
        n += 1
    with open(os.path.join(cartella, nome), "wb") as f:
        f.write(dati)
    return os.path.relpath(os.path.join(cartella, nome), CARTELLA)


def elimina(sezione, sotto, nome):
    p = os.path.join(_cartella(sezione, sotto), _pulisci(nome))
    if os.path.isfile(p):
        os.remove(p)
        return True
    return False


def nuova_cartella(sezione, nome):
    p = _cartella(sezione, nome)
    os.makedirs(p, exist_ok=True)
    return os.path.basename(p)
