"""
Jarvis - "intrattienimi": battute a raffica (con i meme di JV). Con l'IA le inventa, senza usa queste.
"""

import random

BATTUTE = [
    "Sai perché il libro di matematica è triste? Perché ha troppi problemi.",
    "Qual è il colmo per un meccanico? Avere un figlio che non si sblocca.",
    "Perché il computer va dal dottore? Perché ha un virus. E il dottore gli dice: niente panico, è solo un malware di stagione.",
    "Cosa fa un pistone in vacanza? Su e giù tutto il giorno, come al lavoro.",
    "Il mio Wi-Fi e io abbiamo una cosa in comune: quando serve, non ci siamo.",
    "Qual è il colmo per un elettricista? Non essere al corrente.",
    "Perché lo scheletro non litiga mai? Perché non ha il fegato.",
    "Il prof chiede: chi ha fatto i compiti? E in classe parte il silenzio più organizzato della storia.",
    "Cosa dice una vite a un bullone? Ci vediamo al prossimo giro.",
    "Qual è il colmo per un giardiniere? Avere un pollice verde e uno bloccato.",
    "Ho provato a scrivere una battuta sulla chimica, ma non ho ottenuto nessuna reazione.",
    "Perché le moto non si stancano mai? Perché hanno sempre due tempi... o quattro, dipende dall'umore.",
    "Il colmo per un pilota? Avere una vita in discesa e non trovare la frenata.",
    "Sai cosa dice un 1 a un 7? Bella cintura.",
    "Perché il pomodoro arrossisce? Perché ha visto l'insalata scondita.",
    "Cosa fa un robot quando è triste? Si arrugginisce un po'. Io per esempio sto benissimo. Credo.",
    "Qual è il colmo per un fisico? Perdere la forza di volontà.",
    "Perché il pinguino porta sempre lo smoking? Perché non sa mai se c'è una festa.",
    "Il mio carica batterie dura più delle mie promesse di studiare.",
    "Qual è il colmo per un ingegnere? Progettare un ponte e non riuscire a passarci sopra la domenica.",
    "Perché il calendario è sempre stressato? Ha i giorni contati.",
    "Come si chiama un dinosauro che dorme? Un dino-russo.",
    "Qual è il colmo per un saldatore? Non riuscire ad attaccare bottone.",
    "Sai perché il pc non dorme mai? Ha paura di andare in sospensione.",
    "Cosa dice il tornio al trapano? Sei sempre il solito che fa buchi nell'acqua.",
    "Il colmo per una lampadina? Avere una brillante idea e fulminarsi subito dopo.",
    "Perché il gatto non gioca a carte? Perché c'è sempre un ghepardo.",
    "Qual è il colmo per un orologiaio? Non avere mai tempo.",
    "Ho detto al mio motore che era il migliore. Si è montato la testata.",
    "Ultima: perché JV non si stanca mai di fare battute? Perché è alimentato a risate. E a corrente, purtroppo.",
]
ARGOMENTI = ["la scuola", "i motori", "le moto", "i professori", "i compiti", "la tecnologia", "i robot", "il calcio",
             "i videogiochi", "la meccanica", "WhatsApp", "il lunedì mattina", "la matematica", "la fisica", "il cibo"]
_usate = []


def battuta():
    """Una battuta nuova (non ripete le ultime). Con l'IA inventata sul momento."""
    import intelligenza

    if intelligenza.ia_disponibile():
        t = intelligenza.chiedi_ia([
            {"role": "system", "content": intelligenza.personalita_jv() + " Fai UNA battuta breve e originale in italiano, "
             "pulita e adatta a un ragazzo di 18 anni, al massimo 2 frasi. Scrivi solo la battuta."},
            {"role": "user", "content": f"Una battuta su {random.choice(ARGOMENTI)}. Diversa da queste: " + " | ".join(_usate[-5:])}])
        if t and len(t) < 400:
            _usate.append(t.strip())
            return t.strip()
    nuove = [b for b in BATTUTE if b not in _usate] or BATTUTE
    b = random.choice(nuove)
    _usate.append(b)
    del _usate[:-20]
    return b
