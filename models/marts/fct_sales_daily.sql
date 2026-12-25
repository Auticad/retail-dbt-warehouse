{# Aggregato negozio x giorno, con le stesse grandezze della PWA kpi-in-tasca (scontrini, pezzi, vendite). #}
select
    order_date,
    store_key,
    count(distinct order_id)                                     as orders,
    sum(quantity)                                                as units,
    sum(net_revenue_kept)                                        as net_sales,
    sum(case when is_returned then net_revenue else 0 end)       as returned_sales,
    coalesce(sum(gross_margin) filter (where not is_returned), 0) as gross_margin
from {{ ref('fct_sales') }}
group by order_date, store_key
