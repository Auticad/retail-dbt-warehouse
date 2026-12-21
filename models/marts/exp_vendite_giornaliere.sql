{{ config(materialized = 'external', location = 'exports/vendite_giornaliere.csv', format = 'csv') }}

{# File CSV pronto per Power BI (Ottieni dati, Testo/CSV): vendite giornaliere con i dati del negozio. #}
select
    f.order_date,
    s.store_code,
    s.store_name,
    s.city,
    s.region,
    s.channel,
    f.orders,
    f.units,
    f.net_sales,
    f.returned_sales,
    f.gross_margin
from {{ ref('fct_sales_daily') }} as f
inner join {{ ref('dim_store') }} as s on s.store_key = f.store_key
order by f.order_date, s.store_code
