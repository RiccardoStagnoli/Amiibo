"""
Jarvis - Smistamento automatico di Gmail: nello SPAM tutte le email che non arrivano da persone vere
(pubblicita', newsletter, Temu, Shein, social, notifiche automatiche...).

RESTANO nella Posta in arrivo:
- email scritte da persone (nessun segno di invio automatico o di massa);
- email della tua BANCA (domini in BANCHE, piu' quelli che aggiungi in config.GMAIL_BANCHE_EXTRA);
- email di AMAZON che riguardano i tuoi ordini (ordine, spedizione, consegna, reso, rimborso, pagamento);
- protezioni di sicurezza: codici di verifica / avvisi di accesso, e i mittenti in config.MITTENTI_PROTETTI;
- email con la stella, e quelle di chi hai scritto almeno una volta.

Gira da solo ogni GMAIL_SPAM_OGNI_MINUTI minuti. Lo SPAM di Gmail si svuota da solo dopo 30 giorni:
se una mail finisce li' per sbaglio, di' a JV "non è spam 3" (numero dall'elenco "mail messe nello spam")
e il mittente non verra' piu' toccato.
"""

import json
import os
import re
import threading
import time

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE_STATO = os.path.join(CARTELLA, "dati", "gmail_spam.json")
_blocco = threading.Lock()

# domini delle banche italiane e online piu' comuni (aggiungi la tua in config.GMAIL_BANCHE_EXTRA se manca)
BANCHE = [
    "intesasanpaolo.com", "intesasanpaolo.it", "isybank.com", "unicredit.it", "unicredit.eu", "bper.it", "bancobpm.it",
    "fineco.it", "finecobank.com", "bancamediolanum.it", "credem.it", "poste.it", "posteitaliane.it", "postepay.it",
    "bancoposta.it", "n26.com", "revolut.com", "revolut.me", "traderepublic.com", "trade-republic.com", "traderepublic.de", "hype.it", "widiba.it", "credit-agricole.it", "mps.it", "ing.it",
    "chebanca.it", "mediobanca.com", "bancasella.it", "sella.it", "bancaifis.it", "illimity.com", "bnl.it",
    "deutsche-bank.it", "db.com", "bancadiasti.it", "bancadesio.it", "popso.it", "carige.it", "cassacentrale.it",
    "bcc.it", "creval.it", "volksbank.it", "sparkasse.it", "bancaetica.it", "satispay.com", "nexi.it", "buddybank.com",
]
AMAZON = re.compile(r"(^|\.)amazon\.(it|com|de|fr|es|co\.uk|eu)$")
# corrieri e spedizioni: le loro mail sui pacchi restano sempre
CORRIERI = ["poste.it", "posteitaliane.it", "sda.it", "brt.it", "gls-italy.com", "gls-group.eu", "dhl.com", "dhl.it", "dhl.de",
            "ups.com", "fedex.com", "tnt.com", "inpost.it", "inpost.eu", "nexive.it", "fermopoint.it", "milkman.it",
            "amazon.it", "packlink.it", "spedire.com", "paccofacile.it", "17track.net", "parcelsapp.com", "aftership.com"]
# oggetti che parlano di UN TUO pacco (da qualsiasi negozio): restano; "ordina ora" o "spedizione gratuita" invece no
PACCO = re.compile(
    r"(il tuo ordine|tuo ordine|ordine n\.?\s?\w|n\.?\s?ordine|ordine #|order #|conferma (d[ei]ll?'?\s?)?ordine|order confirm|"
    r"(è stato|e' stato|e stato) spedit|spedizione (n\.?|numero|del tuo)|il tuo pacco|tuo pacco|pacco (in arrivo|consegnato|in consegna|n\.)|"
    r"in consegna oggi|consegnat[oa] (oggi|al|presso)|consegna prevista|tracking|tracciamento|traccia (il|la) (tua )?(spedizione|pacco)|"
    r"ritiro (del pacco|presso)|locker|punto di ritiro|has shipped|was delivered|out for delivery|your (order|package)|"
    r"ricevuta (del tuo )?(ordine|acquisto)|reso (n\.?|accettato|ricevuto)|rimborso (emesso|effettuato))", re.I)
