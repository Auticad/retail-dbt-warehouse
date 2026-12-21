"""Generatore di dati sintetici per una catena retail di abbigliamento.

Produce sei file CSV che imitano le tabelle di un gestionale italiano (nomi di colonne in italiano):
negozi, categorie, prodotti, clienti, ordini, righe_ordine. Tutti i dati sono inventati.

I dati contengono di proposito due difetti, che il livello staging di dbt deve correggere:
  * codici negozio scritti in minuscolo o con spazi (circa lo 0,5 % degli ordini);
  * righe d'ordine duplicate (circa lo 0,2 % delle righe).

Uso:
    python -m generator.genera_dati                       # 2025-01-01 .. 2026-12-20 in data/raw
    python -m generator.genera_dati --fino-a 2026-06-30   # primo carico, per provare l'incrementale
"""
from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

SEED = 42
DA_DEFAULT = date(2025, 1, 1)
A_DEFAULT = date(2026, 12, 20)

# codice, nome, città, regione, canale, superficie m², apertura, ordini medi al giorno
NEGOZI = [
    ("BG01", "Bergamo Città Bassa", "Bergamo", "Lombardia", "STORE", 180, "2018-03-10", 9),
    ("BS01", "Brescia Centro", "Brescia", "Lombardia", "STORE", 210, "2016-10-01", 8),
    ("BS02", "Desenzano", "Desenzano del Garda", "Lombardia", "STORE", 150, "2020-05-18", 6),
    ("CR01", "Cremona", "Cremona", "Lombardia", "STORE", 140, "2019-09-14", 5),
    ("MB01", "Monza Centro", "Monza", "Lombardia", "STORE", 190, "2017-04-22", 8),
    ("MB02", "Vimercate", "Vimercate", "Lombardia", "STORE", 320, "2021-11-05", 11),
    ("MI01", "Milano Duomo", "Milano", "Lombardia", "STORE", 450, "2015-02-12", 16),
    ("MI02", "Milano Navigli", "Milano", "Lombardia", "STORE", 230, "2019-03-28", 10),
    ("MI03", "Sesto San Giovanni", "Sesto San Giovanni", "Lombardia", "STORE", 380, "2022-09-09", 12),
    ("NO01", "Novara", "Novara", "Piemonte", "STORE", 160, "2018-10-20", 6),
    ("TO01", "Torino Centro", "Torino", "Piemonte", "STORE", 260, "2016-06-15", 11),
    ("TO02", "Torino Lingotto", "Torino", "Piemonte", "STORE", 340, "2021-03-02", 12),
    ("WEB01", "Negozio online", "Milano", "Lombardia", "ONLINE", 0, "2020-03-16", 18),
]

CATEGORIE = [(1, "Camicie"), (2, "Pantaloni"), (3, "Giacche"), (4, "Maglieria"), (5, "Scarpe"), (6, "Accessori")]

# categoria -> (modelli, prezzo di listino, incidenza del costo sul prezzo)
MODELLI = {
    1: (["Camicia Oxford", "Camicia lino", "Camicia flanella", "Camicia popeline"], 59.0, 0.38),
    2: (["Chino slim", "Jeans regular", "Pantalone lana", "Jogger tecnico"], 79.0, 0.40),
    3: (["Giaccone imbottito", "Blazer cotone", "Bomber", "Impermeabile"], 149.0, 0.42),
    4: (["Maglione girocollo", "Cardigan", "Polo piqué", "Dolcevita"], 69.0, 0.37),
    5: (["Sneaker pelle", "Mocassino", "Stivaletto", "Sneaker running"], 99.0, 0.45),
    6: (["Cintura pelle", "Sciarpa lana", "Cappello", "Portafoglio"], 35.0, 0.35),
}
COLORI = ["blu", "grigio"]
SCONTI_SALDI = [10, 20, 30, 40, 50]
CITTA_CLIENTI = [("Milano", "Lombardia", 25), ("Bergamo", "Lombardia", 8), ("Brescia", "Lombardia", 10),
                 ("Monza", "Lombardia", 9), ("Cremona", "Lombardia", 4), ("Torino", "Piemonte", 18),
                 ("Novara", "Piemonte", 5), ("Varese", "Lombardia", 6), ("Como", "Lombardia", 5),
                 ("Pavia", "Lombardia", 5), ("Lecco", "Lombardia", 5)]

