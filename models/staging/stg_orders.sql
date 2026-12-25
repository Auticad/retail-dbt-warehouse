{# Correzioni: codice negozio normalizzato (maiuscolo, senza spazi) e stati tradotti in inglese.
   Uno stato non previsto resta visibile, in minuscolo: cosi' accepted_values lo segnala invece di perdere l'ordine. #}
select
    id_ordine                                   as order_id,
    upper(trim(codice_negozio))                 as store_code,
    cast(id_cliente as integer)                 as customer_id,
    cast(data_ordine as date)                   as order_date,
    case stato
        when 'COMPLETATO' then 'completed'
        when 'ANNULLATO'  then 'cancelled'
        when 'RESO'       then 'returned'
        else coalesce(lower(stato), 'missing')
    end                                         as status,
    lower(metodo_pagamento)                     as payment_method
from {{ source('raw', 'ordini') }}
qualify row_number() over (partition by id_ordine order by _caricato_il desc) = 1
