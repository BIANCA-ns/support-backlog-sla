-- 07 | Time to resolution that includes open tickets (Kaplan-Meier, reference month).
-- An open ticket tells us "at least this long so far". Dropping it makes resolution look faster.
CREATE OR REPLACE TABLE km_curve AS
WITH s AS (
    SELECT team, COALESCE(res_bus_min, age_bus_min) AS t, (resolved_at IS NOT NULL)::INT AS done
    FROM ticket_facts, params p WHERE created_month = p.period_start
), g AS (SELECT team, t, done FROM s UNION ALL SELECT 'All teams', t, done FROM s),
a AS (SELECT team, t, sum(done) AS d, count(*) AS c FROM g GROUP BY ALL),
r AS (SELECT *, sum(c) OVER (PARTITION BY team ORDER BY t DESC) AS at_risk FROM a)
SELECT team, t / 60.0 AS hours, at_risk, d AS resolved,
       CASE WHEN min(at_risk - d) OVER w = 0 THEN 0
            ELSE exp(sum(ln(CASE WHEN at_risk = d THEN 1 ELSE 1 - d * 1.0 / at_risk END)) OVER w) END AS still_open
FROM r WINDOW w AS (PARTITION BY team ORDER BY t);

CREATE OR REPLACE TABLE time_to_resolve AS
WITH naive AS (
    SELECT team, avg(res_bus_min) / 60 AS mean_h, median(res_bus_min) / 60 AS med_h, quantile_cont(res_bus_min, .9) / 60 AS p90_h, count(*) AS n
    FROM (SELECT team, res_bus_min FROM ticket_facts, params p WHERE created_month = p.period_start AND resolved_at IS NOT NULL
          UNION ALL SELECT 'All teams', res_bus_min FROM ticket_facts, params p WHERE created_month = p.period_start AND resolved_at IS NOT NULL)
    GROUP BY team
)
SELECT n.team, n.n AS resolved_tickets, round(mean_h, 1) AS mean_h_resolved_only, round(med_h, 1) AS median_h_resolved_only,
       round(p90_h, 1) AS p90_h_resolved_only,
       round((SELECT min(hours) FROM km_curve k WHERE k.team = n.team AND still_open <= .5), 1) AS median_h_with_open,
       round((SELECT min(hours) FROM km_curve k WHERE k.team = n.team AND still_open <= .1), 1) AS p90_h_with_open   -- NULL = not reached
FROM naive n ORDER BY resolved_tickets DESC;
