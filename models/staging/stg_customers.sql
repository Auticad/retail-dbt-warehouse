select
    cast(id_cliente as integer)    as customer_id,
    trim(citta)                    as city,
    trim(regione)                  as region,
    cast(data_iscrizione as date)  as signup_date,
    fedelta = 'S'                  as is_loyalty_member
from {{ source('raw', 'clienti') }}
