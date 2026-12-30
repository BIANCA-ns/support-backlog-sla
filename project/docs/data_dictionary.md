# Data dictionary

All files in `data/raw` are **synthetic**. They are created by `src/generate_data.py` with a fixed seed.

## tickets.csv: one row is one exported ticket (before cleaning)

| Column | Meaning |
|---|---|
| ticket_id | Ticket identifier |
| created_at, first_response_at, resolved_at | UTC timestamps. `resolved_at` is the final resolution and is blank while the ticket is open |
| priority | Final priority: Urgent, High, Normal, Low |
| category, channel | Topic and contact channel |
| status | new, open, reopened, solved |
| customer_tier | Starter, Professional, Enterprise. `internal_test` marks QA tickets, which are excluded |
| assigned_team | Frontline, Billing, Integrations |
| region | US census region of the customer *(added)* |

## Other files

| File | One row is | Columns |
|---|---|---|
| staffing.csv | a team on a working day | date, team, agents_scheduled, hours_worked |
| ticket_events.csv *(added)* | one event of a ticket | ticket_id, event_at (UTC), event_type, detail (priority) |
| shift_roster.csv *(added)* | one shift of a team | team, shift, start_hour, end_hour, agents (Eastern time) |
| holidays.csv *(added)* | a company holiday | date, holiday |
| customers.csv *(added)* | a month | month, active_customers |

*(added)* marks fields that the case brief did not list. They are assumptions needed for reopened tickets, hourly coverage and demand per customer.

## What was built into the data

These patterns were chosen by the author, so the analysis shows a method and does not discover facts about a real company.

- September lands exactly on the case's control totals.
- Payroll Export demand rises from September 8.
- The early shift has fewer agents than the late shift, and morning tickets wait longer for a first response.
- The export contains duplicates, test tickets, missing or impossible timestamps, blank teams and inconsistent labels.
