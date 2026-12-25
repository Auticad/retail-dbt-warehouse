-- Lo stato nei fatti deve coincidere con quello attuale dell'ordine: segnala resi e annulli tardivi non recepiti.
select f.order_line_id, f.status as stato_fatti, i.status as stato_attuale
from {{ ref('fct_sales') }} as f
left join {{ ref('int_order_lines_enriched') }} as i on i.order_line_id = f.order_line_id
where i.status is distinct from f.status
