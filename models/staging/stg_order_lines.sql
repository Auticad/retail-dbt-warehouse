{# Correzione: le righe duplicate (stesso id_riga) vengono ridotte a una sola. #}
select
    id_riga                                   as order_line_id,
    id_ordine                                 as order_id,
    cast(id_prodotto as integer)              as product_id,
    cast(quantita as integer)                 as quantity,
    cast(prezzo_unitario as decimal(10, 2))   as unit_price,
    cast(sconto_pct as integer)               as discount_pct
from {{ source('raw', 'righe_ordine') }}
qualify row_number() over (partition by id_riga order by _caricato_il desc) = 1
