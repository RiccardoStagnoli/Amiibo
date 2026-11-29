"""
Jarvis / JV - Preferenze delle risposte (valgono su tutti i dispositivi: PC, telefono, Rabbit R1).

Salvate in dati/preferenze.json. Si cambiano da Impostazioni di JV (o con /api/preferenze).
"""
import json
import os
import threading

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "dati", "preferenze.json")
_blocco = threading.Lock()

# chiave -> (valore predefinito, valori ammessi o tipo)
SCHEMA = {
    "lunghezza": ("normale", ("breve", "normale", "dettagliata")),
    "stile": ("normale", ("normale", "conciso", "spiegazione", "formale")),
    "insulti": ("normali", ("spenti", "leggeri", "normali", "pesanti")),
    "meme": ("a volte", ("mai", "a volte", "spesso")),
    "istruzioni": ("", str),          # come le "preferenze personali" di Claude
    "voce_sempre": (False, bool),     # risponde a voce anche alle domande scritte
    "conferma_ia": (True, bool),      # chiede "si'" prima di inviare/cancellare quando l'IA ha interpretato la frase
}

ISTRUZIONI_STILE = {
    "normale": "",
    "conciso": "Rispondi nel modo più breve possibile: solo l'essenziale, niente premesse.",
    "spiegazione": "Spiega il ragionamento passo per passo, in modo semplice, come a uno studente.",
    "formale": "Usa un tono formale e preciso.",
}
FRASI_PER_LUNGHEZZA = {"breve": 1, "normale": 3, "dettagliata": 5}
MASSIMO_FRASI_IA = {"breve": 2, "normale": 4, "dettagliata": 8}


def leggi():
    try:
        with open(FILE, encoding="utf-8") as f:
            salvate = json.load(f)
    except (OSError, ValueError):
        salvate = {}
    return {k: salvate.get(k, predefinito) for k, (predefinito, _) in SCHEMA.items()}


def aggiorna(nuove):
    """Aggiorna solo chiavi e valori validi. Restituisce le preferenze complete."""
    with _blocco:
        attuali = leggi()
        for k, v in (nuove or {}).items():
            if k not in SCHEMA:
                continue
            _, ammessi = SCHEMA[k]
            if ammessi is bool:
                attuali[k] = bool(v)
            elif ammessi is str:
                attuali[k] = str(v)[:600]
            elif v in ammessi:
                attuali[k] = v
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(attuali, f, ensure_ascii=False, indent=1)
        return attuali


def per_ia():
    """Istruzioni extra da aggiungere al prompt dell'IA locale."""
    p = leggi()
    parti = [f"Rispondi in al massimo {MASSIMO_FRASI_IA[p['lunghezza']]} frasi."]
    if ISTRUZIONI_STILE[p["stile"]]:
        parti.append(ISTRUZIONI_STILE[p["stile"]])
    if p["istruzioni"].strip():
        parti.append("Preferenze dell'utente (rispettale se non vanno contro le regole di precisione): "
                     + p["istruzioni"].strip())
    return " ".join(parti)


def frasi_risposta():
    return FRASI_PER_LUNGHEZZA[leggi()["lunghezza"]]
