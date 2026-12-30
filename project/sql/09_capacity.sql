-- 09 | Is it demand, productivity or staffing? Then size the gap.
CREATE OR REPLACE TABLE capacity_monthly AS
WITH h AS (SELECT CAST(date_trunc('month', date) AS DATE) AS month, team, sum(hours_worked) AS hours_worked,
                  count(*) AS staffed_days, avg(agents_scheduled) AS agents FROM staffing GROUP BY ALL)
SELECT b.month, b.team, b.received, b.resolved, b.closing_backlog, h.hours_worked, h.agents, h.staffed_days,
       round(b.resolved / h.hours_worked, 3) AS resolved_per_hour, round(b.received / h.hours_worked, 3) AS received_per_hour,
       c.active_customers, round(100.0 * b.received / c.active_customers, 2) AS tickets_per_100_customers
FROM backlog_monthly b JOIN h USING (month, team) JOIN customers c ON CAST(c.month AS DATE) = b.month
ORDER BY b.team, b.month;

-- Extra Integrations capacity, at September's productivity.
CREATE OR REPLACE TABLE capacity_gap AS
WITH s AS (SELECT * FROM capacity_monthly, params WHERE month = period_start AND team = 'Integrations'),
     pre AS (SELECT median(closing_backlog) AS normal_backlog FROM capacity_monthly WHERE team = 'Integrations' AND month BETWEEN DATE '2026-04-01' AND DATE '2026-06-01'),
     pay AS (SELECT count(*) FILTER (created_month = DATE '2026-09-01') AS sep_payroll,
                    count(*) FILTER (created_month BETWEEN DATE '2026-04-01' AND DATE '2026-08-01') / 5.0 AS avg_payroll_apr_aug
             FROM ticket_facts WHERE category = 'Payroll Export')
SELECT received, resolved, received - resolved AS monthly_gap, resolved_per_hour, hours_worked / agents AS hours_per_agent,
       round((received - resolved) / resolved_per_hour, 0) AS hours_to_hold_flat,
       round((received - resolved) / resolved_per_hour / (hours_worked / agents), 2) AS agents_to_hold_flat,
       closing_backlog - normal_backlog AS excess_backlog,
       round((closing_backlog - normal_backlog) / 3 / resolved_per_hour / (hours_worked / agents), 2) AS agents_to_clear_excess_in_3_months,
       sep_payroll, avg_payroll_apr_aug, sep_payroll - avg_payroll_apr_aug AS payroll_surge
FROM s, pre, pay;
