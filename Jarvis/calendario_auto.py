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
    r"appuntamento|verifica|interrogazion\w*|esame|compito in classe|dentista|medico|visita|allenamento|partita|gara|"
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


def aggiungi(titolo, giorno, ora=None, durata_min=60, descrizione="", origine=None, tutto_il_giorno=None):
    """Crea l'evento. Con 'origine' (id di ClasseViva/Teams) non crea mai doppioni. Restituisce il dict salvato o None."""
    with _blocco:
        s = _stato()
        if origine and origine in s.get("origini", {}):
            return None
    cal = _calendario()
    if not cal:
        return None
    corpo = {"summary": titolo, "description": (descrizione + "\n\n(Aggiunto da JV)").strip(),
             "reminders": {"useDefault": True}}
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
        s.setdefault("aggiunti", []).append(voce)
        _salva(s)
    return voce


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
    if len(f) < 8 or RX_NON_IMPEGNO.search(f) or RX_PASSATO.search(f) or not RX_IMPEGNO.search(f):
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
            for e in classeviva.agenda(giorni=30):
                if e["tipo"] not in ("compito", "verifica"):
                    continue
                try:
                    inizio = datetime.fromisoformat((e["inizio"] or "").replace("Z", "+00:00"))
                except ValueError:
                    continue
                inizio = inizio.replace(tzinfo=None)  # ClasseViva usa gia' l'ora italiana
                materia = (e.get("materia") or "").title()
                testo = re.sub(r"\s+", " ", e.get("testo") or "")
                if e["tipo"] == "verifica":
                    titolo = f"📝 Verifica {materia}".strip()
                    ora = inizio.strftime("%H:%M") if (inizio.hour, inizio.minute) != (0, 0) else None
                else:
                    titolo = f"📚 Compiti {materia}: {testo[:50]}".strip(": ")
                    ora = None
                v = aggiungi(titolo, inizio.date(), ora, descrizione=f"ClasseViva – {e.get('docente', '')}\n{testo}",
                             origine=e["id"], tutto_il_giorno=ora is None)
                if v:
                    nuove.append(v)
    except Exception as ex:
        print("Calendario/ClasseViva:", ex)
    try:
        import teams_reader

        if teams_reader.configurato():
            for c in teams_reader.compiti_assegnati().get("compiti", []):
                if not c.get("scadenza"):
                    continue
                scad = datetime.fromisoformat(c["scadenza"].replace("Z", "+00:00")).astimezone()
                v = aggiungi(f"📚 Consegna Teams: {c['titolo'][:60]}", scad.date(), scad.strftime("%H:%M"), durata_min=30,
                             descrizione=f"{c.get('testo', '')}\n{c.get('url') or ''}", origine="teams-" + c["id"])
                if v:
                    nuove.append(v)
    except Exception as ex:
        print("Calendario/Teams:", ex)
    return nuove
