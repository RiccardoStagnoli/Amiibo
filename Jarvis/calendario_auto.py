"""
Jarvis - Calendario automatico (Google Calendar).

1. Compiti e verifiche da ClasseViva e dai compiti di Teams finiscono da soli nel calendario (senza doppioni).
2. Quando dici a JV qualcosa che devi fare con un giorno ("domani alle 15 ho il dentista", "venerdi' ho la
   verifica di meccanica", "sabato vado al mare con Marco") lo mette nel calendario senza chiedertelo
   e te lo dice. Per toglierlo: "togli dal calendario dentista" oppure "togli l'ultimo dal calendario".
"""

import json
import os
import re
import threading
from datetime import date, datetime, timedelta

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE_STATO = os.path.join(CARTELLA, "dati", "calendario_auto.json")
_blocco = threading.Lock()

GIORNI = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]
NUMERI = {"una": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8,
          "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "mezzogiorno": 12, "mezzanotte": 0}

RX_GIORNO = re.compile(
    r"\b(?:(?P<oggi>oggi|stasera|stamattina|stanotte|oggi pomeriggio)|(?P<domani>domani(?: mattina| sera| pomeriggio)?)|"
    r"(?P<dopodomani>dopodomani)|(?:(?:il |la |lo )?(?P<prossimo>prossim[oa] )?(?P<sett>luned[iì]|marted[iì]|mercoled[iì]|"
    r"gioved[iì]|venerd[iì]|sabato|domenica)(?: prossim[oa])?)|(?:(?:il |l')?(?P<g>\d{1,2})(?: (?P<mese>" + "|".join(MESI) +
    r")|/(?P<m>\d{1,2})(?:/(?P<a>\d{2,4}))?))|(?:tra|fra) (?P<tra>\d+|due|tre|quattro|cinque|sei|sette) giorni)\b", re.I)
RX_ORA = re.compile(
    r"\b(?:alle|all'|verso le|per le|dalle|ore)\s*(?P<h>\d{1,2}|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|"
    r"dodici|mezzogiorno|mezzanotte)(?:[:.](?P<min>\d{2})| e (?P<mezza>mezza|un quarto|quarto))?"
    r"(?: (?P<parte>di mattina|del mattino|di pomeriggio|del pomeriggio|di sera|della sera|di notte))?\b", re.I)
# frasi che indicano un impegno (non basta dire "domani")
RX_IMPEGNO = re.compile(
    r"\b(devo|dovr[oò]|ho|avr[oò]|abbiamo|avremo|c'?[eè]|ci sar[aà]|vado|andr[oò]|andiamo|dobbiamo|mi tocca|tocca|"
    r"appuntamento|verifica|interrog\w*|esame|compito in classe|dentista|medico|visita|allenamento|partita|gara|"
    r"compleanno|festa|cena|pranzo|riunione|lezione|corso|consegn\w*|scadenza|esco|usciamo|vengo|viene|arriva|parto|"
    r"partenza|prenotat\w*|colloquio|udienza|ricevimento|gita|uscita didattica|ricordami|ricordarmi)\b", re.I)
RX_PASSATO = re.compile(r"\b(ieri|l'altro ieri|(ho|hai|abbiamo|sono|siamo|e') (gia |già )?\w+(ato|ata|ati|ate|uto|uta|uti|ito|ita|iti))\b", re.I)
RX_NON_IMPEGNO = re.compile(r"^(che tempo|meteo|com'?[eè] il tempo|piove|che giorno|quanti giorni|che ore)|"
                            r"\b(che tempo fa|previsioni)\b", re.I)


def _stato():
    try:
        with open(FILE_STATO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"origini": {}, "aggiunti": []}


def _salva(s):
    os.makedirs(os.path.dirname(FILE_STATO), exist_ok=True)
    s["aggiunti"] = s.get("aggiunti", [])[-300:]
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)


def _norm(t):
    return (t.lower().replace("ì", "i").replace("è", "e").replace("é", "e").replace("ò", "o").replace("à", "a")
            .replace("ù", "u"))


