{# Storico per cliente identificato. Gli ordini resi non contano nel fatturato. #}
select
    customer_id,
    min(order_date)                                                  as first_order_date,
    max(order_date)                                                  as last_order_date,
    count(distinct order_id)                                         as orders_count,
    sum(case when status = 'returned' then 0 else net_revenue end)   as lifetime_net_revenue
from {{ ref('int_order_lines_enriched') }}
where customer_id is not null
group by customer_id
