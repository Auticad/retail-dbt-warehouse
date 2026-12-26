"""Contratto dati v1: il generatore deve produrre esattamente i dati descritti in docs/contratto-dati.md.

Da copiare nei progetti che riusano `generator/`: se fallisce, i dati non sono più quelli di `dati-v1`.
"""
from datetime import date
from pathlib import Path

import pytest

from generator.genera_dati import A_DEFAULT, DA_DEFAULT, SEED, genera
from generator.impronta import carica_contratto, confronta, impronta

DOCUMENTO = Path(__file__).resolve().parent.parent / "docs" / "contratto-dati.md"


@pytest.fixture(scope="module")
def cartella(tmp_path_factory):
    out = tmp_path_factory.mktemp("contratto")
    stat = genera(out, caricato_il="2026-12-21T00:00:00")
    return out, stat


def test_parametri_predefiniti_del_contratto():
    p = carica_contratto()["parametri"]
    assert (p["seed"], p["da"], p["a"]) == (SEED, DA_DEFAULT.isoformat(), A_DEFAULT.isoformat())


def test_colonne_righe_e_impronta(cartella):
    out, _ = cartella
    assert confronta(out) == []


def test_difetti_iniettati(cartella):
    _, stat = cartella
    attesi = carica_contratto()["difetti"]
    assert {k: stat[k] for k in attesi} == attesi


def test_impronta_ignora_la_data_di_caricamento(tmp_path):
    fine = date(2025, 1, 5)
    genera(tmp_path / "a", a=fine, caricato_il="2025-01-06T00:00:00")
    genera(tmp_path / "b", a=fine, caricato_il="2026-06-01T12:00:00")
    assert impronta(tmp_path / "a") == impronta(tmp_path / "b")


def test_una_modifica_ai_dati_viene_rilevata(tmp_path):
    genera(tmp_path, a=date(2025, 1, 5))
    prima = impronta(tmp_path)
    f = tmp_path / "prodotti.csv"
    f.write_text(f.read_text(encoding="utf-8").replace("Camicia Oxford blu", "Camicia Oxford nera"),
                 encoding="utf-8", newline="\n")
    dopo = impronta(tmp_path)
    assert dopo["prodotti"]["sha256"] != prima["prodotti"]["sha256"]
    assert dopo["negozi"] == prima["negozi"]


def test_file_mancante_segnalato(tmp_path):
    genera(tmp_path, a=date(2025, 1, 5))
    (tmp_path / "clienti.csv").rename(tmp_path / "altro.csv")
    assert any("clienti" in e and "manca" in e for e in confronta(tmp_path))


def test_il_documento_riporta_i_valori_del_contratto():
    testo = DOCUMENTO.read_text(encoding="utf-8")
    contratto = carica_contratto()
    assert contratto["versione"] in testo
    for nome, atteso in contratto["file"].items():
        riga = next(r for r in testo.splitlines() if r.startswith(f"| `{nome}.csv` |"))
        assert f"{atteso['righe']:,}".replace(",", ".") in riga, nome
        assert atteso["sha256"][:12] in riga, nome
        for colonna in atteso["colonne"]:
            assert f"`{colonna}`" in testo, f"{nome}.{colonna}"
