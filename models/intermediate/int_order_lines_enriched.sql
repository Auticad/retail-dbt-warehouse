{# Una riga per riga d'ordine, con importi calcolati. Gli ordini annullati non entrano. #}
select
    l.order_line_id,
    l.order_id,
    o.order_date,
    o.store_code,
    o.customer_id,
    o.status,
    o.payment_method,
    l.product_id,
    l.quantity,
    l.unit_price,
    l.discount_pct,
    round(l.quantity * l.unit_price, 2)                              as gross_revenue,
    -- importi in DECIMAL: con DOUBLE i mezzi centesimi si arrotondano in modo diverso tra versioni di DuckDB
    -- lo sconto è la differenza tra lordo e netto: così lordo - sconto = netto al centesimo
    -- (arrotondando lo sconto per conto suo il test di coerenza falliva su circa 20.000 righe)
    round(l.quantity * l.unit_price, 2)
        - cast(l.quantity * l.unit_price * (100 - l.discount_pct) * 0.01 as decimal(18, 2)) as discount_amount,
    cast(l.quantity * l.unit_price * (100 - l.discount_pct) * 0.01 as decimal(18, 2)) as net_revenue,
    round(l.quantity * p.unit_cost, 2)                               as cogs
from {{ ref('stg_order_lines') }} as l
inner join {{ ref('stg_orders') }}   as o on o.order_id = l.order_id
inner join {{ ref('stg_products') }} as p on p.product_id = l.product_id
where o.status <> 'cancelled'
