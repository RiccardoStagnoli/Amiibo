"""
Jarvis - Esperto di meccanica basato SOLO sui manuali nella cartella "manuali".

Come funziona:
1. All'avvio legge tutti i file .txt nella cartella "manuali".
2. Divide il testo in brani e, per ogni domanda, trova i brani piu' pertinenti
   (ricerca BM25, tutta in locale, nessun costo).
3. Se sul computer e' attivo Ollama (intelligenza artificiale locale e gratuita),
   Jarvis scrive una risposta usando ESCLUSIVAMENTE quei brani.
   Se Ollama non c'e', Jarvis mostra i brani del manuale cosi' come sono.

Per aggiungere altri manuali basta copiare altri file .txt (UTF-8) in "manuali".
"""

import glob
import json
import math
import os
import re
import unicodedata
import urllib.error
import urllib.request
from collections import Counter

import config

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_MANUALI = os.path.join(CARTELLA, "manuali")
# Documenti caricati dall'utente dal pannello (sezione Memoria), convertiti in .txt
CARTELLA_DOCUMENTI = os.path.join(CARTELLA, "dati", "documenti")
NOME_MEMORIA = "memoria"

PAROLE_VUOTE = set("""
a ad al allo alla ai agli alle all anche come con col coi da dal dallo dalla dai dagli dalle
dall di del dello della dei degli delle dell e ed è il lo la i gli le l un uno una un o od
in nel nello nella nei negli nelle nell su sul sullo sulla sui sugli sulle sull per tra fra
che chi cui non piu più ma se si sia sono era erano essere ha hanno ho hai questo questa
questi queste quello quella quelli quelle cosa cos come quale quali quando dove perche
perché mi ti ci vi ne me te lui lei noi voi loro suo sua suoi sue mio mia tuo tua molto
poi gia già ancora cosi così tanto ogni qualche qual funziona funzionano serve servono
""".split())

# Termini moderni -> termini usati nel manuale del 1907 (solo equivalenze di nome).
SINONIMI = {
    "frizione": ["innesto"],
    "innesto": ["frizione"],
    "batteria": ["accumulatori"],
    "telaio": ["chassis"],
    "chassis": ["telaio"],
}

# Parole tipiche delle domande, che non devono per forza comparire nella risposta.
PAROLE_DOMANDA = set("""
come cosa serve sai sapere ricordi ricorda dimmi dici spiega spiegami descrivi parlami
quanto quanta quanti quante qual quale quali chi dove quando perche perché funziona funzionano
""".split())

RX_TITOLO = re.compile(r"^[A-ZÀÈÉÌÒÙ][A-ZÀÈÉÌÒÙ .,'’—\-]{5,}$")
RX_SOTTOTITOLO = re.compile(r"^[A-ZÀ-Ù][^—\d]{2,60}\.$")


def _normalizza(parola):
    parola = unicodedata.normalize("NFKD", parola.lower())
    return "".join(c for c in parola if not unicodedata.combining(c))


def _radice(parola):
    # Radice approssimata: le prime 6 lettere (carburatore/carburazione -> "carbur").
    return parola[:6]


def _parole(testo, con_sinonimi=False):
    risultato = []
    for p in re.findall(r"[a-zA-ZÀ-ÿ]+", testo):
        p = _normalizza(p)
        if len(p) < 3 or p in PAROLE_VUOTE:
            continue
        risultato.append(_radice(p))
        if con_sinonimi:
            for s in SINONIMI.get(p, []):
                risultato.append(_radice(s))
    return risultato


CARTELLA_TESTI_MANUALI = os.path.join(CARTELLA, "dati", "manuali_testo")  # PDF/Word dei manuali gia' convertiti


def _converti_manuali():
    """I PDF, Word (.docx) e .md messi in 'manuali' vengono convertiti in testo una volta sola
    (e di nuovo solo se il file cambia). Restituisce i percorsi dei testi pronti."""
    import memoria

    os.makedirs(CARTELLA_TESTI_MANUALI, exist_ok=True)
    pronti = []
    for p in sorted(glob.glob(os.path.join(CARTELLA_MANUALI, "*"))):
        est = os.path.splitext(p)[1].lower()
        if est not in (".pdf", ".docx", ".md") or os.path.basename(p).startswith("_"):
            continue
        uscita = os.path.join(CARTELLA_TESTI_MANUALI, os.path.splitext(os.path.basename(p))[0] + ".txt")
        if not os.path.exists(uscita) or os.path.getmtime(uscita) < os.path.getmtime(p):
            try:
                testo = memoria._testo_pdf(p) if est == ".pdf" else memoria._testo_docx(p) if est == ".docx" else \
                    open(p, encoding="utf-8", errors="replace").read()
            except Exception as e:  # PDF rovinato o protetto: lo salto e lo segnalo
                print(f"Manuale non leggibile: {os.path.basename(p)} ({e})")
                continue
            if len(testo.strip()) < 50:
                print(f"Manuale senza testo leggibile (solo immagini?): {os.path.basename(p)}")
                continue
            with open(uscita, "w", encoding="utf-8") as f:
                f.write(testo)
        pronti.append(uscita)
    return pronti