# ------------------------------------------------------------------ date dal testo
def trova_quando(testo, oggi=None):
    """(data, ora 'HH:MM' o None, [pezzi di testo usati]) oppure None se nel testo non c'e' un giorno."""
    oggi = oggi or date.today()
    m = RX_GIORNO.search(testo)
    if not m:
        return None
    pezzi = [m.group(0)]
    if m["oggi"]:
        giorno = oggi
    elif m["domani"]:
        giorno = oggi + timedelta(days=1)
    elif m["dopodomani"]:
        giorno = oggi + timedelta(days=2)
    elif m["sett"]:
        n = GIORNI.index(_norm(m["sett"]))
        diff = (n - oggi.weekday()) % 7
        if diff == 0 or m["prossimo"] or "prossim" in m.group(0).lower():
            diff = diff or 7
        giorno = oggi + timedelta(days=diff)
    elif m["tra"]:
        n = int(m["tra"]) if m["tra"].isdigit() else NUMERI.get(m["tra"].lower(), 0)
        giorno = oggi + timedelta(days=n)
    else:
        g = int(m["g"])
        mese = MESI.index(m["mese"].lower()) + 1 if m["mese"] else int(m["m"])
        anno = int(m["a"]) if m["a"] else oggi.year
        if anno < 100:
            anno += 2000
        try:
            giorno = date(anno, mese, g)
        except ValueError:
            return None
        if not m["a"] and giorno < oggi - timedelta(days=7):
            giorno = date(anno + 1, mese, g)
    ora = None
    o = RX_ORA.search(testo)
    if o:
        pezzi.append(o.group(0))
        h = int(o["h"]) if o["h"].isdigit() else NUMERI.get(o["h"].lower(), 0)
        minuti = int(o["min"]) if o["min"] else (30 if o["mezza"] == "mezza" else 15 if o["mezza"] else 0)
        parte = (o["parte"] or "").lower()
        if ("pomeriggio" in parte or "sera" in parte) and h < 12:
            h += 12
        elif not parte and 1 <= h <= 7 and not o["h"].startswith("0"):
            h += 12  # "alle 3" = 15:00 (nessuno ha appuntamenti alle 3 di notte)
        if 0 <= h <= 23 and 0 <= minuti <= 59:
            ora = f"{h:02d}:{minuti:02d}"
    # "mercoledi' sera", "domani pomeriggio", "stasera": ora indicativa se non c'e' un orario preciso
    dopo = testo[m.end():m.end() + 20].lower()
    parte = re.match(r"\s*(in |di |nel )?(mattina|mattinata|pomeriggio|sera|serata)\b", dopo)
    if parte:
        pezzi.append(testo[m.end():m.end() + parte.end()])
    momento = (parte.group(2) if parte else "") + " " + m.group(0).lower()
    if not ora:
        if "sera" in momento or "stasera" in momento:
            ora = "20:00"
        elif "pomeriggio" in momento:
            ora = "15:00"
        elif "mattin" in momento:
            ora = "09:00"
    return giorno, ora, pezzi


