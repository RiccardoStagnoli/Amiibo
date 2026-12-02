"""
Jarvis - Compiti di Teams e ClasseViva svolti da JV in Word (o PDF se il prof lo chiede) e mandati in chat.

Per ogni compito nuovo trovato da compiti.scansiona():
- se si puo' fare su un documento (esercizi, domande, riassunti, temi, ricerche, relazioni...) JV lo svolge,
  crea il file e te lo manda su WhatsApp (chat "Tu") e nella chat di JV;
- se non si puo' (disegni, tavole, laboratorio, orali, studio sul libro, cose da fare a mano...) te lo scrive
  e ti dice perche'.
Il compito NON viene consegnato al professore: lo controlli tu e lo consegni tu.
"""

import re
from datetime import datetime

# cose che un documento non puo' sostituire
NON_FATTIBILE = [
    (r"\b(disegn\w*|tavol[ae]|squadr[ae]|compasso|schizz\w*|quotatur\w*|assonometri\w*|proiezion\w* ortogonal\w*)\b",
     "è un disegno tecnico da fare a mano"),
    (r"\b(laboratori\w*|esperiment\w*|officina|montaggio|smontaggio|costruir\w*|costruit\w*|modellin\w*|plastic\w*)\b",
     "è un'attività pratica"),
    (r"\b(oral\w*|interrogazion\w*|esposizion\w*|presenta(re|zione) (alla|in) classe)\b", "è una prova orale"),
    (r"\b(studia\w*|ripass\w*|imparare a memoria|memorizz\w*|leggere|leggete|lettura)\b",
     "è da studiare o leggere: posso farti un riassunto se mi mandi il testo"),
    (r"\b(educazione fisica|motoria|corsa|allenament\w*)\b", "è un'attività fisica"),
    (r"\b(verifica|compito in classe)\b", "è una verifica in classe: la metto nel calendario"),
]


def fattibile(testo, bozza=None):
    """(True, "") se si puo' fare su un documento, altrimenti (False, motivo)."""
    t = testo or ""
    for rx, motivo in NON_FATTIBILE:
        if re.search(rx, t, re.I):
            # "studia pag. 40 e fai gli esercizi 3-5": gli esercizi si possono comunque preparare
            if motivo.startswith("è da studiare") and re.search(r"\b(eserciz\w*|domand\w*|rispond\w*|riassun\w*)\b", t, re.I):
                continue
            return False, motivo
    libro = (bozza or {}).get("libro") or []
    risolti = [e for e in (bozza or {}).get("esercizi", []) if e.get("risolto")]
    if libro and not risolti and len(t) < 160:
        return False, ("gli esercizi sono sul libro (" + "; ".join(x.strip() for x in libro) +
                       ") e io non ho il testo: mandami una foto della pagina e li faccio")
    return True, ""


def _svolgi_con_ia(bozza, tipo="docx"):
    import intelligenza

    if not intelligenza.ia_disponibile():
        return None
    risolti = "\n".join(f"- {e['testo']}: {e['risultato']}" for e in bozza.get("esercizi", []) if e.get("risolto"))
    return intelligenza.chiedi_ia(timeout=480, messaggi=[
        {"role": "system", "content": (
            "Sei uno studente di quinta superiore (istituto tecnico, meccanica) bravo e preciso. Svolgi il compito "
            "assegnato dal professore in italiano, completo, ordinato, con titoli che iniziano con '# '. "
            "Per gli esercizi scrivi Dati, Formula, Calcoli, Risultato con le unita' di misura. "
            "Per temi, riassunti e domande scrivi il testo vero, non istruzioni. "
            "Non inventare dati: se ti manca un'informazione indispensabile scrivi [da completare: ...]."
            + (" Il prof vuole un file EXCEL: scrivi SOLO una tabella, una riga per riga di tabella, colonne separate da ';', "
               "prima riga con le intestazioni, niente altro testo." if tipo == "xlsx" else ""))},
        {"role": "user", "content": (f"Materia/titolo: {bozza.get('titolo', '')}\nProfessore: {bozza.get('da', '')}\n"
                                     f"Consegna: {bozza.get('scadenza') or 'non indicata'}\n\nTESTO DEL COMPITO:\n{bozza.get('testo', '')}"
                                     + (f"\n\nRisultati gia' calcolati (esatti, usali):\n{risolti}" if risolti else ""))},
    ])