def firma_cartella_manuali():
    """Cambia quando aggiungi, togli o modifichi un file nella cartella manuali."""
    try:
        return tuple(sorted((n, os.path.getmtime(os.path.join(CARTELLA_MANUALI, n))) for n in os.listdir(CARTELLA_MANUALI)))
    except OSError:
        return ()


def _carica_brani(percorsi=None, lunghezza_massima=1100):
    brani = []
    if percorsi is None:
        percorsi = sorted(glob.glob(os.path.join(CARTELLA_MANUALI, "*.txt"))) + _converti_manuali()
        percorsi += sorted(glob.glob(os.path.join(CARTELLA_DOCUMENTI, "*.txt")))
    for percorso in percorsi:
        nome_manuale = os.path.splitext(os.path.basename(percorso))[0]
        with open(percorso, encoding="utf-8", errors="replace") as f:
            righe = f.read().replace("\r\n", "\n").split("\n")

        sezione = "Introduzione"
        paragrafo, correnti = [], []
        in_illustrazione = False

        def chiudi_brano():
            if correnti:
                brani.append({
                    "manuale": nome_manuale,
                    "sezione": sezione,
                    "testo": "\n\n".join(correnti),
                })
                correnti.clear()

        def chiudi_paragrafo():
            if paragrafo:
                nonlocal sezione
                testo = " ".join(r.strip() for r in paragrafo).strip()
                una_riga = len(paragrafo) == 1
                paragrafo.clear()
                if not testo:
                    return
                # Sottotitolo: riga isolata e breve, es. "Raffreddamento." o "Innesto."
                if una_riga and RX_SOTTOTITOLO.match(testo) and len(testo.split()) <= 4:
                    chiudi_brano()
                    sezione = testo.rstrip(".")
                    return
                if sum(len(c) for c in correnti) + len(testo) > lunghezza_massima:
                    chiudi_brano()
                correnti.append(testo)

        for riga in righe:
            pulita = riga.strip()
            # Le didascalie "[Illustrazione: ...]" (anche su piu' righe) vengono saltate.
            if pulita.startswith("[Illustrazione"):
                in_illustrazione = True
            if in_illustrazione:
                if pulita.endswith("]"):
                    in_illustrazione = False
                continue
            if not pulita:
                chiudi_paragrafo()
                continue
            if re.fullmatch(r"PAGINA \d+", pulita):  # segnaposto dei PDF caricati
                chiudi_paragrafo()
                chiudi_brano()
                sezione = pulita.capitalize()
                continue
            if RX_TITOLO.match(pulita) and not re.search(r"[a-z]", pulita):
                chiudi_paragrafo()
                chiudi_brano()
                sezione = pulita.capitalize()
                continue
            paragrafo.append(riga)
        chiudi_paragrafo()
        chiudi_brano()
    return brani