def titolo_da_frase(frase, pezzi):
    t = frase
    for p in pezzi:
        t = t.replace(p, " ")
    t = re.sub(r"^(ehi |ok )?(jv|jarvis)[,:]?\s*", "", t, flags=re.I)
    t = re.sub(r"\b(ricordati che|ricorda che|sai che|ti dico che|guarda che|comunque|allora|poi|ah|ok|e|ma)\b", " ", t, flags=re.I)
    t = re.sub(r"\b(io |noi )?(devo|dovr[oò]|dobbiamo|mi tocca|tocca|ho|avr[oò]|abbiamo|avremo|c'?[eè]|ci sar[aà])\b", " ", t, flags=re.I)
    t = re.sub(r"[?!.,;]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" -")
    t = re.sub(r"\b(ricordami|ricordarmi|ricorda)\b", " ", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" -")
    t = re.sub(r"^(di|che|la|il|lo|l'|un|una|uno|i|le|gli)\s+", "", t, flags=re.I)
    t = re.sub(r"^(l|un|dell|all|nell)['’]", "", t, flags=re.I)
    return (t[:1].upper() + t[1:])[:80] if t else ""


# ------------------------------------------------------------------ Google Calendar
def _calendario():
    import gmail_reader

    if not os.path.exists(gmail_reader.FILE_TOKEN):
        return None
    return gmail_reader._servizio("calendar", "v3")


# colori di Google Calendar (colorId): 10 = verde "Basilico", 9 = blu "Mirtillo"
COLORE_COMPITI = "10"
COLORE_VERIFICHE = "9"


def aggiungi(titolo, giorno, ora=None, durata_min=60, descrizione="", origine=None, tutto_il_giorno=None, colore=None):
    """Crea l'evento. Con 'origine' (id di ClasseViva/Teams) non crea mai doppioni. Restituisce il dict salvato o None."""
    with _blocco:
        s = _stato()
    if origine and origine in s.get("origini", {}):
        if s.get("titoli", {}).get(origine) != titolo:  # stesso impegno, dettagli nuovi: aggiorno l'evento
            aggiorna_evento(s["origini"][origine], titolo, descrizione, origine, colore)
        return None
    cal = _calendario()
    if not cal:
        return None
    corpo = {"summary": titolo, "description": (descrizione + "\n\n(Aggiunto da JV)").strip(),
             "reminders": {"useDefault": True}}
    if colore:
        corpo["colorId"] = colore
    if ora and not tutto_il_giorno:
        inizio = datetime.combine(giorno, datetime.strptime(ora, "%H:%M").time()).astimezone()
        corpo["start"] = {"dateTime": inizio.isoformat()}
        corpo["end"] = {"dateTime": (inizio + timedelta(minutes=durata_min)).isoformat()}
    else:
        corpo["start"] = {"date": giorno.isoformat()}
        corpo["end"] = {"date": (giorno + timedelta(days=1)).isoformat()}
    ev = cal.events().insert(calendarId="primary", body=corpo).execute()
    voce = {"id": ev["id"], "titolo": titolo, "giorno": giorno.isoformat(), "ora": ora, "origine": origine,
            "creato": datetime.now().isoformat(timespec="minutes")}
    with _blocco:
        s = _stato()
        if origine:
            s.setdefault("origini", {})[origine] = ev["id"]
            s.setdefault("titoli", {})[origine] = titolo
        s.setdefault("aggiunti", []).append(voce)
        _salva(s)
    return voce


def aggiorna_evento(id_evento, titolo, descrizione="", origine=None, colore=None):
    """Cambia titolo e descrizione di un evento gia' messo (es. arrivano gli argomenti della verifica)."""
    cal = _calendario()
    if not cal:
        return False
    try:
        corpo = {"summary": titolo, "description": (descrizione + "\n\n(Aggiunto da JV)").strip()}
        if colore:
            corpo["colorId"] = colore
        cal.events().patch(calendarId="primary", eventId=id_evento, body=corpo).execute()
    except Exception as e:
        print("Calendario, aggiornamento non riuscito:", e)
        return False
    with _blocco:
        s = _stato()
        if origine:
            s.setdefault("titoli", {})[origine] = titolo
        for v in s.get("aggiunti", []):
            if v["id"] == id_evento:
                v["titolo"] = titolo
        _salva(s)
    return True


# ------------------------------------------------------------------ dettagli: materia, argomenti, prof
RX_ARGOMENTI = re.compile(
    r"\b(?:sulla|sullo|sulle|sugli|sul|sui|sull'|su|argoment[oi]\s*:?|programma\s*:?|riguard\w*|tema\s*:?)(?:\s+|(?<='))(?P<a>[^;\n]{3,160})", re.I)
RX_RIFERIMENTI = re.compile(r"\b(cap(?:\.|itol[oi])\s*[\d][\d\s,\-–ea]*|pag(?:\.|in[ae])\s*[\d][\d\s,\-–ea]*|"
                            r"unit[aà]\s*\d+[\d\s,\-–ea]*|modul[oi]\s*\d+[\d\s,\-–ea]*)", re.I)
RX_PROF = re.compile(r"\b(?:la |il |dalla |dal |con la |con il )?prof(?:\.|essor(?:e|essa))?\s+([A-ZÀ-Ý][a-zà-ÿ']+)")


def _cognome_prof(nome, cognome_prima=True):
    """'ROSSI MARIO' (ClasseViva) -> 'Rossi'; 'Mario Rossi' (Teams) -> 'Rossi'."""
    parti = [p for p in re.split(r"\s+", (nome or "").strip()) if p]
    if not parti:
        return ""
    return (parti[0] if cognome_prima else parti[-1]).title()


def _pulisci_argomenti(a):
    a = re.split(r"\.\s+[A-ZÀ-Ý]|:|\b(?:interrogat\w*|interroga|stagn\w*)\b", a, maxsplit=1, flags=re.I)[0]
    a = re.sub(r"[.,]\s*$", "", a)
    a = re.sub(r"\b(?:il|la|lo|i|le|gli|l')\s*$", "", a.strip(" ,-–"), flags=re.I).strip(" ,-–")
    return a[:70]


def _dettagli_con_ia(testo):
    """Con cache: lo stesso messaggio non viene ri-analizzato ogni 15 minuti."""
    import hashlib

    chiave = hashlib.sha1(testo.encode("utf-8")).hexdigest()[:16]
    with _blocco:
        cache = _stato().get("cache_dettagli", {})
    if chiave in cache:
        return cache[chiave]
    d = _dettagli_con_ia_ora(testo)
    if d is not None:
        with _blocco:
            s = _stato()
            c = s.setdefault("cache_dettagli", {})
            c[chiave] = d
            if len(c) > 600:
                for k in list(c)[:200]:
                    del c[k]
            _salva(s)
    return d or {}


def _dettagli_con_ia_ora(testo):
    import intelligenza

    if not intelligenza.ia_disponibile():
        return None  # niente cache: riprovo quando l'IA c'e'
    r = intelligenza.chiedi_ia([
        {"role": "system", "content": (
            "Estrai dal messaggio scolastico: materia, argomenti (o capitoli/pagine) della verifica/interrogazione/compito, "
            "cognome del professore. Rispondi SOLO con JSON {\"materia\": \"\", \"argomenti\": \"\", \"prof\": \"\"}. "
            "Scrivi SOLO quello che c'e' scritto nel messaggio; se un dato non c'e' lascia la stringa vuota. Argomenti brevi.")},
        {"role": "user", "content": testo[:800]}], formato_json=True)
    if not r:
        return None
    try:
        d = json.loads(re.search(r"\{.*\}", r, re.S).group(0))
    except (AttributeError, ValueError):
        return {}
    # anti-invenzione: tengo un dato solo se le sue parole sono davvero nel messaggio
    t = _norm(testo)
    buoni = {}
    for k in ("materia", "argomenti", "prof"):
        v = str(d.get(k) or "").strip()
        parole = [p for p in re.findall(r"[a-z0-9]{3,}", _norm(v))]
        if v and parole and sum(p in t for p in parole) / len(parole) >= 0.7:
            buoni[k] = v[:70]
    return buoni


def dettagli(testo, materia="", docente="", docente_cognome_prima=True):
    """{'materia','argomenti','prof'} presi dal testo (prima con l'IA, controllata; poi con le regole)."""
    testo = re.sub(r"\s+", " ", testo or "").strip()
    d = _dettagli_con_ia(testo) if testo else {}
    mat = materia.strip().title() if materia else (d.get("materia") or _materia(testo))
    argomenti = d.get("argomenti", "")
    if not argomenti:
        rif = [r.strip(" ,") for r in RX_RIFERIMENTI.findall(testo)]
        m = RX_ARGOMENTI.search(testo)
        principale = _pulisci_argomenti(m.group("a")) if m else ""
        pezzi = ([principale] if principale else []) + [r for r in rif if r not in principale]
        argomenti = ", ".join(p for p in pezzi if p and len(p) >= 3)[:70]
    prof = _cognome_prof(docente, docente_cognome_prima) if docente else ""
    if not prof:
        mp = RX_PROF.search(testo)
        prof = mp.group(1) if mp else d.get("prof", "")
    return {"materia": mat.title() if mat and len(mat) > 4 else mat, "argomenti": argomenti, "prof": prof.title() if prof else ""}


def titolo_scuola(icona, tipo, det):
    t = f"{icona} {tipo}" + (f" {det['materia']}" if det.get("materia") else "")
    t += f" – {det['argomenti']}" if det.get("argomenti") else " – argomenti non indicati"
    return t + (f" (prof. {det['prof']})" if det.get("prof") else "")


def descrizione_scuola(det, testo, fonte):
    return (f"Materia: {det.get('materia') or 'non indicata'}\nArgomenti: {det.get('argomenti') or 'non indicati'}\n"
            f"Prof: {det.get('prof') or 'non indicato'}\n\nDa {fonte}: «{testo.strip()[:400]}»")


def quando_leggibile(voce):
    g = date.fromisoformat(voce["giorno"])
    differenza = (g - date.today()).days
    nome = "oggi" if differenza == 0 else "domani" if differenza == 1 else \
        ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"][g.weekday()] + f" {g:%d/%m}"
    return nome + (f" alle {voce['ora']}" if voce.get("ora") else "")


def rimuovi(cosa=""):
    """Toglie dal calendario l'ultimo evento aggiunto da JV (cosa vuoto/"ultimo") o quello col titolo piu' simile."""
    import difflib

    with _blocco:
        s = _stato()
    elenco = s.get("aggiunti", [])
    if not elenco:
        return None
    cosa = (cosa or "").strip().lower()
    if not cosa or re.fullmatch(r"(l')?ultim[oa]( cosa| evento| impegno)?", cosa):
        voce = elenco[-1]
    else:
        punti = [(difflib.SequenceMatcher(None, cosa, v["titolo"].lower()).ratio()
                  + (0.6 if cosa in v["titolo"].lower() else 0), i) for i, v in enumerate(elenco)]
        migliore, i = max(punti)
        if migliore < 0.5:
            return None
        voce = elenco[i]
    cal = _calendario()
    if cal:
        try:
            cal.events().delete(calendarId="primary", eventId=voce["id"]).execute()
        except Exception:
            pass  # gia' cancellato a mano
    with _blocco:
        s = _stato()
        s["aggiunti"] = [v for v in s.get("aggiunti", []) if v["id"] != voce["id"]]
        _salva(s)  # l'origine resta segnata: non verra' ricreato dalla sincronizzazione
    return voce


def ultimi(n=10):
    return list(reversed(_stato().get("aggiunti", [])))[:n]


# ------------------------------------------------------------------ dalle frasi dette a JV
def dal_messaggio(frase, oggi=None):
    """Se la frase accenna a un impegno con un giorno, lo mette nel calendario. Restituisce la voce o None."""
    f = frase.strip()
    interrogazione = bool(re.search(r"\binterrog\w*", f, re.I))
    passato = RX_PASSATO.search(f)
    if passato and interrogazione and re.search(r"interrog", passato.group(0), re.I):
        passato = None  # "sono interrogato martedi'" e' futuro, non passato
    if len(f) < 8 or RX_NON_IMPEGNO.search(f) or passato or not RX_IMPEGNO.search(f):
        return None
    # domande ("domani ho verifica?") e comandi per il calendario stesso non contano
    if f.endswith("?") or re.match(r"^(togli|rimuovi|cancella|elimina|aggiungi|metti|crea|che|cosa|quando|quanto|come|dove|chi|perch)", f, re.I):
        return None
    q = trova_quando(f, oggi)
    if not q:
        return None
    giorno, ora, pezzi = q
    if giorno < (oggi or date.today()):
        return None
    if interrogazione:
        return segna_interrogazione(f, giorno, ora, fonte="Detto a JV")
    titolo = titolo_da_frase(f, pezzi)
    if len(titolo) < 3:
        return None
    return aggiungi(titolo, giorno, ora, descrizione=f"Detto a JV: «{f}»")


# ------------------------------------------------------------------ scuola: ClasseViva e Teams
def sincronizza_scuola():
    """Compiti e verifiche di ClasseViva e compiti di Teams -> calendario. Restituisce le voci nuove."""
    nuove = []
    try:
        import classeviva

        if classeviva.configurato():
            adesso = datetime.now()
            compiti_per_giorno = {}
            for e in classeviva.agenda(giorni=45):
                if e["tipo"] not in ("compito", "verifica"):
                    continue
                if RX_INTERROGAZIONE.search(e.get("testo") or ""):
                    continue  # le interrogazioni solo se ci sei tu: vedi interrogazioni()
                try:
                    inizio = datetime.fromisoformat((e["inizio"] or "").replace("Z", "+00:00"))
                except ValueError:
                    continue
                inizio = inizio.replace(tzinfo=None)  # ClasseViva usa gia' l'ora italiana
                ha_ora = (inizio.hour, inizio.minute) != (0, 0)
                if inizio.date() < adesso.date() or (ha_ora and inizio < adesso):
                    continue  # solo cose future: quello che e' gia' successo non va in agenda
                testo = re.sub(r"\s+", " ", e.get("testo") or "")
                det = dettagli(testo, e.get("materia") or "", e.get("docente") or "")
                if e["tipo"] == "verifica":  # una voce BLU per ogni verifica
                    v = aggiungi(titolo_scuola("📝", "Verifica", det), inizio.date(), inizio.strftime("%H:%M") if ha_ora else None,
                                 descrizione=descrizione_scuola(det, testo, "ClasseViva"), origine=e["id"],
                                 tutto_il_giorno=not ha_ora, colore=COLORE_VERIFICHE)
                    if v:
                        nuove.append(v)
                else:  # compiti: raccolti in UN appunto VERDE per giorno di consegna
                    compiti_per_giorno.setdefault(inizio.date(), []).append((det, testo, e["id"]))
            for giorno, lista in sorted(compiti_per_giorno.items()):
                v = _appunto_compiti(giorno, lista)
                if v:
                    nuove.append(v)
    except Exception as ex:
        print("Calendario/ClasseViva:", ex)
        _segna_esito("classeviva", str(ex))
    try:
        import teams_reader

        if teams_reader.configurato():
            for c in teams_reader.compiti_assegnati().get("compiti", []):
                if not c.get("scadenza"):
                    continue
                scad = datetime.fromisoformat(c["scadenza"].replace("Z", "+00:00")).astimezone()
                det = dettagli(c["titolo"] + ". " + (c.get("testo") or ""))
                v = aggiungi(f"📚 Consegna Teams: {c['titolo'][:60]}" + (f" ({det['materia']})" if det["materia"] else ""),
                             scad.date(), scad.strftime("%H:%M"), durata_min=30,
                             descrizione=descrizione_scuola(det, c.get("testo", ""), "Teams") + f"\n{c.get('url') or ''}",
                             origine="teams-" + c["id"])
                if v:
                    nuove.append(v)
    except Exception as ex:
        print("Calendario/Teams:", ex)
        _segna_esito("teams", str(ex))
    _segna_esito("scuola", None, len(nuove))
    return nuove


def _appunto_compiti(giorno, lista):
    """Un solo evento verde per giorno con TUTTI i compiti da consegnare quel giorno; si aggiorna se ne arrivano altri."""
    lista = sorted(lista, key=lambda x: (x[0].get("materia") or "", x[1]))
    materie = []
    for det, _, _ in lista:
        if det.get("materia") and det["materia"] not in materie:
            materie.append(det["materia"])
    titolo = "📚 Compiti" + (": " + ", ".join(materie) if materie else "")
    righe = [f"• {det.get('materia') or 'Materia non indicata'}"
             + (f" (prof. {det['prof']})" if det.get("prof") else "") + f": {testo}" for det, testo, _ in lista]
    descrizione = "Compiti da consegnare:\n" + "\n".join(righe) + "\n\nDa ClasseViva"
    origine = "compiti-" + giorno.isoformat()
    # versione precedente di JV: un evento per ogni compito -> li tolgo, ora c'e' l'appunto unico
    with _blocco:
        s = _stato()
    vecchi = [(o, s["origini"][o]) for _, _, o in lista if o in s.get("origini", {})]
    if vecchi:
        cal = _calendario()
        for o, id_ev in vecchi:
            try:
                cal and cal.events().delete(calendarId="primary", eventId=id_ev).execute()
            except Exception:
                pass
        with _blocco:
            s = _stato()
            for o, id_ev in vecchi:
                s.get("origini", {}).pop(o, None)
                s["aggiunti"] = [v for v in s.get("aggiunti", []) if v["id"] != id_ev]
            _salva(s)
    # il titolo cambia quando cambia l'elenco: cosi' aggiungi() aggiorna l'appunto esistente
    import hashlib

    firma = hashlib.sha1(descrizione.encode("utf-8")).hexdigest()[:6]
    with _blocco:
        s = _stato()
    if origine in s.get("origini", {}) and s.get("firme", {}).get(origine) == firma:
        return None
    nuovo = origine not in s.get("origini", {})
    if nuovo:
        v = aggiungi(titolo, giorno, None, descrizione=descrizione, origine=origine, tutto_il_giorno=True, colore=COLORE_COMPITI)
    else:
        aggiorna_evento(s["origini"][origine], titolo, descrizione, origine, COLORE_COMPITI)
        v = None
    with _blocco:
        s = _stato()
        s.setdefault("firme", {})[origine] = firma
        _salva(s)
    return v


def _segna_esito(cosa, errore=None, quanti=None):
    """Ricorda quando e come e' andato l'ultimo controllo (per rispondere a "hai aggiornato l'agenda?")."""
    with _blocco:
        s = _stato()
        e = s.setdefault("esiti", {}).setdefault(cosa, {})
        e["ora"] = datetime.now().isoformat(timespec="minutes")
        e["errore"] = errore
        if quanti is not None:
            e["nuovi"] = quanti
        _salva(s)


def esiti():
    return _stato().get("esiti", {})


# ------------------------------------------------------------------ interrogazioni in cui ci sei tu
MATERIE = ["matematica", "italiano", "storia", "inglese", "meccanica", "tecnologia meccanica", "tecnologia", "disegno",
           "sistemi", "sistemi e automazione", "dpo", "disegno progettazione", "religione", "educazione civica", "fisica",
           "chimica", "elettrotecnica", "informatica", "economia", "diritto", "scienze motorie", "tedesco", "spagnolo",
           "francese", "tpsee", "tmpp", "impianti"]
RX_INTERROGAZIONE = re.compile(r"\binterrog\w*", re.I)
PAROLE_NON_NOMI = {"interrogazione", "interrogazioni", "interrogati", "interrogato", "interrogata", "programmata", "programmate",
                   "capitolo", "pagina", "pag", "unita", "modulo", "argomento", "argomenti", "prof", "professore",
                   "professoressa", "lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"} | set(MESI)


def _cognome():
    import config

    return (getattr(config, "COGNOME_UTENTE", "") or "Stagnoli").strip()


def rx_me():
    """Riconosce il cognome anche abbreviato ("Stagno", "Stagn.", "Stagnol") e i soprannomi in config."""
    import config

    c = _norm(_cognome())
    corti = [c[:n] for n in range(min(5, len(c)), len(c) + 1)]  # da 5 lettere al cognome intero
    altri = [_norm(x) for x in getattr(config, "SOPRANNOMI_UTENTE", []) if x.strip()]
    nome = _norm(getattr(config, "NOME_UTENTE", "") or "")
    forme = sorted(set(corti + altri), key=len, reverse=True)
    rx = r"\b(" + "|".join(re.escape(x) for x in forme) + r")\.?(?![a-z])"
    if nome:  # "Riccardo S." / "S. Riccardo"
        rx += r"|\b" + re.escape(nome) + r"\s+" + re.escape(c[0]) + r"\b\.?|\b" + re.escape(c[0]) + r"\.\s*" + re.escape(nome) + r"\b"
    return re.compile(rx, re.I)


def _materia(testo, materia=""):
    if materia:
        return materia.strip().title()
    t = _norm(testo)
    for m in sorted(MATERIE, key=len, reverse=True):
        if re.search(r"\b" + re.escape(m) + r"\b", t):
            return m.title() if len(m) > 4 else m.upper()
    return ""


def riguarda_me(testo):
    """True se il testo parla di un'interrogazione e c'e' il tuo cognome
    (o e' per tutta la classe, cioe' non c'e' nessun nome)."""
    if not RX_INTERROGAZIONE.search(testo or ""):
        return False
    if rx_me().search(_norm(testo)):
        return True
    nomi = [n for n in re.findall(r"\b[A-ZÀ-Ý][a-zà-ÿ']{2,}\b", testo[1:]) if _norm(n) not in PAROLE_NON_NOMI
            and _norm(n) not in MATERIE]
    return not nomi  # nessun nome scritto: tocca a tutti


def segna_interrogazione(testo, giorno, ora=None, materia="", fonte="", origine=None, docente="", cognome_prima=True):
    """Mette (o SPOSTA, se la data e' cambiata) l'interrogazione di quella materia nel calendario,
    con argomenti e prof; se arrivano dettagli nuovi aggiorna l'evento."""
    det = dettagli(testo, materia, docente, cognome_prima)
    if not det["materia"]:
        # materia non scritta: se quel giorno c'e' gia' un'interrogazione, e' quella (prendo la sua materia)
        stesse = [k for k, v in _stato().get("interrogazioni", {}).items() if v.get("giorno") == giorno.isoformat()]
        if len(stesse) == 1 and stesse[0] != "interr-generale":
            det["materia"] = stesse[0][len("interr-"):].title()
    materia = det["materia"]
    titolo = titolo_scuola("🎤", "Interrogazione", det)
    descrizione = descrizione_scuola(det, testo, fonte)
    chiave = "interr-" + (_norm(materia) or "generale")
    with _blocco:
        s = _stato()
        prima = s.setdefault("interrogazioni", {}).get(chiave)
        if origine and origine in s.get("origini", {}):
            return None
    if prima and prima["giorno"] == giorno.isoformat():
        # stessa interrogazione: se ora conosco piu' dettagli (argomenti, prof) aggiorno il titolo
        vecchio = prima.get("titolo", "")
        if titolo != vecchio and ("non indicati" in vecchio or "prof." not in vecchio or not vecchio) \
                and not ("non indicati" in titolo and "non indicati" not in vecchio):
            if aggiorna_evento(prima["id"], titolo, descrizione, colore=COLORE_VERIFICHE):
                with _blocco:
                    s = _stato()
                    s["interrogazioni"][chiave]["titolo"] = titolo
                    _salva(s)
        if origine:
            with _blocco:
                s = _stato()
                s.setdefault("origini", {})[origine] = prima["id"]
                _salva(s)
        return None  # gia' in calendario per quel giorno
    spostata = bool(prima and date.fromisoformat(prima["giorno"]) >= date.today())
    if spostata:  # la data e' cambiata: tolgo quella vecchia
        cal = _calendario()
        try:
            cal and cal.events().delete(calendarId="primary", eventId=prima["id"]).execute()
        except Exception:
            pass
    voce = aggiungi(titolo, giorno, ora, descrizione=descrizione, origine=origine, tutto_il_giorno=ora is None,
                    colore=COLORE_VERIFICHE)
    if voce:
        voce["spostata"] = spostata
        with _blocco:
            s = _stato()
            s.setdefault("interrogazioni", {})[chiave] = {"id": voce["id"], "giorno": voce["giorno"], "titolo": titolo}
            if spostata:
                s["aggiunti"] = [v for v in s.get("aggiunti", []) if v["id"] != prima["id"]]
            _salva(s)
    return voce


def interrogazioni():
    """Cerca interrogazioni che ti riguardano in ClasseViva, Teams e nei gruppi WhatsApp. Restituisce le voci nuove."""
    nuove = []
    with _blocco:
        letti = set(_stato().get("messaggi_letti", []))
    segnati = []

    def da_messaggio(id_msg, testo, quando, fonte, docente=""):
        if id_msg in letti:
            return
        segnati.append(id_msg)
        if not riguarda_me(testo):
            return
        try:
            rif = datetime.fromisoformat((quando or "").replace("Z", "+00:00"))
            rif = (rif.astimezone() if rif.tzinfo else rif).date()
        except ValueError:
            rif = date.today()
        q = trova_quando(testo, rif)
        if not q or q[0] < date.today():
            return
        v = segna_interrogazione(testo, q[0], q[1], fonte=fonte, origine=id_msg, docente=docente, cognome_prima=False)
        if v:
            nuove.append(v)

    # ClasseViva: annotazioni e verifiche in agenda
    try:
        import classeviva

        if classeviva.configurato():
            for e in classeviva.agenda(giorni=30):
                testo = e.get("testo") or ""
                if not riguarda_me(testo):
                    continue
                try:
                    inizio = datetime.fromisoformat((e["inizio"] or "").replace("Z", "+00:00")).replace(tzinfo=None)
                except ValueError:
                    continue
                if inizio.date() < date.today():
                    continue  # gia' passata
                ora = inizio.strftime("%H:%M") if (inizio.hour, inizio.minute) != (0, 0) else None
                v = segna_interrogazione(testo, inizio.date(), ora, materia=e.get("materia") or "", fonte="ClasseViva",
                                         origine="interr-" + e["id"], docente=e.get("docente") or "")
                if v:
                    nuove.append(v)
    except Exception as ex:
        print("Interrogazioni/ClasseViva:", ex)
    # Teams: messaggi dei prof
    try:
        import teams_reader

        if teams_reader.configurato():
            for m in teams_reader.nuovi_messaggi(includi_visti=True).get("messaggi", []):
                da_messaggio("teams-" + m["id"], m.get("testo", ""), m.get("ora"), f"Teams ({m.get('da', '')})", docente=m.get("da", ""))
    except Exception as ex:
        print("Interrogazioni/Teams:", ex)
    # WhatsApp: messaggi dei gruppi (es. il gruppo della classe)
    try:
        with open(os.path.join(CARTELLA, "dati", "whatsapp_archivio.json"), encoding="utf-8") as f:
            archivio = json.load(f)
        for m in archivio[-500:]:
            if m.get("gruppo") and m.get("tipo") == "chat":
                da_messaggio("wa-" + m["id"], m.get("testo", ""), m.get("ora"),
                             f"WhatsApp {m.get('chat_nome', '')} ({m.get('autore', '')})")
    except (OSError, ValueError):
        pass
    if segnati:
        with _blocco:
            s = _stato()
            s["messaggi_letti"] = (s.get("messaggi_letti", []) + segnati)[-5000:]
            _salva(s)
    return nuove
