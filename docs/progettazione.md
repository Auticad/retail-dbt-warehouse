# Progettazione di retail-dbt-warehouse

Documento scritto prima della costruzione e aggiornato a lavoro finito. È il progetto P1 della sezione 9
dell'audit GitHub (dicembre 2026).

## Perché

dbt Core compare tra le competenze dichiarate nel CV e nel profilo, ma nessun repository pubblico lo prova. È lo strumento
più richiesto per i ruoli di analytics engineering e di BI moderna. Il repository deve mostrare, con prove
verificabili, che so costruire un warehouse a livelli e testarlo.

## Obiettivi

- Livelli staging → intermediate → marts su dati retail inventati, riproducibili con due comandi.
- Almeno 40 test dbt tutti verdi, tutti i modelli con descrizione, un modello incrementale provato, controllo di
  freschezza delle sorgenti, sito di documentazione con il grafo del lineage, CI.
- Un file di esportazione pronto per Power BI.

## Non obiettivi

- Non è una copia del corso «Scuola Dati» di Riccardo Maganza (licenza MIT) né usa i suoi dati AdventureWorks:
  il corso è stato la base di studio, il codice e i dati di questo repository sono originali.
- Non costruisce la dashboard Power BI (è prevista: vedi l'esposizione in `models/marts/_exposures.yml`).
- Non rappresenta volumi reali: circa 105.000 ordini inventati.

## Anti-obiettivi (il progetto fallisce se...)

- i test passano solo perché i dati sono perfetti: per questo i dati contengono difetti iniettati che lo staging deve
  correggere e che i test devono vedere;
- la documentazione dice più di quello che il codice prova.

## Approcci valutati

| Approccio | Pro | Contro |
|---|---|---|
| **dbt Core + DuckDB in locale (scelto)** | Nessun server, nessun costo, riproducibile in CI, gira su Windows | DuckDB non è il motore di un'azienda tipica |
| dbt Core + SQL Server in Docker | Più vicino a molte aziende italiane, riusa T-SQL | Setup più pesante, CI più lenta; è il progetto P2 |
| dbt su Microsoft Fabric | Coerente con wind-power-analytics-fabric | Richiede un tenant Fabric: non riproducibile da chi legge |

Scelta confermata da Pietro (21/12/2026): repository nuovo e originale. La scelta di DuckDB è già nella sezione 9.

## Scelte mie (da rivedere)

- Identificatori in inglese nei modelli, nomi italiani solo nei file sorgente grezzi, come in un gestionale reale.
- Nessun pacchetto dbt esterno (nemmeno dbt_utils): due test generici propri in `macros/generic_tests.sql`.
- Chiave surrogata (hash MD5) solo per `dim_store`; le altre dimensioni usano la chiave naturale intera.
- I negozi hanno gli stessi codici della PWA kpi-in-tasca (BG01, MI01, WEB01, ...), ma i dati non sono quelli del
  database MySQL di retail-analytics-omnichannel, che non è esportato in file.
- Generazione giorno per giorno con un generatore casuale per giorno, così un carico successivo ripete i dati vecchi:
  è ciò che permette di provare l'incrementale.
- La documentazione è pubblicata dalla CI come GitHub Pages (sorgente: GitHub Actions), non salvata nel repository.
