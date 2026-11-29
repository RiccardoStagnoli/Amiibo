"""
Jarvis / JV - Insulti composti (solo quando sbagli TU).

Ogni insulto e' costruito al momento combinando:
- la SITUAZIONE (comando vuoto, incompleto, formato sbagliato, nome inesistente, password...);
- la tua RICHIESTA (citata, se corta);
- lo STATO D'ANIMO attuale di JV (felice, assonnato, gia' irritato...);
- QUANTE VOLTE hai sbagliato negli ultimi 30 minuti (piu' sbagli, piu' si incattivisce).
Ricorda gli ultimi pezzi usati per non ripetersi. Facoltativo: con INSULTI_CON_IA = True
li inventa anche l'IA locale (Ollama), con le stesse informazioni.

Limiti voluti: prende in giro quello che hai fatto, mai chi sei (niente insulti su
origine, aspetto, religione, malattie...).
"""
import json
import random
import re
import threading
import time
import urllib.request
from collections import deque

import config

FINESTRA_SECONDI = 30 * 60
_errori = deque(maxlen=50)  # momenti degli ultimi errori dell'utente
_usati = deque(maxlen=40)  # pezzi usati di recente (per non ripetersi)
_contesto = threading.local()
_blocco = threading.Lock()

# ------------------------------- pezzi -------------------------------
# (nome, genere grammaticale) per accordare gli aggettivi
NOMI = [("coglione", "m"), ("genio", "m"), ("fenomeno", "m"), ("testa di rapa", "f"), ("pirla", "m"),
        ("zuccone", "m"), ("somaro", "m"), ("babbeo", "m"), ("scienziato", "m"), ("campione", "m"),
        ("capra", "f"), ("cervellone", "m"), ("professore", "m"), ("luminare", "m"), ("talento", "m"),
        ("mente eccelsa", "f"), ("volpe", "f")]
# (maschile, femminile)
AGGETTIVI = [("certificato", "certificata"), ("patentato", "patentata"), ("a tempo pieno",) * 2,
             ("con lode",) * 2, ("di prima categoria",) * 2, ("doc",) * 2, ("in edizione limitata",) * 2,
             ("da competizione",) * 2, ("laureato in distrazione", "laureata in distrazione"),
             ("senza aggiornamenti",) * 2, ("a batteria scarica",) * 2]
APERTURE = {
    1: ["Ehm.", "Ah, ecco.", "Aspetta.", "Mh.", "Ok, no."],
    2: ["Ma sei serio?", "Di nuovo?", "Ancora?", "Ma dai.", "Ti prego."],
    3: ["Basta.", "Incredibile.", "No, dico, ma ci sei?", "Ma che fai?", "Sto perdendo la pazienza."],
    4: ["Ti spiezzo in due.", "Io mi arrendo.", "Ok, ufficialmente sei un caso di studio.", "Fermati. Respira. Pensa.", "Ma perché?"],
}
PARAGONI_GENERICI = [
    "Un tostapane avrebbe fatto di meglio.",
    "Ho visto calcolatrici scariche ragionare di più.",
    "Persino un criceto in pausa pranzo ci sarebbe arrivato.",
    "Neanche un Nokia 3310 avrebbe sbagliato così.",
    "Il mio processore sta piangendo.",
    "Il tuo cervello ha il wifi spento.",
    "Ho più neuroni io in una resistenza da dieci ohm.",
    "Una lavatrice in centrifuga ha le idee più chiare.",
    "Il tuo ultimo neurone si sente solo.",
    "Mi hai fatto surriscaldare un circuito per niente.",
    # citazioni di film famosi, adattate
    "Houston, abbiamo un problema. E il problema sei tu.",
    "Nemmeno Fantozzi sarebbe riuscito a sbagliare così.",
    "Se fossi Thanos ti cancellerei con uno schiocco di dita.",
    "Sei come il Titanic: affondi da solo, e senza iceberg.",
    "Forrest Gump diceva che la vita è una scatola di cioccolatini. La tua è piena di errori.",
    "Nemmeno con la Forza riusciresti a dare un comando giusto.",
]
PARAGONI = {
    "vuoto": ["Mi hai chiamato per dirmi il nulla. Poetico, ma inutile.",
              "Silenzio totale. Come nella tua testa, immagino.",
              "Hai parlato al vento: almeno lui ti ascolta.",
              "Comando vuoto, come le tue intenzioni."],
    "incompleto": ["Mi dispiace, temo di non poterlo fare. Anche perché non hai detto cosa.", "Mi dai gli ordini a rate?",
                   "Metà frase. L'altra metà è rimasta nel tuo cervello, se c'è.",
                   "Frase interrotta, come i tuoi pensieri.",
                   "Io leggo i comandi, non il pensiero. Per fortuna, visto il pensiero."],
    "formato": ["Il tempo non funziona come pensi tu.",
                "Gli orologi esistono da secoli: aggiornati.",
                "Hai inventato un formato nuovo. Nessuno lo usa. Indovina perché."],
    "inesistente": ["Stai cercando cose che esistono solo nella tua testa.",
                    "Inventi pure i nomi, adesso?",
                    "Ho cercato ovunque. Non esiste. Come la tua memoria."],
    "password": ["Tu non puoi passare!", "La password è tua e non la sai: notevole.",
                 "Neanche la tua password ricordi.",
                 "Se sei un ladro, sei pure scarso."],
    "media": ["Una foto senza descrizione è un ricordo buttato.",
              "Due parole. Ti ho chiesto solo due parole."],
}
CONTEGGIO = {
    2: ["Seconda volta.", "Di nuovo tu.", "Bis. Nessuno l'aveva chiesto."],
    3: ["Terza volta in {tempo}.", "Tre errori. Ancora uno e ti regalo un cappello da asino.",
        "Tre su tre. Costante, almeno."],
    4: ["{n} errori in {tempo}: record personale.", "Sto tenendo il conto: {n}. Brutto numero.",
        "{n} volte. A questo ritmo ti serve un manuale per usare il manuale.",
        "{n} errori. Sto valutando di cambiare utente."],
}
UMORI = {
    "felice": ["Ero pure di buon umore.", "Rovini sempre i momenti belli.", "Stavo sorridendo. Stavo."],
    "sonno": ["Mi hai svegliato per questo?", "Dormivo meglio prima.", "Svegliarmi per questo è crudele."],
    "arrabbiato": ["Ero già nervoso, grazie per l'aiuto.", "Ho gli occhi rossi per colpa tua.",
                   "La mia pazienza è in riserva."],
    "triste": ["Già ero giù, ora pure questo.", "Mi stai deprimendo i circuiti."],
}
CITAZIONI = {
    "incompleto": ["«{r}». E poi? Il resto lo indovino io?", "«{r}» e basta? Coraggioso."],
    "vuoto": [],
    "generico": ["Hai scritto «{r}». Rileggilo con calma.", "«{r}». Ci hai pensato almeno un secondo?"],
}


