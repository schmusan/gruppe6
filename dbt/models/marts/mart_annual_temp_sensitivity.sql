-- Mart (LN2): Jahresmittel für mehrere Schwellen der Mindestabdeckung.
--
-- Grain: eine Zeile = eine Station × eine Schwelle × ein Kalenderjahr.
--
-- Zweck (Feedback Kolloquium 1, Frage 2): Wie verändern sich die Zahl der
-- gültigen Monate, der vollständigen Jahre und damit die Trends, wenn die
-- Mindestabdeckung von 80 % variiert wird? Die Schwellen stehen in
-- dbt_project.yml (var coverage_thresholds). Die Regeln sind identisch mit
-- mart_monthly_temp / mart_annual_temp: Monat gültig ab Schwelle, Jahr nur mit
-- 12 gültigen Monaten, Jahresmittel = Mittel der 12 Monatsmittel. Der Test
-- assert_sensitivity_matches_annual prüft, dass bei 0.8 exakt die
-- LN1-Jahreswerte entstehen.
--
-- Basis ist mart_monthly_coverage (lückenloser Kalender), damit auch Monate
-- ohne jede Zeile als "nicht gültig" mitgezählt werden.

with thresholds as (

    select unnest({{ var('coverage_thresholds') }}) as coverage_threshold

),

monthly as (

    select
        m.site_code,
        m.year,
        t.coverage_threshold,
        m.n_valid_hours >= t.coverage_threshold * m.n_expected_hours as is_valid,
        m.t2m_mean_c
    from {{ ref('mart_monthly_coverage') }} m
    cross join thresholds t

),

annual as (

    select
        site_code,
        coverage_threshold,
        year,
        count(*)                                  as n_months_in_period,
        count(*) filter (where is_valid)          as n_valid_months,
        avg(t2m_mean_c) filter (where is_valid)   as t2m_mean_valid_months_c
    from monthly
    group by site_code, coverage_threshold, year

)

select
    site_code,
    cast(coverage_threshold as double)            as coverage_threshold,
    year,
    n_months_in_period,
    n_valid_months,
    n_valid_months = 12                           as is_complete,
    case when n_valid_months = 12 then round(t2m_mean_valid_months_c, 3) end as t2m_annual_c
from annual
