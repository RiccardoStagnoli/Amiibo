"""
Jarvis - Idee e miglioramenti: la lista delle cose da migliorare in JV (o qualsiasi idea), con "fatto" / "da fare".
Si usa dal menu ☰ → 📝 Idee e miglioramenti, oppure scrivendo "idea: ..." / "miglioramento: ...".
"""

import json
import os
import threading
import time

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(CARTELLA, "dati", "idee.json")
_blocco = threading.Lock()


def elenco():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _salva(lista):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)


def aggiungi(testo):
    testo = " ".join((testo or "").split())[:500]
    if not testo:
        return None
    voce = {"id": str(int(time.time() * 1000)), "testo": testo, "fatto": False, "creata": time.strftime("%Y-%m-%d %H:%M")}
    with _blocco:
        lista = elenco()
        lista.append(voce)
        _salva(lista)
    return voce


def modifica(id_voce, fatto=None, elimina=False):
    with _blocco:
        lista = elenco()
        if elimina:
            lista = [x for x in lista if x["id"] != id_voce]
        else:
            for x in lista:
                if x["id"] == id_voce and fatto is not None:
                    x["fatto"] = bool(fatto)
        _salva(lista)
    return lista


FILE_CLAUDE = os.path.join(CARTELLA, "PER_CLAUDE.md")


def manda_a_claude():
    """Mette le idee da fare (non ancora mandate) nel file C:\\Jarvis\\PER_CLAUDE.md, che Claude legge quando
    lavora sul tuo PC (Claude Code / Remote Control). Restituisce (quante, testo)."""
    with _blocco:
        lista = elenco()
        nuove = [x for x in lista if not x["fatto"] and not x.get("inviata")]
        if not nuove:
            return 0, ""
        adesso = time.strftime("%Y-%m-%d %H:%M")
        for x in nuove:
            x["inviata"] = adesso
        _salva(lista)
    righe = [f"- [ ] {x['testo']}  (id {x['id']}, scritta il {x.get('creata', '')})" for x in nuove]
    blocco = (f"\n## Richieste di Riccardo del {adesso}\n\n" + "\n".join(righe) + "\n")
    import proposte

    intestazione = ("# Richieste per Claude (da JV)\n\nMiglioramenti che Riccardo ha scritto nella sezione "
                    "«Idee e miglioramenti» di JV. Claude: realizzali nel codice di Jarvis (questa cartella) "
                    "come PROPOSTE da far approvare a Riccardo su JV (vedi sotto), poi segna [x] quelli proposti.\n"
                    + proposte.ISTRUZIONI_CLAUDE)
    gia = open(FILE_CLAUDE, encoding="utf-8").read() if os.path.exists(FILE_CLAUDE) else ""
    with open(FILE_CLAUDE, "a", encoding="utf-8") as f:
        if "## Come applicare le modifiche" not in gia:
            f.write(intestazione if not gia else proposte.ISTRUZIONI_CLAUDE)
        f.write(blocco)
    return len(nuove), blocco.strip()