# ------------------------------- logica -------------------------------
def imposta_contesto(richiesta="", umore="", irritazione=0):
    """Chiamata dal server prima di eseguire un comando (vale solo per quella richiesta)."""
    _contesto.richiesta = (richiesta or "").strip()
    _contesto.umore = (umore or "").strip().lower()
    try:
        _contesto.irritazione = max(0, min(5, int(irritazione)))
    except (TypeError, ValueError):
        _contesto.irritazione = 0


def situazione(spiegazione):
    s = spiegazione.lower()
    if "password" in s:
        return "password"
    if re.search(r"non hai detto niente|vuot|non hai scelto", s):
        return "vuoto"
    if re.search(r"foto|video|descrizione", s):
        return "media"
    if re.search(r"non valid|orario|durata|formato", s):
        return "formato"
    if re.search(r"nessun[ao]? .*(chiama|trovat|contenga)|non ho nessun|inesistent|non esiste", s):
        return "inesistente"
    if re.search(r"manca|incomplet|\?", s):
        return "incompleto"
    return "generico"


def _scegli(opzioni):
    """Sceglie un pezzo non usato di recente."""
    liberi = [o for o in opzioni if o not in _usati] or list(opzioni)
    o = random.choice(liberi)
    _usati.append(o)
    return o


def _registra_errore():
    adesso = time.time()
    with _blocco:
        _errori.append(adesso)
        recenti = [t for t in _errori if adesso - t <= FINESTRA_SECONDI]
    minuti = max(1, round((adesso - recenti[0]) / 60)) if len(recenti) > 1 else 0
    return len(recenti), minuti


def _livello(n, irritazione):
    base = 1 if n <= 1 else 2 if n <= 3 else 3 if n <= 5 else 4
    return min(4, base + (1 if irritazione >= 2 else 0))


def _vocativo(livello):
    nome, genere = _scegli(NOMI)
    if livello >= 2 and random.random() < 0.6:
        agg = _scegli(AGGETTIVI)
        return f"{nome} {agg[0] if genere == 'm' else agg[1]}"
    return nome


