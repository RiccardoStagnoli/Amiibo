"""
Jarvis - File che JV chiede a Claude di creare quando Ollama non ce la fa (compiti lunghi, PC lento...).

JV scrive la richiesta "per filo e per segno" in richieste_claude/<id>/richiesta.md (e la segnala in PER_CLAUDE.md).
Claude, collegato alla cartella C:\\Jarvis, crea il file e lo salva come richieste_claude/<id>/risultato.<docx|pdf|xlsx>.
Jarvis se ne accorge da solo (controlla ogni 20 secondi) e te lo manda nella chat di JV e su WhatsApp.
"""

import json
import os
import re
import shutil
import time

CARTELLA = os.path.dirname(os.path.abspath(__file__))
CARTELLA_RICHIESTE = os.path.join(CARTELLA, "richieste_claude")
FILE_CLAUDE = os.path.join(CARTELLA, "PER_CLAUDE.md")


def crea(titolo, testo_compito, tipo="docx", dettagli="", prefisso="Compito"):
    """Prepara la richiesta per Claude. Restituisce l'id."""
    id_r = time.strftime("%Y%m%d-%H%M%S")
    cartella = os.path.join(CARTELLA_RICHIESTE, id_r)
    os.makedirs(cartella, exist_ok=True)
    nome = re.sub(r"[^A-Za-z0-9À-ÿ ]+", "", f"{prefisso} {titolo}")[:45].strip() + f" {time.strftime('%d-%m')}.{tipo}"
    richiesta = (f"# {prefisso} da fare per Riccardo: {titolo}\n\n"
                 f"Crea il file **{tipo.upper()}** e salvalo ESATTAMENTE qui: `richieste_claude/{id_r}/risultato.{tipo}`\n"
                 f"(nome per Riccardo: «{nome}»). Jarvis lo prende da solo e glielo manda.\n\n"
                 "Svolgi il compito completo e ordinato, come uno studente di quinta superiore (istituto tecnico, meccanica): "
                 "titoli, per gli esercizi Dati / Formula / Calcoli / Risultato con le unità di misura, per temi e domande il "
                 "testo vero. Non inventare dati che mancano: scrivi [da completare: ...].\n\n"
                 f"## Testo del compito\n\n{testo_compito.strip()}\n\n" + (f"## Altre informazioni\n\n{dettagli}\n" if dettagli else ""))
    with open(os.path.join(cartella, "richiesta.md"), "w", encoding="utf-8") as f:
        f.write(richiesta)
    with open(os.path.join(cartella, "stato.json"), "w", encoding="utf-8") as f:
        json.dump({"titolo": titolo, "tipo": tipo, "nome": nome, "creata": time.strftime("%Y-%m-%d %H:%M"), "consegnata": False}, f,
                  ensure_ascii=False)
    nuovo = not os.path.exists(FILE_CLAUDE)
    with open(FILE_CLAUDE, "a", encoding="utf-8") as f:
        if nuovo:
            f.write("# Richieste per Claude (da JV)\n")
        f.write(f"\n## File da creare SUBITO ({time.strftime('%Y-%m-%d %H:%M')})\n\n- [ ] {titolo}: leggi "
                f"`richieste_claude/{id_r}/richiesta.md` e crea `richieste_claude/{id_r}/risultato.{tipo}`\n")
    try:  # se attivo, Claude parte da solo sul PC
        import claude_auto

        claude_auto.avvia(f"file da creare: {titolo}")
    except Exception:  # noqa: BLE001
        pass
    return id_r


def consegne():
    """Risultati pronti creati da Claude: li copia tra i file di Jarvis e li restituisce (una volta sola)."""
    import creatore

    pronti = []
    if not os.path.isdir(CARTELLA_RICHIESTE):
        return pronti
    for id_r in sorted(os.listdir(CARTELLA_RICHIESTE)):
        cartella = os.path.join(CARTELLA_RICHIESTE, id_r)
        try:
            with open(os.path.join(cartella, "stato.json"), encoding="utf-8") as f:
                stato = json.load(f)
        except (OSError, ValueError):
            continue
        if stato.get("consegnata"):
            continue
        risultati = [n for n in os.listdir(cartella) if n.startswith("risultato.")]
        if not risultati:
            continue
        sorgente = os.path.join(cartella, risultati[0])
        time.sleep(1)  # se Claude lo sta ancora scrivendo, aspetto un attimo
        est = os.path.splitext(risultati[0])[1]
        nome = os.path.splitext(stato.get("nome") or f"Compito {id_r}")[0] + est
        os.makedirs(creatore.CARTELLA, exist_ok=True)
        shutil.copy2(sorgente, os.path.join(creatore.CARTELLA, nome))
        stato["consegnata"] = time.strftime("%Y-%m-%d %H:%M")
        with open(os.path.join(cartella, "stato.json"), "w", encoding="utf-8") as f:
            json.dump(stato, f, ensure_ascii=False)
        pronti.append({"titolo": stato.get("titolo", ""), "file": {"nome": nome, "url": "/api/file/" + nome.replace(" ", "%20"),
                       "tipo": est[1:], "byte": os.path.getsize(sorgente)}})
    return pronti
