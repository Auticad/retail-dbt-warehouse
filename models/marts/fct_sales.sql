{{
    config(
        materialized = 'incremental',
        unique_key = 'order_line_id',
        incremental_strategy = 'delete+insert',
        on_schema_change = 'fail'
    )
}}

{# Tabella dei fatti: una riga per riga d'ordine non annullata.
   Incrementale: a ogni esecuzione rilegge gli ultimi 3 giorni già caricati, per recuperare righe in ritardo;
   delete+insert su order_line_id evita i duplicati. #}
select
    order_line_id,
    order_id,
    order_date,
    md5(store_code)                         as store_key,
    product_id                              as product_key,
    customer_id                             as customer_key,
    payment_method,
    status,
    status = 'returned'                     as is_returned,
    quantity,
    unit_price,
    discount_pct,
    gross_revenue,
    discount_amount,
    net_revenue,
    cogs,
    net_revenue - cogs                      as gross_margin,
    case when status = 'returned' then 0 else net_revenue end as net_revenue_kept
from {{ ref('int_order_lines_enriched') }}
{% if is_incremental() %}
where order_date > (select coalesce(max(order_date), date '1900-01-01') - interval 3 day from {{ this }})
{% endif %}
