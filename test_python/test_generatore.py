"""Test del generatore di dati sintetici (generator/genera_dati.py)."""
import csv
import hashlib
from datetime import date
from pathlib import Path

import pytest

from generator.genera_dati import genera

DA, A = date(2025, 1, 1), date(2025, 2, 28)
CARICATO = "2025-03-01T00:00:00"


def leggi(cartella: Path, nome: str) -> list[dict]:
    with open(cartella / f"{nome}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def dati(tmp_path_factory):
    cartella = tmp_path_factory.mktemp("raw")
    stat = genera(cartella, DA, A, seed=7, caricato_il=CARICATO)
    return cartella, stat


def test_crea_i_sei_file(dati):
    cartella, _ = dati
    nomi = {p.stem for p in cartella.glob("*.csv")}
    assert nomi == {"negozi", "categorie", "prodotti", "clienti", "ordini", "righe_ordine"}


def test_riproducibile(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    genera(a, DA, A, seed=7, caricato_il=CARICATO)
    genera(b, DA, A, seed=7, caricato_il=CARICATO)
    for p in sorted(a.glob("*.csv")):
        assert hashlib.sha256(p.read_bytes()).hexdigest() == hashlib.sha256((b / p.name).read_bytes()).hexdigest(), p.name


def test_seed_diverso_cambia_i_dati(tmp_path):
    genera(tmp_path / "a", DA, A, seed=7, caricato_il=CARICATO)
    genera(tmp_path / "b", DA, A, seed=8, caricato_il=CARICATO)
    assert (tmp_path / "a" / "ordini.csv").read_bytes() != (tmp_path / "b" / "ordini.csv").read_bytes()


def test_ordini_unici_e_nel_periodo(dati):
    cartella, _ = dati
    ordini = leggi(cartella, "ordini")
    ids = [o["id_ordine"] for o in ordini]
    assert len(ids) == len(set(ids)) > 500
    assert all(DA.isoformat() <= o["data_ordine"] <= A.isoformat() for o in ordini)


def test_righe_duplicate_solo_quelle_iniettate(dati):
    cartella, stat = dati
    righe = leggi(cartella, "righe_ordine")
    ids = [r["id_riga"] for r in righe]
    assert stat["righe_duplicate"] > 0
    assert len(ids) - len(set(ids)) == stat["righe_duplicate"]


def test_integrita_referenziale(dati):
    cartella, _ = dati
    negozi = {n["codice_negozio"] for n in leggi(cartella, "negozi")}
    prodotti = {p["id_prodotto"] for p in leggi(cartella, "prodotti")}
    clienti = {c["id_cliente"] for c in leggi(cartella, "clienti")}
    categorie = {c["id_categoria"] for c in leggi(cartella, "categorie")}
    ordini = leggi(cartella, "ordini")
    ordini_ids = {o["id_ordine"] for o in ordini}
    assert all(o["codice_negozio"].strip().upper() in negozi for o in ordini)
    assert all(o["id_cliente"] == "" or o["id_cliente"] in clienti for o in ordini)
    assert all(p["id_categoria"] in categorie for p in leggi(cartella, "prodotti"))
    righe = leggi(cartella, "righe_ordine")
    assert all(r["id_ordine"] in ordini_ids and r["id_prodotto"] in prodotti for r in righe)


def test_codici_negozio_irregolari_dichiarati(dati):
    cartella, stat = dati
    ordini = leggi(cartella, "ordini")
    irregolari = [o for o in ordini if o["codice_negozio"] != o["codice_negozio"].strip().upper()]
    assert stat["codici_irregolari"] == len(irregolari) > 0


def test_valori_ammessi(dati):
    cartella, _ = dati
    assert {o["stato"] for o in leggi(cartella, "ordini")} <= {"COMPLETATO", "ANNULLATO", "RESO"}
    righe = leggi(cartella, "righe_ordine")
    assert all(int(r["quantita"]) >= 1 for r in righe)
    assert {int(r["sconto_pct"]) for r in righe} <= {0, 10, 20, 30, 40, 50}
    assert all(float(r["prezzo_unitario"]) > 0 for r in righe)


def test_negozi_come_in_kpi_in_tasca(dati):
    cartella, _ = dati
    codici = [n["codice_negozio"] for n in leggi(cartella, "negozi")]
    assert len(codici) == 13 and "WEB01" in codici and "MI01" in codici


def test_primo_carico_e_prefisso_dei_carichi_successivi(tmp_path):
    """Un carico più lungo deve iniziare con gli stessi ordini e righe di uno più corto:
    serve a provare l'incrementale di dbt come in un caso reale (nuovi dati in coda, vecchi invariati)."""
    genera(tmp_path / "corto", DA, date(2025, 1, 31), seed=7, caricato_il=CARICATO)
    genera(tmp_path / "lungo", DA, A, seed=7, caricato_il=CARICATO)
    for nome in ("ordini", "righe_ordine"):
        corto, lungo = leggi(tmp_path / "corto", nome), leggi(tmp_path / "lungo", nome)
        assert len(lungo) > len(corto) > 200
        assert lungo[: len(corto)] == corto, nome
