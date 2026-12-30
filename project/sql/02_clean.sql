-- 02 | Clean the export and log every repair.
-- Grain after this step: one row per customer ticket. All times become US Eastern.
CREATE OR REPLACE TABLE events AS
SELECT ticket_id, event_type, NULLIF(detail, '') AS detail,
       timezone('America/New_York', CAST(event_at AS TIMESTAMPTZ)) AS event_at
FROM raw_events;

CREATE OR REPLACE TABLE event_times AS
SELECT ticket_id,
       min(event_at) FILTER (event_type = 'first_response') AS log_first_response,
       min(event_at) FILTER (event_type = 'resolved')       AS log_first_resolved,
       max(event_at) FILTER (event_type = 'resolved')       AS log_last_resolved,
       min(event_at) FILTER (event_type = 'reopened')       AS log_reopened,
       max(detail)   FILTER (event_type = 'created')        AS initial_priority
FROM events GROUP BY ticket_id;

CREATE OR REPLACE TABLE typed AS
SELECT DISTINCT                                              -- drops rows exported twice
       ticket_id,
       timezone('America/New_York', CAST(created_at AS TIMESTAMPTZ))                    AS created_at,
       timezone('America/New_York', CAST(NULLIF(first_response_at, '') AS TIMESTAMPTZ)) AS raw_first_response,
       timezone('America/New_York', CAST(NULLIF(resolved_at, '') AS TIMESTAMPTZ))       AS raw_resolved,
       priority, category AS raw_category, channel AS raw_channel, status, customer_tier,
       NULLIF(assigned_team, '') AS raw_team, region
FROM raw_tickets;

CREATE OR REPLACE TABLE tickets AS
WITH labelled AS (
    SELECT t.*,
           CASE WHEN lower(replace(raw_category, '-', ' ')) = 'payroll export' THEN 'Payroll Export'
                WHEN raw_category = 'Login and Access' THEN 'Login & Access'
                ELSE raw_category END AS category,
           CASE lower(raw_channel) WHEN 'e-mail' THEN 'Email' WHEN 'chat' THEN 'Chat' ELSE raw_channel END AS channel
    FROM typed t
    WHERE customer_tier <> 'internal_test'                   -- QA tickets are not customer demand
)
SELECT l.ticket_id, l.created_at,
       -- a response stamped before creation is clock skew: use the event log
       CASE WHEN raw_first_response >= created_at THEN raw_first_response ELSE e.log_first_response END AS first_response_at,
       -- solved but no timestamp: use the event log
       CASE WHEN raw_resolved IS NULL AND status = 'solved' THEN e.log_last_resolved ELSE raw_resolved END AS resolved_at,
       l.priority, e.initial_priority, l.category, l.channel, l.status, l.customer_tier, l.region,
       COALESCE(raw_team, CASE WHEN category IN ('Payroll Export', 'Time Clock Sync') THEN 'Integrations'
                               WHEN category = 'Billing & Invoices' THEN 'Billing' ELSE 'Frontline' END) AS team,
       e.log_first_resolved AS first_resolved_at, e.log_reopened AS reopened_at
FROM labelled l LEFT JOIN event_times e USING (ticket_id);

CREATE OR REPLACE TABLE dq_log AS
SELECT * FROM (VALUES
  (1, 'Rows in the raw export', (SELECT count(*) FROM raw_tickets), 'Starting point'),
  (2, 'Rows exported twice', (SELECT (SELECT count(*) FROM raw_tickets) - (SELECT count(*) FROM typed)), 'Removed exact duplicates'),
  (3, 'Internal test tickets', (SELECT count(*) FROM typed WHERE customer_tier = 'internal_test'), 'Excluded from every metric'),
  (4, 'Solved tickets without a resolution time', (SELECT count(*) FROM typed WHERE status = 'solved' AND raw_resolved IS NULL AND customer_tier <> 'internal_test'), 'Recovered from the event log'),
  (5, 'Response time missing although the log has one', (SELECT count(*) FROM typed JOIN event_times USING (ticket_id) WHERE raw_first_response IS NULL AND log_first_response IS NOT NULL), 'Recovered from the event log'),
  (6, 'Response stamped before creation', (SELECT count(*) FROM typed WHERE raw_first_response < created_at AND customer_tier <> 'internal_test'), 'Replaced with the event-log time'),
  (7, 'Blank assigned team', (SELECT count(*) FROM typed WHERE raw_team IS NULL AND customer_tier <> 'internal_test'), 'Derived from category'),
  (8, 'Category or channel spelling variants', (SELECT count(*) FROM typed WHERE customer_tier <> 'internal_test' AND (raw_category IN ('payroll export', 'Payroll-Export', 'Login and Access') OR raw_channel IN ('e-mail', 'CHAT'))), 'Standardized labels'),
  (9, 'Clean customer tickets', (SELECT count(*) FROM tickets), 'One row per ticket')
) v(step, check_name, n, treatment);
