select
    upper(trim(codice_negozio))                       as store_code,
    trim(nome_negozio)                                as store_name,
    trim(citta)                                       as city,
    trim(regione)                                     as region,
    case canale when 'ONLINE' then 'online' else 'store' end as channel,
    cast(superficie_mq as integer)                    as area_sqm,
    cast(data_apertura as date)                       as opened_on
from {{ source('raw', 'negozi') }}
