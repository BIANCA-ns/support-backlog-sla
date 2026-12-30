"""Download a small NYC 311 extract from NYC Open Data (dataset erm2-nwe9, public, no key needed).

Only seven columns are requested. Addresses, coordinates and free text are never downloaded.
Usage: python nyc311/fetch_311.py
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import io, json, urllib.parse, urllib.request
import pandas as pd

URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
OUT = Path(__file__).parent / "data"
AG = "agency in ('DOT','DPR')"


def get(**q):
    with urllib.request.urlopen(f"{URL}?{urllib.parse.urlencode({'$' + k: v for k, v in q.items()})}", timeout=110) as r:
        return pd.read_csv(io.BytesIO(r.read()))


def cohort(offset):
    return get(select="unique_key,created_date,closed_date,agency,complaint_type,borough,status",
               where=f"{AG} and created_date>='2026-09-01' and created_date<'2026-10-01'", order="unique_key", limit=25000, offset=offset)


def open_on(day):                     # requests open at the start of a day, counted by the server
    d = get(select="agency,count(*) as open_requests", where=f"{AG} and created_date<'{day}' and (closed_date is null or closed_date>='{day}')", group="agency")
    return d.assign(day=day)


def flow(col, a, b):
    d = get(select="agency,count(*) as n", where=f"{AG} and {col}>='{a}' and {col}<'{b}'", group="agency")
    return d.assign(month=a, flow=col.split("_")[0])


starts = [f"2026-{m:02d}-01" for m in range(4, 11)]
with ThreadPoolExecutor(4) as ex:
    rows = ex.map(cohort, [0, 25000])
    opened = ex.map(open_on, starts)
    flows = ex.map(lambda x: flow(*x), [(c, a, b) for a, b in zip(starts, starts[1:]) for c in ("created_date", "closed_date")])
    rows, opened, flows = pd.concat(rows), pd.concat(opened), pd.concat(flows)
OUT.mkdir(exist_ok=True)
rows.to_csv(OUT / "requests_sep2026.csv", index=False, lineterminator="\n")
opened.to_csv(OUT / "open_by_day.csv", index=False, lineterminator="\n")
flows.to_csv(OUT / "monthly_flow.csv", index=False, lineterminator="\n")
(OUT / "source.json").write_text(json.dumps({"dataset": "311 Service Requests from 2020 to Present", "id": "erm2-nwe9", "publisher": "NYC Open Data",
    "url": "https://data.cityofnewyork.us/d/erm2-nwe9", "accessed_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "rows": len(rows)}, indent=2) + "\n")
print(len(rows), "requests")
