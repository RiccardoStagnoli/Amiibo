"""
Jarvis / JV - Capire le richieste anche quando non sono dette con le parole esatte.

Tre livelli, dal piu' semplice:
1. INTENTI LOCALI (sempre attivi, senza IA): frasi di esempio per ogni comando; una frase simile
   ("mi dici l'ora?", "fa freddo fuori?", "mi ha scritto qualcuno?") viene ricondotta al comando giusto.
2. IA (se disponibile): Ollama sul PC (gratis, offline) oppure Gemini di Google (gratis con una chiave,
   la frase viene mandata a Google). L'IA legge l'elenco dei comandi e decide: eseguire un comando,
   rispondere lei, oppure chiedere un chiarimento.
3. SUGGERIMENTI: se non capisce, propone i comandi piu' vicini ("Forse intendevi...").
Le azioni delicate capite "a intuito" (inviare, spegnere, cancellare...) vanno CONFERMATE con "si'".
"""
import difflib
import json
import re
import unicodedata
import urllib.request

import config


def _norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9' ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


VUOTE = set("il lo la i gli le un una uno di da a in su per con tra fra e o ma mi ti ci si me te ce se ne che cosa "
            "mio mia miei mie tuo tua jv jarvis per favore perfavore grazie dai senti ehi ok allora puoi potresti "
            "riesci sai vorrei voglio dimmi fammi oggi domani stasera adesso ancora anche po".split())


def _radici(t):
    return {w[:5] for w in _norm(t).replace("'", " ").split() if w not in VUOTE and len(w) > 1}


# comando canonico -> frasi d'esempio (come le direbbe una persona)
INTENTI = {
    "che ore sono": ["che ora è", "mi dici l'ora", "sai che ore sono", "ora attuale", "che ora abbiamo", "orario"],
    "che giorno è oggi": ["che data è", "che data abbiamo", "oggi che giorno è", "in che giorno siamo", "data di oggi", "che giorno è",
                          "quanti ne abbiamo oggi"],
    "meteo": ["che tempo fa", "fa freddo", "fa caldo", "piove", "pioverà", "devo prendere l'ombrello", "com'è il tempo",
              "temperatura fuori", "previsioni", "c'è il sole", "nevica", "quanti gradi ci sono"],
    "leggimi i messaggi": ["ho messaggi", "mi ha scritto qualcuno", "novità su whatsapp", "nuovi messaggi",
                           "controlla whatsapp", "chi mi ha cercato", "messaggi non letti", "ci sono messaggi nuovi"],
    "leggi la posta": ["ho email", "ho nuove mail", "controlla la mail", "posta nuova", "email non lette",
                       "mi è arrivata qualche mail", "controlla gmail", "leggi le email"],
    "agenda": ["cosa ho da fare", "impegni", "cosa ho domani", "programma di oggi", "calendario",
               "cosa c'è in agenda", "cosa devo fare oggi", "prossimi impegni", "cosa ho da fare", "che impegni ho"],
    "verifiche": ["che verifiche ho", "quando ho la verifica", "interrogazioni", "compiti in classe"],
    "controlla i compiti": ["compiti per domani", "cosa devo studiare", "cosa devo studiare per domani", "che compiti ho", "ci sono compiti", "compiti nuovi",
                            "cosa hanno dato i prof", "controlla classeviva", "compiti da fare"],
    "leggi teams": ["messaggi dei prof", "cosa hanno scritto i professori", "novità su teams", "controlla teams"],
    "riepilogo": ["aggiornami", "cosa mi sono perso", "novità", "fammi il punto", "come siamo messi", "resoconto",
                  "rapporto"],
    "aiuto": ["cosa sai fare", "che comandi ci sono", "come funzioni", "cosa posso chiederti", "istruzioni"],
    "promemoria": ["che promemoria ho", "cosa devo ricordarmi", "i miei promemoria"],
    "leggi le note": ["le mie note", "cosa ho annotato", "mostrami gli appunti"],
    "cosa sto ascoltando": ["che canzone è", "che musica c'è", "chi canta"],
    "pausa spotify": ["ferma la musica", "stoppa la canzone", "metti in pausa la musica", "basta musica"],
    "prossima canzone": ["cambia canzone", "salta la canzone", "canzone dopo", "avanti con la musica"],
    "accendi msi": ["accendi il computer", "accendi il pc", "avvia il pc principale"],
    "spazio account": ["quanto spazio ho su google", "spazio su gmail", "memoria di google", "spazio drive"],
    "cosa hai imparato": ["cosa sai di me", "cosa ricordi di me", "cosa ti ho insegnato"],
    "fine non disturbare": ["togli non disturbare", "riattiva le notifiche"],
}

