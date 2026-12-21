{# Periodo di saldi (regola semplificata): dal 4 gennaio a fine febbraio e in luglio-agosto.
   Il generatore dei dati applica la stessa regola agli sconti. #}
{% macro is_clearance_period(date_col) %}
(
    (month({{ date_col }}) = 1 and day({{ date_col }}) >= 4)
    or month({{ date_col }}) = 2
    or month({{ date_col }}) in (7, 8)
)
{% endmacro %}