# ---------------- Argomenti: i brani di tutti i manuali vengono divisi per argomento ----------------
# Una parola chiave conta per un argomento; ogni brano prende gli argomenti di cui parla di piu'.
ARGOMENTI = {
    "motore": "motore motori pistone pistoni cilindro cilindri biella biellismo albero manovella camme valvola valvole "
              "testata basamento cilindrata compressione scoppio combustione due tempi quattro tempi fasi distribuzione "
              "punterie bilancieri segmenti fascia elastica volano",
    "alimentazione": "carburatore carburazione carburante benzina gasolio miscela getto getti spillo vaschetta galleggiante "
                     "iniezione iniettore pompa serbatoio aspirazione filtro aria farfalla starter diffusore polverizzatore",
    "accensione ed elettrico": "accensione candela candele magnete spinterogeno bobina scintilla elettrico elettrica "
                               "batteria accumulatori dinamo alternatore corrente tensione impianto fusibile cavo cavi "
                               "puntine anticipo ruttore circuito",
    "trasmissione": "frizione innesto cambio marce marcia ingranaggio ingranaggi ruota dentata catena pignone corona "
                    "trasmissione differenziale albero cardanico giunto semiasse rapporto rapporti riduttore cinghia",
    "freni": "freno freni frenata frenante ganascia ganasce tamburo disco pastiglie pinza leva pedale",
    "telaio e sospensioni": "telaio chassis sospensione sospensioni molla molle ammortizzatore ammortizzatori forcella "
                            "sterzo sterzata assale ponte balestra balestre forcellone",
    "ruote e pneumatici": "ruota ruote pneumatico pneumatici gomma gomme cerchio cerchi camera aria raggi mozzo pressione "
                          "battistrada",
    "lubrificazione e raffreddamento": "olio lubrificazione lubrificante grasso raffreddamento radiatore acqua ventilatore "
                                       "pompa acqua temperatura surriscaldamento coppa",
    "scarico": "scarico marmitta silenziatore gas combusti collettore catalizzatore",
    "materiali": "acciaio acciai ghisa ferro alluminio lega leghe rame ottone bronzo materiale materiali durezza "
                 "resistenza trazione tempra trattamento termico",
    "lavorazioni": "tornio fresa fresatura tornitura saldatura trapano foratura filettatura filetto vite viti bullone "
                   "bulloni dado rondella tolleranza tolleranze lima officina attrezzi chiave",
    "disegno tecnico": "disegno quota quote proiezione proiezioni sezione scala tolleranze rugosita assonometria",
    "fisica e termodinamica": "termodinamica calore lavoro energia potenza coppia rendimento attrito forza velocita "
                              "accelerazione pressione ciclo otto diesel giri",
    "guida e manutenzione": "guida guidare avviamento avviare manutenzione guasto guasti pulizia regolazione registrazione "
                            "controllo smontaggio montaggio rimessa",
}
_RADICI_ARGOMENTO = {a: {_radice(_normalizza(p)) for p in parole.split() if len(p) >= 3}
                     for a, parole in ARGOMENTI.items()}


def argomenti_di(conteggi, minimo=2):
    """Argomenti di un testo dato il conteggio delle sue radici: al massimo 3, i piu' presenti."""
    punti = []
    for a, radici in _RADICI_ARGOMENTO.items():
        n = sum(conteggi.get(r, 0) for r in radici)
        if n >= minimo:
            punti.append((n, a))
    punti.sort(reverse=True)
    return [a for _, a in punti[:3]]


FILE_INDICE = os.path.join(CARTELLA, "dati", "indice_manuali.json")


def _firma_testi(percorsi):
    firma = []
    for p in percorsi:
        try:
            firma.append([os.path.basename(p), round(os.path.getmtime(p), 2), os.path.getsize(p)])
        except OSError:
            pass
    return firma


def _brani_con_cache():
    """I manuali vengono letti e suddivisi UNA volta sola: poi l'indice e' salvato su disco
    e all'avvio si ricarica in un attimo (si rifa' solo se aggiungi/cambi un manuale)."""
    percorsi = sorted(glob.glob(os.path.join(CARTELLA_MANUALI, "*.txt"))) + _converti_manuali()
    percorsi += sorted(glob.glob(os.path.join(CARTELLA_DOCUMENTI, "*.txt")))
    firma = _firma_testi(percorsi)
    try:
        with open(FILE_INDICE, encoding="utf-8") as f:
            salvato = json.load(f)
        if salvato.get("versione") == 1 and salvato.get("firma") == firma:
            return salvato["brani"]
    except (OSError, ValueError):
        pass
    brani = _carica_brani(percorsi)
    for b in brani:
        conteggi = Counter(_parole(b["sezione"] + " " + b["testo"]))
        b["argomenti"] = argomenti_di(conteggi)
    try:
        os.makedirs(os.path.dirname(FILE_INDICE), exist_ok=True)
        with open(FILE_INDICE, "w", encoding="utf-8") as f:
            json.dump({"versione": 1, "firma": firma, "brani": brani}, f, ensure_ascii=False)
    except OSError:
        pass
    return brani


