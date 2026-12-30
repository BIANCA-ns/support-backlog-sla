-- 06 | Reference month by segment. Volumes sit beside every rate.
CREATE OR REPLACE TABLE segments AS
WITH s AS (SELECT f.* FROM sla_flags f, params p WHERE created_month = period_start),
long AS (
    SELECT 'Team' AS dimension, team AS segment, * FROM s UNION ALL
    SELECT 'Category', category, * FROM s UNION ALL
    SELECT 'Priority (final)', priority, * FROM s UNION ALL
    SELECT 'Priority (initial)', initial_priority, * FROM s UNION ALL
    SELECT 'Channel', channel, * FROM s UNION ALL
    SELECT 'Customer tier', customer_tier, * FROM s UNION ALL
    SELECT 'Region', region, * FROM s
)
SELECT dimension, segment, count(*) AS received, sum(fr_met::INT) AS fr_met, round(100.0 * avg(fr_met::INT), 1) AS fr_sla_pct,
       sum(res_met::INT) AS res_met, round(100.0 * avg(res_met::INT), 1) AS res_sla_pct,
       count(*) - sum(resolved_by_me::INT) AS open_at_month_end,
       round(median(fr_bus_min) FILTER (responded_by_me) / 60.0, 1) AS fr_median_h,
       round(quantile_cont(fr_bus_min, .9) FILTER (responded_by_me) / 60.0, 1) AS fr_p90_h,
       round(median(res_bus_min) FILTER (resolved_by_me) / 60.0, 1) AS res_median_h_resolved_only,
       sum((reopened_at < month_end)::INT) AS reopened
FROM long GROUP BY ALL ORDER BY dimension, received DESC;

-- What the closing backlog is made of (all open tickets, including older ones).
CREATE OR REPLACE TABLE open_backlog AS
SELECT team, category, count(*) AS open_tickets,
       sum((created_at < p.period_start)::INT) AS opened_before_september,
       sum((age_bus_min <= p.res_sla_min)::INT) AS still_inside_24h,
       round(median(age_bus_min) / 60.0, 1) AS median_age_bus_h
FROM ticket_facts, params p WHERE resolved_at IS NULL GROUP BY ALL ORDER BY open_tickets DESC;
