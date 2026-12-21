select
    p.product_id                                  as product_key,
    p.sku,
    p.product_name,
    c.category_name,
    p.list_price,
    p.unit_cost,
    round((p.list_price - p.unit_cost) / p.list_price * 100, 1) as list_margin_pct
from {{ ref('stg_products') }}   as p
inner join {{ ref('stg_categories') }} as c on c.category_id = p.category_id
