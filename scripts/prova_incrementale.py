"""Prova dell'incrementale di fct_sales: ordini nuovi e ordini già caricati che cambiano stato.

Richiede dbt e duckdb installati (pip install -r requirements.txt) e va lanciato dalla radice del progetto:
    python scripts/prova_incrementale.py
Controlla che:
  1. dopo il secondo carico le righe vecchie siano identiche a quelle del primo;
  2. il risultato incrementale coincida con un ricalcolo completo (--full-refresh);
  3. le righe aggiunte siano solo quelle del periodo nuovo;
  4. resi e annulli arrivati dopo il caricamento, anche oltre la finestra di 3 giorni, siano recepiti
     come in un ricalcolo completo.
Il punto 4 modifica per prova data/raw/ordini.csv: alla fine dati, warehouse ed esportazione tornano come prima.
"""
import csv
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import duckdb

PRIMO_CARICO_FINO_AL = "2026-06-30"
DB = "target/warehouse.duckdb"
ORDINI = "data/raw/ordini.csv"
DA_RIPRISTINARE = [ORDINI, DB, "exports/vendite_giornaliere.csv"]


def esegui(*cmd: str) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-1000:])
        sys.exit(f"Comando fallito: {' '.join(cmd)}")


def fotografia() -> dict:
    con = duckdb.connect(DB, read_only=True)
    try:
        n, tot = con.execute("select count(*), round(sum(net_revenue), 2) from main_marts.fct_sales").fetchone()
        vecchie = con.execute(
            "select md5(string_agg(order_line_id || ':' || net_revenue, ',' order by order_line_id)) "
            f"from main_marts.fct_sales where order_date <= date '{PRIMO_CARICO_FINO_AL}'").fetchone()[0]
        return {"righe": n, "netto": tot, "impronta_vecchie": vecchie}
    finally:
        con.close()


def stato_fatti() -> dict:
    """Righe, totali e impronta che comprende lo stato di ogni riga."""
    con = duckdb.connect(DB, read_only=True)
    try:
        n, netto, trattenuto, impronta = con.execute(
            "select count(*), sum(net_revenue), sum(net_revenue_kept), "
            "md5(string_agg(order_line_id || ':' || status || ':' || net_revenue_kept, ',' order by order_line_id)) "
            "from main_marts.fct_sales").fetchone()
        return {"righe": n, "netto": netto, "netto_senza_resi": trattenuto, "impronta": impronta}
    finally:
        con.close()


def cambia_stati() -> dict:
    """Trasforma in resi o annulli ordini completati già caricati, vecchi e recenti. Restituisce quanti."""
    with open(ORDINI, encoding="utf-8", newline="") as f:
        lettore = csv.DictReader(f)
        campi, righe = lettore.fieldnames, list(lettore)
    ultimo = max(date.fromisoformat(r["data_ordine"]) for r in righe)
    giorno = {g: (ultimo - timedelta(days=g)).isoformat() for g in (1, 2, 40, 45)}
    regole = {
        giorno[45]: ("RESO", "resi_vecchi"),
        giorno[40]: ("ANNULLATO", "annulli_vecchi"),
        giorno[2]: ("RESO", "resi_recenti"),
        giorno[1]: ("ANNULLATO", "annulli_recenti"),
    }
    conteggio = {nome: 0 for _, nome in regole.values()}
    for r in righe:
        if r["stato"] == "COMPLETATO" and r["data_ordine"] in regole:
            r["stato"], nome = regole[r["data_ordine"]]
            conteggio[nome] += 1
    with open(ORDINI, "w", encoding="utf-8", newline="") as f:
        scrittore = csv.DictWriter(f, fieldnames=campi)
        scrittore.writeheader()
        scrittore.writerows(righe)
    return conteggio


def prova_cambi_di_stato() -> None:
    with tempfile.TemporaryDirectory() as cartella:
        copie = {p: Path(cartella) / Path(p).name for p in DA_RIPRISTINARE}
        for originale, copia in copie.items():
            shutil.copy2(originale, copia)
        try:
            prima = stato_fatti()
            print("4) resi e annulli su ordini già caricati, dbt build senza --full-refresh")
            conteggio = cambia_stati()
            print("  ", conteggio)
            assert all(conteggio.values()), "nessun ordine modificato in almeno un caso: la prova non prova nulla"
            esegui("dbt", "build", "--exclude", "resource_type:unit_test")
            incrementale = stato_fatti()
            print("  ", incrementale)

            print("5) ricalcolo completo di confronto (--full-refresh)")
            esegui("dbt", "build", "--full-refresh", "--exclude", "resource_type:unit_test")
            completo = stato_fatti()
            print("  ", completo)

            assert incrementale != prima, "i cambi di stato non hanno avuto effetto"
            assert incrementale == completo, "resi o annulli tardivi non recepiti dall'incrementale"
        finally:
            for originale, copia in copie.items():
                shutil.copy2(copia, originale)
    print("OK: resi e annulli tardivi recepiti, identico al ricalcolo da zero. Dati originali ripristinati.")


def main() -> None:
    gen = [sys.executable, "-m", "generator.genera_dati"]
    print(f"1) primo carico fino al {PRIMO_CARICO_FINO_AL}")
    esegui(*gen, "--fino-a", PRIMO_CARICO_FINO_AL)
    esegui("dbt", "build", "--full-refresh", "--exclude", "resource_type:unit_test")
    primo = fotografia()
    print("  ", primo)

    print("2) carico successivo: stessi dati più il periodo nuovo, dbt build senza --full-refresh")
    esegui(*gen)
    esegui("dbt", "build", "--exclude", "resource_type:unit_test")
    incrementale = fotografia()
    print("  ", incrementale)

    print("3) ricalcolo completo di confronto (--full-refresh)")
    esegui("dbt", "build", "--full-refresh", "--exclude", "resource_type:unit_test")
    completo = fotografia()
    print("  ", completo)

    assert incrementale["impronta_vecchie"] == primo["impronta_vecchie"], "le righe vecchie sono cambiate"
    assert incrementale["righe"] == completo["righe"], "numero di righe diverso dal ricalcolo completo"
    assert incrementale["netto"] == completo["netto"], "totale diverso dal ricalcolo completo"
    assert incrementale["righe"] > primo["righe"], "il secondo carico non ha aggiunto righe"
    print(f"OK: +{incrementale['righe'] - primo['righe']} righe, righe vecchie invariate, "
          "identico al ricalcolo da zero.")

    prova_cambi_di_stato()


if __name__ == "__main__":
    main()
