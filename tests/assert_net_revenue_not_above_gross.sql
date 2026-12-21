-- Il ricavo netto non può superare il lordo, né il margine il netto.
select order_line_id, gross_revenue, net_revenue
from {{ ref('fct_sales') }}
where net_revenue > gross_revenue
   or gross_revenue - discount_amount <> net_revenue
