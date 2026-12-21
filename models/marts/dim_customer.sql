select
    c.customer_id                                   as customer_key,
    c.city,
    c.region,
    c.signup_date,
    c.is_loyalty_member,
    o.first_order_date,
    o.last_order_date,
    coalesce(o.orders_count, 0)                     as orders_count,
    coalesce(o.lifetime_net_revenue, 0)             as lifetime_net_revenue
from {{ ref('stg_customers') }} as c
left join {{ ref('int_customer_orders') }} as o on o.customer_id = c.customer_id
