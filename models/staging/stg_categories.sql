select
    cast(id_categoria as integer) as category_id,
    trim(nome_categoria)          as category_name
from {{ source('raw', 'categorie') }}
