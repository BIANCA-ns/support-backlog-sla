-- 08 | Demand by weekday and hour against the shift roster (April to September).
CREATE OR REPLACE TABLE hours AS SELECT CAST(range AS INT) AS hour FROM range(0, 24);
CREATE OR REPLACE TABLE coverage_hourly AS
WITH open_days AS (SELECT isodow(day) AS dow, count(*) AS n_days FROM calendar
                   WHERE is_open AND day BETWEEN DATE '2026-04-01' AND DATE '2026-09-30' GROUP BY 1),
arr AS (SELECT isodow(created_at) AS dow, hour(created_at) AS hour, team, count(*) AS tickets
        FROM ticket_facts f JOIN calendar c ON c.day = CAST(f.created_at AS DATE)
        WHERE c.is_open AND created_at >= DATE '2026-04-01' GROUP BY ALL),
ag AS (SELECT h.hour, r.team, sum(CASE WHEN h.hour >= start_hour AND h.hour < end_hour THEN agents ELSE 0 END) AS agents
       FROM hours h, shift_roster r GROUP BY ALL)
SELECT d.dow, ag.hour, ag.team, COALESCE(tickets, 0) AS tickets, d.n_days,
       COALESCE(tickets, 0) * 1.0 / d.n_days AS tickets_per_day, ag.agents,
       CASE WHEN ag.agents > 0 THEN COALESCE(tickets, 0) * 1.0 / d.n_days / ag.agents END AS tickets_per_agent_hour
FROM open_days d CROSS JOIN ag LEFT JOIN arr ON arr.dow = d.dow AND arr.hour = ag.hour AND arr.team = ag.team
ORDER BY ALL;

-- First-response SLA by the time of day the ticket arrived (reference month).
CREATE OR REPLACE TABLE coverage_blocks AS
WITH s AS (
    SELECT f.*, CASE WHEN NOT c.is_open OR hour(created_at) < 8 OR hour(created_at) >= 20 THEN 'Desk closed'
                     WHEN hour(created_at) < 12 THEN '8 AM - 12 PM' WHEN hour(created_at) < 16 THEN '12 PM - 4 PM' ELSE '4 PM - 8 PM' END AS block
    FROM sla_flags f JOIN calendar c ON c.day = CAST(created_at AS DATE), params p WHERE created_month = period_start
)
SELECT block, count(*) AS received, sum(fr_met::INT) AS fr_met, round(100.0 * avg(fr_met::INT), 1) AS fr_sla_pct,
       CASE block WHEN '8 AM - 12 PM' THEN (SELECT sum(agents) FROM shift_roster WHERE shift = 'Early')
                  WHEN '12 PM - 4 PM' THEN (SELECT sum(agents) FROM shift_roster)
                  WHEN '4 PM - 8 PM' THEN (SELECT sum(agents) FROM shift_roster WHERE shift = 'Late') ELSE 0 END AS agents_on_shift
FROM s GROUP BY block ORDER BY CASE block WHEN '8 AM - 12 PM' THEN 1 WHEN '12 PM - 4 PM' THEN 2 WHEN '4 PM - 8 PM' THEN 3 ELSE 4 END;
