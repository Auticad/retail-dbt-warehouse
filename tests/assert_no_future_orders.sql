-- Nessun ordine con data futura.
select order_id, order_date
from {{ ref('stg_orders') }}
where order_date > current_date
