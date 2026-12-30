"""Numbers, colors and shapes shared by the Tableau workbook and the web dashboard.

Everything is read from data/processed, so both versions always show the same figures.
"""
from pathlib import Path
import math
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/processed"
INK, FRAME, TAB, CARD, MID, PALE, TINT, RED, BLUSH, GREY, SOFT, TEAL, WHITE = (
    "#0e3336", "#0f4347", "#1b5a5e", "#f6faf9", "#23777b", "#bbd6d3", "#ddebe9", "#d8432b", "#efd1cc", "#55706f", "#bbd6d3", "#0b8a7e", "#ffffff")
MONTHS = {f"2026-{m:02d}-01": f"{n} 2026" for m, n in zip(range(4, 10), "Apr May Jun Jul Aug Sep".split())}
TEAMS = ["Integrations", "Frontline", "Billing"]
TOPICS = ["Payroll Export", "Time Clock Sync", "Login & Access", "How-To & Setup", "Billing & Invoices", "Mobile App"]
ICONS = {"Queue": '<path d="M4 6h16M4 12h16M4 18h10"/>', "Cause": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/>', "Plan": '<path d="M5 13l4.5 4.5L20 7"/>'}
FOOT = "Punchwell, Inc. Fictional company, synthetic data. Support hours: Mon to Fri, 8 AM to 8 PM ET."
read = lambda n: pd.read_csv(P / f"{n}.csv")


def figures():
    """One dictionary with every number on the three pages."""
    bm, sla, daily = read("backlog_monthly"), read("sla_monthly").set_index("month"), read("backlog_daily").groupby("day").closing_backlog.sum()
    t = pd.read_csv(P / "tickets_model.csv", parse_dates=["created_at", "resolved_at"])
    open_at = lambda day: t[(t.created_at < day) & ~(t.resolved_at < day)].groupby("category").size().reindex(TOPICS, fill_value=0)
    months = {}
    for key, name in MONTHS.items():
        q = bm[bm.month == key].set_index("team"); a, s = q.loc["All teams"], sla.loc[key]
        after = str((pd.Timestamp(key) + pd.offsets.MonthBegin(1)).date())
        solved = t[(t.created_month == key)].resolved_by_month_end.sum()
        start, end = open_at(key), open_at(after)
        assert end.sum() == a.closing_backlog and start.sum() == a.opening_backlog
        months[name] = dict(open=int(a.opening_backlog), came=int(a.received), solved=int(a.resolved), close=int(a.closing_backlog),
                            answered=int(s.fr_met), fast=int(s.res_met), cohort_solved=int(solved),
                            teams=[[int(q.opening_backlog[x]), int(q.closing_backlog[x])] for x in TEAMS],
                            topics=[[int(start[x]), int(end[x])] for x in TOPICS])
    i = bm[bm.team == "Integrations"]
    c = read("coverage_hourly").query("8 <= hour < 20")
    days = c[c.team == "Billing"].drop_duplicates("dow").n_days.sum()
    per_hour = (c.groupby("hour").tickets.sum() / days).tolist()
    today = c[c.dow == 1].groupby("hour").agents.sum().astype(int).tolist()
    moved = [a + (2 if h < 4 else -2 if h >= 8 else 0) for h, a in enumerate(today)]
    load = lambda agents: [sum(per_hour[b:b + 4]) / sum(agents[b:b + 4]) for b in (0, 4, 8)]
    cap, block = read("capacity_gap").iloc[0], read("coverage_blocks").set_index("block")
    return dict(months=months, start=int(bm[(bm.team == "All teams")].opening_backlog.iloc[0]), daily=[int(v) for v in daily],
                came=i.received.astype(int).tolist(), solved=i.resolved.astype(int).tolist(), per_hour=per_hour,
                plans={"Today": today, "After the move": moved}, load={"Today": load(today), "After the move": load(moved)},
                hold=float(cap.agents_to_hold_flat), clear=float(cap.agents_to_clear_excess_in_3_months),
                goals=[["Payroll tickets", "a month", f"{cap.sep_payroll:.0f}", "130"],
                       ["Morning answers", "on time", f"{block.fr_sla_pct['8 AM - 12 PM']:.0f}%", "80%"],
                       ["Integrations tickets", "open", str(months["Sep 2026"]["teams"][0][1]), f"{months['Sep 2026']['teams'][0][1] - cap.excess_backlog:.0f}"]])


# ---------- shapes ----------
def mini(x, y, w, h):
    """Outline of one small ticket: a rectangle with a bite on each side. (x, y) is the lower left corner."""
    m, r = y + h / 2, h * .19
    bite = lambda cx, s: [(cx + s * r * math.sin(a), m + s * r * math.cos(a)) for a in (0, math.pi / 4, math.pi / 2, 3 * math.pi / 4, math.pi)]
    return [(x, y), *bite(x, 1)[::-1], (x, y + h), (x + w, y + h), *bite(x + w, -1)[::-1], (x + w, y)]


def headset():
    """Outline of a headset, 16 wide and 15 high, centered on zero."""
    arc = lambda r: [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)) + .5) for a in range(180, -1, -15)]
    return [(-8, -7), (-8, 0), *arc(7), (8, 0), (8, -7), (4, -7), (4, 0), *arc(5)[::-1], (-4, 0), (-4, -7)]


def strip(points, half):
    """Upper and lower edges of a line of the given half width, so a line can be drawn as a polygon."""
    up, low = [], []
    for i, (x, y) in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        d1 = math.atan2(y - a[1], x - a[0]) if i else None
        d2 = math.atan2(b[1] - y, b[0] - x) if i < len(points) - 1 else None
        d1, d2 = d2 if d1 is None else d1, d1 if d2 is None else d2
        mid = (d1 + d2) / 2; k = min(half / max(math.cos((d1 - d2) / 2), .3), 2 * half)
        dx, dy = -math.sin(mid) * k, math.cos(mid) * k
        up.append((x + dx, y + dy)); low.append((x - dx, y - dy))
    return up, low


def rounded(x0, y0, x1, y1, r):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
            for cx, cy, s in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)) for a in range(s, s + 91, 15)]