ORDINE_AMAZON = re.compile(
    r"\b(ordin\w*|spedi\w*|spedizion\w*|consegn\w*|in arrivo|arriva|pacco|reso|resi|rimbors\w*|pagament\w*|fattur\w*|"
    r"addebit\w*|order\w*|shipp\w*|deliver\w*|dispatch\w*|refund\w*|return\w*|package|invoice|payment)\b", re.I)
SICUREZZA = re.compile(
    r"\b(codice di (verifica|sicurezza|accesso|conferma)|verification code|security code|one[- ]time|otp|"
    r"avviso di sicurezza|security alert|nuovo accesso|new sign[- ]in|reimposta(re)? (la )?password|reset (your )?password|"
    r"verifica (il tuo|la tua) (account|email|indirizzo)|verify your (email|account))\b", re.I)
MITTENTE_AUTOMATICO = re.compile(
    r"(^|[._-])(no-?reply|do-?not-?reply|noreply|newsletter|news|marketing|promo|promotions|offerte|offers|deals|"
    r"info|hello|hi|team|support|notifications?|notify|alert|alerts|updates?|mailer|mail|email|community|digest|"
    r"store|shop|sales|account|accounts|customer|service|servizio ?clienti|bounce|campaign)([._-]|$)", re.I)
INTESTAZIONI_MASSA = ("list-unsubscribe", "list-id", "x-campaign", "x-mailgun-sid", "x-sg-eid", "x-mc-user",
                      "x-mailchimp", "x-sib-id", "x-mailjet-campaign", "x-feedback-id", "feedback-id", "x-csa-complaints")
CATEGORIE_AUTO = ("CATEGORY_PROMOTIONS", "CATEGORY_SOCIAL", "CATEGORY_UPDATES", "CATEGORY_FORUMS")


def _stato():
    try:
        with open(FILE_STATO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"valutati": [], "spostati": [], "salvi": []}


def _salva(s):
    os.makedirs(os.path.dirname(FILE_STATO), exist_ok=True)
    s["valutati"] = s.get("valutati", [])[-20000:]
    s["spostati"] = s.get("spostati", [])[-300:]
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False)


def _indirizzo(mittente):
    m = re.search(r"<([^>]+)>", mittente or "")
    return (m.group(1) if m else (mittente or "")).strip().lower()


def _dominio_in(dominio, lista):
    return any(dominio == d or dominio.endswith("." + d) for d in lista)


def classifica(h, etichette, scritto_a_mittente=False, salvi=()):
    """Restituisce (resta: bool, motivo). h = intestazioni in minuscolo."""
    indirizzo = _indirizzo(h.get("from", ""))
    locale, _, dominio = indirizzo.partition("@")
    oggetto = h.get("subject", "")
    protetti = [p.lower() for p in getattr(config, "MITTENTI_PROTETTI", [])] + list(salvi)
    if "STARRED" in etichette:
        return True, "con la stella"
    if indirizzo in protetti or _dominio_in(dominio, [p for p in protetti if "@" not in p]):
        return True, "mittente protetto"
    if _dominio_in(dominio, BANCHE + [d.lower() for d in getattr(config, "GMAIL_BANCHE_EXTRA", [])]):
        return True, "banca"
    # domini che IMITANO una banca o Amazon (es. intesasanpaolo.com.truffa.xyz): truffe, nello spam
    radici = [d.split(".")[0] for d in BANCHE if len(d.split(".")[0]) >= 4] + ["amazon"]
    if any(r in dominio for r in radici) and not AMAZON.search(dominio):
        return False, "imita una banca o Amazon (possibile truffa)"
    if AMAZON.search(dominio):
        return (True, "ordine Amazon") if ORDINE_AMAZON.search(oggetto) else (False, "Amazon, non riguarda un ordine")
    if _dominio_in(dominio, CORRIERI) and not re.search(r"\b(offert|scont|promo|newsletter|novit)", oggetto, re.I):
        return True, "corriere: pacco"
    if PACCO.search(oggetto):
        return True, "riguarda un tuo pacco/ordine"
    if SICUREZZA.search(oggetto):
        return True, "codice o avviso di sicurezza"
    if scritto_a_mittente:
        return True, "persona a cui hai scritto"
    # segni di invio automatico o di massa
    if any(h.get(k) for k in INTESTAZIONI_MASSA):
        return False, "invio di massa"
    if h.get("precedence", "").lower() in ("bulk", "list", "junk"):
        return False, "invio di massa"
    if h.get("auto-submitted", "no").lower() not in ("no", ""):
        return False, "messaggio automatico"
    if any(c in etichette for c in CATEGORIE_AUTO):
        return False, "Gmail lo classifica come pubblicità/notifica"
    if MITTENTE_AUTOMATICO.search(locale):
        return False, "mittente automatico"
    return True, "sembra una persona"


