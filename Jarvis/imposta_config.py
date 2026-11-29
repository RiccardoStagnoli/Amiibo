"""Cambia un valore in config.py da riga di comando: py imposta_config.py MODELLO_OLLAMA qwen2.5:7b"""
import os
import re
import sys

nome, valore = sys.argv[1], sys.argv[2]
percorso = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.py")
with open(percorso, encoding="utf-8") as f:
    testo = f.read()
nuovo, n = re.subn(rf"^{re.escape(nome)}\s*=.*$", f'{nome} = "{valore}"', testo, flags=re.M)
if not n:
    nuovo = testo.rstrip("\n") + f'\n{nome} = "{valore}"\n'
with open(percorso, "w", encoding="utf-8") as f:
    f.write(nuovo)
print(f"config.py: {nome} = \"{valore}\"")
