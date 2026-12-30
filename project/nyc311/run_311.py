"""Run nyc311/analyze_311.sql and save the results. Usage: python nyc311/run_311.py"""
from pathlib import Path
import os
import duckdb

os.chdir(Path(__file__).resolve().parents[1])
con = duckdb.connect()
con.execute(Path("nyc311/analyze_311.sql").read_text())
for t in ["nyc_backlog", "nyc_estimates", "nyc_summary"]:
    con.execute(f"COPY {t} TO 'nyc311/data/{t}.csv' (HEADER)")
    print(con.execute(f"SELECT * FROM {t}").df().to_string(index=False), "\n")
gap = con.execute("SELECT max(abs(difference) / received) FROM nyc_backlog").fetchone()[0]
assert gap < .001, "Backlog equation is more than 0.1% away from the counted backlog"   # see README: impossible closing dates