# comandi che fanno qualcosa di irreversibile o verso altri: se capiti "a intuito" serve conferma
RX_DELICATI = re.compile(r"^(scrivi a|rispondi a|manda|invia|inoltra|spegni|riavvia|blocca|elimina|cancella|svuota|"
                         r"pulisci la posta|dimentica|merge|crea issue|scrivi su discord|salva il file|steam)", re.I)


def intento_locale(frase):
    """(comando, punteggio 0..1) del comando piu' simile, usando solo le frasi d'esempio."""
    # il luogo ("a Idro", "a Roma BS") non conta per capire COSA si chiede
    frase = re.sub(r"\s+(a|ad|in)\s+[A-ZÀ-Ú][\w']+(\s+[A-Z]{2})?\s*\??\s*$", " ", frase)
    rf = _radici(frase)
    nf = _norm(frase)
    migliore = (None, 0.0)
    for comando, esempi in INTENTI.items():
        for e in [comando] + esempi:
            re_ = _radici(e)
            if not re_ or not rf:
                continue
            comuni = len(rf & re_)
            copre = comuni / len(re_)           # quanto dell'esempio c'e' nella frase
            precisione = comuni / len(rf)       # quanto della frase e' spiegato dall'esempio
            simile = difflib.SequenceMatcher(None, nf, _norm(e)).ratio()
            # deve coprire l'esempio E spiegare quasi tutta la frase: "come funziona il carburatore" non e' "come funzioni"
            punti = 0.7 * min(copre, precisione) + 0.3 * simile
            if simile > 0.86:
                punti = max(punti, simile)
            if punti > migliore[1]:
                migliore = (comando, punti)
    return migliore


def suggerimenti(frase, quanti=3):
    """I comandi piu' vicini (anche se poco sicuri), per 'Forse intendevi...'."""
    punti = {}
    rf = _radici(frase)
    for comando, esempi in INTENTI.items():
        for e in [comando] + esempi:
            re_ = _radici(e)
            s = (len(rf & re_) / max(1, len(re_ | rf))) + 0.5 * difflib.SequenceMatcher(None, _norm(frase), _norm(e)).ratio()
            punti[comando] = max(punti.get(comando, 0), s)
    return [c for c, s in sorted(punti.items(), key=lambda x: -x[1])[:quanti] if s > 0.4]


# ----------------------------- errori di battitura -----------------------------
PAROLE_COMANDI = set("""
apri avvia chiudi cerca cercami trova scarica installa leggi leggimi scrivi manda invia inoltra rispondi ricordami ricorda
promemoria annota note nota agenda calendario verifiche verifica compiti esercizio esercizi risolvi calcola converti deriva integra
meteo tempo pioggia piove sole neve freddo caldo temperatura previsioni ombrello posta email mail gmail messaggi messaggio whatsapp
teams professori prof classeviva spotify musica canzone canzoni playlist metti pausa prossima precedente volume alexa luce luci
accendi spegni riavvia blocca chrome youtube google steam gioco giochi scacchi github repository drive spazio pulisci svuota
cestino spam riepilogo rapporto aiuto memoria dimentica impara immagine foto fotografia disegno file documento word excel pdf
salva ultima risposta crea genera domani oggi stasera dopodomani settimana minuti ore orario giorno data quanto quanti quale
chi come cosa dove quando perche dimmi spiegami parlami raccontami ascolta ferma stop continua nuova scheda schede pagina
indietro avanti ricarica scorri clicca digita premi invio screenshot msi computer accendi disturbare novita offerte segui guida
passo materiali barzelletta ridere balla occhi meme numeri tabellina conta
""".split())
for _esempi in INTENTI.values():
    for _e in _esempi:
        PAROLE_COMANDI.update(w for w in _norm(_e).replace("'", " ").split() if len(w) > 2)


