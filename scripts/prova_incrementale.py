"""Prova dell'incrementale di fct_sales: primo carico, carico successivo, confronto con il ricalcolo da zero.

Richiede dbt e duckdb installati (pip install -r requirements.txt) e va lanciato dalla radice del progetto:
    python scripts/prova_incrementale.py
Controlla che:
  1. dopo il secondo carico le righe vecchie siano identiche a quelle del primo;
  2. il risultato incrementale coincida con un ricalcolo completo (--full-refresh);
  3. le righe aggiunte siano solo quelle del periodo nuovo.
"""
import subprocess
import sys

import duckdb

PRIMO_CARICO_FINO_AL = "2026-06-30"
DB = "target/warehouse.duckdb"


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


if __name__ == "__main__":
    main()
