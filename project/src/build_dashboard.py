"""Build ../web/index.html: one self-contained page with the data inside (no server, no libraries).

Usage: python src/build_dashboard.py
"""
import json
import pandas as pd
from figures import FOOT, ICONS, MONTHS, ROOT, TEAMS, TOPICS, figures

data = dict(figures(), teams=TEAMS, topics=TOPICS, icons=ICONS, days=[pd.Period(k[:7]).days_in_month for k in MONTHS])
html = (ROOT / "src/dashboard_template.html").read_text(encoding="utf-8")
html = html.replace("/*DATA*/", json.dumps(data, separators=(",", ":"))).replace("/*FOOT*/", FOOT)
(ROOT.parent / "web").mkdir(exist_ok=True)
(ROOT.parent / "web/index.html").write_text(html, encoding="utf-8")
print("wrote ../web/index.html", round(len(html) / 1024), "KB")
