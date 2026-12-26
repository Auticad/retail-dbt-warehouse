"""Impronta dei dati sintetici e confronto con il contratto (generator/contratto-dati-v1.json).

L'impronta è lo SHA-256 del contenuto di ogni CSV, esclusa la colonna `_caricato_il`, che cambia a ogni
esecuzione. Serve a dimostrare che due progetti lavorano sugli stessi dati.

Uso:
    python -m generator.impronta                 # controlla data/raw
    python -m generator.impronta altra/cartella
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

CONTRATTO = Path(__file__).with_name("contratto-dati-v1.json")
COLONNA_ESCLUSA = "_caricato_il"


def carica_contratto() -> dict:
    return json.loads(CONTRATTO.read_text(encoding="utf-8"))


def _impronta_file(percorso: Path) -> dict:
    h = hashlib.sha256()
    righe = 0
    with open(percorso, newline="", encoding="utf-8") as f:
        lettore = csv.reader(f)
        colonne = next(lettore)
        tieni = [i for i, c in enumerate(colonne) if c != COLONNA_ESCLUSA]
        h.update(("\x1f".join(colonne[i] for i in tieni) + "\n").encode("utf-8"))
        for riga in lettore:
            h.update(("\x1f".join(riga[i] for i in tieni) + "\n").encode("utf-8"))
            righe += 1
    return {"colonne": colonne, "righe": righe, "sha256": h.hexdigest()}


def impronta(cartella) -> dict:
    """Colonne, numero di righe e SHA-256 di ogni CSV della cartella."""
    return {p.stem: _impronta_file(p) for p in sorted(Path(cartella).glob("*.csv"))}


def confronta(cartella) -> list[str]:
    """Elenco delle differenze rispetto al contratto; vuoto se i dati coincidono."""
    trovati = impronta(cartella)
    errori = []
    for nome, atteso in carica_contratto()["file"].items():
        if nome not in trovati:
            errori.append(f"{nome}.csv: manca")
            continue
        for voce in ("colonne", "righe", "sha256"):
            if trovati[nome][voce] != atteso[voce]:
                errori.append(f"{nome}.csv: {voce} attese {atteso[voce]}, trovate {trovati[nome][voce]}")
    return errori


def main() -> int:
    cartella = sys.argv[1] if len(sys.argv) > 1 else "data/raw"
    versione = carica_contratto()["versione"]
    errori = confronta(cartella)
    if errori:
        print(f"I dati in {cartella} NON corrispondono al contratto {versione}:")
        print("\n".join(f"  - {e}" for e in errori))
        return 1
    print(f"I dati in {cartella} corrispondono al contratto {versione}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
