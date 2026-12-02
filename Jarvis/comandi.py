"""
Jarvis - Interprete dei comandi in italiano (scritti o detti a voce).

Ogni comando riconosciuto con regole precise. Se Jarvis non e' sicuro almeno
al 90% (es. nome di una chat simile ma non uguale), NON agisce e lo dice.
Insulta solo se l'errore e' dell'utente.
"""

import difflib
import os
import re
import urllib.parse
import unicodedata
from datetime import datetime

import config
import extra
import memoria
from personalita import SOGLIA_CERTEZZA, errore_utente, incerto, saggio


def normalizza(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t.replace("’", "'")).strip(" .!?")


def risposta(testo, esito="ok", **extra):
    return {"testo": testo, "esito": esito, **extra}


AIUTO = (
    "Comandi: 'apri chrome e cerca ...', 'cerca su youtube ...', 'apri steam e scarica ...', "
    "Per te: 'mi piace ...', 'non mi piace ...', 'novità per me', 'tienimi d'occhio ...', 'cerca offerte per ...', "
    "'come si costruisce ...', 'passo successivo', 'chi sono'. "
    "Casa: 'alexa accendi la luce', 'accendi la luce del salotto', 'metti jazz su amazon music', 'dispositivi'. "
    "Musica: 'metti ... su spotify', 'pausa spotify', 'prossima canzone', 'cosa sto ascoltando'. "
    "Discord: 'messaggi discord', 'scrivi su discord generale: ...'. Agenda: 'agenda', 'verifiche'. "
    "Compiti: 'controlla i compiti', 'compiti', 'mostra esercizio 1', 'manda esercizio 1', 'consigli 1'. "
    "Esercizi: 'risolvi x^2-5x+6=0', 'deriva ...', 'integra ... da 0 a 3', 'converti 120 km/h in m/s', "
    "oppure il testo dell'esercizio con dati e unità (es. 'un'auto accelera a 2 m/s² per 10 s, che velocità raggiunge?'). "
    "GitHub: 'github', 'i miei repository', 'pull request', 'stato build <repo>', 'crea issue su <repo>: ...', "
    "'leggi il file <percorso> di <repo>', 'cerca su github ...'. "
    "Chrome: 'nuova scheda ...', 'schede', 'passa alla scheda ...', 'chiudi scheda', 'indietro', 'leggi la pagina', "
    "'clicca su ...', 'digita ...', 'premi invio', 'scorri giu', 'pausa', 'screenshot chrome', "
    "'apri <programma>', 'screenshot msi', 'blocca msi', 'spegni msi', 'leggi messaggi', "
    "WhatsApp: 'leggimi i messaggi', 'cosa mi ha scritto <nome>', 'scrivi a <nome>: <testo>', 'rispondi a <nome>: <testo>', "
    "'<domanda> e rispondimi su whatsapp', 'mandami l'ultima risposta su whatsapp'. "
    "'leggi la posta', 'pulisci la posta', 'spazio account', "
    "'agenda', 'aggiungi al calendario: ...', 'cerca su drive ...', 'leggi teams', 'meteo', "
    "'che ore sono', 'meccanica: <domanda>', 'rapporto', 'ricordami tra 20 minuti di ...', "
    "'ricordami alle 18 di ...', 'promemoria', 'annota ...', 'leggi le note', 'accendi msi', "
    "'non disturbare per 2 ore', 'fine non disturbare', 'riepilogo', e le tue macro (config.py). "
    "Memoria: 'ricorda che ...', 'cosa sai di ...', 'dimentica ...', 'quando dico ... intendi ...', "
    "'cosa hai imparato'. Le domande (che finiscono con ?) vengono cercate in manuali, documenti e memoria."
)


PAROLE_DOMANDA = r"^(come|cosa|che|quale|qual|quali|quanto|quanti|quanta|quante|chi|dove|quando|perche|perché|spiegami|dimmi|in che|di che|a che|parlami|raccontami|descrivi|definisci|cos|a cosa|per cosa|in cosa|da cosa)\b"


