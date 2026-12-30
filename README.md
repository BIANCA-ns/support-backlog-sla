# Is the support queue building up?

A support backlog and SLA analysis for **Punchwell, Inc.**, a fictional US company that sells time-clock software. Built with **SQL (DuckDB) and Tableau**, with Python for data generation and validation. The company data is synthetic. A companion section tests the method on real New York City 311 records.

**[Open the interactive dashboard](https://bianca-ns.github.io/support-backlog-sla/web/)** (runs in the browser, no Tableau needed)

[![Queue page of the support dashboard, September 2026: 180 tickets already waiting, plus 1,200 that came in, minus 1,080 solved, leaves 300 still open](project/images/web-queue.png)](https://bianca-ns.github.io/support-backlog-sla/web/)

**Question.** Punchwell gained customers and support says waiting times went up. Does the team need more people, is one type of problem causing the queue, and are the service targets being met?

**Answer.** Open tickets went from 180 to 300 in September 2026. One team, Integrations, accounts for 102 of the 120 added tickets, and Payroll Export tickets alone account for 77. Across all tickets, 75% got a first response within 4 business hours and 65% were resolved within 24.

**Recommendation.** Fix the causes of Payroll Export tickets, move two agents to the early shift, and give Integrations two temporary agents. The data does not support a general hiring plan. It shows where the queue grew, not why customers have payroll export problems.

## Where to look

| If you have | Open |
|---|---|
| 1 minute | [One-page summary](project/docs/executive_summary.md) |
| 5 minutes | [Full write-up: scope, metric definitions, validation, limits](project/README.md) |
| 10 minutes | [Method memo](project/docs/method_memo.md) and [NYC 311 test on real data](project/nyc311/README.md) |
| Tableau | [Packaged workbook](project/tableau/support_backlog_sla.twbx), with its data included |
| Time for the code | [SQL queries](project/sql) and [validation script](project/src/validate.py) |

## Can the numbers be trusted?

- All 14 control checks pass, and 7 of 7 results match an independent calculation in pandas.
- The method was tested on 40,275 real NYC 311 requests. An estimate made with September 30 information came within 1.1 percentage points of what had happened by December.
- The definition matters: leaving open tickets out would make the 65% resolution rate look like 83%.

## Folders

- `project/` has the analysis: SQL, Tableau, Python, data, documents and images.
- `web/` has the source of the [interactive dashboard](https://bianca-ns.github.io/support-backlog-sla/web/), a single HTML file.

To rebuild everything, run the commands in [Run it](project/README.md#run-it) from inside `project/`.

Real data source: [311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/d/erm2-nwe9), NYC Open Data. The extract has no names, addresses or free text.