def _combina(spiegazione, n, minuti, umore, richiesta, irritazione):
    sit = situazione(spiegazione)
    liv = _livello(n, irritazione)
    pezzi = []
    if liv >= 2 or random.random() < 0.5:
        pezzi.append(_scegli(APERTURE[liv]))
    # insulto diretto: "Coglione certificato." / "Senti, genio."
    voc = _vocativo(liv)
    pezzi.append(random.choice([f"{voc[0].upper()}{voc[1:]}.", f"Senti, {voc}.", f"Complimenti, {voc}.",
                                f"Bravo, {voc}.", f"Ascolta, {voc}."]))
    if n >= 2:
        chiave = 4 if n >= 4 else n
        tempo = "meno di un minuto" if minuti <= 1 else f"{minuti} minuti"
        pezzi.append(_scegli(CONTEGGIO[chiave]).format(n=n, tempo=tempo))
    if umore in UMORI and (liv >= 2 or random.random() < 0.5):
        pezzi.append(_scegli(UMORI[umore]))
    # paragone: prima quelli della situazione, poi i generici; citazione della richiesta se corta
    citazioni = CITAZIONI.get(sit, CITAZIONI["generico"])
    if richiesta and len(richiesta) <= 40 and citazioni and random.random() < 0.45:
        pezzi.append(_scegli(citazioni).format(r=richiesta))
    elif liv >= 2 or random.random() < 0.6:
        pezzi.append(_scegli(PARAGONI.get(sit, []) + PARAGONI_GENERICI))
    # lunghezza massima in base al livello: deve restare veloce da ascoltare
    massimo = {1: 2, 2: 3, 3: 4, 4: 4}[liv]
    if len(pezzi) > massimo:
        tieni = [pezzi[1]] + random.sample(pezzi[2:], massimo - 2) if massimo > 2 else [pezzi[1], pezzi[-1]]
        if liv >= 2:
            tieni = [pezzi[0]] + tieni[: massimo - 1]
        pezzi = [p for p in pezzi if p in tieni]
    return " ".join(pezzi)


def _con_ia(spiegazione, n, minuti, umore, richiesta):
    """Fa inventare l'insulto all'IA locale. None se non disponibile o risposta inadatta."""
    indirizzo = getattr(config, "INDIRIZZO_OLLAMA", "http://127.0.0.1:11434")
    modello = getattr(config, "MODELLO_OLLAMA", "")
    if not modello:
        return None
    richiesta_testo = (
        "Sei JV, un piccolo robot assistente sarcastico. L'utente ha sbagliato un comando. "
        "Scrivi UN insulto creativo in italiano, massimo 25 parole, volgarità leggera ammessa "
        "(es. 'coglione'), che prenda in giro l'errore, MAI l'aspetto, l'origine, la religione, "
        "il sesso o la salute. Niente virgolette, niente spiegazioni, solo l'insulto.\n"
        f"Errore: {spiegazione}\nRichiesta dell'utente: {richiesta or '(vuota)'}\n"
        f"Errori negli ultimi 30 minuti: {n}\nStato d'animo di JV: {umore or 'normale'}"
    )
    corpo = json.dumps({"model": modello, "prompt": richiesta_testo, "stream": False,
                        "options": {"temperature": 1.0, "num_predict": 60}}).encode()
    try:
        req = urllib.request.Request(indirizzo.rstrip("/") + "/api/generate", data=corpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=12) as r:
            testo = json.loads(r.read()).get("response", "")
    except Exception:
        return None
    testo = " ".join(testo.replace('"', "").replace("«", "").replace("»", "").split())
    if not testo or len(testo) > 220 or len(testo.split()) < 3:
        return None
    return testo


def componi(spiegazione):
    """Insulto + spiegazione secca dell'errore."""
    if not getattr(config, "INSULTI_ATTIVI", True):
        return spiegazione
    import preferenze

    livello_pref = preferenze.leggi()["insulti"]
    if livello_pref == "spenti":
        return spiegazione
    n, minuti = _registra_errore()
    umore = getattr(_contesto, "umore", "")
    umore = {"rosso": "arrabbiato", "dubbio": "", "pensa": "", "ascolto": "", "normale": ""}.get(umore, umore)
    richiesta = getattr(_contesto, "richiesta", "")
    irritazione = getattr(_contesto, "irritazione", 0)
    insulto = None
    if getattr(config, "INSULTI_CON_IA", False):
        insulto = _con_ia(spiegazione, n, minuti, umore, richiesta)
    if not insulto:
        if livello_pref == "leggeri":  # prese in giro gentili: niente parolacce, al massimo livello 1
            insulto = _combina(spiegazione, 1, minuti, "", "", 0)
            for parola in ("coglione", "pirla", "capra", "babbeo", "somaro"):
                insulto = insulto.replace(parola, "genio").replace(parola.capitalize(), "Genio")
        else:
            extra = 2 if livello_pref == "pesanti" else 0  # piu' cattivo da subito
            insulto = _combina(spiegazione, n + extra, minuti, umore, richiesta, irritazione + (2 if extra else 0))
    return f"{insulto} {spiegazione}".strip()


def errori_recenti():
    adesso = time.time()
    return sum(1 for t in _errori if adesso - t <= FINESTRA_SECONDI)
