"""Generate the SYNTHETIC support dataset for Punchwell, Inc. (a fictional US company).

Every row is invented. The seed is fixed, so running this script again gives identical files.
Outcomes are calibrated so the September 2026 reference month lands exactly on the case's
control totals: 1,200 received, 1,080 resolved, backlog 180 -> 300, 900 first responses
within 4 h and 780 resolutions within 24 h (business hours).

Usage: python src/generate_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20260930
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
TZ = "America/New_York"
BASE = pd.Timestamp("2026-01-01")                       # minute 0 of the local (Eastern) axis
SNAPSHOT = pd.Timestamp("2026-10-01 00:00")             # extract taken when September closed

HOLIDAYS = {"2026-01-01": "New Year's Day", "2026-01-19": "Martin Luther King Jr. Day",
            "2026-05-25": "Memorial Day", "2026-06-19": "Juneteenth",
            "2026-07-03": "Independence Day (observed)", "2026-09-07": "Labor Day",
            "2026-11-26": "Thanksgiving Day", "2026-11-27": "Day after Thanksgiving",
            "2026-12-25": "Christmas Day"}
OPEN_MIN, CLOSE_MIN = 8 * 60, 20 * 60                   # support desk: Mon-Fri 08:00-20:00 Eastern

# Tickets received per month and team, and the open tickets each team carries out of the month.
RECEIVED = {3: dict(F=535, B=165, I=200), 4: dict(F=555, B=170, I=205), 5: dict(F=575, B=178, I=212),
            6: dict(F=598, B=183, I=224), 7: dict(F=624, B=188, I=238), 8: dict(F=654, B=196, I=270),
            9: dict(F=655, B=205, I=340)}
CLOSING = {3: dict(F=45, B=12, I=38), 4: dict(F=46, B=12, I=40), 5: dict(F=47, B=13, I=44),
           6: dict(F=48, B=12, I=52), 7: dict(F=50, B=13, I=71), 8: dict(F=56, B=14, I=110),
           9: dict(F=72, B=16, I=212)}
FR_MET_RATE = {3: .86, 4: .86, 5: .855, 6: .84, 7: .82, 8: .79, 9: .75}
RES_MET = {3: 684, 4: 707, 5: 733, 6: 744, 7: 746, 8: 762, 9: 780}   # resolved within 24 h, as of month end
TEAM = {"F": "Frontline", "B": "Billing", "I": "Integrations"}
CATS = {"F": (["Login & Access", "How-To & Setup", "Mobile App"], [.40, .35, .25]),
        "B": (["Billing & Invoices"], [1.0]),
        "I": (["Payroll Export", "Time Clock Sync"], [.55, .45])}
CAT_EFFORT = {"Login & Access": .7, "How-To & Setup": .9, "Mobile App": 1.5, "Billing & Invoices": 1.0,
              "Payroll Export": 1.35, "Time Clock Sync": .8}
ROSTER = [("Frontline", "Early", 8, 16, 2), ("Frontline", "Late", 12, 20, 3),
          ("Billing", "Early", 8, 16, 1), ("Billing", "Late", 12, 20, 1),
          ("Integrations", "Early", 8, 16, 1), ("Integrations", "Late", 12, 20, 2)]
CUSTOMERS = {4: 4100, 5: 4210, 6: 4330, 7: 4450, 8: 4610, 9: 4780}

rng = np.random.default_rng(SEED)
days = pd.date_range(BASE, "2026-12-31")
is_open = np.array([d.weekday() < 5 and str(d.date()) not in HOLIDAYS for d in days])
OPEN = np.concatenate([i * 1440 + np.arange(OPEN_MIN, CLOSE_MIN) for i in np.flatnonzero(is_open)])


def bm(t):
    """Open minutes elapsed before local minute t."""
    return np.searchsorted(OPEN, t, side="left")


def add_bm(t, d):
    """Local minute reached after d open minutes."""
    return OPEN[np.minimum(bm(t) + np.asarray(d, dtype=int), len(OPEN) - 1)]


def minute(ts):
    return int((pd.Timestamp(ts) - BASE).total_seconds() // 60)


HOUR_W = np.array([.4, .2, .1, .1, .1, .3, .9, 2.6, 6.2, 9.4, 10.2, 9.0, 7.0, 6.6, 6.4, 6.0,
                   5.2, 4.6, 3.7, 3.0, 2.2, 1.6, 1.1, .7])
DOW_W = np.array([1.32, 1.14, 1.05, 1.0, .92, .16, .13])


def arrivals(month, n, team):
    ds = pd.date_range(f"2026-{month:02d}-01", periods=pd.Period(f"2026-{month:02d}").days_in_month)
    w = np.array([DOW_W[d.weekday()] * (.22 if str(d.date()) in HOLIDAYS else 1) for d in ds])
    if team == "I" and month == 9:                      # payroll-export release on Sep 8 (assumption)
        w = w * np.where(ds >= "2026-09-08", 1.45, 1.0)
    d = rng.choice(len(ds), n, p=w / w.sum())
    h = rng.choice(24, n, p=HOUR_W / HOUR_W.sum())
    return np.sort(minute(ds[0]) + d * 1440 + h * 60 + rng.integers(0, 60, n))


def bisect(count, target, lo, hi, increasing):
    """Find a scale whose integer count is as close as possible to target."""
    best = (10**9, None)
    for _ in range(70):
        mid = np.sqrt(lo * hi)
        c = count(mid)
        if abs(c - target) < best[0]:
            best = (abs(c - target), mid)
        if c == target:
            break
        if (c < target) == increasing:
            lo = mid
        else:
            hi = mid
    return best[1]


def build_month(m, carried):
    end = minute(pd.Timestamp(2026, m, 1) + pd.offsets.MonthBegin(1))
    parts = []
    for t in "FBI":
        n = RECEIVED[m][t]
        created = arrivals(m, n, t)
        cats, p = CATS[t]
        if t == "I" and m == 9:
            p = [.68, .32]
        cat = rng.choice(cats, n, p=p)
        pri = rng.choice(["Urgent", "High", "Normal", "Low"], n, p=[.08, .22, .52, .18])
        parts.append(pd.DataFrame(dict(team=t, created=created, category=cat, priority=pri, month=m,
                                       z=rng.normal(size=n))))
    df = pd.concat(parts, ignore_index=True)
    effort = df.category.map(CAT_EFFORT).to_numpy() * \
        df.priority.map(dict(Urgent=.45, High=.75, Normal=1.0, Low=1.35)).to_numpy()
    still = {t: int(((carried.team == t) & (carried.resolved >= end)).sum()) for t in "FBI"} \
        if len(carried) else dict(F=0, B=0, I=0)

    def durations(sigma):
        D = np.zeros(len(df), int)
        for t in "FBI":
            i = np.flatnonzero(df.team == t)
            f = lambda s: np.maximum(12, s * effort[i] * np.exp(sigma * df.z.to_numpy()[i])).astype(int)
            opened = lambda s: int((add_bm(df.created.to_numpy()[i], f(s)) >= end).sum())
            D[i] = f(bisect(opened, CLOSING[m][t] - still[t], 1, 1e6, True))
        return D

    met = lambda D: int(((D <= 1440) & (add_bm(df.created.to_numpy(), D) < end)).sum())
    # Choose the spread of durations that gives the month's on-time count.
    sigma = min(np.arange(.5, 2.6, .04), key=lambda s: abs(met(durations(s)) - RES_MET[m]))
    D = durations(sigma)
    created = df.created.to_numpy()
    for t in "FBI":                                     # exact closing backlog
        i = np.flatnonzero(df.team == t)
        gap = CLOSING[m][t] - still[t] - int((add_bm(created[i], D[i]) >= end).sum())
        room = bm(end) - bm(created[i])                 # open minutes left before month end
        if gap > 0:
            c = [j for j in np.argsort(room - D[i]) if room[j] > D[i][j]][:gap]
            D[i[c]] = room[c] + 60
        elif gap < 0:
            c = [j for j in np.argsort(D[i] - room) if room[j] <= D[i][j] and room[j] > 60][:-gap]
            D[i[c]] = room[c] - 30
    done = add_bm(created, D) < end                     # exact on-time resolutions
    gap = RES_MET[m] - met(D)
    if gap > 0:
        c = np.flatnonzero(done & (D > 1440)); c = c[np.argsort(D[c])][:gap]
        D[c] = rng.integers(1300, 1440, len(c))
    elif gap < 0:
        c = np.flatnonzero(done & (D <= 1440) & (bm(end) - bm(created) > 1700))
        c = c[np.argsort(-D[c])][:-gap]
        D[c] = rng.integers(1450, 1650, len(c))
    print(f"2026-{m:02d} spread {sigma:.2f}, resolved within 24 h: {met(D)}")
    df["D"], df["resolved"] = D, add_bm(created, D)

    hour = (created % 1440) // 60
    cover = np.select([(hour >= 8) & (hour < 12), (hour >= 12) & (hour < 16), (hour >= 16) & (hour < 20)],
                      [1.75, .65, .9], 1.5)             # mornings are thinly staffed (see ROSTER)
    df["channel"] = rng.choice(["Email", "Web Form", "Chat", "Phone"], len(df), p=[.38, .27, .22, .13])
    f = cover * df.team.map(dict(F=.85, B=.8, I=1.75)).to_numpy() * \
        df.channel.map({"Email": 1.15, "Web Form": 1.2, "Chat": .6, "Phone": .55}).to_numpy() * \
        df.priority.map(dict(Urgent=.4, High=.75, Normal=1.0, Low=1.25)).to_numpy() * \
        np.exp(.85 * rng.normal(size=len(df)))
    cap = D * rng.uniform(.1, .6, len(df))
    fr = lambda s: np.maximum(2, np.minimum(s * f, cap)).astype(int)
    met_fr = lambda s: int(((fr(s) <= 240) & (add_bm(created, fr(s)) < end)).sum())
    target = round(FR_MET_RATE[m] * len(df))
    FR = fr(bisect(met_fr, target, .5, 5000, False))
    ok = lambda: (FR <= 240) & (add_bm(created, FR) < end)
    gap = target - int(ok().sum())
    if gap > 0:
        c = np.flatnonzero((FR > 240) & (add_bm(created, 240) < end)); FR[c[np.argsort(FR[c])][:gap]] = 238
    elif gap < 0:
        c = np.flatnonzero(ok() & (cap > 260)); FR[c[np.argsort(-FR[c])][:-gap]] = 245
    df["FR"], df["responded"] = FR, add_bm(created, FR)
    return df


frames, carried = [], pd.DataFrame()
for m in range(3, 10):
    cur = build_month(m, carried)
    frames.append(cur)
    carried = pd.concat(frames, ignore_index=True)
t = carried
t = t[~((t.month == 3) & (t.resolved < minute("2026-04-01")))]    # March: keep only the opening backlog
t = t.sort_values("created", kind="stable").reset_index(drop=True)
n, snap = len(t), minute(SNAPSHOT)
t["ticket_id"] = [f"PW-{100001 + i}" for i in range(n)]
t["customer_tier"] = rng.choice(["Starter", "Professional", "Enterprise"], n, p=[.45, .38, .17])
t["region"] = rng.choice(["South", "West", "Midwest", "Northeast"], n, p=[.36, .25, .21, .18])

# Reopened tickets: D runs to the FINAL resolution; a first resolution and a reopen sit inside it.
u = rng.random(n)
cand = (u < np.where(t.team == "I", .13, .075)) & (t.D > 200) & (t.FR < .28 * t.D)
first = add_bm(t.created.to_numpy(), (t.D * rng.uniform(.3, .55, n)).astype(int))
reop = add_bm(first, np.maximum(20, t.D * rng.uniform(.08, .3, n)).astype(int))
t["reopened"] = cand & (reop < snap) & (reop < t.resolved) & (first < reop)

# Priority changes: the export shows the final priority, the log keeps the original one.
order = ["Low", "Normal", "High", "Urgent"]
chg = (rng.random(n) < .06) & (t.resolved - t.created > 60)
initial = t.priority.to_numpy(dtype=object).copy()
for i in np.flatnonzero(chg):
    k = order.index(initial[i])
    initial[i] = order[k - 1] if k > 0 else order[1]


def utc(x):
    s = BASE + pd.to_timedelta(np.asarray(x), unit="m")
    return pd.DatetimeIndex(s).tz_localize(TZ).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


done, answered = (t.resolved < snap).to_numpy(), (t.responded < snap).to_numpy()
tk = pd.DataFrame(dict(
    ticket_id=t.ticket_id, created_at=utc(t.created),
    first_response_at=np.where(answered, utc(t.responded), ""), resolved_at=np.where(done, utc(t.resolved), ""),
    priority=t.priority, category=t.category, channel=t.channel,
    status=np.where(done, "solved", np.where(t.reopened, "reopened", np.where(answered, "open", "new"))),
    customer_tier=t.customer_tier, assigned_team=t.team.map(TEAM), region=t.region)).astype(object)

ev = [pd.DataFrame(dict(ticket_id=t.ticket_id, event_at=t.created, event_type="created", detail=initial)),
      pd.DataFrame(dict(ticket_id=t.ticket_id, event_at=t.responded, event_type="first_response", detail=""))[answered],
      pd.DataFrame(dict(ticket_id=t.ticket_id, event_at=first, event_type="resolved", detail=""))[t.reopened],
      pd.DataFrame(dict(ticket_id=t.ticket_id, event_at=reop, event_type="reopened", detail=""))[t.reopened],
      pd.DataFrame(dict(ticket_id=t.ticket_id, event_at=t.resolved, event_type="resolved", detail=""))[done]]
pc = pd.DataFrame(dict(ticket_id=t.ticket_id, event_at=t.created + 1 + ((np.minimum(t.resolved, snap) - t.created) * .2).astype(int),
                       event_type="priority_changed", detail=t.priority))[chg]
ev = pd.concat(ev + [pc[pc.event_at < snap]]).sort_values(["ticket_id", "event_at"], kind="stable")
ev["event_at"] = utc(ev.event_at)

# --- Realistic export defects (each one is repaired and counted in sql/02_clean.sql) ---
pick = lambda mask, k: rng.choice(np.flatnonzero(mask), k, replace=False)
free = np.ones(n, bool)
for col, mask, k in [("resolved_at", done, 9), ("first_response_at", answered & done, 14)]:
    i = pick(mask & free, k); tk.loc[i, col] = ""; free[i] = False
i = pick(answered & free, 11)                           # clock skew: response stamped before creation
tk.loc[i, "first_response_at"] = utc(t.created.to_numpy()[i] - rng.integers(2, 45, 11)); free[i] = False
tk.loc[pick(free, 16), "assigned_team"] = ""
for a, b, k in [("Payroll Export", "payroll export", 40), ("Payroll Export", "Payroll-Export", 25), ("Login & Access", "Login and Access", 45)]:
    tk.loc[pick(tk.category == a, k), "category"] = b
for a, b, k in [("Email", "e-mail", 60), ("Chat", "CHAT", 30)]:
    tk.loc[pick(tk.channel == a, k), "channel"] = b
test = tk.sample(22, random_state=SEED).copy()          # QA tickets logged by staff
test["ticket_id"] = [f"PW-T{i:03d}" for i in range(1, 23)]
test["customer_tier"], test["category"] = "internal_test", "How-To & Setup"
dup = tk.sample(27, random_state=SEED + 1)              # rows exported twice
tk = pd.concat([tk, test, dup]).sort_values(["created_at", "ticket_id"], kind="stable")

# --- Staffing, roster, calendar, customers ---
rows = []
for d in pd.date_range("2026-04-01", "2026-09-30"):
    if d.weekday() > 4 or str(d.date()) in HOLIDAYS:
        continue
    for team in ["Frontline", "Billing", "Integrations"]:
        a = sum(r[4] for r in ROSTER if r[0] == team)
        absent = rng.random() < .05
        rows.append((d.date(), team, a, round(a * 7.5 * rng.uniform(.95, 1.02) - (3.75 if absent else 0), 1)))
OUT.mkdir(parents=True, exist_ok=True)
w = lambda df, name: df.to_csv(OUT / name, index=False, lineterminator="\n")
w(tk, "tickets.csv"); w(ev, "ticket_events.csv")
w(pd.DataFrame(rows, columns=["date", "team", "agents_scheduled", "hours_worked"]), "staffing.csv")
w(pd.DataFrame(ROSTER, columns=["team", "shift", "start_hour", "end_hour", "agents"]), "shift_roster.csv")
w(pd.DataFrame(HOLIDAYS.items(), columns=["date", "holiday"]), "holidays.csv")
w(pd.DataFrame([(f"2026-{m:02d}-01", c) for m, c in CUSTOMERS.items()], columns=["month", "active_customers"]), "customers.csv")
print(len(tk), "ticket rows,", len(ev), "events,", len(rows), "staffing rows ->", OUT)
