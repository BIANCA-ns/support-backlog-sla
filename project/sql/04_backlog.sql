-- 04 | Backlog: opening + received - resolved = closing.
-- Main definition (net): a ticket counts as resolved once, at its FINAL resolution. A ticket that
-- was solved and then reopened therefore stays in the backlog until it is solved for good.
CREATE OR REPLACE TABLE backlog_daily AS
WITH grid AS (
    SELECT c.day, c.is_open, c.holiday, t.team FROM calendar c, (SELECT DISTINCT team FROM ticket_facts) t
    WHERE c.day BETWEEN DATE '2026-04-01' AND DATE '2026-09-30'
), r AS (SELECT CAST(created_at  AS DATE) AS day, team, count(*) AS n FROM ticket_facts GROUP BY ALL),
   s AS (SELECT CAST(resolved_at AS DATE) AS day, team, count(*) AS n FROM ticket_facts WHERE resolved_at IS NOT NULL GROUP BY ALL),
   o AS (SELECT team, count(*) AS n FROM ticket_facts WHERE created_at < DATE '2026-04-01' GROUP BY team)
SELECT g.day, g.team, g.is_open, g.holiday, COALESCE(r.n, 0) AS received, COALESCE(s.n, 0) AS resolved,
       o.n + sum(COALESCE(r.n, 0) - COALESCE(s.n, 0)) OVER (PARTITION BY g.team ORDER BY g.day) AS closing_backlog
FROM grid g LEFT JOIN r USING (day, team) LEFT JOIN s USING (day, team) JOIN o USING (team);

CREATE OR REPLACE TABLE backlog_monthly AS
WITH m AS (
    SELECT CAST(date_trunc('month', day) AS DATE) AS month, team, sum(received) AS received, sum(resolved) AS resolved,
           arg_max(closing_backlog, day) AS closing_backlog
    FROM backlog_daily GROUP BY ALL
)
SELECT month, team, closing_backlog - received + resolved AS opening_backlog, received, resolved, closing_backlog,
       received - resolved AS net_change FROM m
UNION ALL
SELECT month, 'All teams', sum(closing_backlog - received + resolved), sum(received), sum(resolved), sum(closing_backlog),
       sum(received - resolved) FROM m GROUP BY month
ORDER BY month, team;

-- Second definition (ledger): count every solve and every reopen when it happened.
-- It must reach the same closing backlog; the opening can differ because some tickets that
-- looked solved on day 1 were reopened later.
CREATE OR REPLACE TABLE backlog_ledger AS
WITH p AS (SELECT CAST(period_start AS TIMESTAMP) AS s, snapshot_at AS e FROM params),
     x AS (SELECT v.*, p.s, p.e FROM events v JOIN tickets USING (ticket_id), p)
SELECT sum(CASE WHEN event_at < s THEN CASE event_type WHEN 'created' THEN 1 WHEN 'reopened' THEN 1 WHEN 'resolved' THEN -1 ELSE 0 END ELSE 0 END) AS opening_point_in_time,
       count(*) FILTER (event_at >= s AND event_type = 'created')  AS received,
       count(*) FILTER (event_at >= s AND event_type = 'reopened') AS reopened,
       count(*) FILTER (event_at >= s AND event_type = 'resolved') AS solve_events,
       sum(CASE event_type WHEN 'created' THEN 1 WHEN 'reopened' THEN 1 WHEN 'resolved' THEN -1 ELSE 0 END) AS closing
FROM x;
