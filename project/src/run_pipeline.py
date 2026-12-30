"""Run every SQL step in order, export the result tables, then run the independent validation.

Usage (from the project folder): python src/run_pipeline.py
"""
from pathlib import Path
import os, subprocess, sys
import duckdb

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
con = duckdb.connect()
for f in sorted(Path("sql").glob("*.sql")):
    con.execute(f.read_text())
    print("ran", f)
Path("data/processed").mkdir(parents=True, exist_ok=True)
for t in ["dq_log", "tickets_model", "backlog_daily", "backlog_monthly", "backlog_ledger", "sla_monthly", "sla_denominators",
          "fr_denominators", "segments", "open_backlog", "km_curve", "time_to_resolve", "coverage_hourly", "coverage_blocks",
          "capacity_monthly", "capacity_gap", "control_totals"]:
    if t == "tickets_model":        # one row per ticket, used by Tableau and the browser dashboard
        q = """SELECT f.ticket_id, f.created_at, f.first_response_at, f.resolved_at, f.reopened_at, f.priority, f.initial_priority, f.category,
                      f.channel, f.status, f.customer_tier, f.region, f.team, f.created_month, f.fr_bus_min / 60.0 AS first_response_bus_h,
                      f.res_bus_min / 60.0 AS resolution_bus_h, f.age_bus_min / 60.0 AS age_bus_h,
                      COALESCE(s.fr_met, false)::INT AS fr_met, COALESCE(s.res_met, false)::INT AS res_met,
                      COALESCE(s.resolved_by_me, false)::INT AS resolved_by_month_end, s.age_at_month_end AS age_at_month_end_bus_min, COALESCE(s.first_res_met, false)::INT AS first_res_met, (f.resolved_at IS NULL)::INT AS open_at_snapshot
               FROM ticket_facts f LEFT JOIN sla_flags s USING (ticket_id) ORDER BY ticket_id"""
    elif t == "backlog_daily":
        q = "SELECT * FROM backlog_daily ORDER BY day, team"
    elif t == "km_curve":
        q = "SELECT team, round(hours, 4) AS hours, at_risk, resolved, round(still_open, 6) AS still_open FROM km_curve ORDER BY team, hours"
    else:
        q = f"SELECT * FROM {t}"
    con.execute(f"COPY ({q}) TO 'data/processed/{t}.csv' (HEADER, DELIMITER ',')")
bad = con.execute("SELECT count(*) FROM control_totals WHERE result = 'FAIL'").fetchone()[0]
print(con.execute("SELECT check_name, expected, actual, result FROM control_totals").df().to_string(index=False))
if bad:
    sys.exit(f"{bad} control total(s) failed")
subprocess.run([sys.executable, "src/validate.py"], check=True)
