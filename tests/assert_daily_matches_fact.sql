-- L'aggregato giornaliero deve conservare il totale delle vendite nette dei fatti.
select d.v as giornaliero, f.v as fatti
from (select sum(net_sales) as v from {{ ref('fct_sales_daily') }}) as d,
     (select sum(net_revenue_kept) as v from {{ ref('fct_sales') }}) as f
where abs(d.v - f.v) > 0.01
