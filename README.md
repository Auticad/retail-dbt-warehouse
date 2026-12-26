# retail-dbt-warehouse

[![CI](https://github.com/Auticad/retail-dbt-warehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/Auticad/retail-dbt-warehouse/actions/workflows/ci.yml)
![Licenza MIT](https://img.shields.io/badge/licenza-MIT-e6a817)
![dbt Core](https://img.shields.io/badge/dbt-Core-ff694b)
![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-fff000)

**In English.** A small retail data warehouse built with dbt Core and DuckDB on synthetic data (a fictional Italian
clothing chain, about 105,000 orders). Sources → staging → intermediate → marts, 83 data tests and 2 unit tests, an
incremental fact table proven against a full rebuild, source freshness checks, generated docs with lineage, and a CSV
export ready for Power BI. Everything runs locally with two commands; no data is real.

## Che cosa è

Un data warehouse retail costruito con **dbt Core** e **DuckDB** su dati sintetici di una catena di abbigliamento
inventata: 12 negozi in Lombardia e Piemonte più il negozio online, due anni di vendite (dal 01/01/2025 al 20/12/2026).
È il progetto con cui provo in pubblico la competenza dbt dichiarata nel CV.

**Risultato in una riga:** 6 file CSV grezzi → 15 modelli → fatti e dimensioni controllati da 85 test, con tabella dei
fatti incrementale provata contro il ricalcolo da zero.

```
 data/raw/*.csv           staging (6 view)        intermediate (2 view)        marts (7)
 ┌──────────────┐        ┌─────────────────┐     ┌────────────────────────┐   ┌─────────────────────────┐
 │ negozi       │───────▶│ stg_stores      │────▶│                        │──▶│ dim_store, dim_date     │
 │ categorie    │───────▶│ stg_categories  │     │ int_order_lines_       │   │ dim_product             │
 │ prodotti     │───────▶│ stg_products    │────▶│   enriched             │──▶│ fct_sales (incrementale)│
 │ clienti      │───────▶│ stg_customers   │     │ int_customer_orders    │──▶│ dim_customer            │
 │ ordini       │───────▶│ stg_orders      │────▶│                        │   │ fct_sales_daily         │
 │ righe_ordine │───────▶│ stg_order_lines │────▶└────────────────────────┘   │ exp_vendite_giornaliere │
 └──────────────┘        └─────────────────┘                                  └─────────────────────────┘
                                                                                  └─▶ exports/*.csv (Power BI)
```

## Avvio

Servono Python 3.10 o successivo e Git. Da PowerShell, nella cartella del progetto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

python -m generator.genera_dati     # crea i sei CSV in data/raw
dbt build                           # modelli e test
```

Altri comandi utili:

| Comando | Cosa fa |
|---|---|
| `pytest -q test_python` | Prova il generatore di dati e il contratto (17 test) |
| `python -m generator.impronta` | Confronta `data/raw` con il contratto dati `dati-v1` |
| `dbt source freshness` | Controlla che le sorgenti non siano vecchie (colonna `_caricato_il`) |
| `dbt docs generate --static` | Crea `target/static_index.html`: documentazione con grafo del lineage, in un solo file |
| `python scripts/controlla_descrizioni.py` | Verifica che ogni modello abbia una descrizione |
| `python scripts/prova_incrementale.py` | Prova dell'incrementale, vedi sotto |
| `dbt build --full-refresh` | Ricostruisce anche `fct_sales` da zero |

Il file `exports/vendite_giornaliere.csv` si importa in Power BI con Ottieni dati, Testo/CSV.

## Che cosa è provato e che cosa no

| Elemento | Stato |
|---|---|
| `dbt build`: 15 modelli, 83 test sui dati, 2 test unitari | Provato il 25/12/2026 su Linux (Python 3.10, dbt-core 1.12.8, dbt-duckdb 1.11.1): 100 esiti verdi, 1 esposizione |
| Resi e annulli tardivi in `fct_sales` | Provati con lo stesso script, che la CI esegue a ogni push: 922 ordini già caricati cambiano stato, dentro e fuori dalla finestra di 3 giorni, e l'incrementale coincide con il ricalcolo completo |
| Incrementale di `fct_sales` | Provato con `scripts/prova_incrementale.py`: dopo un secondo carico le righe vecchie sono identiche, quelle nuove sono +45.634 e il risultato coincide con il ricalcolo completo |
| Controllo di freschezza delle sorgenti | Provato: 6 sorgenti verdi. I CSV sono generati al momento, quindi passa sempre; in produzione il controllo ha senso solo con carichi reali |
| Documentazione con lineage | Provata la generazione (`dbt docs generate --static`); pubblicata dalla CI su [GitHub Pages](https://auticad.github.io/retail-dbt-warehouse/) |
| CI su GitHub Actions | Eseguita a ogni push: test, `dbt build`, freschezza, documentazione, prova dell'incrementale |
| Contratto dati | Righe e impronta SHA-256 dei sei CSV verificate da `test_python/test_contratto.py` |
| Esecuzione su Windows | Non ancora provata: i comandi sopra sono quelli di PowerShell |
| Dashboard Power BI | **Non costruita.** Esiste solo l'esposizione dbt (`models/marts/_exposures.yml`) e il CSV di esportazione |
| SQL Server o altri motori | Non coperti: il progetto usa solo DuckDB |

## Contratto dati

Colonne, tipi, vincoli, difetti e impronta dei sei CSV sono descritti in
[docs/contratto-dati.md](docs/contratto-dati.md), versione `dati-v1`. Un test controlla che il generatore produca
esattamente quei dati, così altri progetti possono riusarlo e dimostrare di lavorare sulla stessa base.

## Difetti dei dati e come sono gestiti

I dati grezzi contengono due difetti iniettati di proposito, perché un warehouse che riceve solo dati puliti non
dimostra nulla:

| Difetto nei CSV | Dove si vede | Dove si corregge | Chi lo controlla |
|---|---|---|---|
| Codice negozio in minuscolo o con spazi (circa lo 0,5 % degli ordini) | `ordini.codice_negozio` | `stg_orders` (`upper(trim(...))`) | test `relationships` verso `stg_stores` |
| Righe d'ordine duplicate (circa lo 0,2 %) | `righe_ordine.id_riga` | `stg_order_lines` (`qualify row_number()`) | test `unique` su `order_line_id` |

Un difetto vero lo ha trovato un test durante lo sviluppo: sconto e netto arrotondati separatamente differivano di un
centesimo su circa 20.000 righe. Lo sconto ora è la differenza tra lordo e netto, e il test
`assert_net_revenue_not_above_gross` lo controlla.

## Come è fatto

- **Sorgenti**: dbt-duckdb legge i CSV direttamente (`meta: external_location` in `models/sources.yml`).
- **Staging**: rinomina in inglese, assegna i tipi, ripulisce. Una vista per sorgente.
- **Intermediate**: `int_order_lines_enriched` calcola lordo, sconto, netto e costo; `int_customer_orders` riassume il cliente.
- **Marts**: dimensioni (`dim_store`, `dim_product`, `dim_customer`, `dim_date`) e fatti (`fct_sales`, `fct_sales_daily`).
- **Incrementale**: `fct_sales` rilegge gli ultimi 3 giorni già caricati e sostituisce le righe con lo stesso `order_line_id` (`delete+insert`). Un `pre_hook` toglie le righe annullate o con stato cambiato, a qualunque data, e l'esecuzione ricarica quelle ancora valide; il confronto legge tutta la tabella, quindi su volumi grandi avrebbe un costo.
- **Test**: unique, not_null, relationships, accepted_values; due test generici propri (`unique_combination`, `non_negative`); sei test singolari di riconciliazione tra livelli e di plausibilità; due test unitari sulle formule degli importi.
- **Macro**: `is_clearance_period` definisce una volta sola il periodo dei saldi usato nel calendario.
- **Esposizione**: `dashboard_vendite_power_bi`, dichiarata con maturità bassa perché la dashboard non esiste ancora.

## Limiti onesti

- I dati sono inventati e hanno una stagionalità semplice (saldi, fine anno, sabato forte); non dicono nulla su un'azienda vera.
- Se cambi la logica di un modello incrementale, le righe già caricate restano calcolate con la logica vecchia:
  serve `dbt build --full-refresh`. Lo sconto arrotondato male mi ha fatto cadere in questa trappola durante lo sviluppo.
- Il prezzo di vendita del 2026 è il listino più il 3 %; `dim_product.list_price` è il listino attuale.
- Il database MySQL di retail-analytics-omnichannel non è esportato in file, quindi questo progetto ne ripete solo i codici dei negozi, non i dati.

## Fonti e crediti

Come base di studio ho usato il corso «Scuola Dati — Modellazione Semantica con dbt» di Riccardo Maganza (licenza MIT,
[repository originale](https://github.com/rmaganza/scuoladati-semantic-modeling)). Questo repository non ne riutilizza
codice né dati (AdventureWorks): struttura, generatore e modelli sono scritti da me. La documentazione ufficiale di
riferimento è [docs.getdbt.com](https://docs.getdbt.com) e [github.com/duckdb/dbt-duckdb](https://github.com/duckdb/dbt-duckdb).

## Struttura

```
generator/       generatore dei dati sintetici, contratto in JSON e controllo dell'impronta
models/          sources.yml, staging, intermediate, marts (con i file _*.yml di test e descrizioni)
tests/           test singolari dbt (SQL)
macros/          test generici e macro
test_python/     test pytest del generatore e del contratto dati
scripts/         prova dell'incrementale, controllo delle descrizioni
docs/            contratto dati e note di progettazione
exports/         file CSV per Power BI (generato)
```

## Licenza

Licenza MIT: testo completo nel file [LICENSE](LICENSE). Copyright (c) 2026 Pietro Cammise.

## Autore

**Pietro Cammise**

- GitHub: [Auticad](https://github.com/Auticad)
- Portfolio: <https://auticad.github.io/cv_cammise/>
- Email: <pietro_cam@hotmail.com>