def smista(massimo=200, prova=False):
    """Controlla la Posta in arrivo e sposta nello SPAM le email non da persone.
    prova=True: non sposta niente, dice solo cosa farebbe. Restituisce l'elenco dei messaggi spostati."""
    import gmail_reader

    if not os.path.exists(gmail_reader.FILE_TOKEN):
        return []
    srv = gmail_reader._servizio()
    with _blocco:
        s = _stato()
    valutati = set(s.get("valutati", []))
    salvi = set(s.get("salvi", []))
    ids, pagina = [], None
    while len(ids) < massimo:
        r = srv.users().messages().list(userId="me", labelIds=["INBOX"], maxResults=100, pageToken=pagina).execute()
        ids += [m["id"] for m in r.get("messages", []) if m["id"] not in valutati]
        pagina = r.get("nextPageToken")
        if not pagina:
            break
    ids = ids[:massimo]
    scritti, da_spostare, nuovi_valutati = {}, [], []
    for i in ids:
        try:
            d = srv.users().messages().get(userId="me", id=i, format="metadata", metadataHeaders=[
                "From", "Subject", "Date", "Precedence", "Auto-Submitted", *[x.title() for x in INTESTAZIONI_MASSA]]).execute()
        except Exception:
            continue
        h = {x["name"].lower(): x.get("value", "") for x in d.get("payload", {}).get("headers", [])}
        indirizzo = _indirizzo(h.get("from", ""))
        if indirizzo and indirizzo not in scritti:
            try:
                r = srv.users().messages().list(userId="me", q=f"to:{indirizzo} in:sent", maxResults=1).execute()
                scritti[indirizzo] = bool(r.get("messages"))
            except Exception:
                scritti[indirizzo] = True  # nel dubbio non tocco
        resta, motivo = classifica(h, d.get("labelIds", []), scritti.get(indirizzo, True), salvi)
        nuovi_valutati.append(i)
        if not resta:
            da_spostare.append({"id": i, "da": h.get("from", ""), "oggetto": h.get("subject", "(senza oggetto)"),
                                "motivo": motivo, "ora": time.time()})
    if not prova and da_spostare:
        gmail_reader.segna_spam([m["id"] for m in da_spostare])
    if not prova:
        with _blocco:
            s = _stato()
            s["valutati"] = s.get("valutati", []) + nuovi_valutati
            s["spostati"] = s.get("spostati", []) + da_spostare
            _salva(s)
    return da_spostare


def ultimi_spostati(n=15):
    return list(reversed(_stato().get("spostati", [])))[:n]


def non_spam(numero):
    """Riporta nella Posta in arrivo la mail n. 'numero' dell'elenco e protegge il mittente per sempre."""
    import gmail_reader

    elenco = ultimi_spostati(50)
    if not 1 <= numero <= len(elenco):
        return None
    m = elenco[numero - 1]
    gmail_reader._servizio().users().messages().modify(
        userId="me", id=m["id"], body={"addLabelIds": ["INBOX"], "removeLabelIds": ["SPAM"]}).execute()
    with _blocco:
        s = _stato()
        s["salvi"] = sorted(set(s.get("salvi", [])) | {_indirizzo(m["da"])})
        s["spostati"] = [x for x in s.get("spostati", []) if x["id"] != m["id"]]
        _salva(s)
    return m
