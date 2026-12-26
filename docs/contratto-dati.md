# Contratto dati `dati-v1`

Questo documento descrive i sei file CSV prodotti da `generator/genera_dati.py`: colonne, tipi, vincoli e difetti
inseriti di proposito. È la base comune dei progetti che riusano lo stesso generatore. Tutti i dati sono inventati.

La versione leggibile dal codice è [`generator/contratto-dati-v1.json`](../generator/contratto-dati-v1.json);
`test_python/test_contratto.py` controlla che generatore, JSON e questo documento dicano la stessa cosa.

## Parametri

| Parametro | Valore |
|---|---|
| Seed | 42 |
| Primo giorno | 2025-01-01 |
| Ultimo giorno | 2026-12-20 |
| Formato | CSV, UTF-8, virgola come separatore, punto decimale, intestazione nella prima riga |

Con parametri diversi i dati restano validi per struttura e vincoli, ma l'impronta cambia.

## Impronta

SHA-256 del contenuto di ogni file, esclusa la colonna `_caricato_il`, che riporta l'ora di generazione.
Nella tabella ci sono i primi 12 caratteri; il valore completo è nel JSON.

| File | Righe | Impronta |
|---|---:|---|
| `negozi.csv` | 13 | `6e7e9a440a27` |
| `categorie.csv` | 6 | `8dd5a16d881b` |
| `prodotti.csv` | 48 | `5aaaff4b068c` |
| `clienti.csv` | 3.500 | `62a8d00688ec` |
| `ordini.csv` | 104.553 | `442198f30c85` |
| `righe_ordine.csv` | 175.650 | `7bddcf40a50d` |

Le righe d'ordine sono 175.305 più 345 duplicate.

```powershell
python -m generator.genera_dati     # crea i sei CSV in data/raw
python -m generator.impronta        # li confronta con il contratto
```

## Colonne

Ogni file ha in coda `_caricato_il` (data e ora UTC della generazione, `AAAA-MM-GGThh:mm:ss`), usata per il controllo di
freschezza. Salvo dove indicato, nessuna colonna è vuota.

### negozi

| Colonna | Tipo | Vincoli |
|---|---|---|
| `codice_negozio` | testo | Chiave primaria. Maiuscolo, senza spazi |
| `nome_negozio` | testo | |
| `citta` | testo | |
| `regione` | testo | `Lombardia`, `Piemonte` |
| `canale` | testo | `STORE`, `ONLINE` (solo `WEB01`) |
| `superficie_mq` | intero | ≥ 0; 0 per il negozio online |
| `data_apertura` | data | `AAAA-MM-GG` |

### categorie

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id_categoria` | intero | Chiave primaria |
| `nome_categoria` | testo | |

### prodotti

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id_prodotto` | intero | Chiave primaria |
| `sku` | testo | Unico |
| `nome_prodotto` | testo | |
| `id_categoria` | intero | Chiave esterna verso `categorie` |
| `prezzo_listino` | decimale | > 0, in euro |
| `costo_unitario` | decimale | > 0 e minore di `prezzo_listino`, in euro |

### clienti

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id_cliente` | intero | Chiave primaria |
| `citta` | testo | |
| `regione` | testo | `Lombardia`, `Piemonte` |
| `data_iscrizione` | data | Dal 2022-01-01 al 2024-12-30, quindi prima di ogni ordine |
| `fedelta` | testo | `S`, `N` |

### ordini

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id_ordine` | testo | Chiave primaria: `O` e 7 cifre |
| `codice_negozio` | testo | Chiave esterna verso `negozi`, **dopo** pulizia (vedi Difetti) |
| `id_cliente` | intero | Chiave esterna verso `clienti`. Vuoto per 40.391 vendite in negozio senza cliente riconosciuto; mai vuoto online |
| `data_ordine` | data | Nel periodo dei parametri |
| `stato` | testo | `COMPLETATO`, `RESO`, `ANNULLATO` |
| `metodo_pagamento` | testo | In negozio `CARTA`, `CONTANTI`, `BANCOMAT`; online `CARTA`, `PAYPAL` |

### righe_ordine

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id_riga` | testo | `R` e 8 cifre. Chiave primaria **dopo** pulizia (vedi Difetti) |
| `id_ordine` | testo | Chiave esterna verso `ordini`. Ogni ordine ha da 1 a 4 righe |
| `id_prodotto` | intero | Chiave esterna verso `prodotti` |
| `quantita` | intero | Da 1 a 3 |
| `prezzo_unitario` | decimale | > 0. Listino nel 2025, listino + 3 % dal 2026; sconto non applicato |
| `sconto_pct` | intero | 0, 10, 20, 30, 40, 50 |

## Difetti inseriti di proposito

Chi usa questi dati deve correggerli, non eliminarli dal generatore.

| Difetto | Quanti | Correzione attesa |
|---|---:|---|
| `ordini.codice_negozio` in minuscolo o con spazi | 489 ordini | Togliere gli spazi e portare in maiuscolo |
| `righe_ordine` duplicate, identiche all'originale | 345 righe | Tenere una riga per `id_riga` |

## Come riusare il generatore

1. Copia la cartella `generator/`, `test_python/test_contratto.py` e questo documento, partendo dal tag `dati-v1`.
2. Scrivi nel README del nuovo progetto da quale tag provengono.
3. Lancia `pytest`: se il test del contratto passa, i dati sono gli stessi.

## Come cambia la versione

Il contratto si modifica solo in questo repository. Se cambiano colonne, vincoli o impronta, si crea un nuovo file
`contratto-dati-v2.json` con un nuovo tag. Un progetto rimasto a una versione precedente resta valido: dichiara la sua.

**Limite noto.** NumPy non garantisce che i numeri casuali restino identici tra tutte le versioni future. Se il test
sull'impronta fallisce dopo un aggiornamento di NumPy, senza modifiche al generatore, la causa probabile è quella.
