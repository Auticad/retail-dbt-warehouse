-- Riconciliazione tra livelli: il netto dei fatti deve coincidere con quello ricalcolato dallo staging,
-- ordini annullati esclusi (differenza ammessa: un centesimo per arrotondamenti).
with fatti as (select sum(net_revenue) as v from {{ ref('fct_sales') }}),
staging as (
    select sum(round(l.quantity * l.unit_price * (1 - l.discount_pct / 100.0), 2)) as v
    from {{ ref('stg_order_lines') }} as l
    inner join {{ ref('stg_orders') }} as o on o.order_id = l.order_id
    where o.status <> 'cancelled'
)
select fatti.v as fatti, staging.v as staging
from fatti, staging
where abs(fatti.v - staging.v) > 0.01
