-- 05 | SLA attainment and time distributions, by month of creation.
-- Every month is judged with what was known at its own month end, so months are comparable.
CREATE OR REPLACE TABLE sla_flags AS
SELECT f.*, odometer(month_end) - (odometer(created_at)) AS age_at_month_end,
       (resolved_at IS NOT NULL AND resolved_at < month_end)                                   AS resolved_by_me,
       (first_response_at IS NOT NULL AND first_response_at < month_end)                       AS responded_by_me,
       (first_response_at < month_end AND fr_bus_min <= p.fr_sla_min) IS TRUE                  AS fr_met,
       (resolved_at < month_end AND res_bus_min <= p.res_sla_min) IS TRUE                      AS res_met,
       (first_response_at < month_end AND fr_cal_min <= p.fr_sla_min) IS TRUE                  AS fr_met_calendar,
       (resolved_at < month_end AND res_cal_min <= p.res_sla_min) IS TRUE                      AS res_met_calendar,
       (first_resolved_at < month_end AND first_res_bus_min <= p.res_sla_min) IS TRUE          AS first_res_met
FROM ticket_facts f, params p
WHERE created_at >= DATE '2026-04-01';

CREATE OR REPLACE TABLE sla_monthly AS
SELECT created_month AS month, count(*) AS received,
       sum(fr_met::INT) AS fr_met, round(100.0 * avg(fr_met::INT), 1) AS fr_sla_pct,
       sum(res_met::INT) AS res_met, round(100.0 * avg(res_met::INT), 1) AS res_sla_pct,
       round(100.0 * sum(res_met::INT) / sum(resolved_by_me::INT), 1) AS res_sla_pct_resolved_only,
       round(median(fr_bus_min)  FILTER (responded_by_me) / 60.0, 1) AS fr_median_h,
       round(quantile_cont(fr_bus_min, .9) FILTER (responded_by_me) / 60.0, 1) AS fr_p90_h,
       round(median(res_bus_min) FILTER (resolved_by_me) / 60.0, 1) AS res_median_h_resolved_only
FROM sla_flags GROUP BY ALL ORDER BY month;

-- The same 780 on-time tickets under different denominators and rules (reference month).
CREATE OR REPLACE TABLE sla_denominators AS
WITH s AS (SELECT f.*, p.fr_sla_min, p.res_sla_min FROM sla_flags f, params p WHERE created_month = period_start)
SELECT * FROM (VALUES
 (1, 'Headline: all tickets received', (SELECT sum(res_met::INT) FROM s), (SELECT count(*) FROM s)),
 (2, 'Mature tickets only: resolved, or open past 24 business hours', (SELECT sum(res_met::INT) FROM s), (SELECT count(*) FROM s WHERE resolved_by_me OR age_at_month_end > res_sla_min)),
 (3, 'Resolved tickets only (biased: hides the open queue)', (SELECT sum(res_met::INT) FROM s), (SELECT count(*) FROM s WHERE resolved_by_me)),
 (4, 'First resolution instead of final (ignores reopens)', (SELECT sum(first_res_met::INT) FROM s), (SELECT count(*) FROM s)),
 (5, 'Calendar hours instead of business hours', (SELECT sum(res_met_calendar::INT) FROM s), (SELECT count(*) FROM s))
) v(ord, rule, met, eligible);
CREATE OR REPLACE TABLE fr_denominators AS
WITH s AS (SELECT f.*, p.fr_sla_min FROM sla_flags f, params p WHERE created_month = period_start)
SELECT * FROM (VALUES
 (1, 'Headline: all tickets received', (SELECT sum(fr_met::INT) FROM s), (SELECT count(*) FROM s)),
 (2, 'Tickets with an observed response only', (SELECT sum(fr_met::INT) FROM s), (SELECT count(*) FROM s WHERE responded_by_me)),
 (3, 'Calendar hours instead of business hours', (SELECT sum(fr_met_calendar::INT) FROM s), (SELECT count(*) FROM s))
) v(ord, rule, met, eligible);