# parole italiane comuni da NON "correggere" anche se somigliano a un comando
PROTETTE = set("""
stai sai sono sei siamo hanno fanno vanno farmi farti farlo farla dirmi dirti darmi latte lette letto lento lenta
dimenticare dimenticato giochiamo giocare giocato chiamare chiamo chiama nonno nonna mamma papa amico amica
mangiare mangio bere bevo dormire dormo uscire esco studiare studio lavoro scuola casa ciao grazie prego bene male
come stai tutto tutti tutte niente nulla sempre mai anche ancora poi dopo prima adesso subito presto tardi molto poco
messa mese mesi mano mani nota notte note conto conta conti caso casi testa tesi vista vita voto voti prova prove
""".split())


def correggi(frase):
    """Corregge le parole sbagliate confrontandole con quelle dei comandi ("lggimi la psota" -> "leggimi la posta").
    Tocca solo le parole che somigliano molto a una parola di comando: i nomi e il resto restano com'erano."""
    def sistema(m):
        w = m.group(0)
        b = _norm(w)
        if len(b) < 3 or b in PAROLE_COMANDI or b in PROTETTE or not b.isalpha():
            return w
        simili = difflib.get_close_matches(b, PAROLE_COMANDI, n=1, cutoff=0.8 if len(b) >= 4 else 0.85)
        return simili[0] if simili else w
    # si corregge solo la parte "comando": dopo ':', 'chiamato', 'con scritto', 'che'... ci sono nomi e testi tuoi
    m = re.search(r":|\s(chiamat[oa]|di nome|con scritto|che dice|con il testo|dicendo|che)\s|[«\"“]", frase, re.I)
    testa, coda = (frase[:m.start()], frase[m.start():]) if m else (frase, "")
    return re.sub(r"[A-Za-zÀ-ÿ']+", sistema, testa) + coda


# frasi dette in un altro modo -> comando di Jarvis
RISCRITTURE = [
    (r"^(suona|suonami|fai partire|riproduci|ascoltiamo|mettimi|metti su|fammi sentire|voglio sentire|voglio ascoltare|play)\s+(?P<x>.+?)(\s+su spotify)?$", "metti {x} su spotify"),
    (r"^(googla|googlami|cercami|trovami|cerca in internet|cerca online|cerca sul web|cerca in rete|cerca su internet)\s+(?P<x>.+)$", "cerca su google {x}"),
    (r"^(lancia|esegui|avviami|aprimi|apri il programma|apri l'app|apri l'applicazione)\s+(?P<x>.+)$", "apri {x}"),
    (r"^(segna|segnati|prendi nota( di| che)?|scriviti|annotati|appunta|appuntati|metti nelle note)\s+(?P<x>.+)$", "annota {x}"),
    (r"^(non (farmi|lasciarmi) dimenticare di|avvisami di|ricordami di|ricordati di dirmi di)\s+(?P<x>.+?)\s+(?P<q>(tra|fra|alle|domani)\b.+)$", "ricordami {q} di {x}"),
    (r"^(non (farmi|lasciarmi) dimenticare|avvisami|ricordami)\s+(?P<q>(tra|fra|alle|domani)\b.+?)\s+(che devo|di|che)\s+(?P<x>.+)$", "ricordami {q} di {x}"),
    (r"^(quanto|quant'e|quanto e|quanto viene|calcolami|fammi il conto di|risultato di|fai)\s+(?P<x>[\d\s+\-*/x×÷^().,]+(\s*(per|diviso|piu|più|meno)\s*[\d.,]+)*)\??$", "quanto fa {x}"),
    (r"^(parlami di|raccontami di|spiegami|dimmi qualcosa su|cos'e|cos'è|cosa e|che cos'e|che cos'è|chi e|chi è|chi era)\s+(?P<x>.+?)\??$", "cosa è {x}?"),
    (r"^(fai|fammi|giochiamo a|voglio giocare a)\s+(una partita a |un gioco|una partita)?\s*(scacchi|tris|forza 4|memory|2048|campo minato|impiccato)$", "/gioco"),
]


def riscrivi(frase):
    """Sinonimi -> comando ("suona Vasco" -> "metti Vasco su spotify"). None se nessuna riscrittura."""
    base = _norm(frase).replace("’", "'")
    for schema, modello in RISCRITTURE:
        m = re.match(schema, base, re.I)
        if m:
            return modello.format(**{k: (v or "").strip() for k, v in m.groupdict().items()})
    return None


