-- The project's backlog and open-ticket methods on real NYC 311 requests (DuckDB).
-- Two agencies: DOT (streets, signals) and DPR (Parks: trees, playgrounds). Time is in calendar days.
CREATE OR REPLACE TABLE r AS
SELECT unique_key, agency, complaint_type, created_date, closed_date
FROM read_csv('nyc311/data/requests_sep2026.csv', header = true)
WHERE closed_date IS NULL OR closed_date >= created_date;            -- drops impossible closing dates

-- 1. Backlog equation against the server's own count of open requests.
CREATE OR REPLACE TABLE nyc_backlog AS
WITH f AS (SELECT agency, CAST(month AS DATE) AS month, sum(n) FILTER (flow = 'created') AS received, sum(n) FILTER (flow = 'closed') AS closed
           FROM read_csv('nyc311/data/monthly_flow.csv', header = true) GROUP BY ALL),
     o AS (SELECT agency, CAST(day AS DATE) AS day, open_requests FROM read_csv('nyc311/data/open_by_day.csv', header = true))
SELECT f.agency, f.month, a.open_requests AS opening, received, closed, a.open_requests + received - closed AS closing_by_equation,
       b.open_requests AS closing_counted, closing_by_equation - closing_counted AS difference
FROM f JOIN o a ON a.agency = f.agency AND a.day = f.month JOIN o b ON b.agency = f.agency AND b.day = CAST(f.month + INTERVAL 1 MONTH AS DATE)
ORDER BY f.agency, f.month;

-- 2. Stand on September 30 and estimate the share closed within N days in two ways.
--    Then check both against what really happened, using closings recorded up to December.
CREATE OR REPLACE TABLE s AS
SELECT agency, created_date, closed_date, closed_date < TIMESTAMP '2026-10-01' IS TRUE AS done,
       date_diff('second', created_date, CASE WHEN closed_date < TIMESTAMP '2026-10-01' THEN closed_date ELSE TIMESTAMP '2026-10-01' END) / 86400.0 AS t
FROM r;
CREATE OR REPLACE TABLE km AS
WITH a AS (SELECT agency, t, sum(done::INT) AS d, count(*) AS c FROM s GROUP BY ALL),
     k AS (SELECT *, sum(c) OVER (PARTITION BY agency ORDER BY t DESC) AS at_risk FROM a)
SELECT agency, t, exp(sum(ln(greatest(1e-12, 1 - d * 1.0 / at_risk))) OVER (PARTITION BY agency ORDER BY t)) AS still_open FROM k;
CREATE OR REPLACE TABLE nyc_estimates AS
SELECT g.agency, h.days,
       round(100.0 * (SELECT avg((t <= h.days)::INT) FROM s WHERE done AND s.agency = g.agency), 1) AS closed_requests_only_pct,
       round(100.0 * (1 - (SELECT min(still_open) FROM km WHERE km.agency = g.agency AND t <= h.days)), 1) AS with_open_requests_pct,
       round(100.0 * (SELECT avg((closed_date IS NOT NULL AND date_diff('second', created_date, closed_date) <= h.days * 86400)::INT) FROM s WHERE s.agency = g.agency), 1) AS actual_pct
FROM (SELECT DISTINCT agency FROM s) g, (VALUES (3), (7), (14), (21)) h(days) ORDER BY g.agency, h.days;
CREATE OR REPLACE TABLE nyc_summary AS
SELECT agency, count(*) AS requests, sum(done::INT) AS closed_by_sep_30, sum((closed_date IS NOT NULL)::INT) AS closed_by_access_date,
       round(median(t) FILTER (done), 1) AS median_days_closed_only,
       (SELECT round(min(t), 1) FROM km WHERE km.agency = s.agency AND still_open <= .5) AS median_days_with_open,
       round(median(COALESCE(date_diff('second', created_date, closed_date) / 86400.0, 9999)), 1) AS actual_median_days
FROM s GROUP BY agency ORDER BY agency;
