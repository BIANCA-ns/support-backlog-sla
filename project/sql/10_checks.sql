-- 10 | Control totals from the case brief. Any FAIL stops the pipeline.
CREATE OR REPLACE TABLE control_totals AS
WITH b AS (SELECT b.* FROM backlog_monthly b, params WHERE month = period_start AND team = 'All teams'),
     s AS (SELECT s.* FROM sla_monthly s, params WHERE month = period_start)
SELECT *, CASE WHEN expected = actual THEN 'PASS' ELSE 'FAIL' END AS result FROM (VALUES
 ('Tickets received', 1200, (SELECT received FROM b)), ('Opening backlog', 180, (SELECT opening_backlog FROM b)),
 ('Tickets resolved', 1080, (SELECT resolved FROM b)), ('Closing backlog', 300, (SELECT closing_backlog FROM b)),
 ('Backlog growth', 120, (SELECT net_change FROM b)),
 ('First responses within 4 h', 900, (SELECT fr_met FROM s)), ('First-response SLA %', 75, (SELECT fr_sla_pct FROM s)),
 ('Resolved within 24 h', 780, (SELECT res_met FROM s)), ('Resolution SLA %', 65, (SELECT res_sla_pct FROM s)),
 ('Closing backlog = tickets without a resolution', (SELECT count(*) FROM tickets WHERE resolved_at IS NULL), (SELECT closing_backlog FROM b)),
 ('Closing backlog = event ledger', (SELECT closing FROM backlog_ledger), (SELECT closing_backlog FROM b)),
 ('One row per ticket (duplicates left)', 0, (SELECT count(*) - count(DISTINCT ticket_id) FROM tickets)),
 ('Resolved before created', 0, (SELECT count(*) FROM tickets WHERE resolved_at < created_at OR first_response_at < created_at)),
 ('Status and resolution time disagree', 0, (SELECT count(*) FROM tickets WHERE (status = 'solved') <> (resolved_at IS NOT NULL)))
) v(check_name, expected, actual);