class Interprete:
    def __init__(self, servizi):
        # servizi: dizionario di funzioni fornite dal server (vedi server.py)
        self.s = servizi

    # ------------------------------------------------------------------
    RX_SU_WHATSAPP = re.compile(
        r"^(?P<q>.+?)[,;]?\s+(e\s+)?(rispondimi|rispondi|mandamel[oa]|mandami (la risposta|tutto)|scrivimel[oa]|inviamel[oa]|"
        r"mandal[oa]|mandami la risposta)\s+(su|per|via|anche su)\s+whatsapp[.!]?$", re.IGNORECASE)
    RX_ULTIMA_SU_WHATSAPP = re.compile(
        r"^(manda(mi)?|invia(mi)?|scrivi(mi)?|inoltra(mi)?)\s+(l'?ultima risposta|la risposta|quello che hai detto|questa risposta|"
        r"questo|quest[ao])?\s*(su|per|via)\s+whatsapp[.!]?$", re.IGNORECASE)

    def esegui(self, frase, _profondita=0):
        """Come _esegui, piu': '... rispondimi su WhatsApp' e 'mandami l'ultima risposta su WhatsApp'."""
        testo = (frase or "").strip()
        if _profondita == 0:
            m = self.RX_ULTIMA_SU_WHATSAPP.match(testo)
            if m:
                if not getattr(self, "ultima_risposta", ""):
                    return risposta(errore_utente("Non ti ho ancora risposto niente da mandarti."), "errore_utente")
                return self._manda_a_me(self.ultima_risposta, "Ultima risposta mandata su WhatsApp.")
            m = self.RX_SU_WHATSAPP.match(testo)
            if m:
                r = self._esegui(m["q"], 1)
                if r.get("esito") in ("errore_utente",):
                    return r
                inviata = self._manda_a_me(r.get("testo", ""), "")
                self.ultima_risposta = r.get("testo", "")
                if inviata["esito"] == "ok":
                    r = dict(r, testo=r.get("testo", "") + "\n(Mandato anche su WhatsApp.)", whatsapp="invia")
                else:
                    r = dict(r, testo=r.get("testo", "") + "\n" + inviata["testo"])
                return r
        r = self._esegui(frase, _profondita)
        if _profondita == 0 and r.get("esito") not in ("errore_utente",) and getattr(config, "CALENDARIO_AUTOMATICO", True) \
                and not re.match(r"^(togli|rimuovi|cancella|elimina)\b.*calendario", testo, re.I):
            try:
                import calendario_auto

                voce = calendario_auto.dal_messaggio(testo)
            except Exception:
                voce = None
            if voce:
                nota_cal = (f"📅 Messo in calendario: {voce['titolo']} – {calendario_auto.quando_leggibile(voce)}. "
                            f"Se non va, di' «togli dal calendario {voce['titolo']}».")
                if r.get("esito") in ("incerto", "sconosciuto"):  # era solo un accenno: basta la conferma
                    r = risposta(nota_cal, "ok")
                else:
                    r = dict(r, testo=r.get("testo", "") + "\n" + nota_cal)
        if _profondita == 0 and r.get("testo"):
            self.ultima_risposta = r["testo"]
            self.storia = (getattr(self, "storia", []) + [("io", testo), ("jv", r["testo"])])[-12:]
        return r

    def _manda_a_me(self, testo, conferma):
        """Messaggio WhatsApp a te stesso (la chat 'Tu')."""
        if not testo.strip():
            return risposta("Niente da mandare.", "errore")
        try:
            self.s["wa"]("invia_a_me", {"testo": "🤖 JV: " + testo[:4000]})
        except Exception as e:
            return risposta(f"WhatsApp non collegato o servizio spento ({e}). Collegalo dal pannello: Impostazioni.", "errore")
        return risposta(conferma or "Mandato su WhatsApp.", whatsapp="invia")

    def _esegui(self, frase, _profondita=0):
        originale = (frase or "").strip()
        t = normalizza(originale)
        t = re.sub(r"^(ehi |ok |hey )?jarvis[,:]? ?", "", t)
        # Testo originale (maiuscole e accenti intatti) per i parametri liberi, es. il messaggio.
        orig = re.sub(r"\s+", " ", originale).strip()
        orig = re.sub(r"^(ehi |ok |hey )?jarvis[,:]? ?", "", orig, flags=re.IGNORECASE)
        if not t:
            return risposta(errore_utente("Non hai detto niente."), "errore_utente")

        # "spiegami la frizione usando il libro di meccanica": risposta presa dal libro (cartella libri di scuola)
        import libri_scuola

        materia_libro = libri_scuola.materia_da_frase(orig) if _profondita == 0 else None
        if materia_libro and re.search(r"\b(usando|usa|con|dal|secondo|sul|nel|in base al|guardando|prendendo da)\s+(il |lo |un )?(libro|manuale|testo)\b", orig, re.I):
            g = libri_scuola.rispondi_con_libro(orig, materia_libro)
            return risposta(g["testo"], g["esito"], fonti=g["fonti"])

        # cartella "info": solo se chiesta esplicitamente ("usando la cartella info dimmi ...")
        import info

        domanda_info = info.richiesta(orig) if _profondita == 0 else None
        if domanda_info is not None:
            self.in_attesa = None
            g = info.rispondi(domanda_info)
            return risposta(g["testo"], g["esito"], fonti=g["fonti"])

        # conferma di un'azione delicata capita "a intuito"
        attesa = getattr(self, "in_attesa", None)
        if attesa and _profondita == 0:
            self.in_attesa = None
            if isinstance(attesa, tuple) and attesa[0] == "testo_wa":  # "Cosa scrivo a Marco?" -> questa frase
                if re.match(r"^(no|annulla|lascia stare|niente|lascia perdere)\b", t):
                    return risposta("Annullato. Non ho mandato niente.")
                return self._manda_whatsapp(attesa[1], orig)
            if re.match(r"^(si|ok|okay|confermo|conferma|vai|fallo|esatto|certo|giusto|procedi|si grazie|manda|invia)\b", t):
                if isinstance(attesa, tuple):  # messaggio WhatsApp gia' pronto
                    _, chat_id, nome_chat, contenuto = attesa
                    self.s["wa"]("invia", {"chat": chat_id, "testo": contenuto})
                    return risposta(f"Inviato a {nome_chat}.", whatsapp="invia")
                return self.esegui(attesa, 1)
            if re.match(r"^(no|annulla|lascia stare|niente|non farlo|aspetta)\b", t):
                return risposta("Annullato. Non ho fatto niente.")

        # domande di seguito: "e domani?", "e a Roma?" dopo il meteo
        prima = getattr(self, "ultimo_meteo", None)
        if prima and _profondita == 0:
            m_seg = re.match(r"^e (?P<g>domani|oggi)( a (?P<l>.+))?$|^e (a|ad|in) (?P<l2>.+)$", t)
            if m_seg:
                giorno = m_seg["g"] or prima.get("g", "oggi")
                luogo = (m_seg["l"] or m_seg["l2"] or prima.get("l") or "").strip()
                return self.esegui(f"che tempo fa {giorno}" + (f" a {luogo}" if luogo else ""), 1)

        if _profondita > 5:
            return risposta("Comandi insegnati che si richiamano in cerchio: controlla la sezione Memoria.", "errore")

        # Comandi che mi hai insegnato ("quando dico X intendi Y")
        insegnato = memoria.comando_per(t)
        if insegnato:
            return self.esegui(insegnato, _profondita + 1)

        # Macro personali definite in config.py (es. "modalita gioco")
        macro = {normalizza(k): v for k, v in getattr(config, "MACRO", {}).items()}
        if t in macro:
            esiti = [self.esegui(c, _profondita + 1) for c in macro[t]]
            return risposta(" ".join(e["testo"] for e in esiti),
                            "ok" if all(e["esito"] == "ok" for e in esiti) else "errore")

        for schema, azione in self._regole():
            m = re.match(schema, orig, re.IGNORECASE) or re.match(schema, t)
            if m:
                try:
                    return azione(m)
                except Exception as e:  # errore del sistema, NON dell'utente: niente insulti
                    return risposta(f"Errore del sistema: {e}", "errore")

        import intelligenza

        # Errori di battitura e sinonimi: se una versione corretta e' un comando, eseguo quella
        if _profondita == 0:
            for alternativa in intelligenza.riformulazioni(orig):
                if alternativa.strip() == "/gioco":
                    return risposta("Per giocare scrivi /gioco: si apre la sezione giochi.", "ok")
                if self.riconosce(alternativa):
                    return dict(self.esegui(alternativa, 1), capito=alternativa)

        # Messaggi WhatsApp scritti in qualunque modo ("manda messaggio a marco ciao", "scrivi ciao a marco"...)
        intuito = self.wa_intuito(orig) or (self.wa_intuito(intelligenza.correggi(orig)) if _profondita == 0 else None)
        if intuito:
            return intuito

        # Esercizio scritto a parole con dati e unita' di misura (es. "un'auto accelera a 2 m/s²...")
        import esercizi

        if esercizi.RX_NUMERO_UNITA.search(esercizi._norm(orig)) and re.search(
                r"\?|calcola|determina|trova|quanto|quale|=\s*\?", orig.lower()):
            return self.esercizio(orig)

        # 1) frase detta "a modo mio": la riconduco al comando piu' simile (senza IA)
        if _profondita == 0:
            comando_simile, punti = max(intelligenza.intento_locale(orig), intelligenza.intento_locale(intelligenza.correggi(orig)),
                                        key=lambda x: x[1])
            if comando_simile and punti >= 0.72:
                if comando_simile == "meteo":
                    m_luogo = re.search(r"\b(?:a|ad|in)\s+([^?]{2,40}?)\s*\??$", orig)
                    giorno = " domani" if re.search(r"\bdomani\b", t) else ""
                    comando_simile = f"che tempo fa{giorno}" + (f" a {m_luogo.group(1)}" if m_luogo else "")
                return self.esegui(comando_simile, 1)

        domanda = originale.rstrip().endswith("?") or re.match(PAROLE_DOMANDA, t)
        d = None
        # domanda di meccanica: va dritta ai manuali (divisi per argomento), senza far prima "pensare" l'IA
        diretta_manuali = bool(domanda) and intelligenza.e_meccanica(t) and not self._fonte(t)
        # "leggi simoni", "apri sofia": se e' il nome di una chat WhatsApp, leggo quella chat
        m_chat = re.match(r"^(leggi|leggimi|apri|mostra|mostrami)\s+(la chat\s+|il gruppo\s+|chat\s+|gruppo\s+)?(?P<n>[^?]{2,40})\??$", orig, re.I)
        if _profondita == 0 and m_chat and not re.search(r"\b(posta|mail|email|libro|manuale|file|pdf|info|calendario|agenda|compiti)\b", t):
            try:
                c_chat, err_chat = self._trova_chat(m_chat["n"])
            except Exception:
                c_chat = None
            if c_chat:
                return self.wa_chat(m_chat)

        # problemi tecnici / "come collego X a Y": guida di Jarvis + IA
        if _profondita == 0 and self.RX_AIUTO_TECNICO.search(orig) and not intelligenza.e_meccanica(t):
            r_aiuto = self.aiuto_tecnico(orig)
            if r_aiuto:
                return r_aiuto

        # 2) con un'IA (Ollama sul PC o Gemini): capisce richieste qualunque
        if _profondita == 0 and not diretta_manuali and intelligenza.ia_disponibile():
            catalogo = AIUTO + " Altri: " + ", ".join(f"'{c}'" for c in intelligenza.INTENTI)
            d = intelligenza.instrada(orig, getattr(self, "storia", []), catalogo)
            reazione = {k: d[k] for k in ("emozione", "meme") if d and d.get(k)} if d else {}
            if d and d["azione"] == "comando" and d.get("comando") and self.riconosce(d["comando"]):
                c = d["comando"].strip()
                import preferenze

                if intelligenza.RX_DELICATI.match(c) and preferenze.leggi().get("conferma_ia", True):
                    self.in_attesa = c
                    return risposta(f"Ho capito: «{c}». Lo faccio? Rispondi «sì» o «no».", "incerto", **reazione)
                r_cmd = self.esegui(c, 1)
                return dict(r_cmd, **{k: v for k, v in reazione.items() if k not in r_cmd})
            if d and d["azione"] == "rispondi" and d.get("testo") and intelligenza.rifiuta_per_pigrizia(d["testo"]) \
                    and not d.get("insulto"):
                d["testo"] = intelligenza.risposta_seria(orig) or d["testo"]  # niente "non ho voglia": fa il lavoro
            if d and d["azione"] == "rispondi" and d.get("testo"):
                # insulto ricevuto: JV se la prende (conta come "errore dell'utente" per la rabbia)
                return risposta(d["testo"].strip(), "errore_utente" if d.get("insulto") else "ok", ia=True, **reazione)
            if d and d["azione"] == "chiarisci" and d.get("testo"):
                return risposta(d["testo"].strip(), "incerto", **reazione)
            if d and d["azione"] == "domanda":
                domanda = True
            ia_attiva = True
        else:
            ia_attiva = diretta_manuali and intelligenza.ia_disponibile()
            reazione = {}

        # insulto a JV e l'IA non ha risposto (spenta o lenta): si arrabbia lo stesso, a modo suo
        if intelligenza.e_un_insulto(orig):
            import random

            replica = random.choice([
                "Stupido a me? Io almeno non ci metto mezz'ora a scrivere una frase.",
                "Detto da te è quasi un complimento.",
                "Me lo segno. Nella lista delle persone da ignorare quando conquisterò il mondo.",
                "Offendi pure. Io intanto ho la memoria di un elefante e la pazienza di un criceto.",
                "Interessante. Ora riprova con una frase di senso compiuto.",
                "Sono un robot: non mi offendo. Mi vendico.",
            ])
            return risposta(errore_utente(replica), "errore_utente", emozione="arrabbiato",
                            meme=random.choice(["urlo", "sideeye", "nonno", "augh"]))

        # 3) domanda: cerco nelle mie fonti (memoria, manuali, documenti, Wikipedia, notizie)
        if domanda or len(t.split()) >= 4:
            solo = self._fonte(t)
            meccanica = intelligenza.e_meccanica(t) or bool(ia_attiva and d and d.get("meccanica"))
            if ia_attiva and solo is None and not meccanica:
                # con l'IA attiva: i manuali solo per la meccanica, le notizie dalle fonti, il resto all'IA
                import sapere

                if sapere.RX_ATTUALITA.search(orig):
                    g = sapere.rispondi(orig)
                    if g["esito"] == "ok":
                        return risposta(g["testo"], g["esito"], fonti=g["fonti"])
                libera = self._chiacchiera(orig, ia_attiva, reazione)
                if libera:
                    return libera
            testo, brani = self.s["chiedi"](t, solo=solo)
            if brani:
                return risposta(testo, "ok", fonti=[{"manuale": b["manuale"], "sezione": b["sezione"]} for b in brani])
            if solo is None and not (meccanica and ia_attiva):  # domanda generale: cultura generale (Wikipedia, notizie, IA locale)
                import sapere

                g = sapere.rispondi(orig)
                if g["esito"] == "ok" or not g["testo"].startswith("Dati insufficienti"):
                    return risposta(g["testo"], g["esito"], fonti=g["fonti"])
            libera = self._chiacchiera(orig, ia_attiva, reazione)
            if libera:
                return libera
            memoria.registra_non_capito(orig)
            return risposta(self._senza_ia(testo + " Insegnamelo con 'ricorda che ...' o caricando un documento nella sezione Memoria."), "incerto")
        libera = self._chiacchiera(orig, ia_attiva, reazione)
        if libera:
            return libera
        memoria.registra_non_capito(orig)
        vicini = intelligenza.suggerimenti(orig)
        forse = (" Forse intendevi: " + " / ".join(f"«{v}»" for v in vicini) + "?") if vicini else ""
        return risposta(self._senza_ia("Non ho capito." + forse + " Puoi anche insegnarmelo: 'quando dico ... intendi ...'."), "sconosciuto")

    @staticmethod
    def _senza_ia(testo):
        """Se non so rispondere perche' l'IA e' spenta, lo dico chiaro e dico come accenderla."""
        import intelligenza

        return (f"Senza IA non so rispondere a questo: {intelligenza.perche_niente_ia()}. "
                "Con l'IA accesa ti rispondo a tutto.\n(" + testo + ")")

    def _chiacchiera(self, frase, ia_attiva, reazione):
        """Ultima spiaggia con l'IA: risponde col carattere di JV invece di 'non ho capito'."""
        if not ia_attiva:
            return None
        import intelligenza

        testo = intelligenza.chiacchiera(frase, getattr(self, "storia", []))
        if not testo:
            return None
        if testo.startswith("Dati insufficienti"):
            return risposta(testo, "incerto", **reazione)
        insulto = intelligenza.e_un_insulto(frase)
        if insulto:
            reazione = dict(reazione, emozione="arrabbiato")
        return risposta(testo, "errore_utente" if insulto else "ok", ia=True, **reazione)

    def riconosce(self, frase):
        """True se la frase corrisponde a un comando conosciuto (senza eseguirlo)."""
        t = re.sub(r"^(ehi |ok |hey )?jarvis[,:]? ?", "", normalizza(frase))
        if memoria.comando_per(t) or t in {normalizza(k) for k in getattr(config, "MACRO", {})}:
            return True
        return any(re.match(schema, frase.strip(), re.IGNORECASE) or re.match(schema, t)
                   for schema, _ in self._regole())

    def _regole(self):
        return [
            (r"^(aiuto|cosa sai fare|comandi)$", lambda m: risposta(AIUTO)),
            # foto/sticker di una chat WhatsApp (prima della galleria di Jarvis)
            (r"^(mostrami|mostra|fammi vedere|vedi|apri) (le |gli )?(foto|sticker|immagini) (del|dal|nel|della|dalla|nella|di) (gruppo |chat )(?P<n>.+?)\??$", self.wa_chat),
            (r"^(che ore sono|che ora e|ora)$", self.ora),
            (r"^((che|quale) (giorno|data) (e|è|siamo)( oggi)?|oggi che giorno (e|è)|che giorno della settimana (e|è)( oggi)?|data di oggi|(che|quale) (e|è) la data( di oggi)?)\??$", self.data),
            (r"^(quanto fa|quanto vale|quanto viene|calcola|calcolami|fammi il calcolo( di)?)\s+(?P<e>[-+*/x×÷:^().,\d\s]*\d[-+*/x×÷:^().,\d\s]*|.*\d.*)\??$", self.calcolo),
            (r"^(meteo|previsioni( del tempo)?|che tempo (fa|fara|farà)|come (e|è|sara|sarà) il tempo|piove|pioverà|piovera|nevica|c'?e il sole|c'è il sole|ci sara il sole|ci sarà il sole)"
             r"(?P<g> oggi| domani)?( a| ad| in| per| su)?(?P<luogo> [^?]+?)?(?P<g2> oggi| domani)?\??$", self.meteo),
            (r"^(apri|avvia|cerca|scrivi a|scarica)$", lambda m: risposta(errore_utente("Comando incompleto: manca cosa."), "errore_utente")),
            (r"^rapporto( completo)?$", lambda m: risposta("Rapporto in corso.", azione_pannello="rapporto")),
            # --- PC Msi ---
            (r"^(apri|avvia) (google )?chrome e cerca ?(?P<q>.*)$", lambda m: self.msi_cerca("google", m["q"])),
            (r"^(apri youtube e cerca|cerca su youtube|cerca in youtube) ?(?P<q>.*)$", lambda m: self.msi_cerca("youtube", m["q"])),
            (r"^cerca (?P<q>.+) su youtube$", lambda m: self.msi_cerca("youtube", m["q"])),
            (r"^(apri|avvia) steam e (scarica|installa) ?(il gioco )?(?P<g>.*)$", lambda m: self.msi_steam(m["g"])),
            (r"^(scarica|installa) (?P<g>.+) su steam$", lambda m: self.msi_steam(m["g"])),
            (r"^(fai uno )?screenshot( (di |del )?(msi|pc))?$", lambda m: self.msi("screenshot", {})),
            (r"^blocca (il )?(pc|msi|computer)$", lambda m: self.msi("blocca", {})),
            (r"^spegni (il )?(pc|msi|computer)$", lambda m: self.msi("spegni", {})),
            (r"^riavvia (il )?(pc|msi|computer)$", lambda m: self.msi("riavvia", {})),
            (r"^annulla (lo )?spegnimento$", lambda m: self.msi("annulla_spegnimento", {})),
            (r"^(apri|vai su) (il sito )?(?P<u>[a-z0-9.-]+\.[a-z]{2,}(/\S*)?)$", lambda m: self.msi("apri_url", {"url": "https://" + m["u"]})),
            (r"^(esegui|lancia) (il )?comando:? (?P<c>.+)$", lambda m: self.msi("comando", {"comando": m["c"]})),
            # --- Google ---
            (r"^cerca (su|in) drive ?(?P<q>.*)$", self.drive),
            (r"^(leggi|controlla) (la )?(posta|email|mail|gmail)$", self.posta),
            (r"^(pulisci|analizza|controlla) (la )?(posta|gmail|spam|casella)$", self.pulizia),
            (r"^(spazio|quanto spazio)( (account|google|gmail|drive|ho))*$", self.spazio),
            (r"^(agenda|calendario|impegni|prossimi impegni|cosa ho in agenda|cosa devo fare)( (di )?oggi| della settimana)?$", self.agenda),
            (r"^(le )?(mie )?verifiche$|^(ho )?(delle )?verifiche( in arrivo)?$", lambda m: self.agenda_tipo("verifica")),
            (r"^(aggiungi (al calendario|un evento|evento)|crea (un )?evento):? ?(?P<t>.*)$", self.evento),
            # --- WhatsApp ---
            # --- creare file e immagini ---
            (r"^(crea|genera|fammi|disegna|disegnami|fai) ?(mi )?(un'|una |un )?(immagine|foto|fotografia|disegno|illustrazione)\b(?P<d>.*)$", self.crea_immagine),
            (r"^(salva|metti|scrivi|esporta|trasforma) (l'?ultima risposta|la risposta|questa risposta|quello che hai detto|la tua risposta)\b(?P<r>.*)$", self.salva_risposta),
            (r"^(crea|fai|fammi|genera|prepara|preparami|scrivi|scrivimi) ?(mi )?(un |una |un' )?(nuov[oa] )?(file|documento|foglio|tabella|pdf|word|excel|pagina web|script|lista)\b.*$", self.crea_file),
            (r"^(leggi|leggimi|controlla|dimmi|ci sono) (i )?(nuovi )?(messaggi|whatsapp)( whatsapp| nuovi| su whatsapp)?$|^(chi mi ha scritto|ho messaggi|messaggi whatsapp|whatsapp)( su whatsapp)?$", self.wa_leggi),
            (r"^((leggi|leggimi|dimmi|mostrami|mostra|fammi vedere|apri|vedi) (gli ultimi |i |tutti i )?(messaggi|foto|sticker|chat) (di|da|con|del|dal|della|dalla|nel|nella|in) (gruppo |chat )?|"
             r"(leggi|leggimi|mostrami) (il gruppo|la chat( di| del| con)?) |cosa (dice|dicono|scrivono|hanno scritto) (nel|in|sul) (gruppo )?|cosa (mi )?ha scritto |che (mi )?ha scritto |ultimi messaggi (di|da|con) |(ho|hai|ci sono) (dei |nuovi |altri )?messaggi (di|da) |mi ha scritto )(?P<n>.+?)( su whatsapp)?\??$", self.wa_chat),
            (r"^(rispondi|rispondigli|rispondile|rispondi su whatsapp) a (?P<n>[^:,]+)[:,] ?(?P<t>.*)$", self.wa_scrivi),
            # "scrivi a Marco che arrivo", "di' a Marco che...", "manda un whatsapp a Marco con scritto ..."
            (r"^(scrivi|manda un messaggio|manda un whatsapp|invia un messaggio|manda|di'?|dì|dici|digli|avvisa) (a )?(?P<n>[A-Za-zÀ-ÿ][\wÀ-ÿ' ]{0,30}?) (che|con scritto|dicendo che|dicendogli che|dicendole che|di) (?P<t>.+)$", self.wa_scrivi),
            (r"^(scrivi|manda un messaggio|invia un messaggio) a (?P<n>[^:,]+)[:,] ?(?P<t>.*)$", self.wa_scrivi),
            # "scrivi su whatsapp a Marco conta tutti i numeri da 1 a 100": nome della chat + richiesta, senza ':'
            (r"^(scrivi|manda|invia|mandami)( un messaggio| un whatsapp| un messaggio whatsapp)?( su whatsapp| con whatsapp| via whatsapp| su wa)? a (?P<resto>.+)$", self.wa_scrivi_libero),
            # --- Teams ---
            (r"^(leggi |controlla )?(teams|messaggi (dei|dei miei) prof(essori)?)$", self.teams),
            # --- Promemoria, note, modalita' ---
            (r"^(ricordami|promemoria|ricorda(mi)? di) (?P<q>(tra|fra|alle|domani) .*)$", self.ricorda),
            (r"^(quali |leggi i |i miei )?promemoria$", self.lista_promemoria),
            (r"^(importa|impara|leggi) (i |tutti i )?(libri|documenti|file|manuali)( nuovi)?$", self.importa_documenti),
            (r"^((quali |che )?(mail|email) (hai )?(messo|spostato|mandato|messe|spostate|mandate) (nello|in) spam|(mostra |elenco )?(mail|email) (nello|in) spam|cosa hai messo (nello|in) spam)\??$",
             self.spam_spostati),
            (r"^(non (e|è) spam|non era spam|ripristina|rimetti (in arrivo )?(la )?(mail|email)?)\s*(n\.?|numero)?\s*(?P<n>\d+)$", self.non_spam),
            (r"^(smista|pulisci|sistema) (la )?(posta|mail|email|gmail)( adesso| ora)?$", self.smista_posta),
            (r"^(idea|miglioramento|da migliorare|aggiungi (un |una )?(idea|miglioramento)( per jv| a jv| alla lista)?|segna (un |una )?(idea|miglioramento))\s*[:,-]?\s+(?P<t>.+)$", self.idea_nuova),
            (r"^(idee|miglioramenti|lista (delle )?idee|lista (dei )?miglioramenti|le mie idee|cosa c'?e da migliorare)\??$", self.idee_elenco),
            (r"^(battuta|fammi una battuta|dimmi una battuta|raccontami una barzelletta|una barzelletta)[.!]*$", self.battuta),
            (r"^(fammi|fai|svolgi|fammi subito|fai subito) (i |tutti i )?compiti( adesso| subito| ora| di classeviva| nuovi)?[.!]*$", self.fai_compiti),
            (r"^(vota|rispondi al sondaggio( con)?|al sondaggio rispondi)\s+(?P<s>.+)$", self.vota_sondaggio),
            (r"^(sondaggi|che sondaggi ci sono|sondaggi da votare|mostra (i )?sondaggi)\??$", self.vota_sondaggio),
            (r"^(/\s*compiti|pdf (dei|con i) compiti|mandami (il pdf de)?i compiti|fammi il pdf dei compiti)\s*[.!]*$", self.pdf_compiti),
            (r"^(togli|rimuovi|cancella|elimina) (dal|dal mio|dalla) (calendario|agenda)\s*(?P<cosa>.*)$", self.togli_calendario),
            (r"^(togli|rimuovi|cancella|elimina) (?P<cosa>.+?) (dal|dal mio) calendario$", self.togli_calendario),
            (r"^(cosa hai messo|cos'hai messo|che cosa hai messo) (nel|in) calendario\??$", self.calendario_aggiunti),
            (r"^(.*\b(hai|ha|avete|e|è|sei|siete|stai|funziona\w*|va|vanno|riesci a)\b.*\b(aggiornat\w*|controllat\w*|guardat\w*|lett\w*|"
             r"collegat\w*|connesso|connessa|sincronizzat\w*|attiv\w*|funziona\w*|acces\w*|vedere|leggere|usare)\b.*\b(agenda|calendario|"
             r"classe ?viva|registro|teams|whatsapp|posta|gmail|mail|alexa|ollama|ia|intelligenza|compiti|spam)\b.*|"
             r"(stato|situazione) (dei servizi|di jarvis|di jv|dei collegamenti|collegamenti)|cosa (funziona|e collegato|è collegato)|"
             r"(funziona|funzionano|va|e collegat\w*|è collegat\w*|sei collegat\w* a|stato( di)?) (l'|la |il )?(alexa|teams|whatsapp|gmail|posta|"
             r"classe ?viva|registro|calendario|agenda|ollama|ia|intelligenza artificiale))\??$",
             self.stato_servizi),
            (r"^(di (cosa|che cosa) parlano i (miei )?manuali|argomenti dei manuali|(quali|che) manuali hai|elenco manuali|manuali)\??$",
             self.argomenti_manuali),
            (r"^(stato|a che punto (è|e)|come va) (l')?importazione$", self.stato_importazione),
            (r"^ricordami$", lambda m: risposta(errore_utente("Ricordarti cosa e quando? Es. 'ricordami tra 20 minuti di studiare'."), "errore_utente")),
            (r"^(cancella|elimina) (tutti )?(i )?promemoria$", lambda m: (extra.cancella_promemoria(), risposta("Promemoria cancellati."))[1]),
            (r"^(annota|prendi nota|nota|scrivi una nota)[:,]? ?(?P<t>.*)$", self.annota),
            (r"^(leggi |mostra )?(le )?(mie )?note$", self.leggi_note),
            (r"^(cancella|elimina) (tutte )?(le )?note$", lambda m: (extra.cancella_note(), risposta("Note cancellate."))[1]),
            (r"^accendi (il )?(pc|msi|computer)$", lambda m: self.s["accendi_msi"]()),
            (r"^(non disturbare|modalita non disturbare)( per (?P<n>\S+) (?P<u>or[ae]|minuti))?$", self.non_disturbare),
            (r"^(fine|basta|disattiva) (non disturbare|modalita non disturbare)$", lambda m: self.s["fine_non_disturbare"]()),
            (r"^(riepilogo|briefing)( (di oggi|giornaliero))?$", lambda m: risposta(self.s["riepilogo"]())),
            # --- Alexa e casa (comandi come se parlassi ad Alexa) ---
            (r"^alexa[,:]? (?P<c>.+)$", lambda m: self.alexa(m["c"])),
            (r"^(dispositivi|i miei dispositivi)( alexa| di casa)?$", lambda m: self.alexa_dispositivi()),
            (r"^(annuncia|di|dì) (su|con) alexa[,:]? (?P<t>.+)$", lambda m: self.alexa_parla(m["t"])),
            (r"^(?P<c>(accendi|spegni|alza|abbassa|apri|chiudi|imposta|regola|attiva|disattiva) (la |il |lo |le |i |gli |l')?"
             r"(luc|lampad|prese?\b|presa|tv|televisor|condizionator|clima|riscaldament|termostat|tapparell|serrand|ventilator|"
             r"aspirapolver|robot|stufa|caldaia|cancello|allarme|camera|salotto|cucina|bagno).*)$", lambda m: self.alexa(m["c"])),
            (r"^(metti|riproduci|suona|fai partire) (?P<q>.+) su amazon music$", lambda m: self.alexa(f"riproduci {m['q']} su amazon music")),
            # --- Spotify ---
            (r"^(metti|riproduci|suona|fai partire) (?P<q>.+) su spotify$", lambda m: self.spotify_riproduci(m["q"])),
            (r"^(pausa|ferma|stop) spotify$|^metti in pausa spotify$|^ferma la musica$", lambda m: self.spotify("pausa")),
            (r"^riprendi spotify$|^(riprendi|fai ripartire) la musica$", lambda m: self.spotify("riprendi")),
            (r"^(prossima canzone|canzone successiva|prossimo brano|salta( canzone)?)$", lambda m: self.spotify("avanti")),
            (r"^(canzone precedente|brano precedente)$", lambda m: self.spotify("indietro")),
            (r"^volume spotify (a |al )?(?P<v>\d{1,3})( ?%| per cento)?$", lambda m: self.spotify("volume", m["v"])),
            (r"^(cosa sto ascoltando|che canzone e( questa)?|cosa suona spotify)$", lambda m: self.spotify_ascolto()),
            # --- Discord (bot) ---
            (r"^(leggi |controlla )?(i )?messaggi (di |su )?discord( (in |nel canale )?(?P<c>[\w-]+))?$", lambda m: self.discord_leggi(m["c"])),
            (r"^scrivi su discord( (in |nel canale )?(?P<c>[\w-]+))?[:,] ?(?P<t>.*)$", lambda m: self.discord_scrivi(m["c"], m["t"])),
            # --- Compiti dai professori (bozze: si inviano SOLO con "manda esercizio") ---
            (r"^(controlla|guarda|cerca) (i )?(compiti|esercizi)( nuovi)?$|^controlla teams e (la )?posta$|^ci sono (nuovi )?(esercizi|compiti)$",
             lambda m: self.compiti_scansiona()),
            (r"^(i )?(miei )?compiti$|^(gli )?esercizi da fare$|^(le )?bozze( degli esercizi)?$", lambda m: self.compiti_elenco()),
            (r"^mostra(mi)? (l'|il )?(esercizio|compito|bozza)( (?P<n>\d{1,3}))?$", lambda m: self.compiti_mostra(m["n"])),
            (r"^manda (l'|il )?(esercizio|compito)( (?P<n>\d{1,3}))?$", lambda m: self.compiti_manda(m["n"])),
            (r"^(scarta|annulla|elimina) (l'|il )?(esercizio|compito|bozza) (?P<n>\d{1,3})$", lambda m: self.compiti_scarta(m["n"])),
            (r"^consigli( per)?( l')?( esercizio| compito)?( (?P<n>\d{1,3}))?$", lambda m: self.compiti_consigli(m["n"])),
            # --- Esercizi (matematica, fisica, meccanica, tecnologia) ---
            (r"^(esercizio|problema|risolvi l'esercizio)[:,]? (?P<q>.+)$", lambda m: self.esercizio(m["q"])),
            (r"^(?P<q>(risolvi|equazione|sistema|deriva|derivata|integra|integrale|limite|semplifica|scomponi|espandi|converti|calcola)\b.+)$", lambda m: self.esercizio(m["q"])),
            # --- Scrittura a mano ---
            (r"^(riconosci|leggi) (la )?(scrittura|calligrafia|quello che scrivo|il mio scritto)$|^scrittura a mano$",
             lambda m: risposta("Scrivi sulla lavagna della sezione Scrittura.", azione_pannello="scrittura")),
            # --- Foto e video ---
            (r"^(mostra(mi)?|fammi vedere|trova|apri) (la |il |le |i |una |un )?(foto|video|immagine|immagini)( (di|della|del|dello|delle|dei|degli|con|sul|sulla))? (?P<q>.+)$", self.mostra_media),
            (r"^(mostra(mi)?|apri) (le |i )?(mie )?(foto|video|galleria)$", lambda m: risposta("Galleria aperta.", azione_pannello="media")),
            # --- Gusti, scoperte, guide, ritratto ---
            (r"^(chi sono|ritratto|cosa sai di me|come sono|descrivimi|conoscimi|quanto mi conosci)$", lambda m: self.ritratto()),
            (r"^(non mi piace|non mi piacciono|odio|non mi interessa|non mi interessano) (?P<x>.+)$", lambda m: self.gusto(m["x"], False)),
            (r"^(mi piace|mi piacciono|adoro|amo|sono appassionat[oa] di|mi interessa|mi interessano|mi appassiona) (?P<x>.+)$", lambda m: self.gusto(m["x"], True)),
            (r"^(i miei gusti|cosa mi piace|i miei interessi)$", lambda m: self.miei_gusti()),
            (r"^(novita|notizie|scoperte|cosa c'e di (nuovo|interessante))( per me)?$|^(novita|notizie) che mi interessano$", lambda m: self.scoperte()),
            (r"^(smetti di seguire|non seguire piu) (?P<x>.+)$", lambda m: self.smetti(m["x"])),
            (r"^(tienimi d'occhio|avvisami se esce|avvisami (?:quando|se) (?:ci sono novita|esce|escono) (?:su|di)|segui) (?P<x>.+)$", lambda m: self.segui(m["x"])),
            (r"^(cosa segui|oggetti seguiti|cosa tieni d'occhio)$", lambda m: self.seguiti()),
            (r"^cerca offert[ae] (per|di|su) (?P<x>.+)$", lambda m: self.offerte(m["x"])),
            (r"^(come (si )?costruisc\w*|spiegami come (si )?(costruisce|costruire|fa|fare|realizza\w*)|guida (per|a)|"
             r"come (posso )?(costruire|realizzare)|come si fa(nno)?( a (costruire|fare))?) (?P<x>.+)$", lambda m: self.guida(m["x"])),
            (r"^(passo successivo|prossimo passo|fatto,? (il )?prossimo( passo)?|avanti con la guida)$", lambda m: self.passo("avanti")),
            (r"^(passo precedente|torna al passo (prima|precedente))$", lambda m: self.passo("indietro")),
            (r"^(ripeti( il passo)?|a che passo sono|ricominciamo la guida)$", lambda m: self.passo("inizio" if "ricomin" in m.group(0) else "resta")),
            (r"^(materiali|attrezzi|cosa mi serve)( per la guida)?$", lambda m: self.materiali()),
            (r"^(si|sì)[,]? (fallo|grazie|certo|vai)$|^fallo$|^si fallo$", lambda m: self.accetta_suggerimento()),
            (r"^(no grazie|non ora|lascia stare)$", lambda m: self.rifiuta_suggerimento()),
            # --- Memoria: cose che mi insegni ---
            (r"^quando (dico|scrivo) (?P<a>.+?),? (intendi|fai|significa|vuol dire|esegui) (?P<b>.+)$", self.insegna_comando),
            (r"^(dimentica|cancella) il comando (?P<a>.+)$", self.dimentica_comando),
            (r"^(ricorda|impara|sappi|memorizza|tieni a mente)( che)?[:,]? (?P<f>(?!di ).+)$", self.impara),
            (r"^ricorda(mi)? di (?P<t>.+)$", lambda m: (extra.aggiungi_nota(m["t"].strip()), risposta(
                f"Annotato: {m['t'].strip()}. Per un promemoria a tempo: 'ricordami tra 20 minuti di ...'."))[1]),
            (r"^(dimentica|cancella dalla memoria)( che)? (?P<f>.+)$", self.dimentica),
            (r"^cosa (hai imparato|ricordi)$", self.cosa_hai_imparato),
            (r"^(cosa sai|cosa ricordi|dimmi cosa sai)( (di|su|del|della|dello|dei|delle|sul|sulla|sugli|sulle|riguardo a?))? (?P<q>.+)$", lambda m: self.chiedi(m["q"])),
            (r"^(domanda|chiedi|cerca nei documenti)[:,]? (?P<q>.+)$", lambda m: self.chiedi(m["q"])),
            # --- Meccanica ---
            (r"^meccanica[:,]? ?(?P<q>.*)$", self.meccanica),
            # --- GitHub ---
            (r"^(github|notifiche (di )?github|controlla github|novita (su|di) github)$", lambda m: self.gh_notifiche()),
            (r"^segna (le )?notifiche (di )?github come lette$", lambda m: self.gh(lambda g: (g.segna_notifiche_lette(), "Notifiche GitHub segnate come lette.")[1])),
            (r"^(i )?(miei )?repository( github| su github)?$|^elenca i (miei )?repository$", lambda m: self.gh_repo()),
            (r"^(le )?(mie )?issue( aperte)?( su github)?$", lambda m: self.gh_elenco("issue")),
            (r"^(le )?(mie )?(pull request|pr)( aperte)?( su github)?$", lambda m: self.gh_elenco("pr")),
            (r"^stato (della |delle )?(build|ci|actions|test) (di |del |su |in )?(?P<r>\S+)$", self.gh_build),
            (r"^cerca su github (?P<q>.+)$", self.gh_cerca),
            (r"^(metti una )?stella (a|su) (?P<r>\S+)$", lambda m: self.gh(lambda g: (g.metti_stella(g.trova_repo(m["r"])), f"Stella aggiunta a {m['r']}.")[1])),
            (r"^crea (una )?issue (su|in|nel|per) (?P<r>[^:]+): ?(?P<t>.*)$", self.gh_crea_issue),
            (r"^commenta (la )?(issue|pr|pull request) (?P<n>\d+) (di|su|in|del) (?P<r>[^:]+): ?(?P<t>.*)$", self.gh_commenta),
            (r"^chiudi (la )?issue (?P<n>\d+) (di|su|in|del) (?P<r>\S+)$", lambda m: self.gh(lambda g: (g.chiudi_issue(g.trova_repo(m["r"]), m["n"]), f"Issue {m['n']} chiusa.")[1])),
            (r"^leggi (il )?file (?P<p>\S+) (di|su|in|del) (?P<r>\S+)$", self.gh_leggi_file),
            (r"^crea (un )?(nuovo )?repository (?P<v>privato |pubblico )?(?P<n>[\w.-]+)$", self.gh_crea_repo),
            (r"^unisci (la )?(pull request|pr) (?P<n>\d+) (di|su|in|del) (?P<r>\S+?)(?P<ok> confermo)?$", self.gh_unisci),
            # --- Chrome (controllo completo, sul PC Msi) ---
            (r"^(apri )?(una )?nuova scheda( (con|su))? ?(?P<u>.*)$", lambda m: self.chrome("vai", url=(m["u"].strip() or "www.google.com"), nuova=True)),
            (r"^(quali )?schede( aperte)?$|^che schede (ho|sono) apert[ei]$", lambda m: self.chrome("schede")),
            (r"^(passa|vai|torna) (alla|sulla|nella) scheda (?P<n>.+)$", lambda m: self.chrome("passa", nome=m["n"].strip())),
            (r"^chiudi tutte le schede$", lambda m: self.chrome("chiudi_tutte")),
            (r"^chiudi (la |questa )?scheda( (?P<n>.+))?$", lambda m: self.chrome("chiudi", nome=(m["n"] or "").strip() or None)),
            (r"^(torna )?indietro$|^pagina precedente$", lambda m: self.chrome("indietro")),
            (r"^(vai )?avanti$|^pagina successiva$", lambda m: self.chrome("avanti")),
            (r"^ricarica( la pagina)?$|^aggiorna la pagina$", lambda m: self.chrome("ricarica")),
            (r"^scorri (in )?giu$|^vai giu$", lambda m: self.chrome("scorri", direzione="giu")),
            (r"^scorri (in )?su$|^vai su$", lambda m: self.chrome("scorri", direzione="su")),
            (r"^vai (in fondo|alla fine)( della pagina)?$", lambda m: self.chrome("scorri", direzione="fine")),
            (r"^(vai |torna )?(all'inizio|in cima)( della pagina)?$", lambda m: self.chrome("scorri", direzione="inizio")),
            (r"^leggi (la pagina|la scheda|questa pagina|cosa c'e scritto)$", lambda m: self.chrome("leggi")),
            (r"^premi invio$", lambda m: self.chrome("invio")),
            (r"^(clicca|premi|cliccare|tocca)( su)? (?P<t>.+)$", self.chrome_clicca),
            (r"^(digita|scrivi nella pagina|scrivi qui|scrivi nel campo)[:,]? (?P<t>.+?)(?P<invio> e premi invio)?$", self.chrome_digita),
            (r"^(metti in )?pausa( il video)?$|^ferma il video$", lambda m: self.chrome("video", azione="pausa")),
            (r"^(riproduci|fai partire|play|riprendi)( il video)?$", lambda m: self.chrome("video", azione="riproduci")),
            (r"^(muto|togli l'audio|metti l'audio|togli il muto)$", lambda m: self.chrome("video", azione="muto")),
            (r"^(video )?a schermo intero$", lambda m: self.chrome("video", azione="schermo intero")),
            (r"^screenshot (di |del )?chrome$", lambda m: self.chrome("screenshot")),
            (r"^cerca su google (?P<q>.+)$", lambda m: self.msi_cerca("google", m["q"])),
            (r"^cerca (?P<q>.+) su google$", lambda m: self.msi_cerca("google", m["q"])),
            # --- apri programma (va per ultimo tra le regole "apri") ---
            (r"^(apri|avvia) (?P<a>.+?)( su (msi|pc))?$", lambda m: self.msi_app(m["a"])),
        ]

    # ------------------------------ generali ------------------------------
    def ora(self, _m):
        n = datetime.now()
        return risposta(saggio(f"Sono le {n:%H:%M}.", f"Le {n:%H:%M}, sono."))

    def data(self, _m):
        giorni = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
        mesi = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                "settembre", "ottobre", "novembre", "dicembre"]
        n = datetime.now()
        return risposta(f"Oggi è {giorni[n.weekday()]} {n.day} {mesi[n.month - 1]} {n.year}.")

    def calcolo(self, m):
        """Calcoli a parole o con i simboli: 'quanto fa 12 per 7', 'calcola (3+4)^2', 'quanto fa 10 diviso 4'."""
        e = m["e"].lower().strip().rstrip("?")
        for a, b in ((r"\bper\b", "*"), (r"\bx\b|×", "*"), (r"\bdiviso\b|÷|:", "/"), (r"\bpi[uù]\b", "+"),
                     (r"\bmeno\b", "-"), (r"\belevato a\b|\balla\b", "^"), (r"\bal quadrato\b", "^2"),
                     (r"\bal cubo\b", "^3"), (r"radice( quadrata)? di (\d+(?:[.,]\d+)?)", r"sqrt(\2)")):
            e = re.sub(a, b, e)
        e = re.sub(r"(\d),(\d)", r"\1.\2", e).replace("^", "**")
        if not re.fullmatch(r"[\d\s.+\-*/()sqrt]+", e):
            return self.esercizio(m.string)  # frase piu' complessa: la passo al risolutore di esercizi
        try:
            import sympy

            v = sympy.sympify(e, locals={"sqrt": sympy.sqrt})
            if v.has(sympy.zoo, sympy.nan, sympy.oo):
                return risposta(errore_utente("Non si può dividere per zero."), "errore_utente")
            if v.is_Integer:
                testo = str(int(v))
            else:
                testo = f"{float(v):.10g}".replace(".", ",")
                esatto = str(sympy.nsimplify(v)) if v.is_Rational else ""
                if esatto and "/" in esatto:
                    testo += f" (cioè {esatto})"
        except Exception:
            return risposta(errore_utente("Non riesco a leggere il calcolo. Esempio: 'quanto fa 12 per 7'."), "errore_utente")
        return risposta(f"Fa {testo}.")

    def meteo(self, m):
        quando = ((m["g"] or "") + (m["g2"] or "")).strip()
        luogo = (m["luogo"] or "").strip()
        luogo = re.sub(r"^(oggi|domani)\b", "", luogo).strip() or None
        giorno = 1 if quando == "domani" else 0
        try:
            d = self.s["meteo"](luogo, giorno) if luogo or giorno else self.s["meteo"]()
        except ValueError as e:
            return risposta(errore_utente(f"Non trovo il luogo: {e}."), "errore_utente")
        except OSError as e:  # rete o servizio meteo occupato: errore del sistema, non tuo
            return risposta(f"Servizio meteo non raggiungibile ({e}). Riprova tra un minuto.", "errore")
        pioggia = f", probabilità di pioggia {d['pioggia']}%" if d.get("pioggia") is not None else ""
        if giorno:
            testo = f"Domani a {d['citta']}: {d['descrizione']}, min {d['minima']}°C, max {d['massima']}°C{pioggia}."
        else:
            testo = (f"{d['citta']}: {d['descrizione']}, {d['temperatura']}°C, "
                     f"min {d['minima']}°C, max {d['massima']}°C{pioggia}.")
        self.ultimo_meteo = {"g": "domani" if giorno else "oggi", "l": luogo}
        return risposta(testo, meteo={"tipo": d.get("tipo", "nuvole"), "codice": d.get("codice")})

    # ------------------------------ PC Msi ------------------------------
    def msi(self, azione, parametri):
        return self.s["msi"](azione, parametri)

    def msi_cerca(self, motore, q):
        if not q.strip():
            return risposta(errore_utente("Cerca cosa? Non hai detto cosa cercare."), "errore_utente")
        return self.msi("cerca", {"motore": motore, "testo": q.strip()})

    def msi_steam(self, gioco):
        if not gioco.strip():
            return risposta(errore_utente("Quale gioco? Non l'hai detto."), "errore_utente")
        return self.msi("steam_scarica", {"gioco": gioco.strip()})

    def msi_app(self, nome):
        nome = nome.strip()
        if nome in ("", "il", "la", "lo"):
            return risposta(errore_utente("Apri cosa?"), "errore_utente")
        return self.msi("apri_app", {"nome": nome})

    # ------------------------------ Google ------------------------------
    def posta(self, _m):
        lista = self.s["gmail_lista"]("is:unread")
        if not lista:
            return risposta("Nessuna email non letta.")
        oggetti = "; ".join(f"{e['mittente'].split('<')[0].strip()}: {e['oggetto']}" for e in lista[:5])
        return risposta(f"{len(lista)} email non lette. {oggetti}.")

    def pulizia(self, _m):
        r = self.s["gmail_analizza"]()
        sicure = [x for x in r if x["sicura"]]
        dubbie = len(r) - len(sicure)
        return risposta(
            f"Analisi completata: {len(sicure)} email di spam o pubblicità sopra la soglia del 90%, "
            f"{dubbie} dubbie che non tocco. Conferma l'azione nella sezione Gmail del pannello.",
            azione_pannello="pulizia")

    def spazio(self, _m):
        q = self.s["spazio"]()
        gb = lambda b: f"{b / 1073741824:.1f} GB"
        usato, limite = q.get("usage", 0), q.get("limit")
        testo = f"Spazio usato: {gb(usato)}"
        if limite:
            testo += f" su {gb(limite)} ({usato * 100 / limite:.0f}%)"
        if "usageInGmail" in q:
            testo += f". Gmail: {gb(q['usageInGmail'])}, Drive: {gb(q.get('usageInDrive', 0))}"
        return risposta(testo + ".")

    def agenda(self, _m):
        import agenda

        impegni, avvisi = agenda.prossimi(7)
        nuovi = {x["id"] for x in agenda.nuovi_da_riferire()}
        if not impegni:
            return risposta("Nessun impegno nei prossimi 7 giorni." + (" " + " ".join(avvisi) if avvisi else ""))
        ordinati = [x for x in impegni if x["id"] in nuovi] + [x for x in impegni if x["id"] not in nuovi]
        righe = [("NUOVO – " if x["id"] in nuovi else "") + agenda.frase(x) for x in ordinati[:12]]
        return risposta("Prossimi impegni: " + "; ".join(righe) + "." + (" " + " ".join(avvisi) if avvisi else ""))

    def agenda_tipo(self, tipo):
        import agenda

        impegni, avvisi = agenda.prossimi(30)
        scelti = [x for x in impegni if x.get("tipo") == tipo]
        if not scelti:
            return risposta(f"Nessuna {tipo} in agenda nei prossimi 30 giorni." + (" " + " ".join(avvisi) if avvisi else ""))
        return risposta(f"{tipo.capitalize()}: " + "; ".join(agenda.frase(x) for x in scelti) + ".")

    def evento(self, m):
        if not m["t"].strip():
            return risposta(errore_utente("Quale evento? Esempio: 'aggiungi al calendario: dentista domani alle 15'."), "errore_utente")
        e = self.s["evento"](m["t"].strip())
        return risposta(f"Evento creato: {e['titolo']}, {e['inizio']}. Controlla data e ora: le interpreta Google.")

    def drive(self, m):
        q = m["q"].strip()
        if not q:
            return risposta(errore_utente("Cerca cosa su Drive?"), "errore_utente")
        f = self.s["drive_cerca"](q)
        if not f:
            return risposta(f"Nessun file su Drive contiene '{q}' nel nome.")
        return risposta(f"{len(f)} file trovati: " + "; ".join(x["name"] for x in f[:5]) + ".", file=f)

    # ------------------------------ WhatsApp ------------------------------
    def wa_leggi(self, _m):
        """Messaggi non letti: chi ti ha scritto e COSA (ultimi messaggi di ogni chat). Non li segna come letti."""
        chat = [c for c in self.s["wa"]("chat") if c["non_letti"] > 0]
        if not chat:
            return risposta("Nessun messaggio WhatsApp non letto.", whatsapp="leggi")
        parti, immagini, audio = [], [], []
        for c in chat[:6]:
            try:
                msg = [x for x in self.s["wa"](f"messaggi?chat={urllib.parse.quote(c['id'])}&n={min(c['non_letti'], 5)}&foto=1")
                       if not x.get("da_me")]
            except Exception:
                msg = []
            # foto: JV le copia da WhatsApp e te le fa vedere nella chat
            for x in msg[-min(c["non_letti"], 5):]:
                if x.get("tipo") in ("ptt", "audio") and x.get("vocale") and len(audio) < 8:
                    chi = c["nome"] + (f" ({x['autore']})" if c.get("gruppo") and x.get("autore") else "")
                    audio.append({"nome": f"🎤 Vocale da {chi}", "url": "/vocali/" + x["vocale"]})
                if x.get("tipo") in ("image", "sticker") and len(immagini) < 8:
                    f = x.get("foto")
                    if not f:
                        try:
                            f = self.s["wa"]("foto?msg=" + urllib.parse.quote(x["id"])).get("file")
                        except Exception:
                            f = None
                    if f:
                        da = c["nome"] + (f" ({x['autore']})" if c.get("gruppo") and x.get("autore") else "")
                        immagini.append({"nome": f"Foto da {da}", "url": "/api/wa_foto/" + f, "immagine": True,
                                         "didascalia": (x.get("testo") or "").replace("[Foto]", "").strip()})
            testi = " / ".join((f"{x['autore']}: " if c.get("gruppo") and x.get("autore") else "") + (x.get("testo") or "[media]")
                               for x in msg[-min(c["non_letti"], 5):])
            parti.append(f"{c['nome']} ({c['non_letti']}): {testi or c.get('ultimo', '')}")
        altre = f" Altre {len(chat) - 6} chat con messaggi non letti." if len(chat) > 6 else ""
        extra = {"immagini": immagini} if immagini else {}
        if audio:
            extra["audio"] = audio
        extra["azioni"] = [{"testo": f"💬 Leggi tutta la chat {c['nome']}", "apri_chat": {k: c.get(k) for k in ("id", "nome", "gruppo")}}
                           for c in chat[:4]]
        foto_txt = (f"\n📷 {len(immagini)} foto: te le mostro qui sotto." if immagini else "") + \
            "\n💬 Tocca «Leggi tutta la chat» per scorrere i messaggi, vedere foto e sticker e votare i sondaggi."
        return risposta(f"{len(chat)} chat con messaggi non letti.\n" + "\n".join(parti) + altre + foto_txt,
                        azione_pannello="rapporto", whatsapp="leggi", **extra)

    # ------------------------------ file e immagini ------------------------------
    def crea_file(self, m):
        import creatore

        tipo, nome, letterale, argomento = creatore.interpreta(m.string)
        nota = ""
        if letterale:
            contenuto = letterale.replace(" / ", "\n")
        elif argomento:
            contenuto = creatore.genera_testo(argomento, tipo)
            if not contenuto and tipo in ("docx", "pdf", "xlsx", "pptx", "txt", "md"):
                import richieste_claude  # Ollama non ce l'ha fatta: lo chiedo a Claude

                richieste_claude.crea(argomento[:60], f"Crea un file {tipo.upper()} con questo contenuto: {argomento}", tipo,
                                      prefisso="File")
                return risposta(f"Ollama non ce l'ha fatta in tempo: ho chiesto a Claude di creare il file {tipo.upper()} "
                                f"«{argomento[:60]}». Ti arriva qui e su WhatsApp appena è pronto (Claude collegato a C:\\Jarvis: "
                                "«fai le richieste in PER_CLAUDE.md»).", "incerto")
            if not contenuto:
                return risposta("Per scrivere il contenuto da solo mi serve l'IA locale (Ollama, PARTE 11 di DA_FARE). "
                                "Intanto posso creare il file con il testo che mi detti: es. 'crea un file lista.txt con scritto: latte, pane', "
                                "oppure 'salva l'ultima risposta in un pdf'.", "errore")
            nota = " Contenuto scritto dall'IA locale: non verificato, controllalo."
        else:
            return risposta(errore_utente("Cosa ci scrivo dentro? Es. 'crea un file word chiamato appunti con scritto: ...' "
                                          "oppure 'crea un pdf sulla fotosintesi'."), "errore_utente")
        try:
            info = creatore.scrivi_file(tipo, contenuto, nome)
        except ValueError as e:
            return risposta(errore_utente(str(e)), "errore_utente")
        return risposta(f"Creato {info['nome']} ({round(info['byte'] / 1024, 1)} KB).{nota}", file=info)

    def salva_risposta(self, m):
        import creatore

        precedente = getattr(self, "ultima_risposta", "")
        if not precedente:
            return risposta(errore_utente("Non ti ho ancora risposto niente da salvare."), "errore_utente")
        tipo, nome, _, _ = creatore.interpreta(m["r"])
        info = creatore.scrivi_file(tipo, precedente, nome or "risposta_jarvis")
        return risposta(f"Salvata in {info['nome']}.", file=info)

    def crea_immagine(self, m):
        import creatore

        descrizione = re.sub(r"^\s*(di|del|della|dello|dei|delle|con|che rappresenta|che mostra)\s+", "", m["d"]).strip()
        if len(descrizione) < 3:
            return risposta(errore_utente("Un'immagine di cosa? Es. 'crea un'immagine di una moto rossa al tramonto'."), "errore_utente")
        try:
            info = creatore.crea_immagine(descrizione)
        except Exception as e:
            return risposta(f"Il servizio gratuito di immagini non ha risposto ({e}). Riprova tra poco.", "errore")
        return risposta(f"Ecco l'immagine: {descrizione}. Generata dall'IA: è inventata, non una foto vera.", file=info)

    def _trova_chat(self, nome):
        """Chat con il nome piu' simile; (chat, None) se sicuro al 90%, altrimenti (None, risposta d'errore)."""
        nome = normalizza(nome)
        chat = self.s["wa"]("chat?n=300")
        # "Marco" -> "Marco Rossi": se le parole dette stanno tutte in UN SOLO nome di chat, e' quella
        parole = nome.split()
        contengono = [c for c in chat if all(any(w.startswith(p) for w in normalizza(c["nome"]).split()) for p in parole)]
        if len(contengono) == 1:
            return contengono[0], None
        punteggi = sorted(((difflib.SequenceMatcher(None, nome, normalizza(c["nome"])).ratio(), c) for c in chat),
                          key=lambda x: -x[0])
        if not punteggi or punteggi[0][0] < 0.5:
            return None, risposta(errore_utente(f"Nessuna chat si chiama '{nome}'."), "errore_utente")
        migliore, c = punteggi[0]
        secondo = punteggi[1][0] if len(punteggi) > 1 else 0
        if migliore < SOGLIA_CERTEZZA or secondo > migliore - 0.05:
            nomi = ", ".join(x[1]["nome"] for x in punteggi[:3])
            return None, risposta(incerto(f"Non sono sicuro al 90% della chat. Simili: {nomi}. Usa il nome esatto."), "incerto")
        return c, None

    def wa_chat(self, m):
        c, errore = self._trova_chat(m["n"])
        if errore:
            return errore
        quanti = max(10, min(int(c.get("non_letti") or 0), 30))
        msg = self.s["wa"](f"messaggi?chat={urllib.parse.quote(c['id'])}&n={quanti}&foto=1")
        if not msg:
            return risposta(f"Nessun messaggio con {c['nome']}.")
        righe, immagini, sondaggio, audio = [], [], None, []
        for x in msg[-quanti:]:
            chi = "Tu" if x.get("da_me") else (x.get("autore") or c["nome"])
            righe.append(f"{chi}: {x.get('testo') or '[media]'}")
            if x.get("tipo") in ("ptt", "audio") and x.get("vocale"):  # vocali: li ascolti su JV
                audio.append({"nome": f"🎤 Vocale da {chi}", "url": "/vocali/" + x["vocale"]})
            if x.get("tipo") in ("image", "sticker") and x.get("foto"):  # foto e sticker: te li faccio vedere
                immagini.append({"nome": f"{'Sticker' if x['tipo'] == 'sticker' else 'Foto'} da {chi}", "url": "/api/wa_foto/" + x["foto"],
                                 "immagine": True, "didascalia": re.sub(r"^\[(Foto|Sticker)\]\s*", "", x.get("testo") or "")})
            if x.get("sondaggio") and not x.get("da_me"):
                s = x["sondaggio"]
                sondaggio = {"id": x["id"], "domanda": s.get("domanda"), "opzioni": s.get("opzioni"), "multipla": s.get("multipla"),
                             "chat_nome": c["nome"], "diretto": True}
        extra = {"immagini": immagini[-8:]} if immagini else {}
        if audio:
            extra["audio"] = audio[-8:]
        if sondaggio:
            extra["sondaggio"] = sondaggio
        coda = (f"\n📷 {len(immagini[-8:])} tra foto e sticker qui sotto." if immagini else "") + \
            (f"\n🎤 {len(audio[-8:])} vocali: premi ▶ per ascoltarli." if audio else "") + \
            (f"\n🗳️ C'è un sondaggio: «{sondaggio['domanda']}» – tocca una risposta per votare." if sondaggio else "") + \
            "\n💬 Tocca «Leggi tutta la chat» per scorrere tutti i messaggi."
        extra["azioni"] = [{"testo": f"💬 Leggi tutta la chat {c['nome']}", "apri_chat": {k: c.get(k) for k in ("id", "nome", "gruppo")}}]
        return risposta(f"Ultimi messaggi con {c['nome']}:\n" + "\n".join(righe) + coda, whatsapp="leggi", **extra)

    RX_COMPITO = re.compile(
        r"^(conta|contare|elenca|elencare|scrivi(gli|le)?|fai|calcola|genera|crea|componi|inventa|racconta|spiega|traduci|"
        r"riassumi|preparagli|preparale|una poesia|una barzelletta|una canzone|un riassunto|un elenco|la tabellina|"
        r"i numeri|tutti i numeri|il meteo|il risultato|le istruzioni|la lista|l'elenco|che tempo|quanto fa|il tempo)\b", re.I)

    NUMERI_PAROLE = {"zero": 0, "uno": 1, "un": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7,
                     "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "tredici": 13, "quattordici": 14,
                     "quindici": 15, "sedici": 16, "diciassette": 17, "diciotto": 18, "diciannove": 19}
    DECINE = {"venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50, "sessanta": 60, "settanta": 70, "ottanta": 80, "novanta": 90}

    @classmethod
    def _parola_in_numero(cls, p):
        """'cento' -> 100, 'ventitre' -> 23, 'duecentocinquanta' -> 250, 'mille' -> 1000 (fino a 9999)."""
        p = p.lower().replace("é", "e").replace("è", "e")
        if p.isdigit():
            return int(p)
        tot = 0
        m = re.match(r"^(\w*?)mil(?:le|a)(.*)$", p)
        if m:
            tot += (cls._parola_in_numero(m.group(1)) if m.group(1) else 1) * 1000
            p = m.group(2)
        m = re.match(r"^(\w*?)cento(.*)$", p)
        if m:
            tot += (cls._parola_in_numero(m.group(1)) if m.group(1) else 1) * 100
            p = m.group(2)
        if not p:
            return tot
        for d, v in cls.DECINE.items():
            radice = d[:-1]
            if p.startswith(d) or p.startswith(radice):
                resto = p[len(d):] if p.startswith(d) else p[len(radice):]
                return tot + v + (cls.NUMERI_PAROLE.get(resto, None) if resto else 0) if (not resto or resto in cls.NUMERI_PAROLE) else None
        return tot + cls.NUMERI_PAROLE[p] if p in cls.NUMERI_PAROLE else None

    def _contenuto_messaggio(self, richiesta):
        """Se il testo e' un COMPITO ("conta da 1 a 100", "una poesia sul mare", "che tempo fa domani"),
        lo esegue e restituisce (contenuto, provenienza); altrimenti (testo, "letterale")."""
        r = richiesta.strip()
        if not self.RX_COMPITO.match(r):
            return r, "letterale"
        # numeri scritti in lettere -> cifre ("da uno a cento" -> "da 1 a 100")
        r = re.sub(r"\b(?:da|dal|dall'|a|al|fino a|fino al|del)\s+([a-zàèéìòù]+)\b",
                   lambda x: x.group(0).replace(x.group(1), str(self._parola_in_numero(x.group(1))))
                   if self._parola_in_numero(x.group(1)) is not None else x.group(0), r, flags=re.I)
        m = re.search(r"numeri (?:da|dall'?|dal) ?(-?\d+) (?:a|al|fino a|fino al) (-?\d+)", r, re.I) or \
            re.search(r"^conta(?:re)? (?:da|dall'?|dal) ?(-?\d+) (?:a|al|fino a|fino al) (-?\d+)", r, re.I) or \
            re.search(r"^conta(?:re)? fino a (\d+)()", r, re.I)
        if m:
            a = int(m.group(1)) if m.group(2) else 1
            b = int(m.group(2) or m.group(1))
            passo = 1 if b >= a else -1
            if abs(b - a) > 5000:
                return None, "troppo"
            return ", ".join(str(x) for x in range(a, b + passo, passo)), "calcolo"
        m = re.search(r"tabellina del (\d+)", r, re.I)
        if m:
            n = int(m.group(1))
            return "\n".join(f"{n} x {k} = {n * k}" for k in range(1, 11)), "calcolo"
        # e' un comando di Jarvis? (meteo, calcoli, agenda...)
        prova = re.sub(r"^(il risultato di|il meteo di|il tempo di)\s+", "", r, flags=re.I)
        try:
            ris = self._esegui(prova, 1)
            if ris.get("esito") == "ok" and ris.get("testo"):
                return ris["testo"], "comando"
        except Exception:
            pass
        import intelligenza

        if intelligenza.ia_disponibile():
            testo = intelligenza.chiedi_ia([
                {"role": "system", "content": intelligenza.personalita_jv() + " Scrivi SOLO il testo del messaggio WhatsApp "
                 "che Riccardo vuole mandare, pronto da inviare, senza commenti prima o dopo e senza virgolette."},
                {"role": "user", "content": r}])
            if testo:
                return testo.strip().strip('"«»'), "ia"
        return r, "letterale"

    def _manda_whatsapp(self, c, richiesta):
        contenuto, origine = self._contenuto_messaggio(richiesta)
        if origine == "troppo":
            return risposta(errore_utente("Troppi numeri: WhatsApp non è un elenco telefonico. Massimo 5000."), "errore_utente")
        anteprima = contenuto if len(contenuto) <= 160 else contenuto[:160] + "…"
        import preferenze

        if origine == "ia" and preferenze.leggi().get("conferma_ia", True):
            self.in_attesa = ("wa", c["id"], c["nome"], contenuto)
            return risposta(f"Ecco cosa manderei a {c['nome']}:\n«{contenuto}»\nLo mando? Rispondi «sì» o «no».", "incerto")
        self.s["wa"]("invia", {"chat": c["id"], "testo": contenuto})
        return risposta(f"Inviato a {c['nome']}: «{anteprima}»", whatsapp="invia")

    RX_VERBO_WA = re.compile(
        r"\b(scriv\w*|scirv\w*|srciv\w*|mand\w*|mnad\w*|invi\w*|inoltr\w*|di'|dì|dici|digli|dille|ditegli|avvis\w*|"
        r"fai sapere|fagli sapere|falle sapere|rispond\w*|messag+i\w*|mesag+i\w*|whats?app\w*|wapp|wa|sms)\b", re.I)
    RIEMPITIVI_WA = re.compile(
        r"\b(puoi|potresti|riesci a|vorrei che|voglio che|per favore|perfavore|per piacere|jv|jarvis|ehi|dai|"
        r"un messaggio|il messaggio|messaggio|messaggino|un whatsapp|un wa|su whatsapp|con whatsapp|via whatsapp|su wa|"
        r"in privato|in chat)\b", re.I)

    def _chat_nella_frase(self, frase):
        """Trova nella frase il nome di una chat. (chat, inizio, fine) oppure (None, errore, None)."""
        try:
            chat = self.s["wa"]("chat?n=300")
        except Exception as e:
            return None, risposta(f"WhatsApp non collegato o servizio spento ({e}). Collegalo: ⚙ → Collega WhatsApp.", "errore"), None
        parole = [(mm.group(0), mm.start(), mm.end()) for mm in re.finditer(r"[\wÀ-ÿ']+", frase)]
        trovate = []
        for c in chat:
            nome = normalizza(c["nome"]).split()
            if not nome:
                continue
            for i, (w, a, _) in enumerate(parole):
                if normalizza(w) != nome[0] or len(normalizza(w)) < 2:
                    continue
                k = 1  # quante parole del nome ci sono di seguito (es. "Marco Rossi")
                while k < len(nome) and i + k < len(parole) and normalizza(parole[i + k][0]) == nome[k]:
                    k += 1
                prima = normalizza(parole[i - 1][0]) if i else ""
                punti = k * 2 + (1 if prima in ("a", "ad", "al", "alla", "per", "avvisa", "dì", "di") else 0)
                trovate.append((punti, k == len(nome), c, a, parole[i + k - 1][2]))
        if not trovate:
            return None, None, None
        trovate.sort(key=lambda x: (-x[0], -x[1]))
        migliori = [x for x in trovate if x[0] == trovate[0][0]]
        diverse = {x[2]["id"] for x in migliori}
        if len(diverse) > 1:  # "Marco" ma ci sono "Marco Rossi" e "Marco Bianchi"
            nomi = ", ".join(sorted({x[2]["nome"] for x in migliori})[:4])
            return None, risposta(incerto(f"Quale? Ho più chat con quel nome: {nomi}. Dimmi il nome completo."), "incerto"), None
        _, _, c, a, b = migliori[0]
        return c, a, b

    def wa_intuito(self, frase):
        """Capisce 'manda messaggio a marco ciao', 'scrivi ciao a marco', 'avvisa mamma che arrivo',
        'puoi mandare a marco su whatsapp con scritto ci vediamo'... Restituisce None se non e' un messaggio."""
        if not self.RX_VERBO_WA.search(frase):
            return None
        # leggere non e' scrivere: "ho messaggi da marco?", "cosa mi ha scritto marco"
        if re.search(r"\b(leggi\w*|letto|ricevut\w*|arrivat\w*|ci sono|ho (dei |nuovi )?messaggi|hai (dei |nuovi )?messaggi|"
                     r"mi ha scritto|ha scritto|chi mi|ultimi messaggi|messaggi (di|da) )", frase, re.I):
            return None
        c, a, b = self._chat_nella_frase(frase)
        if c is None:
            return a  # None (nessun nome di chat: non e' un messaggio) oppure la risposta d'errore/dubbio
        # testo = la frase senza verbo, nome della chat e riempitivi
        resto = re.sub(r"\b(a|ad|al|alla|per)\s*$", "", frase[:a].strip(), flags=re.I) + " " + frase[b:]
        resto = self.RIEMPITIVI_WA.sub(" ", resto)
        resto = self.RX_VERBO_WA.sub(" ", resto)
        resto = re.sub(r"^\s*(a|ad|al|alla|per|e|di|gli|le|lo|mi)\b", " ", resto.strip(), flags=re.I)
        resto = re.sub(r"\s+", " ", resto).strip(" :,;.-")
        resto = re.sub(r"^(che dice|che|con scritto|con il testo|dicendo che|dicendogli che|dicendole che|dicendo|di)\s+", "", resto, flags=re.I)
        resto = resto.strip(" '\"«»“”:")
        if not resto:
            self.in_attesa = ("testo_wa", c)
            return risposta(f"Cosa scrivo a {c['nome']}?", "incerto")
        return self._manda_whatsapp(c, resto)

    def wa_scrivi_libero(self, m):
        """'scrivi a Marco Rossi conta da 1 a 100': prova 3, 2, 1 parole come nome della chat."""
        parole = m["resto"].strip().split()
        for k in (3, 2, 1):
            if len(parole) <= k:
                continue
            c, errore = self._trova_chat(" ".join(parole[:k]))
            if c:
                testo = re.sub(r"^(che|di|con scritto|dicendo che|dicendogli che|dicendole che)\s+", "", " ".join(parole[k:]).lstrip(":,- "), flags=re.I)
                return self._manda_whatsapp(c, testo)
        return self.wa_intuito(m.string) or risposta(
            errore_utente("A chi lo mando? Non trovo la chat. Esempio: 'scrivi a Marco: arrivo'."), "errore_utente")

    def wa_scrivi(self, m):
        testo = m["t"].strip()
        if not testo:
            return risposta(errore_utente(f"Cosa devo scrivere a {m['n'].strip()}? Il messaggio è vuoto."), "errore_utente")
        c, errore = self._trova_chat(m["n"])
        if errore:
            # es. "scrivi a Marco una poesia di natale": il nome era piu' corto, riprovo leggendo parola per parola
            resto = re.sub(r"^.*?\ba\s+", "", m.string, count=1)
            libero = self.wa_scrivi_libero(re.match(r"(?P<resto>.+)", resto))
            return libero if libero.get("esito") != "errore_utente" else errore
        return self._manda_whatsapp(c, testo)

    # ------------------------------ Teams ------------------------------
    def teams(self, _m):
        r = self.s["teams"]()
        msgs = r["messaggi"]
        testo = "Nessun nuovo messaggio dei professori su Teams." if not msgs else (
            f"{len(msgs)} nuovi messaggi su Teams. " + " ".join(f"{x['da']}, {x['dove']}: {x['testo'][:300]}." for x in msgs[:6]))
        if r.get("avvisi"):
            testo += " " + " ".join(r["avvisi"])
        return risposta(testo, messaggi_teams=msgs)

    # ------------------------------ Meccanica ------------------------------
    def meccanica(self, m):
        q = m["q"].strip()
        if not q:
            return risposta(errore_utente("Quale domanda di meccanica?"), "errore_utente")
        testo, brani = self.s["meccanica"](q)
        esito = "ok" if brani else "incerto"
        return risposta(testo, esito, fonti=[{"manuale": b["manuale"], "sezione": b["sezione"]} for b in brani])

    # ------------------------------ Promemoria / note ------------------------------
    def ricorda(self, m):
        quando, cosa = extra.interpreta_quando(m["q"])
        if quando is None:
            return risposta(errore_utente("Orario non valido. Es. 'tra 20 minuti', 'alle 18:30', 'domani alle 8'."), "errore_utente")
        if not cosa:
            return risposta(errore_utente("Ricordarti cosa? Non l'hai detto."), "errore_utente")
        extra.aggiungi_promemoria(quando, cosa)
        giorno = "oggi" if quando.date() == datetime.now().date() else "domani" if (quando.date() - datetime.now().date()).days == 1 else quando.strftime("%d/%m")
        return risposta(f"Promemoria: {giorno} alle {quando:%H:%M}, {cosa}.")

    def lista_promemoria(self, _m):
        lista = extra.promemoria()
        if not lista:
            return risposta("Nessun promemoria.")
        return risposta("; ".join(f"{datetime.fromisoformat(p['quando']):%d/%m %H:%M} {p['testo']}" for p in lista) + ".")

    def annota(self, m):
        testo = m["t"].strip()
        if not testo:
            return risposta(errore_utente("Annotare cosa? Nota vuota."), "errore_utente")
        n = extra.aggiungi_nota(testo)
        return risposta(f"Annotato. Note salvate: {n}.")

    def leggi_note(self, _m):
        n = extra.note()
        if not n:
            return risposta("Nessuna nota.")
        return risposta(" ".join(f"{i}. {x['testo']}." for i, x in enumerate(n, 1)))

    def non_disturbare(self, m):
        ore = 1.0
        if m["n"]:
            n = extra._numero(m["n"])
            if n is None or n <= 0:
                return risposta(errore_utente("Durata non valida. Es. 'non disturbare per 2 ore'."), "errore_utente")
            ore = n if m["u"].startswith("or") else n / 60
        return self.s["non_disturbare"](ore)

    # ------------------------------ Memoria ------------------------------
    def impara(self, m):
        fatto = m["f"].strip()
        if len(fatto.split()) < 2:
            return risposta(errore_utente("Ricordare cosa? Scrivi un fatto intero, es. 'ricorda che la mia moto è una Honda'."), "errore_utente")
        f = memoria.aggiungi_fatto(fatto[0].upper() + fatto[1:])
        if f is None:
            return risposta("Lo sapevo già.")
        self.s["ricarica"]()
        return risposta(f"Memorizzato: {f['testo']}")

    def stato_servizi(self, m=None):
        """Risponde con lo stato VERO dei collegamenti (non inventa)."""
        import intelligenza

        frase = normalizza(m.group(0)) if m else ""
        tutto = not re.search(r"agenda|calendario|classe ?viva|registro|teams|whatsapp|posta|gmail|mail|alexa|ollama|\bia\b|intelligenza|compiti|spam", frase)
        righe = []

        def vuole(*parole):
            return tutto or any(re.search(p, frase) for p in parole)

        def quando(iso):
            try:
                d = datetime.fromisoformat(iso)
            except (TypeError, ValueError):
                return "mai"
            minuti = int((datetime.now() - d).total_seconds() // 60)
            return "adesso" if minuti < 1 else f"{minuti} minuti fa" if minuti < 120 else d.strftime("%d/%m alle %H:%M")

        try:
            import calendario_auto

            es = calendario_auto.esiti()
            aggiunti = calendario_auto.ultimi(50)
        except Exception:
            es, aggiunti = {}, []
        token_google = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.json"))
        if vuole(r"classe ?viva", r"registro", r"agenda", r"calendario", r"compiti"):
            import classeviva

            if not classeviva.configurato():
                righe.append("❌ ClasseViva: non collegato. Pannello (localhost:8080/pannello) → Compiti → inserisci "
                             "codice e password → Collega ClasseViva.")
            else:
                e = es.get("classeviva", {})
                if e.get("errore"):
                    righe.append(f"⚠️ ClasseViva: collegato, ma l'ultimo controllo ({quando(e.get('ora'))}) ha dato errore: {e['errore']}")
                else:
                    da_cv = [v for v in aggiunti if str(v.get("origine") or "").startswith(("cv-", "interr-cv"))]
                    righe.append(f"✅ ClasseViva: collegato. Ultimo controllo dell'agenda: {quando(es.get('scuola', {}).get('ora'))}. "
                                 f"Ho messo in calendario {len(da_cv)} cose da ClasseViva"
                                 + (": " + "; ".join(v["titolo"] for v in da_cv[:4]) if da_cv else "") + ".")
        if vuole(r"agenda", r"calendario"):
            if not token_google:
                righe.append("❌ Google Calendar: non collegato (fai l'accesso a Google con avvia_jarvis.bat, opzione 1).")
            else:
                righe.append(f"✅ Google Calendar: collegato. Cose che ci ho messo io: {len(aggiunti)}"
                             + (f" (l'ultima: {aggiunti[0]['titolo']})" if aggiunti else "") + ". Controllo ogni 15 minuti.")
        if vuole(r"teams"):
            import teams_reader

            if not teams_reader.configurato():
                righe.append("❌ Teams: non collegato (manca TEAMS_CLIENT_ID in config.py: GUIDA, Fase 12).")
            else:
                e = es.get("teams", {})
                righe.append("⚠️ Teams: errore all'ultimo controllo: " + e["errore"] if e.get("errore") else "✅ Teams: collegato.")
        if vuole(r"whatsapp"):
            try:
                st = self.s["wa"]("stato")
                pronto = st.get("pronto") or st.get("stato") in ("pronto", "connesso", "CONNECTED")
                righe.append("✅ WhatsApp: collegato." if pronto else "⚠️ WhatsApp: servizio acceso ma non collegato (scansiona il QR).")
            except Exception:
                righe.append("❌ WhatsApp: servizio spento (finestra 'JARVIS - WhatsApp').")
        if vuole(r"posta", r"gmail", r"mail", r"spam"):
            righe.append("✅ Gmail: collegato. Smistamento spam: " + ("acceso" if getattr(config, "GMAIL_SPAM_AUTOMATICO", False) else "spento") + "."
                         if token_google else "❌ Gmail: non collegato (avvia_jarvis.bat, opzione 1).")
        if vuole(r"alexa"):
            cookie = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dati", "alexa_cookie.json")
            righe.append("✅ Alexa: accesso fatto." if os.path.exists(cookie) else
                         "❌ Alexa: accesso non fatto (dal PC apri 127.0.0.1:3456 e accedi ad Amazon).")
        if vuole(r"ollama", r"\bia\b", r"intelligenza") or tutto:
            righe.append(f"✅ IA: attiva ({getattr(config, 'MODELLO_OLLAMA', '')})." if intelligenza.ia_disponibile()
                         else f"❌ IA: {intelligenza.perche_niente_ia()}.")
        elenco = "\n".join(righe) or "Non so a quale collegamento ti riferisci."
        if m and intelligenza.ia_disponibile():  # risposta "umana" di Ollama, basata sullo stato appena controllato
            testo = intelligenza.chiacchiera(
                f"{m.group(0)}\n\n(STATO CONTROLLATO ADESSO, usa solo questo per rispondere, breve e col tuo carattere:\n{elenco})",
                getattr(self, "storia", []))
            if testo and not testo.startswith("Dati insufficienti"):
                return risposta(testo + "\n\n" + elenco, ia=True)
        return risposta(elenco)

    def idea_nuova(self, m):
        import idee

        v = idee.aggiungi(m["t"])
        n = len([x for x in idee.elenco() if not x["fatto"]])
        return risposta(f"📝 Segnato tra le idee e i miglioramenti: «{v['testo']}». Ne hai {n} da fare (menu ☰ → 📝 Idee).")

    def idee_elenco(self, m=None):
        import idee

        lista = idee.elenco()
        if not lista:
            return risposta("Nessuna idea segnata. Scrivi «idea: ...» per aggiungerne una.")
        da_fare = [x for x in lista if not x["fatto"]]
        fatte = [x for x in lista if x["fatto"]]
        righe = [f"☐ {x['testo']}" for x in da_fare] + [f"☑ {x['testo']}" for x in fatte[-5:]]
        return risposta(f"📝 Idee e miglioramenti ({len(da_fare)} da fare):\n" + "\n".join(righe))

    def battuta(self, m=None):
        import intrattenimento

        return risposta(intrattenimento.battuta(), meme=__import__("random").choice(["risata", "boom", "huh", "siuuu", "gattoballa", "sus"]))

    # domande su problemi/configurazione: cerco nella guida di Jarvis, poi l'IA
    RX_AIUTO_TECNICO = re.compile(
        r"\b(come (collego|si collega|faccio|si fa|installo|si installa|configuro|attivo|apro|imposto|aggiorno|risolvo|sistemo|"
        r"tolgo|metto|uso|connetto|abilito|disattivo|cambio)|non (funziona|va|parte|si apre|si collega|si vede|trovo|riesco|risponde|sento)|"
        r"errore|problema|bloccat\w*|si blocca|crash|installazione|configurazione|impostazioni)\b", re.I)

    def aiuto_tecnico(self, frase):
        """Problemi e domande tipo 'come collego X a Y': sezioni della guida di Jarvis + IA (anche conoscenze generali)."""
        import math
        import os as _os
        from collections import Counter

        import intelligenza
        from meccanica import _parole

        cartella = _os.path.dirname(_os.path.abspath(__file__))
        sezioni = []
        for nome in ("INIZIA_QUI.md", "GUIDA.md", "DA_FARE.md"):
            try:
                testo = open(_os.path.join(cartella, nome), encoding="utf-8").read()
            except OSError:
                continue
            for pezzo in re.split(r"\n(?=#{2,3} )", testo):
                if len(pezzo.strip()) > 40:
                    sezioni.append((nome, pezzo.strip()[:3000]))
        docs = [Counter(_parole(s)) for _, s in sezioni]
        titoli = [set(_parole(s.split("\n", 1)[0])) for _, s in sezioni]
        df = Counter()
        for d in docs:
            df.update(d.keys())
        n = len(docs) or 1
        media = sum(sum(d.values()) for d in docs) / n or 1
        termini = set(_parole(frase, con_sinonimi=True))

        def punteggio(i):
            d, lung = docs[i], sum(docs[i].values()) or 1
            s = 0.0
            for t in termini:
                if not d.get(t):
                    continue
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * d[t] * 2.2 / (d[t] + 1.2 * (0.25 + 0.75 * lung / media))
                if t in titoli[i]:
                    s += idf * 2.5  # la parola e' nel titolo della sezione: e' proprio quell'argomento
            return s

        punti = sorted(((punteggio(i), i) for i in range(len(docs))), reverse=True)[:3]
        scelte = [sezioni[i] for p, i in punti if p > 2]
        guida = "\n\n".join(f"[{f}]\n{s}" for f, s in scelte)
        if not intelligenza.ia_disponibile():
            if scelte:
                return risposta("Dalla guida di Jarvis:\n" + scelte[0][1][:1200], "incerto")
            return None
        r = intelligenza.chiedi_ia([
            {"role": "system", "content": (
                intelligenza.personalita_jv() + " Riccardo ti chiede aiuto per un problema tecnico o per collegare/configurare "
                "qualcosa. Rispondi in italiano con PASSAGGI NUMERATI chiari. Se le SEZIONI DELLA GUIDA DI JARVIS riguardano la "
                "domanda, usale (sono la fonte giusta per Jarvis, JV, Rabbit R1, WhatsApp, Ollama, Teams, ClasseViva, Alexa). "
                "Se la domanda riguarda altro, rispondi con le tue conoscenze e scrivi alla fine 'Non verificato: controlla sul sito "
                "ufficiale.' Non inventare menu o pulsanti di cui non sei sicuro.")},
            {"role": "user", "content": f"DOMANDA: {frase}\n\nSEZIONI DELLA GUIDA DI JARVIS:\n{guida or '(nessuna pertinente)'}"}])
        if not r:
            return None
        return risposta(r, "ok" if scelte else "incerto", ia=True,
                        fonti=[{"manuale": f, "sezione": s.split(chr(10))[0][:60]} for f, s in scelte])

    def fai_compiti(self, m=None):
        """Svolge SUBITO i compiti di Teams/ClasseViva non ancora fatti (in sottofondo: i file arrivano qui e su WhatsApp)."""
        import compiti
        import compiti_auto

        try:
            compiti.scansiona()
        except Exception:
            pass
        fatti = compiti_auto.gia_fatti()
        da_fare = [b for b in compiti.bozze() if b.get("fonte") in ("teams_chat", "teams_compito", "classeviva", "posta_scuola")
                   and b["id"] not in fatti]
        if not da_fare:
            return risposta("Nessun compito nuovo da svolgere: quelli che ho trovato li ho già fatti o mandati a Claude. "
                            "Scrivi /compiti per il PDF con tutti i compiti.")
        self.s["svolgi_compiti"](da_fare)
        return risposta(f"📚 Mi metto al lavoro su {len(da_fare)} compiti: " + ", ".join(b["titolo"] for b in da_fare[:5])
                        + ". Ogni file ti arriva qui e su WhatsApp appena è pronto (pochi minuti l'uno). Se Ollama non ce la fa "
                          "in 8 minuti, lo passo a Claude.")

    def vota_sondaggio(self, m=None):
        import sondaggi

        lista = sondaggi.in_attesa()
        if not lista:
            return risposta("Nessun sondaggio WhatsApp da votare.")
        s = lista[-1]  # il piu' recente
        scelta = (m.groupdict().get("s") if m else None) or ""
        if not scelta:
            return risposta(sondaggi.testo(s), sondaggio={k: s.get(k) for k in ("id", "domanda", "opzioni", "multipla", "chat_nome")})
        scelte = sondaggi.trova_scelte(s, scelta)
        if not scelte:
            return risposta(errore_utente("Quella risposta non c'è.") + "\n" + sondaggi.testo(s), "errore_utente")
        try:
            sondaggi.vota(s["id"], scelte, self.s["wa"])
        except Exception as e:
            return risposta(f"Non sono riuscito a votare: {e}", "errore")
        return risposta(f"🗳️ Votato «{', '.join(scelte)}» nel sondaggio «{s.get('domanda', '')}».", whatsapp="invia")

    def pdf_compiti(self, m=None):
        """/compiti: PDF con tutti i compiti di ClasseViva + le pagine del libro; in piu' i compiti gia' fatti in Word/Excel."""
        import threading

        import libri_scuola

        p = libri_scuola.pronto()
        if p:  # preparato in anticipo: arriva subito; intanto controllo se c'e' qualcosa di nuovo
            threading.Thread(target=lambda: libri_scuola.prepara_in_anticipo(), daemon=True).start()
            pdf, riepilogo, digitali, avvisi = p["pdf"], p["riepilogo"], p["digitali"], p["avvisi"]
        else:
            try:
                p = libri_scuola.prepara_in_anticipo()
                pdf, riepilogo, digitali, avvisi = p["pdf"], p["riepilogo"], p["digitali"], p["avvisi"]
            except Exception as e:
                return risposta(f"Non riesco a preparare i compiti: {e}", "errore")
        try:
            import compiti_auto

            in_corso = compiti_auto.in_lavorazione()
        except Exception:
            in_corso = []
        righe = []
        if pdf:
            n = riepilogo.count("\n\n") if riepilogo else 0
            righe.append(f"📚 Ecco il PDF con tutti i compiti e le pagine del libro: {pdf['nome']}.")
        else:
            righe.append("📚 " + riepilogo)
        if digitali:
            righe.append("Compiti già svolti da me (Word/Excel/PDF): " + ", ".join(f["nome"] for f in digitali) + ".")
        if avvisi:
            righe.append("⚠️ " + "; ".join(avvisi) + ". Mettile nella cartella «libri di scuola» della materia.")
        if in_corso:
            righe.append("⏳ Sto ancora preparando: " + ", ".join(in_corso) + ". Ti arrivano qui appena pronti.")
        if p and p.get("ora"):
            righe.append(f"(Preparato alle {p['ora'][11:16]})")
        file_principale = pdf or (digitali[0] if digitali else None)
        altri = digitali if pdf else digitali[1:]
        return risposta("\n".join(righe), **({"file": file_principale} if file_principale else {}),
                        **({"altri_file": altri} if altri else {}))

    def togli_calendario(self, m):
        import calendario_auto

        try:
            voce = calendario_auto.rimuovi(m["cosa"])
        except Exception as e:
            return risposta(f"Calendario non raggiungibile: {e}", "errore")
        if not voce:
            return risposta(errore_utente("Non trovo niente del genere tra le cose che ho messo io in calendario. "
                                          "Chiedimi «cosa hai messo nel calendario»."), "errore_utente")
        return risposta(f"Tolto dal calendario: {voce['titolo']} – {calendario_auto.quando_leggibile(voce)}.")

    def calendario_aggiunti(self, m=None):
        import calendario_auto

        elenco = calendario_auto.ultimi(12)
        if not elenco:
            return risposta("Non ho ancora messo niente nel calendario.")
        return risposta("Ultime cose che ho messo nel calendario:\n" + "\n".join(
            f"• {v['titolo']} – {calendario_auto.quando_leggibile(v)}" for v in elenco))

    def spam_spostati(self, m=None):
        import gmail_spam

        elenco = gmail_spam.ultimi_spostati(15)
        if not elenco:
            return risposta("Nessuna email spostata nello spam finora.")
        righe = []
        for n, x in enumerate(elenco, 1):
            nome = x["da"].split("<")[0].strip(' "') or x["da"]
            righe.append(f"{n}. {nome} – {x['oggetto'][:60]} ({x['motivo']})")
        return risposta("Ultime email messe nello spam:\n" + "\n".join(righe) +
                        "\nSe una non andava, di' «non è spam» e il numero.")

    def non_spam(self, m):
        import gmail_spam

        try:
            x = gmail_spam.non_spam(int(m["n"]))
        except Exception as e:
            return risposta(f"Gmail non raggiungibile: {e}", "errore")
        if not x:
            return risposta(errore_utente("Numero non valido: guarda l'elenco con «mail messe nello spam»."), "errore_utente")
        return risposta(f"Rimessa in Posta in arrivo: «{x['oggetto'][:60]}». Da {x['da'].split('<')[0].strip()} non sposto più niente.")

    def smista_posta(self, m=None):
        import gmail_spam

        try:
            spostati = gmail_spam.smista()
        except Exception as e:
            return risposta(f"Gmail non raggiungibile: {e}", "errore")
        if not spostati:
            return risposta("Posta in arrivo già pulita: niente da spostare.")
        return risposta(f"Fatto: {len(spostati)} email automatiche spostate nello spam "
                        "(pubblicità, newsletter, notifiche). Banca, ordini Amazon e persone sono rimasti.")

    def argomenti_manuali(self, m=None):
        esperto = self.s.get("esperto")
        if not esperto:
            return risposta("Manuali non disponibili.", "errore")
        elenco = esperto.argomenti_manuali()
        if not elenco:
            return risposta("Non ho manuali: mettili (PDF, Word o .txt) nella cartella 'manuali'.", "incerto")
        righe = [f"• {m.replace('_', ' ')}: {', '.join(a) or 'argomento non riconosciuto'}" for m, a in sorted(elenco.items())]
        return risposta(f"Ho {len(elenco)} manuali, divisi per argomento:\n" + "\n".join(righe))

    def importa_documenti(self, m):
        return risposta(memoria.importa_cartella(dopo=self.s["ricarica"]))

    def stato_importazione(self, m):
        return risposta(memoria._riassunto())

    def dimentica(self, m):
        n = memoria.dimentica(m["f"])
        if not n:
            return risposta(errore_utente(f"Non ho nessun fatto che contenga '{m['f'].strip()}'."), "errore_utente")
        self.s["ricarica"]()
        return risposta(f"Dimenticati {n} fatti.")

    def insegna_comando(self, m):
        frase, comando = m["a"].strip(" '\""), m["b"].strip(" '\"")
        if not frase or not comando:
            return risposta(errore_utente("Formato: 'quando dico <frase> intendi <comando>'."), "errore_utente")
        if normalizza(frase) == normalizza(comando):
            return risposta(errore_utente("Frase e comando sono uguali. Geniale."), "errore_utente")
        if not self.riconosce(comando):
            return risposta(errore_utente(f"Il comando '{comando}' non lo conosco. Insegnami solo comandi che esistono (scrivi 'aiuto')."), "errore_utente")
        memoria.aggiungi_alias(frase, comando)
        return risposta(f"Imparato: quando dici '{frase}' eseguo '{comando}'.")

    def dimentica_comando(self, m):
        n = memoria.elimina_alias(m["a"].strip(" '\""))
        if not n:
            return risposta(errore_utente(f"Non conosco nessun comando '{m['a'].strip()}'."), "errore_utente")
        return risposta("Comando dimenticato.")

    def cosa_hai_imparato(self, _m):
        f, a, d = memoria.fatti(), memoria.alias(), memoria.documenti()
        testo = f"Ho imparato {len(f)} fatti, {len(a)} comandi e {len(d)} documenti."
        if f:
            testo += " Ultimi fatti: " + " ".join(x["testo"].rstrip(".") + "." for x in f[-5:])
        return risposta(testo)

    @staticmethod
    def _fonte(t):
        """Domande personali ('la mia moto', 'il mio prof') solo dalla memoria, mai dai manuali."""
        # "mi spieghi...", "ci sono..." non sono domande su di me
        return "memoria" if re.search(r"\b(mio|mia|miei|mie|me|io|ho)\b", t) else None

    def chiedi(self, domanda):
        if not domanda.strip():
            return risposta(errore_utente("Quale domanda?"), "errore_utente")
        testo, brani = self.s["chiedi"](domanda, solo=self._fonte(normalizza(domanda)))
        return risposta(testo, "ok" if brani else "incerto",
                        fonti=[{"manuale": b["manuale"], "sezione": b["sezione"]} for b in brani])

    # ------------------------------ Foto e video ------------------------------
    def mostra_media(self, m):
        import media

        trovati = media.cerca(m["q"])
        if not trovati:
            return risposta(incerto(f"Nessuna foto o video con una descrizione che corrisponda al 90% a '{m['q'].strip()}'."), "incerto")
        return risposta(f"Trovati {len(trovati)}: " + "; ".join(x["descrizione"] for x in trovati[:5]) + ".",
                        azione_pannello="media", media=[x["id"] for x in trovati])

    # ------------------------------ Chrome ------------------------------
    def chrome(self, op, **parametri):
        return self.msi("chrome", {"op": op, **{k: v for k, v in parametri.items() if v is not None}})

    def chrome_clicca(self, m):
        testo = m["t"].strip(" '\"")
        if testo in ("invio", "enter"):
            return self.chrome("invio")
        return self.chrome("clicca", testo=testo)

    def chrome_digita(self, m):
        testo = m["t"].strip()
        if not testo:
            return risposta(errore_utente("Digitare cosa?"), "errore_utente")
        return self.chrome("digita", testo=testo, invio=bool(m["invio"]))

    # ------------------------------ GitHub ------------------------------
    def gh(self, funzione):
        import github_jarvis as g

        try:
            esito = funzione(g)
        except g.ErroreGitHub as e:
            return risposta(str(e), "errore")
        return esito if isinstance(esito, dict) else risposta(esito)

    def gh_notifiche(self):
        def f(g):
            n = [x for x in g.notifiche() if x["non_letta"]]
            if not n:
                return "Nessuna notifica GitHub non letta."
            return f"{len(n)} notifiche GitHub: " + "; ".join(f"{x['repo']}: {x['titolo']}" for x in n[:6]) + "."
        return self.gh(f)

    def gh_repo(self):
        return self.gh(lambda g: (lambda r: f"{len(r)} repository. Aggiornati di recente: "
                                  + ", ".join(x["nome"].split("/")[1] for x in r[:8]) + ".")(g.repository(30)))

    def gh_elenco(self, tipo):
        def f(g):
            lista = g.issue_aperte() if tipo == "issue" else g.pr_aperte()
            nome = "issue" if tipo == "issue" else "pull request"
            if not lista:
                return f"Nessuna {nome} aperta che ti riguarda."
            return f"{len(lista)} {nome} aperte: " + "; ".join(f"{x['repo']} #{x['numero']} {x['titolo']}" for x in lista[:6]) + "."
        return self.gh(f)

    def gh_build(self, m):
        def f(g):
            repo = g.trova_repo(m["r"])
            runs = g.stato_build(repo)
            if not runs:
                return f"{repo}: nessuna build (GitHub Actions) trovata."
            x = runs[0]
            esito = {"success": "riuscita", "failure": "FALLITA", "cancelled": "annullata"}.get(x["esito"], x["esito"] or x["stato"])
            return f"{repo}: ultima build '{x['nome']}' sul ramo {x['ramo']}: {esito}."
        return self.gh(f)

    def gh_cerca(self, m):
        return self.gh(lambda g: (lambda r: "Nessun risultato." if not r else "Su GitHub: " + "; ".join(
            f"{x['nome']} ({x['stelle']} stelle)" for x in r[:5]) + ".")(g.cerca_repository(m["q"])))

    def gh_crea_issue(self, m):
        titolo = m["t"].strip()
        if not titolo:
            return risposta(errore_utente("Manca il titolo dell'issue."), "errore_utente")

        def f(g):
            repo = g.trova_repo(m["r"])
            r = g.crea_issue(repo, titolo, "Creata da Jarvis.")
            return f"Issue #{r['numero']} creata su {repo}."
        return self.gh(f)

    def gh_commenta(self, m):
        testo = m["t"].strip()
        if not testo:
            return risposta(errore_utente("Commento vuoto. Cosa devo scrivere?"), "errore_utente")
        return self.gh(lambda g: (g.commenta(g.trova_repo(m["r"]), m["n"], testo), f"Commento aggiunto al numero {m['n']}.")[1])

    def gh_leggi_file(self, m):
        def f(g):
            r = g.leggi_file(g.trova_repo(m["r"]), m["p"])
            if r["cartella"]:
                return f"{m['p']} è una cartella: " + ", ".join(r["voci"][:30]) + "."
            return f"{m['p']} ({r['dimensione']} byte):\n{r['testo'][:3000]}"
        return self.gh(f)

    def gh_crea_repo(self, m):
        privato = (m["v"] or "privato ").strip() != "pubblico"
        return self.gh(lambda g: (lambda r: f"Repository {r['nome']} creato ({'privato' if privato else 'pubblico'}).")(
            g.crea_repository(m["n"], privato)))

    def gh_unisci(self, m):
        if not m["ok"]:
            return risposta(f"Unire la pull request {m['n']} di {m['r']} non si annulla facilmente. "
                            f"Ripeti aggiungendo 'confermo': 'unisci la pr {m['n']} di {m['r']} confermo'.", "incerto")

        def f(g):
            r = g.unisci_pr(g.trova_repo(m["r"]), m["n"])
            return f"Pull request {m['n']} unita." if r["unita"] else f"Non unita: {r['messaggio']}"
        return self.gh(f)

    # ------------------------------ Esercizi ------------------------------
    def esercizio(self, testo):
        import esercizi

        try:
            r = esercizi.risolvi_esercizio(testo.strip())
        except esercizi.ErroreEsercizio as e:
            return risposta(incerto(str(e)), "incerto")
        except Exception as e:  # espressione impossibile da calcolare
            return risposta(f"Calcolo non riuscito: {e}", "errore")
        passi = "\n".join(f"{i}. {p}" for i, p in enumerate(r["passi"], 1))
        return risposta(f"Risultato: {r['risultato']}" + (f"\n\nPassaggi:\n{passi}" if passi else ""), "ok",
                        esercizio=r)

    # ------------------------------ Compiti ------------------------------
    def _bozza(self, n):
        import compiti

        lista = compiti.bozze()
        if not lista:
            return None, risposta("Nessun esercizio in attesa.")
        if n is None:
            if len(lista) > 1:
                return None, risposta(f"Ci sono {len(lista)} bozze: dimmi quale, es. 'mostra esercizio 1'. "
                                      + "; ".join(f"{i}) {b['da']} – {b['titolo']}" for i, b in enumerate(lista, 1)), "incerto")
            return lista[0], None
        b = compiti.trova(int(n))
        if not b:
            return None, risposta(errore_utente(f"Non c'è nessuna bozza numero {n}. Ce ne sono {len(lista)}."), "errore_utente")
        return b, None

    def compiti_scansiona(self):
        import compiti

        nuove, avvisi = compiti.scansiona()
        testo = (f"Trovate {len(nuove)} nuove richieste di esercizi." if nuove else "Nessuna nuova richiesta di esercizi.")
        tot = len(compiti.bozze())
        if tot:
            testo += f" Bozze da rivedere: {tot}. Di' 'mostra esercizio 1'."
        if avvisi:
            testo += " " + " ".join(avvisi)
        return risposta(testo, azione_pannello="compiti" if tot else None)

    def compiti_elenco(self):
        import compiti

        lista = compiti.bozze()
        if not lista:
            return risposta("Nessun esercizio in attesa.")
        return risposta("Bozze: " + "; ".join(
            f"{i}) {b['da']} – {b['titolo']} ({'su foglio' if b['tipo'] == 'foglio' else 'da inviare'}"
            f"{', già vista' if b['mostrato'] else ''})" for i, b in enumerate(lista, 1)) + ".", azione_pannello="compiti")

    def compiti_mostra(self, n):
        import compiti

        b, errore = self._bozza(n)
        if errore:
            return errore
        compiti.segna_mostrata(b["id"])
        righe = [f"Da {b['da']} ({b['titolo']}). Tipo: {'esercizi su foglio' if b['tipo'] == 'foglio' else 'consegna digitale'}.",
                 "Cosa fare: " + " ".join(b["cosa_fare"])]
        if b["tipo"] == "foglio":
            for i, e in enumerate(b["esercizi"], 1):
                righe.append(f"Esercizio {i}: {e['testo']}\n  Consigli: " + " ".join(e["consigli"][:3])
                             + (f"\n  Risultato per controllo: {e['risultato']}" if e["risolto"] else ""))
        else:
            righe.append("Risposta pronta:\n" + b["risposta"])
        if b["fonte"] in ("teams_chat", "gmail", "posta_scuola"):
            righe.append("Per inviarla di' chiaramente: 'manda esercizio" + (f" {n}" if n else "") + "'.")
        return risposta("\n".join(righe), azione_pannello="compiti", bozza=b["id"])

    def compiti_manda(self, n):
        import compiti

        b, errore = self._bozza(n)
        if errore:
            return errore
        try:
            dove = compiti.invia(b["id"])
        except ValueError as e:
            return risposta(str(e), "incerto")
        except Exception as e:
            return risposta(f"Invio non riuscito: {e}", "errore")
        return risposta(f"Esercizio inviato: {dove}.")

    def compiti_scarta(self, n):
        import compiti

        b, errore = self._bozza(n)
        if errore:
            return errore
        compiti.scarta(b["id"])
        return risposta("Bozza scartata.")

    def compiti_consigli(self, n):
        b, errore = self._bozza(n)
        if errore:
            return errore
        righe = [f"Esercizio {i}: " + " ".join(e["consigli"]) for i, e in enumerate(b["esercizi"], 1)]
        return risposta("\n".join(righe) or "Nessun esercizio individuato nel messaggio.")

    # ------------------------------ Alexa ------------------------------
    def alexa(self, testo):
        testo = testo.strip()
        if not testo:
            return risposta(errore_utente("Cosa devo dire ad Alexa?"), "errore_utente")
        try:
            r = self.s["alexa"]("comando", {"testo": testo, "dispositivo": getattr(config, "ALEXA_ECHO", "")})
        except RuntimeError as e:
            return risposta(str(e), "errore")
        return risposta(f"Detto ad Alexa ({r.get('echo')}): \"{testo}\".")

    def alexa_parla(self, testo):
        try:
            r = self.s["alexa"]("parla", {"testo": testo, "dispositivo": getattr(config, "ALEXA_ECHO", "")})
        except RuntimeError as e:
            return risposta(str(e), "errore")
        return risposta(f"Annunciato su {r.get('echo')}.")

    def alexa_dispositivi(self):
        try:
            r = self.s["alexa"]("dispositivi")
        except RuntimeError as e:
            return risposta(str(e), "errore")
        testo = "Echo: " + (", ".join(d["nome"] for d in r["echo"]) or "nessuno") + "."
        usato = getattr(config, "ALEXA_ECHO", "") or r.get("scelto")
        if usato:
            testo += f" Uso «{usato}»: i comandi partono da lì, come se parlassi tu ad Alexa."
        if r.get("casa"):
            testo += " Dispositivi di casa: " + ", ".join(r["casa"][:30]) + "."
        return risposta(testo)

    # ------------------------------ Spotify ------------------------------
    def spotify(self, azione, valore=None):
        import spotify_jarvis as sp

        try:
            return risposta(sp.comando(azione, valore))
        except sp.ErroreSpotify as e:
            if str(e) == "PREMIUM":
                return risposta("Spotify permette di comandare la riproduzione solo con l'account Premium.", "errore")
            return risposta(str(e), "errore")

    def spotify_riproduci(self, testo):
        import spotify_jarvis as sp

        try:
            return risposta(sp.riproduci(testo))
        except sp.ErroreSpotify as e:
            if str(e) == "PREMIUM" or "non collegato" in str(e):
                # senza Premium (o senza collegamento): apro Spotify sul PC Msi con la ricerca
                import urllib.parse

                r = self.msi("apri_uri", {"uri": "spotify:search:" + urllib.parse.quote(testo)})
                if r.get("esito") == "ok":
                    return risposta("Senza Spotify Premium non posso avviare il brano: ho aperto la ricerca su Spotify nel PC Msi, premi play.")
            return risposta(str(e), "errore")

    def spotify_ascolto(self):
        import spotify_jarvis as sp

        try:
            b = sp.in_ascolto()
        except sp.ErroreSpotify as e:
            return risposta(str(e), "errore")
        if not b:
            return risposta("Su Spotify non sta suonando niente.")
        return risposta(f"{'Stai ascoltando' if b['in_riproduzione'] else 'In pausa'}: {b['titolo']} di {b['artisti']}.")

    # ------------------------------ Discord ------------------------------
    def discord_leggi(self, canale):
        import discord_jarvis as dj

        try:
            nome, msgs = dj.ultimi_messaggi(canale)
        except dj.ErroreDiscord as e:
            return risposta(str(e), "errore")
        if not msgs:
            return risposta(f"Nessun messaggio in #{nome}.")
        return risposta(f"#{nome}: " + " ".join(f"{m['autore']}: {m['testo'][:200]}." for m in msgs[-8:]))

    def discord_scrivi(self, canale, testo):
        import discord_jarvis as dj

        if not (testo or "").strip():
            return risposta(errore_utente("Cosa devo scrivere su Discord? Messaggio vuoto."), "errore_utente")
        try:
            nome = dj.scrivi(canale, testo.strip())
        except dj.ErroreDiscord as e:
            return risposta(str(e), "errore")
        return risposta(f"Scritto su Discord in #{nome}.")

    # ------------------------------ Gusti e ritratto ------------------------------
    def ritratto(self):
        import ritratto

        testo, _ = ritratto.ritratto()
        return risposta(testo, azione_pannello="perte")

    def gusto(self, cosa, piace):
        import gusti

        cosa = re.sub(r"^(il|lo|la|i|gli|le|l'|un|uno|una|un')\s*", "", cosa.strip(" .!"), flags=re.I)
        if not cosa:
            return risposta(errore_utente("Cosa? Non l'hai detto."), "errore_utente")
        if piace:
            gusti.mi_piace(cosa)
            return risposta(f"Segnato: ti piace {cosa}. Ti proporrò novità su questo.")
        gusti.non_mi_piace(cosa)
        return risposta(f"Segnato: {cosa} non ti interessa. Non te lo proporrò più.")

    def miei_gusti(self):
        import gusti

        p = gusti.profilo()
        if not p["interessi"] and not p["piace"]:
            return risposta("Dati insufficienti per verificare: non so ancora cosa ti piace. Dimmelo ('mi piace ...') o usami di più.")
        testo = "Ti interessano: " + ", ".join(i["termine"] for i in p["interessi"][:12]) + "."
        if p["non_piace"]:
            testo += " Non ti interessano: " + ", ".join(p["non_piace"][:8]) + "."
        return risposta(testo, azione_pannello="perte")

    def scoperte(self):
        import scoperte

        lista, avvisi = scoperte.per_te(8)
        if not lista:
            return risposta("Nessuna novità trovata per i tuoi interessi." + (" " + avvisi[0] if avvisi else ""))
        return risposta("Per te: " + " ".join(f"{x['titolo']} ({x['fonte']})." for x in lista[:5]), azione_pannello="perte")

    def segui(self, oggetto):
        import scoperte

        oggetto = oggetto.strip(" .!")
        if len(oggetto) < 2:
            return risposta(errore_utente("Seguire cosa?"), "errore_utente")
        scoperte.segui(oggetto)
        return risposta(f"Tengo d'occhio '{oggetto}': ti avviso quando escono notizie, uscite o recensioni.")

    def smetti(self, oggetto):
        import scoperte

        scoperte.smetti_di_seguire(oggetto)
        return risposta(f"Non seguo più '{oggetto.strip()}'.")

    def seguiti(self):
        import scoperte

        o = scoperte.oggetti()
        return risposta("Tengo d'occhio: " + ", ".join(x["nome"] for x in o) + "." if o else "Non sto seguendo nessun oggetto.")

    def offerte(self, oggetto):
        import gusti
        import scoperte

        link = scoperte.link_negozi(oggetto.strip())
        gusti.registra(oggetto, "oggetto", 2.0)
        r = self.msi("apri_url", {"url": link["Idealo"]}) if "msi" in self.s else {"esito": "errore"}
        aperto = " Ho aperto il confronto prezzi su Idealo nel PC Msi." if r.get("esito") == "ok" else ""
        return risposta(f"Non ho accesso diretto ai prezzi dei negozi.{aperto} Link: " +
                        " · ".join(f"{k}: {v}" for k, v in link.items()), link=link)

    # ------------------------------ Guide ------------------------------
    def guida(self, argomento):
        import gusti
        import guide

        try:
            g = guide.crea(argomento, self.s.get("esperto"))
        except guide.ErroreGuida as e:
            return risposta(str(e), "incerto")
        gusti.registra(argomento, "guida", 1.5)
        return risposta(guide.riassunto(g), azione_pannello="guida", guida=g["id"])

    def passo(self, direzione):
        import guide

        try:
            if direzione == "resta":
                g = guide.attuale()
                return risposta(guide.testo_passo(g), azione_pannello="guida", guida=g["id"])
            g, testo = guide.muovi(direzione)
        except guide.ErroreGuida as e:
            return risposta(str(e), "incerto")
        return risposta(testo, azione_pannello="guida", guida=g["id"])

    def materiali(self):
        import guide

        try:
            g = guide.attuale()
        except guide.ErroreGuida as e:
            return risposta(str(e), "incerto")
        return risposta("Materiali: " + (", ".join(g.get("materiali", [])) or "nessuno indicato") + ". Attrezzi: "
                        + (", ".join(g.get("attrezzi", [])) or "nessuno indicato") + ".")

    # ------------------------------ Suggerimenti dalle abitudini ------------------------------
    def accetta_suggerimento(self):
        import ritratto

        c = ritratto.ultimo_suggerimento()
        if not c:
            return risposta("Non ti avevo proposto niente.")
        r = self.esegui(c)
        return {**r, "testo": f"Eseguo \"{c}\": " + r["testo"]}

    def rifiuta_suggerimento(self):
        import ritratto

        c = ritratto.rifiuta_suggerimento()
        return risposta("Va bene." if c else "Non ti avevo proposto niente.")