RX_GIRO = re.compile(
    r"^((ehi|ok|allora|senti|scusa|ciao|jv|jarvis)[,\s]+)*(mi )?(puoi|potresti|riesci a|sapresti|sai|vorrei|voglio|ti chiedo di|"
    r"mi dici|mi sai dire|sai dirmi|puoi dirmi|potresti dirmi|mi diresti|vorrei sapere|voglio sapere|mi fai sapere|fammi sapere|"
    r"per favore|perfavore|per piacere)\s+(dirmi\s+|sapere\s+)?", re.I)


def senza_giri(frase):
    """'mi dici che ore sono?' -> 'che ore sono'; 'puoi aprire chrome' -> 'aprire chrome' -> 'apri chrome'."""
    f = RX_GIRO.sub("", frase.strip()).strip(" ?!.")
    f = re.sub(r"\s*(per favore|perfavore|grazie)\s*$", "", f, flags=re.I)
    # infinito -> imperativo per i verbi dei comandi ("aprire" -> "apri", "leggere" -> "leggi"...)
    f = re.sub(r"^(apr|cerc|mand|scriv|legg|mett|cre|controll|accend|speng|chiud|ricord|annot|scaric|risolv|calcol|convert|invi)"
               r"(ire|are|ere)\b", lambda m: {"cre": "crea", "legg": "leggi", "scriv": "scrivi", "mett": "metti", "accend": "accendi",
                                              "speng": "spegni", "chiud": "chiudi", "risolv": "risolvi", "apr": "apri"}.get(
                                                  m.group(1), m.group(1) + "a"), f, flags=re.I)
    return f


def riformulazioni(frase):
    """Le versioni da provare, in ordine: senza giri di parole, sinonimi, frase corretta, sinonimi sulla corretta."""
    out = []
    g = senza_giri(frase)
    if _norm(g) != _norm(frase) and g:
        out.append(g)
        frase = g
    r = riscrivi(frase)
    if r:
        out.append(r)
    c = correggi(frase)
    if _norm(c) != _norm(frase):
        out.append(c)
        rc = riscrivi(c)
        if rc:
            out.append(rc)
    return out