class EspertoMeccanica:
    """Motore di ricerca su: manuali, documenti caricati dall'utente e fatti insegnati (memoria)."""

    def __init__(self):
        self.ricarica()

    def ricarica(self):
        """Rilegge manuali, documenti e fatti: da chiamare dopo ogni cosa nuova imparata."""
        import memoria

        self._firma = firma_cartella_manuali()
        self._controllata = __import__("time").time()
        brani = [dict(b) for b in _brani_con_cache()]
        for f in memoria.fatti():
            brani.append({"manuale": NOME_MEMORIA, "sezione": "Fatto insegnato", "testo": f["testo"], "id": f["id"],
                          "argomenti": []})
        if not brani:
            raise FileNotFoundError("Nessun manuale trovato nella cartella:\n  " + CARTELLA_MANUALI)
        self.brani = brani
        # indice inverso: per ogni parola, solo i brani che la contengono (la ricerca non scorre tutto)
        self._indice = {}
        self._lunghezze = []
        self._per_argomento = {}
        self._per_fonte = {}
        for i, b in enumerate(brani):
            conteggi = Counter(_parole(b["sezione"] + " " + b["testo"]))
            self._lunghezze.append(sum(conteggi.values()) or 1)
            for t, tf in conteggi.items():
                self._indice.setdefault(t, []).append((i, tf))
            for a in b.get("argomenti", []):
                self._per_argomento.setdefault(a, set()).add(i)
            self._per_fonte.setdefault(b["manuale"], set()).add(i)
        self._lunghezza_media = sum(self._lunghezze) / len(self._lunghezze)
        n = len(brani)
        self._idf = {t: math.log(1 + (n - len(post) + 0.5) / (len(post) + 0.5)) for t, post in self._indice.items()}

    def argomenti_domanda(self, domanda):
        return argomenti_di(Counter(_parole(domanda, con_sinonimi=True)), minimo=1)

    def argomenti_manuali(self):
        """Per ogni manuale: gli argomenti di cui parla (quanti brani per argomento)."""
        out = {}
        for b in self.brani:
            if b["manuale"] == NOME_MEMORIA:
                continue
            c = out.setdefault(b["manuale"], Counter())
            c.update(b.get("argomenti", []))
        return {m: [a for a, _ in c.most_common(6)] for m, c in out.items()}

    def _aggiorna_se_serve(self):
        """Ogni 30 s controlla la cartella manuali: se hai aggiunto un PDF lo impara da solo."""
        import time

        if time.time() - getattr(self, "_controllata", 0) < 30:
            return
        self._controllata = time.time()
        if firma_cartella_manuali() != getattr(self, "_firma", None):
            self.ricarica()

    def manuali_caricati(self):
        return sorted({b["manuale"] for b in self.brani})

    def cerca(self, domanda, quanti=4, solo=None):
        """Ricerca BM25 sull'indice inverso. Prima riconosce l'argomento della domanda (motore, freni...)
        e cerca solo nei brani di quell'argomento; se li' non trova niente, cerca ovunque.
        solo: nome di una fonte (es. "memoria") per cercare solo li'."""
        self._aggiorna_se_serve()
        termini = set(_parole(domanda, con_sinonimi=True))
        ammessi = self._per_fonte.get(solo, set()) if solo else None
        argomenti = self.argomenti_domanda(domanda)
        if argomenti and not solo:
            reparto = set().union(*(self._per_argomento.get(a, set()) for a in argomenti))
            reparto |= self._per_fonte.get(NOME_MEMORIA, set())
            trovati = self._bm25(termini, reparto, quanti) if reparto else []
            if trovati:
                return trovati
        return self._bm25(termini, ammessi, quanti)

    def _bm25(self, termini, ammessi, quanti):
        k1, b = 1.5, 0.75
        punteggi = {}
        for t in termini:
            idf = self._idf.get(t)
            if idf is None:
                continue
            for i, tf in self._indice[t]:
                if ammessi is not None and i not in ammessi:
                    continue
                punteggi[i] = punteggi.get(i, 0.0) + idf * tf * (k1 + 1) / (
                    tf + k1 * (1 - b + b * self._lunghezze[i] / self._lunghezza_media))
        migliori = sorted(punteggi.items(), key=lambda x: -x[1])[:quanti]
        return [dict(self.brani[i], punteggio=round(s, 2)) for i, s in migliori]

    def copertura(self, domanda, brani):
        """Quota (0..1) dei termini della domanda presenti nei brani trovati."""
        gruppi = []
        for p in re.findall(r"[a-zA-ZÀ-ÿ]+", domanda):
            n = _normalizza(p)
            if len(n) < 3 or n in PAROLE_VUOTE or n in PAROLE_DOMANDA:
                continue
            gruppi.append({_radice(n)} | {_radice(s) for s in SINONIMI.get(n, [])})
        if not gruppi:
            return 0.0
        presenti = set()
        for b in brani:
            presenti.update(_parole(b["sezione"] + " " + b["testo"]))
        return sum(1 for g in gruppi if g & presenti) / len(gruppi)

    def rispondi(self, domanda, solo=None):
        """
        Restituisce (testo_risposta, brani_usati).
        La risposta si basa solo su manuali, documenti e fatti insegnati e viene
        data solo se almeno il 90% dei termini della domanda vi compare.
        """
        significative = [p for p in re.findall(r"[a-zA-ZÀ-ÿ]+", domanda)
                         if len(_normalizza(p)) >= 3 and _normalizza(p) not in PAROLE_VUOTE and _normalizza(p) not in PAROLE_DOMANDA]
        if len(significative) < 2 and solo != NOME_MEMORIA and not self.argomenti_domanda(domanda):  # "dove sei?": troppo poco per cercare nei manuali
            return ("Dati insufficienti per verificare: domanda troppo corta per cercarla nelle mie fonti.", [])
        brani = self.cerca(domanda, quanti=config.BRANI_PER_RISPOSTA, solo=solo)
        if not brani:
            return ("Dati insufficienti per verificare: non ho informazioni su questo argomento.", [])
        soglia = getattr(config, "SOGLIA_CERTEZZA", 0.90)
        cop = self.copertura(domanda, brani)
        if cop < soglia:
            return (f"Dati insufficienti per verificare: le mie fonti coprono solo il {round(cop * 100)}% "
                    "dei termini della domanda. Non rispondo.", [])

        # Se la risposta sta tutta nei fatti che mi hai insegnato, li riporto cosi' come sono.
        fatti = [b for b in brani if b["manuale"] == NOME_MEMORIA]
        if fatti and self.copertura(domanda, fatti) >= soglia:
            return ("Dalla memoria: " + " ".join(f["testo"] for f in fatti[:3]), fatti[:3])

        risposta_ai = _chiedi_a_ollama(domanda, brani)
        if risposta_ai:
            return (risposta_ai, brani)

        testo = [
            "(Ollama non attivo o modello '" + config.MODELLO_OLLAMA + "' non scaricato: "
            "ecco i passaggi piu' pertinenti delle mie fonti)\n"
        ]
        for n, br in enumerate(brani, 1):
            testo.append(f"[{n}] Sezione: {br['sezione']}\n{br['testo']}\n")
        return ("\n".join(testo), brani)


