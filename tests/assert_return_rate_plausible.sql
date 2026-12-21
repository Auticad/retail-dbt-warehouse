-- Controllo di plausibilità: la quota di righe rese deve stare tra 0 e 10 %.
select share_returned
from (select avg(case when is_returned then 1.0 else 0.0 end) as share_returned from {{ ref('fct_sales') }})
where share_returned < 0 or share_returned > 0.10
