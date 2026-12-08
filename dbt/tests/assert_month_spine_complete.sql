-- LN2: Der Monatskalender darf keine Lücke haben. Pro Station muss die Zahl der
-- Zeilen genau der Zahl der Monate zwischen erstem und letztem Monat entsprechen,
-- und jeder Monat darf nur einmal vorkommen.
select site_code, count(*) as n, count(distinct month_start) as n_distinct,
       date_diff('month', min(month_start), max(month_start)) + 1 as n_expected
from {{ ref('mart_monthly_coverage') }}
group by site_code
having count(*) <> date_diff('month', min(month_start), max(month_start)) + 1
    or count(*) <> count(distinct month_start)
