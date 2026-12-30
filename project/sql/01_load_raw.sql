-- 01 | Load the raw exports exactly as delivered (everything as text, no fixes here).
-- Dialect: DuckDB. Paths are relative to the project folder.
CREATE OR REPLACE TABLE raw_tickets  AS SELECT * FROM read_csv('data/raw/tickets.csv',       header = true, all_varchar = true);
CREATE OR REPLACE TABLE raw_events   AS SELECT * FROM read_csv('data/raw/ticket_events.csv', header = true, all_varchar = true);
CREATE OR REPLACE TABLE staffing     AS SELECT * FROM read_csv('data/raw/staffing.csv',      header = true);
CREATE OR REPLACE TABLE shift_roster AS SELECT * FROM read_csv('data/raw/shift_roster.csv',  header = true);
CREATE OR REPLACE TABLE holidays     AS SELECT * FROM read_csv('data/raw/holidays.csv',      header = true);
CREATE OR REPLACE TABLE customers    AS SELECT * FROM read_csv('data/raw/customers.csv',     header = true);

-- Analysis parameters live in one place.
CREATE OR REPLACE TABLE params AS
SELECT DATE '2026-09-01'                AS period_start,    -- reference month
       TIMESTAMP '2026-10-01 00:00:00'  AS snapshot_at,     -- extract time, US Eastern
       4 * 60                           AS fr_sla_min,      -- first response: 4 business hours
       24 * 60                          AS res_sla_min,     -- resolution: 24 business hours
       8 * 60                           AS open_min,        -- desk opens 8:00 AM ET
       20 * 60                          AS close_min;       -- desk closes 8:00 PM ET
