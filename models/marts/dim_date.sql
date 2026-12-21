{# Calendario dal primo ordine a fine anno dell'ultimo ordine. #}
with limiti as (
    select min(order_date) as d_min, make_date(extract(year from max(order_date))::int, 12, 31) as d_max
    from {{ ref('stg_orders') }}
)
select
    cast(d as date)                                       as date_day,
    extract(year from d)::int                             as year,
    extract(quarter from d)::int                          as quarter,
    extract(month from d)::int                            as month,
    case extract(month from d)::int
        when 1 then 'gennaio' when 2 then 'febbraio' when 3 then 'marzo' when 4 then 'aprile'
        when 5 then 'maggio' when 6 then 'giugno' when 7 then 'luglio' when 8 then 'agosto'
        when 9 then 'settembre' when 10 then 'ottobre' when 11 then 'novembre' else 'dicembre'
    end                                                   as month_name,
    extract(isoyear from d)::int * 100 + extract(week from d)::int as iso_year_week,
    extract(isodow from d)::int                           as iso_day_of_week,
    extract(isodow from d)::int >= 6                      as is_weekend,
    {{ is_clearance_period('d') }}                        as is_clearance_period
from limiti, unnest(generate_series(d_min, d_max, interval 1 day)) as t(d)