def _chiedi_a_ollama(domanda, brani):
    estratti = "\n\n".join(
        f"[{n}] (Fonte: {b['manuale']}, sezione: {b['sezione']})\n{b['testo']}" for n, b in enumerate(brani, 1)
    )
    istruzioni = (
        "Sei Jarvis, assistente personale. Rispondi in italiano, in modo serio, preciso e conciso: "
        "niente complimenti, niente giri di parole, niente frasi di cortesia. "
        "Usa ESCLUSIVAMENTE le informazioni contenute negli ESTRATTI forniti (manuali, documenti dell'utente, fatti insegnati). "
        "Non aggiungere conoscenze esterne. Se gli estratti non contengono la risposta, "
        "rispondi esattamente: 'Dati insufficienti per verificare.' "
        "Indica tra parentesi quadre il numero dell'estratto usato, ad esempio [1]. "
        "Se usi il manuale 'la_vettura_automobile_1907', ricorda che e' del 1907."
    )
    try:
        import preferenze

        istruzioni += " " + preferenze.per_ia()
    except Exception:
        pass
    corpo = {
        "model": config.MODELLO_OLLAMA,
        "stream": False,
        "options": {"temperature": 0.1},
        "keep_alive": "30m",  # il modello resta in memoria: le domande dopo la prima partono subito
        "messages": [
            {"role": "system", "content": istruzioni},
            {"role": "user", "content": f"ESTRATTI:\n{estratti}\n\nDOMANDA: {domanda}"},
        ],
    }
    richiesta = urllib.request.Request(
        config.INDIRIZZO_OLLAMA.rstrip("/") + "/api/chat",
        data=json.dumps(corpo).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(richiesta, timeout=300) as r:
            dati = json.loads(r.read().decode("utf-8"))
        return (dati.get("message", {}).get("content") or "").strip() or None
    except (urllib.error.URLError, OSError, ValueError):
        return None
