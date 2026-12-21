select
    cast(id_prodotto as integer)        as product_id,
    trim(sku)                           as sku,
    trim(nome_prodotto)                 as product_name,
    cast(id_categoria as integer)       as category_id,
    cast(prezzo_listino as decimal(10, 2)) as list_price,
    cast(costo_unitario as decimal(10, 2)) as unit_cost
from {{ source('raw', 'prodotti') }}
