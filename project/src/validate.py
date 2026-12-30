"""Independent validation: recompute the headline numbers without the SQL and compare.

What is different here: pandas instead of SQL, the event log as the only source (the SQL reads the
ticket export first), and a brute-force business clock that walks through every minute of the year.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
raw, out = ROOT / "data/raw", ROOT / "data/processed"
tk = pd.read_csv(raw / "tickets.csv")
real = set(tk.loc[tk.customer_tier != "internal_test", "ticket_id"])
ev = pd.read_csv(raw / "ticket_events.csv", parse_dates=["event_at"])
ev = ev[ev.ticket_id.isin(real)]
ev["at"] = ev.event_at.dt.tz_convert("America/New_York").dt.tz_localize(None)

# One boolean per minute of 2026: is the desk open?
minutes = pd.date_range("2026-01-01", "2026-12-31 23:59", freq="min")
hol = set(pd.read_csv(raw / "holidays.csv").date)
is_open = (minutes.weekday < 5) & (minutes.hour >= 8) & (minutes.hour < 20) & ~minutes.strftime("%Y-%m-%d").isin(hol)
pos = lambda s: ((s - minutes[0]).dt.total_seconds() // 60).astype(int)
between = lambda a, b: np.array([is_open[i:j].sum() for i, j in zip(pos(a), pos(b))])

S, E = pd.Timestamp("2026-09-01"), pd.Timestamp("2026-10-01")
state = {}                                              # replay each ticket's history
for r in ev.sort_values("at", kind="stable").itertuples():
    s = state.setdefault(r.ticket_id, {"open": True, "resolved": pd.NaT, "responded": pd.NaT})
    if r.event_type == "created": s["created"] = r.at
    elif r.event_type == "first_response": s["responded"] = r.at
    elif r.event_type == "resolved": s["resolved"], s["open"] = r.at, False
    elif r.event_type == "reopened": s["resolved"], s["open"] = pd.NaT, True
d = pd.DataFrame.from_dict(state, orient="index")
sep = d[(d.created >= S) & (d.created < E)]
a, b = sep.dropna(subset=["responded"]), sep.dropna(subset=["resolved"])
mine = {"Tickets received": len(sep), "Opening backlog": int(((d.created < S) & ~(d.resolved < S)).sum()),
        "Tickets resolved": int(((d.resolved >= S) & (d.resolved < E)).sum()), "Closing backlog": int(d.open.sum()),
        "First responses within 4 h": int((between(a.created, a.responded) <= 240).sum()),
        "Resolved within 24 h": int((between(b.created, b.resolved) <= 1440).sum())}
sql = pd.read_csv(out / "control_totals.csv").set_index("check_name").actual
res = pd.DataFrame([(k, int(sql[k]), v, "PASS" if sql[k] == v else "FAIL") for k, v in mine.items()],
                   columns=["metric", "sql_result", "independent_result", "result"])

# Kaplan-Meier by hand, compared with the SQL curve
hrs = np.where(sep.resolved.notna(), 0, 1)
t = np.where(hrs == 0, between(sep.created, sep.resolved.fillna(E)), between(sep.created, pd.Series(E, sep.index)))
surv, med = 1.0, None
for x in np.unique(t):
    done, risk = ((t == x) & (hrs == 0)).sum(), (t >= x).sum()
    surv *= 1 - done / risk
    if med is None and surv <= .5: med = round(x / 60, 1)
km = pd.read_csv(out / "time_to_resolve.csv").set_index("team").loc["All teams", "median_h_with_open"]
res.loc[len(res)] = ["Median hours to resolve, open tickets included", km, med, "PASS" if abs(km - med) <= .1 else "FAIL"]
res.to_csv(out / "independent_validation.csv", index=False)
print(res.to_string(index=False))
if (res.result == "FAIL").any():
    raise SystemExit("Independent validation failed")