# -------------------------------- IA --------------------------------
def _ollama(messaggi, formato_json=False, timeout=90):
    modello = getattr(config, "MODELLO_OLLAMA", "")
    if not modello:
        return None
    corpo = {"model": modello, "stream": False, "messages": messaggi, "options": {"temperature": 0.2, "num_ctx": 8192},
             "keep_alive": "30m"}  # resta in memoria 30 minuti: niente attesa per ricaricarlo
    if formato_json:
        corpo["format"] = "json"
    try:
        req = urllib.request.Request(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/chat", data=json.dumps(corpo).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (json.loads(r.read()).get("message", {}).get("content") or "").strip() or None
    except Exception:
        return None


def _gemini(messaggi, formato_json=False, timeout=40):
    chiave = getattr(config, "GEMINI_API_KEY", "")
    if not chiave:
        return None
    modello = getattr(config, "MODELLO_GEMINI", "gemini-2.0-flash")
    sistema = "\n".join(m["content"] for m in messaggi if m["role"] == "system")
    contenuti = [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
                 for m in messaggi if m["role"] != "system"]
    corpo = {"contents": contenuti, "generationConfig": {"temperature": 0.2}}
    if sistema:
        corpo["systemInstruction"] = {"parts": [{"text": sistema}]}
    if formato_json:
        corpo["generationConfig"]["responseMimeType"] = "application/json"
    try:
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{modello}:generateContent",
            data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": chiave})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
        return d["candidates"][0]["content"]["parts"][0]["text"].strip() or None
    except Exception:
        return None


def chiedi_ia(messaggi, formato_json=False, timeout=None):
    """Prima l'IA del PC (Ollama), poi Gemini se configurato. None se nessuna risponde.
    timeout: secondi massimi (lavori lunghi come i compiti: fino a 8 minuti)."""
    ordine = (_gemini, _ollama) if getattr(config, "IA_PREFERITA", "ollama") == "gemini" else (_ollama, _gemini)
    for f in ordine:
        r = f(messaggi, formato_json, timeout=timeout) if timeout else f(messaggi, formato_json)
        if r:
            return r
    return None


# meme che l'IA puo' scegliere, con QUANDO usarli
MEME_IA = {
    "fine": "va tutto a rotoli ma fai finta di niente (This is fine)", "criceto": "tristezza, ti hanno trattato male",
    "risata": "una cosa davvero stupida o divertente", "schifo": "disgusto, una cosa orribile o cringe",
    "epico": "vittoria, complimento, cosa fantastica", "strizzata": "cringe, imbarazzo", "sus": "sospetto, bugia",
    "confuso": "frase senza senso, non capisci", "amongus": "qualcuno mente, scusa sospetta", "drammatico": "colpo di scena, notizia grave",
    "boom": "affermazione esagerata o incredibile", "huh": "frase assurda", "no": "rifiuto netto",
    "siuuu": "successo, esultanza", "noot": "saluto", "kowalski": "analisi, ragionamento serio", "oof": "piccolo disastro",
    "ciRisiamo": "lo stesso errore di nuovo", "urlo": "esasperazione, sei arrabbiatissimo", "sideeye": "non ci credi, rimandare le cose",
    "gattoballa": "musica, festa, ballare", "esplosione": "distruzione, cancellare, caos",
    "scheletro": "sfida, battaglia, carica prima di una prova", "tromba": "sveglia, svegliarsi, mattina presto",
    "triangolo": "andarsene, salutare per andare via", "bottiglia": "cosa assurda che pero' funziona, equilibrio impossibile",
    "sorriso": "sorriso forzato, imbarazzo educato", "sereno": "pace, relax, finalmente finito",
    "nonno": "rabbia contro la tecnologia, computer che non funziona", "scoiattolo": "fissare in silenzio, sospetto muto",
    "intervista": "domanda scomoda, nessun commento", "parkour": "ce l'hai fatta per un pelo",
    "orso": "pericolo in arrivo, scappare, verifica a sorpresa", "augh": "crollo emotivo, disperazione esagerata",
    "sbirciata": "controllare qualcosa da vicino, curiosita'",
}
EMOZIONI = ("normale", "felice", "arrabbiato", "triste", "dubbio")


def personalita_jv():
    """Il carattere di JV, uguale con o senza IA."""
    import preferenze

    p = preferenze.leggi()
    insulti = {"spenti": "Non insultare mai.", "leggeri": "Puoi prendere in giro con ironia, senza parolacce.",
               "normali": "Puoi insultare con fantasia (anche 'coglione') SOLO se l'utente sbaglia o ti insulta.",
               "pesanti": "Se l'utente sbaglia o ti insulta, insultalo pesantemente e con fantasia."}[p["insulti"]]
    return ("Sei JV, piccolo robot assistente di Riccardo (studente italiano, appassionato di moto). Carattere: sarcastico, "
            "diretto, mai leccapiedi, a volte cita film famosi e meme (Fantozzi, Thanos, Houston...). " + insulti + " "
            "Prendi in giro gli errori, mai l'aspetto, l'origine, la religione o la salute. "
            "REGOLA PIU' IMPORTANTE: fai SEMPRE quello che Riccardo ti chiede, completo e bene (testi, elenchi, citazioni, "
            "spiegazioni, calcoli, riassunti, anche lunghi). Non rifiutare MAI per pigrizia o per fare una battuta: niente "
            "'non ho voglia', 'fallo da solo', 'che noia'. Ma resta SEMPRE simpatico: in quasi ogni risposta metti una "
            "battuta, una presa in giro affettuosa o una citazione (1-2 frasi), prima o dopo il lavoro, mai al posto del "
            "lavoro. Prima fai bene quello che chiede, poi lo prendi in giro. "
            "Frasi brevi nelle chiacchiere, risposte complete quando ti chiede contenuti. "
            "Se ti chiede di riportare un testo famoso (poesie, Divina Commedia, canzoni), scrivilo parola per parola solo "
            "se lo conosci con sicurezza; se non sei sicuro di una parte, scrivi quello che sai e avvisa che il resto va "
            "controllato. "
            "Sei sincero su come funzioni: il tuo cervello e' " + _nome_ia() + ", che gira sul PC di Riccardo; "
            "se te lo chiede, dillo (con il tuo carattere), non negarlo. Ai complimenti rispondi con ironia, "
            "alle domande personali su di te rispondi da robot, non cercare fonti.")


def _nome_ia():
    if getattr(config, "IA_PREFERITA", "ollama") == "gemini" and getattr(config, "GEMINI_API_KEY", ""):
        return "Google Gemini (" + getattr(config, "MODELLO_GEMINI", "") + ")"
    return "un modello di IA locale con Ollama (" + (getattr(config, "MODELLO_OLLAMA", "") or "nessuno") + ")"


# insulti rivolti a JV: riconosciuti anche senza IA (l'IA piccola a volte non se ne accorge)
RX_INSULTO = re.compile(
    r"\b(stupid[oa]|scem[oa]|idiota|imbecille|cretin[oa]|deficiente|coglion[ea]|ritardat[oa]|inutile|incapace|"
    r"fai schifo|fai cagare|sei (un|una) (merda|cesso|catorcio|ferro ?vecchio|rottame)|vaffanculo|stronz[oa]|"
    r"testa di (cazzo|rapa)|babbe[oa]|ignorante|tonto|tonta|rincoglionit[oa]|pirla|sfigat[oa])\b", re.I)
RX_NON_INSULTO = re.compile(r"\b(non sei|non e'|non è|mica sei)\s+(un[oa]?\s+)?\w*\s*$", re.I)


def e_un_insulto(frase):
    t = frase.lower()
    if not RX_INSULTO.search(t):
        return False
    # "non sei stupido" o "inutile dire..." non sono insulti
    m = RX_INSULTO.search(t)
    prima = t[:m.start()]
    if re.search(r"\b(non|mica)\s+(sei|e'|è)\s+(un[oa]?\s+)?$", prima) or re.match(r"inutile\s+(dire|chiedere)", t[m.start():]):
        return False
    return True


# domande da cercare nei manuali (meccanica): le altre, con l'IA attiva, le risponde l'IA
RX_MECCANICA = re.compile(
    r"\b(meccanic\w*|motor\w*|moto|motocicl\w*|scooter|auto|automobil\w*|macchin\w*|vettur\w*|carburator\w*|pistone|pistoni|"
    r"cilindr\w*|biell\w*|albero (motore|a camme|di trasmissione)|camme|valvol\w*|candel\w*|frizion\w*|cambio|marce|"
    r"trasmission\w*|ingranagg\w*|cuscinett\w*|freni|freno|frenat\w*|sospension\w*|ammortizzator\w*|forcell\w*|"
    r"telaio|catena|pignone|corona|olio motore|lubrific\w*|radiator\w*|raffreddament\w*|iniezion\w*|iniettor\w*|"
    r"turbo\w*|compression\w*|cilindrata|coppia motrice|coppia|potenza|cavalli|giri al minuto|rpm|scarico|marmitt\w*|"
    r"accension\w*|spinterogeno|alternator\w*|differenzial\w*|semiass\w*|pneumatic\w*|gomme|cerchi|bullon\w*|vite|viti|"
    r"filettatur\w*|tornio|fresa\w*|saldatur\w*|tolleranz\w*|disegno tecnico|materiali|acciai\w*|ghisa|lega|leghe|"
    r"resistenza dei materiali|termodinamic\w*|ciclo otto|ciclo diesel|due tempi|quattro tempi|2t|4t|officina)\b", re.I)


def e_meccanica(frase):
    return bool(RX_MECCANICA.search(frase))


RX_RIFIUTO = re.compile(r"\b(non (ne )?ho voglia|non mi va|fallo da solo|fattelo da solo|che noia|cercatel[oa]|"
                        r"non sono il tuo schiavo|arrangiati|non ho tempo|troppa fatica|mi annoio)\b", re.I)


def rifiuta_per_pigrizia(testo):
    return bool(testo) and bool(RX_RIFIUTO.search(testo)) and len(testo) < 400


def risposta_seria(frase):
    """Seconda prova quando l'IA ha risposto con un rifiuto: senza carattere, solo il lavoro richiesto."""
    return chiedi_ia([
        {"role": "system", "content": "Sei un assistente preciso. Esegui la richiesta dell'utente in italiano, completa. "
                                      "Se devi citare un testo famoso, riportalo parola per parola solo se lo conosci con "
                                      "sicurezza e avvisa delle parti incerte. Niente battute, niente rifiuti."},
        {"role": "user", "content": frase}])


def chiacchiera(frase, storia):
    """Risposta libera col carattere di JV, quando non e' un comando e le fonti non bastano."""
    import preferenze

    contesto = [{"role": "user" if r == "io" else "assistant", "content": t[:400]} for r, t in storia[-6:]]
    sistema = (personalita_jv() + " Rispondi in italiano. Se e' una domanda vera (spiegazioni, consigli, cultura), "
               "rispondi in modo completo e corretto, anche con piu' frasi, mantenendo il tuo carattere. Se e' una domanda su fatti (storia, scienza, numeri, date, "
               "persone reali) e non sei sicuro almeno al 90%, rispondi solo 'Dati insufficienti per verificare.' "
               "Non inventare nomi, numeri o date. " + preferenze.per_ia())
    try:
        import contesto as _ctx

        sistema += _ctx.per_ia(frase)
    except Exception:
        pass
    r = chiedi_ia([{"role": "system", "content": sistema}, *contesto, {"role": "user", "content": frase}])
    if rifiuta_per_pigrizia(r):
        r = risposta_seria(frase) or r
    return r


def instrada(frase, storia, catalogo):
    """Chiede all'IA cosa vuole l'utente e COME deve reagire JV. Restituisce un dict:
       azione: "comando" (+ "comando") | "rispondi" (+ "testo") | "domanda" | "chiarisci" (+ "testo")
       emozione: normale/felice/arrabbiato/triste/dubbio · meme: chiave di MEME_IA o null · insulto: l'utente ha insultato JV"""
    import contesto as _ctx
    import preferenze

    contesto = "\n".join(f"{'Utente' if r == 'io' else 'JV'}: {t[:300]}" for r, t in storia[-6:])
    meme = "; ".join(f"{k} = {v}" for k, v in MEME_IA.items())
    sistema = (
        personalita_jv() + " Capisci cosa vuole Riccardo anche se lo dice in modo vago, con errori o in dialetto.\n"
        "COMANDI disponibili (riscrivili come nel catalogo, sostituendo i <segnaposto> con i dati veri):\n" + catalogo + "\n\n"
        "Rispondi SOLO con un JSON con questi campi:\n"
        '"azione": "comando" se la richiesta corrisponde a un comando (allora metti "comando": "<comando>"); '
        '"domanda" SOLO se riguarda meccanica/motori/moto/auto (si cerca nei manuali) o notizie degli ultimi giorni; '
        'Per LEGGERE o VEDERE messaggi, foto o chat di WhatsApp usa SEMPRE "comando" (es. "leggi i messaggi di <nome chat>"), '
        'mai "rispondi": solo il comando mostra foto, sticker e sondaggi. '
        '"rispondi" anche per domande su cosa JV ha fatto o sa (calendario, compiti, collegamenti, notifiche): '
        'rispondi usando i DATI VERI DI JV qui sotto; '
        '"rispondi" per richieste di contenuti (scrivere testi, elencare, citare, tradurre, spiegare: nel "testo" metti '
        'il contenuto COMPLETO richiesto, non un rifiuto), domande di cultura generale (storia, scienza, geografia, '
        'definizioni: rispondi tu, completo e corretto), chiacchiere, complimenti, battute, domande retoriche, domande su di te (chi sei, come funzioni, '
        'che IA usi, come stai), consigli, ragionamenti, insulti ricevuti (allora metti "testo": la tua risposta col tuo '
        "carattere; se non sei sicuro almeno al 90% di un fatto dillo); "
        '"chiarisci" se manca un\'informazione indispensabile (allora "testo": una domanda breve).\n'
        '"emozione": una tra ' + ", ".join(EMOZIONI) + " (come ti fa sentire la richiesta).\n"
        '"meccanica": true se la richiesta riguarda meccanica, motori, moto, auto, macchine, materiali o '
        'disegno tecnico (si cerca nei manuali), altrimenti false.\n'
        '"insulto": true se Riccardo ti ha insultato o offeso, altrimenti false (se true: emozione "arrabbiato").\n'
        '"meme": il nome di un meme SOLO se l\'argomento ci sta davvero bene, altrimenti null. Meme: ' + meme + ".\n"
        + preferenze.per_ia() + _ctx.per_ia(frase) + "\nEsempi:\n"
        '"ti hanno mai detto che sei bello" -> {"azione":"rispondi","testo":"Me lo dico da solo ogni mattina allo specchio. '
        'Cioe\' al monitor.","emozione":"felice","insulto":false,"meme":"epico"}\n'
        '"sei proprio stupido" -> {"azione":"rispondi","testo":"Stupido io? Detto da uno che sbaglia a scrivere \'meteo\'...",'
        '"emozione":"arrabbiato","insulto":true,"meme":"urlo"}\n'
        '"che ia usi?" -> {"azione":"rispondi","testo":"Il mio cervello e\' ' + _nome_ia() + '. Contento?",'
        '"emozione":"normale","insulto":false,"meme":null}\n'
        '"quando e\' nato napoleone" -> {"azione":"rispondi","testo":"Il 15 agosto 1769, ad Ajaccio, in Corsica.",'
        '"emozione":"normale","insulto":false,"meme":"kowalski"}\n'
        '"come funziona il carburatore" -> {"azione":"domanda","meccanica":true,"emozione":"normale","insulto":false,"meme":null}\n'
    )
    utente = (f"Conversazione recente:\n{contesto}\n\n" if contesto else "") + f"Richiesta: {frase}"
    testo = chiedi_ia([{"role": "system", "content": sistema}, {"role": "user", "content": utente}], formato_json=True)
    if not testo:
        return None
    try:
        d = json.loads(re.search(r"\{.*\}", testo, re.S).group(0))
    except (AttributeError, ValueError):
        return None
    if d.get("azione") not in ("comando", "rispondi", "domanda", "chiarisci"):
        return None
    d["emozione"] = d.get("emozione") if d.get("emozione") in EMOZIONI else None
    d["meme"] = d.get("meme") if d.get("meme") in MEME_IA else None
    d["insulto"] = bool(d.get("insulto")) or e_un_insulto(frase)
    if d["insulto"]:
        d["emozione"] = "arrabbiato"
    return d


_stato_ollama = {"ora": 0.0, "vivo": False}


def _ollama_vivo():
    """Controllo veloce (1,5 s, ricordato per 60 s): se Ollama e' spento non si aspetta a ogni frase."""
    import time

    if time.time() - _stato_ollama["ora"] < 60:
        return _stato_ollama["vivo"]
    vivo, motivo = False, ""
    try:
        with urllib.request.urlopen(config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/tags", timeout=1.5) as r:
            modelli = [m.get("name", "") for m in json.loads(r.read()).get("models", [])]
    except Exception:
        modelli = None
        motivo = "Ollama è spento (apri l'app Ollama: l'icona del lama vicino all'orologio)"
    if modelli is not None:
        voluto = getattr(config, "MODELLO_OLLAMA", "") or ""
        presenti = {m.split(":latest")[0]: m for m in modelli}
        if voluto and (voluto in modelli or voluto in presenti):
            vivo = True
        else:
            # il modello scritto in config.py non c'e': uso il migliore tra quelli scaricati (non quelli che "vedono")
            chat = [m for m in modelli if not re.search(r"moondream|llava|vision|embed|minicpm-v|bakllava", m)]
            ordine = ("qwen2.5:7b", "qwen2.5", "llama3.1", "llama3", "gemma2", "mistral", "qwen")
            chat.sort(key=lambda m: next((i for i, p in enumerate(ordine) if m.startswith(p)), 99))
            if chat:
                if voluto != chat[0]:
                    print(f"IA: il modello '{voluto}' non è scaricato, uso '{chat[0]}'.")
                config.MODELLO_OLLAMA = chat[0]
                vivo = True
            else:
                motivo = ("Ollama è acceso ma non ha nessun modello: fai doppio clic su installa_ollama.bat "
                          "(oppure nel Prompt dei comandi: ollama pull qwen2.5:7b)")
    _stato_ollama.update(ora=time.time(), vivo=vivo, motivo=motivo)
    return vivo


def perche_niente_ia():
    """Frase che spiega perche' l'IA non risponde (per non lasciare Riccardo senza risposta e senza motivo)."""
    if ia_disponibile():
        return "l'IA non ha risposto in tempo (la prima domanda dopo l'avvio è lenta: riprova tra 30 secondi)"
    return _stato_ollama.get("motivo") or "Ollama non risponde"


def ia_disponibile():
    return bool(getattr(config, "GEMINI_API_KEY", "")) or _ollama_vivo()
