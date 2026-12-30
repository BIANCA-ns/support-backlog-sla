"""Draw images/nyc311_check.png from the results (needs Google Chrome). Usage: python nyc311/plot_311.py"""
from pathlib import Path
import shutil, subprocess, tempfile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "nyc311/data/nyc_estimates.csv")
S = [("closed_requests_only_pct", "Estimate from closed requests only", "#f47230"), ("with_open_requests_pct", "Estimate with open requests included", "#257de0"),
     ("actual_pct", "What really happened (seen in December)", "#8a8f98")]
y = lambda v: 300 - v * 2.1
s = ""
for p, (ag, name) in enumerate([("DOT", "DOT: streets and signals"), ("DPR", "DPR: parks and trees")]):
    x0 = 50 + p * 500
    s += f"<text x='{x0}' y='76' class='h'>{name}</text>"
    for v in (0, 25, 50, 75, 100):
        s += f"<line x1='{x0}' x2='{x0 + 440}' y1='{y(v)}' y2='{y(v)}' stroke='#e4e6ea'/><text x='{x0 - 8}' y='{y(v) + 4}' text-anchor='end'>{v}%</text>"
    for i, r in enumerate(d[d.agency == ag].itertuples()):
        cx = x0 + 55 + i * 110
        s += f"<text x='{cx}' y='320' text-anchor='middle'>{r.days} days</text>"
        for j, (c, _, col) in enumerate(S):
            v, a = getattr(r, c), cx - 46 + j * 31
            s += (f"<path d='M{a} 300V{y(v) + 4}a4 4 0 0 1 4 -4h21a4 4 0 0 1 4 4V300z' fill='{col}'/><text class='v' x='{a + 14.5}' y='{y(v) - 5}' text-anchor='middle'>{v:.0f}</text>")
leg = "".join(f"<rect x='{50 + i * 290}' y='38' width='11' height='11' rx='3' fill='{c}'/><text x='{67 + i * 290}' y='48'>{n}</text>" for i, (_, n, c) in enumerate(S))
html = (f"<!DOCTYPE html><style>body{{margin:0;background:#fff}}text{{font:12.5px system-ui,sans-serif;fill:#5f6368}}.h{{font-weight:600;font-size:14px;fill:#191919}}.v{{fill:#191919;font-size:12px}}"
        f".t{{font-size:18px;font-weight:650;fill:#191919}}</style><svg width='1010' height='336'><text x='50' y='22' class='t'>Share of September 311 requests closed within N days, as estimated on September 30</text>{leg}{s}</svg>")
chrome = next(filter(None, map(shutil.which, ["google-chrome", "chromium", "chrome"])))
with tempfile.TemporaryDirectory() as t:
    h = Path(t) / "c.html"; h.write_text(html)
    subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=2", "--window-size=1010,346", f"--screenshot={ROOT / 'images/nyc311_check.png'}", h.as_uri()], check=True, capture_output=True)
