# Is the support queue building up?

A backlog and SLA analysis for **Punchwell, Inc.**, a fictional US company that sells time-clock software. Built with **SQL (DuckDB) and Tableau**, with Python to run the steps.

> The company and its ticket data are synthetic. The only real data is the NYC 311 extract in `nyc311/`.

![Queue page: 180 + 1,200 - 1,080 = 300 open tickets](images/tableau-queue.png)

| Where does it pile up? | How do we shorten it? |
|---|---|
| ![Cause page](images/tableau-cause.png) | ![Plan page](images/tableau-plan-after.png) |

## The question

Punchwell gained customers and support says waiting times went up. Leadership wants to know three things: does the team need more people, is one type of problem causing the queue, and are the service targets being met?

## The answer

- **The queue is growing.** Open tickets went from 180 to 300 in September 2026.
- **It is mostly one team.** Integrations accounts for 102 of the 120 added tickets. Payroll Export tickets alone account for 77.
- **Targets are being missed.** 75% of tickets got a first response within 4 business hours, and 65% were resolved within 24.
- **Shifts do not match demand.** Mornings have 3.5 times as many new tickets per agent-hour as early afternoons.

**Recommendation:** fix the causes of Payroll Export tickets, move two agents to the early shift, and give Integrations two temporary agents. A general hiring plan is not supported by this data. The one-page version is in [docs/executive_summary.pdf](docs/executive_summary.pdf).

## Scope and definitions

The reference month is September 2026. April to August give the trend. Times are US Eastern.

| Term | Definition |
|---|---|
| Business hours | Monday to Friday, 8 AM to 8 PM Eastern, excluding company holidays |
| First-response SLA | Tickets answered within 4 business hours / all tickets received |
| Resolution SLA | Tickets resolved within 24 business hours / all tickets received |
| Resolved | Final resolution. A reopened ticket stays in the backlog |
| Closing backlog | Opening backlog + received - resolved |
| Median time to resolve | Kaplan-Meier median, which includes tickets that are still open |

The reasoning behind each rule, with an example, is in [docs/method_memo.md](docs/method_memo.md).

## Validation

| Check | How | Result |
|---|---|---|
| Control totals | 14 checks in `sql/10_checks.sql` against the case's reference figures and basic integrity rules | 14 of 14 pass |
| Independent calculation | `src/validate.py` rebuilds the results in pandas from the event log, with a minute-by-minute business clock | 7 of 7 match |
| Workbook check | Opened in Tableau Public 2026.3. All six months on the Queue page, three on the Cause page, and the buttons compared with the result tables | Same numbers |
| Second backlog method | Every solve and reopen counted as an event | Also ends at 300 |

## Tested on real data

The median time to resolve counts open tickets as well as solved ones. To check that choice, [nyc311/](nyc311/README.md) applies the same method to 40,275 real New York City 311 requests. An estimate made with September 30 information came within 1.1 percentage points of what had happened by December. Counting only closed requests was off by up to 56 points.

![NYC 311 check](images/nyc311_check.png)

## Data preparation

The raw export has 6,414 rows and becomes 6,365 customer tickets. The pipeline removes 27 duplicate rows and 22 test tickets. It also repairs 34 missing or impossible timestamps from the event log, 16 blank teams and 200 rows with inconsistent labels. The full log is `data/processed/dq_log.csv`.

## Project structure

| Path | Content |
|---|---|
| `sql/` | The analysis, in ten numbered steps |
| `../web/index.html` | The same three pages for the web. Opens in any browser, no installation |
| `tableau/support_backlog_sla.twbx` | Tableau workbook with its data inside: Queue, Cause and Plan |
| `nyc311/` | Companion section with real public data |
| `docs/` | One-page summary, method memo and data dictionary |
| `data/raw/`, `data/processed/` | Synthetic inputs and result tables |
| `images/` | Screenshots of the workbook and the web version |
| `src/` | Data generator, pipeline runner, validation, dashboard and workbook builders. `figures.py` feeds both versions, so their numbers always match |

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py     # optional: recreates the same synthetic data
python src/run_pipeline.py      # runs the SQL, the checks and the validation
python src/build_dashboard.py
python src/build_images.py      # page backgrounds for the workbook, needs Google Chrome
python src/build_tableau.py
```

## Limits

- The data is synthetic and its main patterns were built in, so this project shows a method and not facts about a real company. [The data dictionary](docs/data_dictionary.md) lists what was built in.
- The analysis locates the queue. It does not prove what causes payroll export problems.
- "After the move" on the Plan page is simple arithmetic: the same tickets divided by the new shifts. It does not forecast the backlog.
