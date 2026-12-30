-- 03 | Business-hours clock.
-- Idea: give each day a running count of support minutes. The business time between two
-- timestamps is then a subtraction, with no loops: like reading an odometer twice.
CREATE OR REPLACE TABLE calendar AS
WITH d AS (
    SELECT CAST(x AS DATE) AS day FROM range(TIMESTAMP '2026-01-01', TIMESTAMP '2027-01-01', INTERVAL 1 DAY) r(x)
), f AS (
    SELECT d.day, h.holiday, (isodow(d.day) <= 5 AND h.day IS NULL) AS is_open
    FROM d LEFT JOIN (SELECT CAST(date AS DATE) AS day, holiday FROM holidays) h USING (day)
)
SELECT day, holiday, is_open,
       COALESCE(sum(CASE WHEN is_open THEN 720 ELSE 0 END)
           OVER (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS open_min_before
FROM f;

CREATE OR REPLACE MACRO odometer(ts) AS (
    SELECT c.open_min_before + CASE WHEN c.is_open
               THEN greatest(0, least(p.close_min, datediff('minute', CAST(c.day AS TIMESTAMP), ts)) - p.open_min) ELSE 0 END
    FROM calendar c, params p WHERE c.day = CAST(ts AS DATE)
);

CREATE OR REPLACE TABLE ticket_facts AS
WITH o AS (
    SELECT t.*, odometer(created_at) AS o_created, odometer(first_response_at) AS o_resp,
           odometer(resolved_at) AS o_res, odometer(first_resolved_at) AS o_first_res,
           odometer((SELECT snapshot_at FROM params)) AS o_snap
    FROM tickets t
)
SELECT ticket_id, created_at, first_response_at, resolved_at, first_resolved_at, reopened_at, priority, initial_priority,
       category, channel, status, customer_tier, region, team,
       CAST(date_trunc('month', created_at) AS DATE)            AS created_month,
       date_trunc('month', created_at) + INTERVAL 1 MONTH       AS month_end,
       o_resp - o_created                                       AS fr_bus_min,
       o_res  - o_created                                       AS res_bus_min,
       o_first_res - o_created                                  AS first_res_bus_min,
       o_snap - o_created                                       AS age_bus_min,
       datediff('minute', created_at, first_response_at)        AS fr_cal_min,
       datediff('minute', created_at, resolved_at)              AS res_cal_min
FROM o;