FATTORE_MESE = {1: 1.25, 2: 0.95, 3: 1.0, 4: 1.0, 5: 1.05, 6: 1.0, 7: 1.2, 8: 0.8, 9: 1.05, 10: 1.1, 11: 1.35, 12: 1.5}
FATTORE_GIORNO = [0.8, 0.85, 0.9, 0.95, 1.15, 1.5, 0.6]  # lunedì … domenica (i negozi fisici la domenica ancora meno)
N_CLIENTI = 3500
P_IRREGOLARE = 0.005
P_DUPLICATA = 0.002


def _scrivi(percorso: Path, colonne: list[str], righe) -> None:
    with open(percorso, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(colonne)
        w.writerows(righe)


def _in_saldo(d: date) -> bool:
    return (d.month == 1 and d.day >= 4) or d.month == 2 or d.month in (7, 8)


def genera(out_dir, da: date = DA_DEFAULT, a: date = A_DEFAULT, seed: int = SEED,
           caricato_il: str | None = None) -> dict:
    """Scrive i sei CSV in `out_dir` e restituisce alcune statistiche sui difetti iniettati."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ts = caricato_il or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    rng = np.random.default_rng(seed)

    # ---- dimensioni ----
    _scrivi(out / "negozi.csv",
            ["codice_negozio", "nome_negozio", "citta", "regione", "canale", "superficie_mq", "data_apertura", "_caricato_il"],
            [(c, n, ct, rg, ch, mq, ap, ts) for c, n, ct, rg, ch, mq, ap, _ in NEGOZI])
    _scrivi(out / "categorie.csv", ["id_categoria", "nome_categoria", "_caricato_il"],
            [(i, n, ts) for i, n in CATEGORIE])

    prodotti = []
    pid = 1
    for cat, (modelli, prezzo, incid) in MODELLI.items():
        for m_i, modello in enumerate(modelli):
            for c_i, colore in enumerate(COLORI):
                listino = round(prezzo * (1 + 0.12 * m_i) + 2 * c_i, 2)
                prodotti.append((pid, f"SKU-{cat}{m_i + 1}{c_i + 1}", f"{modello} {colore}", cat, listino,
                                 round(listino * incid, 2), ts))
                pid += 1
    _scrivi(out / "prodotti.csv",
            ["id_prodotto", "sku", "nome_prodotto", "id_categoria", "prezzo_listino", "costo_unitario", "_caricato_il"],
            prodotti)
    prezzi = np.array([p[4] for p in prodotti])

    pesi_citta = np.array([c[2] for c in CITTA_CLIENTI], dtype=float)
    citta_idx = rng.choice(len(CITTA_CLIENTI), size=N_CLIENTI, p=pesi_citta / pesi_citta.sum())
    giorni_iscr = rng.integers(0, 3 * 365, size=N_CLIENTI)
    fedelta = rng.random(N_CLIENTI) < 0.7
    clienti = [(i + 1, CITTA_CLIENTI[citta_idx[i]][0], CITTA_CLIENTI[citta_idx[i]][1],
                (date(2022, 1, 1) + timedelta(days=int(giorni_iscr[i]))).isoformat(), "S" if fedelta[i] else "N", ts)
               for i in range(N_CLIENTI)]
    _scrivi(out / "clienti.csv", ["id_cliente", "citta", "regione", "data_iscrizione", "fedelta", "_caricato_il"], clienti)

    # ---- ordini e righe: un giorno alla volta, con un generatore casuale per giorno ----
    # Ogni giorno usa un generatore derivato da (seed, giorno): allungare il periodo non cambia i giorni
    # già generati, quindi un secondo carico contiene gli stessi dati del primo più quelli nuovi.
    base = np.array([riga[7] for riga in NEGOZI], dtype=float)
    online_neg = np.array([riga[4] == "ONLINE" for riga in NEGOZI])
    peso_cat = np.array([0.18, 0.18, 0.12, 0.2, 0.17, 0.15])
    prod_cat = np.array([p[3] for p in prodotti])
    peso_prod = peso_cat[prod_cat - 1]
    peso_prod = peso_prod / peso_prod.sum()

    ordini, righe = [], []
    n_dup = n_irreg = 0
    for d in (da + timedelta(days=i) for i in range((a - da).days + 1)):
        r = np.random.default_rng([seed, d.toordinal()])
        stag = (FATTORE_MESE[d.month] * FATTORE_GIORNO[d.weekday()]
                * (1.5 if (d.month == 11 and 24 <= d.day <= 30) else 1.0)
                * (1 + 0.08 * (d.year - 2025) + 0.08 * (d.timetuple().tm_yday / 366)))
        lam = base * stag * np.where(~online_neg & (d.weekday() == 6), 0.4, 1.0)
        n_neg = r.poisson(lam)
        neg = np.repeat(np.arange(len(NEGOZI)), n_neg)
        n = len(neg)
        if n == 0:
            continue
        online = online_neg[neg]
        cliente = np.where(online | (r.random(n) < 0.55), r.integers(1, N_CLIENTI + 1, size=n), 0)
        x = r.random(n)
        p_reso = np.where(online, 0.09, 0.04)
        stato = np.where(x < 0.03, "ANNULLATO", np.where(x < 0.03 + p_reso, "RESO", "COMPLETATO"))
        pagamento = np.where(online, r.choice(["CARTA", "PAYPAL"], size=n, p=[0.6, 0.4]),
                             r.choice(["CARTA", "CONTANTI", "BANCOMAT"], size=n, p=[0.55, 0.25, 0.20]))
        irregolare = r.random(n) < P_IRREGOLARE
        forma = r.integers(0, 2, size=n)
        n_righe_ord = r.choice([1, 2, 3, 4], size=n, p=[0.55, 0.28, 0.12, 0.05])
        ord_idx = np.repeat(np.arange(n), n_righe_ord)
        m = len(ord_idx)
        prod_idx = r.choice(len(prodotti), size=m, p=peso_prod)
        quantita = r.choice([1, 2, 3], size=m, p=[0.9, 0.09, 0.01])
        sconto_saldo = r.choice(SCONTI_SALDI, size=m, p=[0.15, 0.3, 0.3, 0.15, 0.1])
        sconto_norm = r.choice([0, 10, 20], size=m, p=[0.82, 0.12, 0.06])
        usa_saldo = r.random(m) < 0.8
        sconto = np.where(_in_saldo(d) & usa_saldo, sconto_saldo, sconto_norm)
        prezzo_riga = np.round(prezzi[prod_idx] * (1.03 if d.year >= 2026 else 1.0), 2)
        duplicata = r.random(m) < P_DUPLICATA

        primo_ordine = len(ordini)
        for i in range(n):
            codice = NEGOZI[neg[i]][0]
            if irregolare[i]:
                codice = codice.lower() if forma[i] == 0 else f" {codice} "
                n_irreg += 1
            ordini.append((f"O{primo_ordine + i + 1:07d}", codice, "" if cliente[i] == 0 else int(cliente[i]),
                           d.isoformat(), stato[i], pagamento[i], ts))
        for j in range(m):
            riga = (f"R{len(righe) + 1 - n_dup:08d}", f"O{primo_ordine + ord_idx[j] + 1:07d}",
                    int(prodotti[prod_idx[j]][0]), int(quantita[j]), f"{prezzo_riga[j]:.2f}", int(sconto[j]), ts)
            righe.append(riga)
            if duplicata[j]:
                righe.append(riga)
                n_dup += 1
    n_ord, n_righe = len(ordini), len(righe) - n_dup

    _scrivi(out / "ordini.csv",
            ["id_ordine", "codice_negozio", "id_cliente", "data_ordine", "stato", "metodo_pagamento", "_caricato_il"], ordini)
    _scrivi(out / "righe_ordine.csv",
            ["id_riga", "id_ordine", "id_prodotto", "quantita", "prezzo_unitario", "sconto_pct", "_caricato_il"], righe)

    return {"ordini": n_ord, "righe": n_righe, "righe_duplicate": n_dup,
            "codici_irregolari": n_irreg, "caricato_il": ts}


def _data(s: str) -> date:
    return date.fromisoformat(s)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--da", type=_data, default=DA_DEFAULT, help="primo giorno (default 2025-01-01)")
    p.add_argument("--fino-a", type=_data, default=A_DEFAULT, help="ultimo giorno (default 2026-12-20)")
    p.add_argument("--out", default="data/raw", help="cartella di destinazione (default data/raw)")
    p.add_argument("--seed", type=int, default=SEED)
    arg = p.parse_args()
    stat = genera(arg.out, arg.da, arg.fino_a, arg.seed)
    print(f"Scritti sei CSV in {arg.out}: {stat['ordini']} ordini, {stat['righe']} righe "
          f"(+{stat['righe_duplicate']} duplicate), {stat['codici_irregolari']} codici negozio irregolari.")


if __name__ == "__main__":
    main()
