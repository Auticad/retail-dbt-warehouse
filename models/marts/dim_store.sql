select
    md5(store_code)  as store_key,
    store_code,
    store_name,
    city,
    region,
    channel,
    area_sqm,
    opened_on
from {{ ref('stg_stores') }}