def _registra(bozza, risultato):
    import json
    import os

    percorso = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dati", "compiti_auto.json")
    try:
        with open(percorso, encoding="utf-8") as f:
            log = json.load(f)
    except (OSError, ValueError):
        log = []
    log.append({"id": bozza.get("id"), "titolo": bozza.get("titolo", ""), "fatto": risultato["fatto"],
                "file": (risultato.get("file") or {}).get("nome"), "motivo": risultato["messaggio"][:200],
                "ora": datetime.now().isoformat(timespec="minutes")})
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    with open(percorso, "w", encoding="utf-8") as f:
        json.dump(log[-50:], f, ensure_ascii=False)


def svolgi(bozza):
    _in_lavorazione[bozza.get("id")] = bozza.get("titolo", "compito")
    try:
        r = _svolgi(bozza)
    finally:
        _in_lavorazione.pop(bozza.get("id"), None)
    try:
        _registra(bozza, r)
    except OSError:
        pass
    return r


def _svolgi(bozza):
    """Prova a fare il compito. Restituisce {'fatto': bool, 'file': {...} | None, 'messaggio': str}."""
    import creatore
    import compiti

    titolo = bozza.get("titolo") or "Compito"
    # esercizi sul libro: se il PDF del libro e' nella cartella "libri di scuola", JV legge il testo delle pagine
    try:
        import libri_scuola

        testo_libro = libri_scuola.testo_pagine(titolo, bozza.get("testo", ""))
    except Exception:
        testo_libro = ""
    if testo_libro:
        bozza = dict(bozza, testo=bozza.get("testo", "") + "\n\nTESTO DELLE PAGINE DEL LIBRO:\n" + testo_libro, libro=[])
    ok, motivo = fattibile(bozza.get("testo", ""), bozza)
    if not ok:
        return {"fatto": False, "file": None,
                "messaggio": f"📚 Compito «{titolo}»: non posso farlo io, {motivo}.\nTesto: {bozza.get('testo', '')[:300]}"}
    t = bozza.get("testo", "")
    tipo = "xlsx" if re.search(r"\b(excel|xlsx|foglio di calcolo|foglio elettronico)\b", t, re.I) else \
        "pdf" if re.search(r"\bpdf\b", t, re.I) else "docx"
    import time as _t

    inizio = _t.time()
    contenuto = _svolgi_con_ia(bozza, tipo)  # Ollama: massimo 8 minuti
    if not contenuto:
        risolti = [e for e in bozza.get("esercizi", []) if e.get("risolto")]
        if not risolti:
            # Ollama non ce l'ha fatta (spento, PC lento, compito lungo): lo chiedo a Claude per filo e per segno
            import richieste_claude

            id_r = richieste_claude.crea(titolo, bozza.get("testo", ""), tipo,
                                         f"Assegnato da: {bozza.get('da', '')}. Consegna: {bozza.get('scadenza') or 'non indicata'}.")
            minuti = round((_t.time() - inizio) / 60, 1)
            return {"fatto": False, "file": None, "claude": id_r,
                    "messaggio": f"📚 Compito «{titolo}»: Ollama non ce l'ha fatta ({minuti} min). L'ho mandato a Claude "
                                 "(PER_CLAUDE.md): il file ti arriva qui e su WhatsApp appena Claude lo crea. "
                                 "Su Claude, collegato a C:\\Jarvis, scrivi «fai le richieste in PER_CLAUDE.md»."}
        contenuto = compiti._testo_risposta(bozza)
    intestazione = "" if tipo == "xlsx" else (
        f"# {titolo}\n\nAssegnato da: {bozza.get('da', '')}\n"
        + (f"Consegna: {bozza['scadenza'][:10]}\n" if bozza.get("scadenza") else "")
        + f"Preparato da JV il {datetime.now():%d/%m/%Y}: controllalo prima di consegnarlo.\n\n")
    nome = re.sub(r"[^A-Za-z0-9À-ÿ ]+", "", "Compito " + titolo)[:45] + f" {datetime.now():%d-%m}"
    f = creatore.scrivi_file(tipo, intestazione + contenuto, nome)
    return {"fatto": True, "file": f,
            "messaggio": f"📚 Compito «{titolo}» fatto: {f['nome']}. Controllalo e consegnalo tu."}


def gia_fatti():
    """id delle bozze gia' svolte da JV (o mandate a Claude)."""
    import json
    import os

    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dati", "compiti_auto.json"), encoding="utf-8") as f:
            return {c.get("id") for c in json.load(f) if c.get("id") and (c.get("fatto") or "Claude" in c.get("motivo", ""))}
    except (OSError, ValueError):
        return set()


_in_lavorazione = {}


def in_lavorazione():
    return list(_in_lavorazione.values())
