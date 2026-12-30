"""Build the packaged Tableau workbook (.twbx): Queue, Cause, Plan and Plan after the shift move.

One small extract feeds every chart; the `view` column says which chart a row belongs to. Tickets, bars and
lines are polygons in pixel coordinates, and the Month control decides which rows show. Run build_images.py first.
Usage: python src/build_tableau.py
"""
import tempfile
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
import pandas as pd
from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, NULLABLE, SchemaName,
                             SqlType, TableDefinition, TableName, Telemetry)
from figures import (ROOT, INK, FRAME, TAB, CARD, MID, PALE, RED, BLUSH, GREY, SOFT, TEAL, WHITE, MONTHS, TEAMS, TOPICS, FOOT,
                     figures, mini, headset, strip, rounded)

NAME = "support_backlog_sla"
DS = "federated.supportbacklog"
FONT = "Arial"
FEATURES = ["BasicButtonObject", "BasicButtonObjectTextSupport", "SetMembershipControl", "SheetIdentifierTracking",
            "SortTagCleanup", "WindowsPersistSimpleIdentifiers", "ZoneBackgroundTransparency"]
F = figures()
FIRST = "Sep 2026"

# ====================== data ======================
# x, y: position in pixels inside the chart (y grows upward).
COLS = [("view", "Chart", "string"), ("month", "Month", "string"), ("item", "Item", "string"), ("part", "Shape part", "string"),
        ("tone", "Color group", "string"), ("label", "Label", "string"), ("order", "Sort order", "integer"), ("vertex", "Shape vertex", "integer"),
        ("x", "Shape x", "real"), ("y", "Shape y", "real"), ("n", "Value", "real"), ("base", "Base", "real")]
signed = lambda v: f"+{v}" if v > 0 else f"\u2212{-v}" if v else "0"


def build_rows():
    rows = []
    add = lambda view, **kw: rows.append({"view": view, **kw})

    def shape(view, points, **kw):
        for v, (x, y) in enumerate(points): add(view, vertex=v, x=x, y=y, **kw)

    # ---- Queue
    for month, m in F["months"].items():
        for i, k in enumerate(("open", "came", "solved", "close")): add("sum", month=month, item=k, order=i, n=m[k], base=1)
        for j, k in enumerate(("answered", "fast")):
            add("rate", month=month, item=k, order=j, n=m[k], base=m["came"])
            for q in range(20):
                shape("speed", mini(q % 10 * 35, 226 - 196 * j - q // 10 * 30, 30, 23), month=month, item=k, part=str(q), order=q + 1, n=m[k], base=m["came"])
        add("skip", month=month, order=1, n=m["fast"], base=m["cohort_solved"])
    # daily area: one slice per month, from the last day of the month before
    X, Y = (lambda i: 18 + (i + 1) / 183 * 650), (lambda v: 46 + v)
    levels = [F["start"], *F["daily"]]; points = [(X(i - 1), Y(v)) for i, v in enumerate(levels)]
    up, low = strip(points, 1.7); at = 0
    above = lambda i: 46 + max(levels[max(i - 6, 0):i + 7]) + 18      # labels sit clear of the nearby peaks
    for key, month in MONTHS.items():
        a, b = at, at + pd.Period(key[:7]).days_in_month; at = b
        shape("daily", [(points[a][0], 46), *low[a:b + 1], (points[b][0], 46)], month=month, part="area", tone="area")
        shape("daily", up[a:b + 1] + low[a:b + 1][::-1], month=month, part="line", tone="line")
        for part, (x, y), text in (("month", ((points[a][0] + points[b][0]) / 2, 20), month[:3]), ("open", (points[a][0], above(a)), str(levels[a])), ("close", (points[b][0], above(b)), str(levels[b]))):
            add("daily", month=month, part=part, vertex=0, x=x, y=y, label=text)
        for part, i in (("open dot", a), ("close dot", b)): add("daily", month=month, part=part, vertex=0, x=points[i][0], y=points[i][1], label="\u25cf")
    # ---- Cause
    for month, m in F["months"].items():
        for t, (a, b), top in zip(TEAMS, m["teams"], (462, 203, 70)):
            for q in range(b):
                shape("pile", mini(8 + q % 25 * 22, top - 16 - q // 25 * 21, 19, 16), month=month, item=t, part=str(q), tone="Open before" if q < a else "Net increase")
            add("pile", month=month, item=t, part="count", vertex=0, x=557 - 9 * len(str(b)), y=top + 24, label=str(b))
            add("pile", month=month, item=t, part="change" if b > a else "no growth", vertex=0, x=540 - 18 * len(str(b)) - 6 * len(signed(b - a)), y=top + 22, label=signed(b - a))
        for i, (t, (a, b)) in enumerate(zip(TOPICS, m["topics"])):
            y, k = 206 - i * 37, 250 / 146
            keep = min(a, b)
            shape("topics", rounded(192, y, 192 + keep * k, y + 24, 5), month=month, item=t, part="kept", tone="Open before")
            if b > a: shape("topics", rounded(194 + a * k, y, 194 + b * k, y + 24, 5), month=month, item=t, part="added", tone="Net increase")
            add("topics", month=month, item=t, part="change", vertex=0, x=222 + b * k, y=y + 12, label=signed(b - a))
    X, Y = (lambda i: 24 + i * 71), (lambda v: 36 + (v - 180) / 170 * 172)
    top, bottom = [[(X(i), Y(v)) for i, v in enumerate(F[k])] for k in ("came", "solved")]
    (u1, l1), (u2, l2) = strip(top, 2), strip(bottom, 2)
    shape("gap", [(x, max(y, w)) for (x, y), (_, w) in zip(l1, u2)] + u2[::-1], item="Gap", part="gap", tone="Gap")
    shape("gap", u1 + l1[::-1], item="Came in", part="line", tone="Came in"); shape("gap", u2 + l2[::-1], item="Solved", part="line", tone="Solved")
    # ---- Plan
    for h, v in enumerate(F["per_hour"]):
        x, height = 14 + h * 56, v / max(F["per_hour"]) * 122
        shape("hours", rounded(x, 28, x + 38, 28 + height, 7), item=str(h), part="bar", tone="Morning" if h < 4 else "Later")
        add("hours", item=str(h), part="value", vertex=0, x=x + 19, y=28 + height + 13, label=f"{v:.1f}")
        add("hours", item=str(h), part="hour", vertex=0, x=x + 19, y=10, label=f"{(h + 7) % 12 + 1} {'AM' if h < 4 else 'PM'}")
    for plan, agents in F["plans"].items():
        for h, n in enumerate(agents):
            for q in range(n):
                cx, cy = 14 + h * 56 + 9 + q % 2 * 20, 148 - q // 2 * 30
                shape("agents", [(cx + a, cy + b) for a, b in headset()], item=plan, part=f"{h}-{q}", tone="Moved agent" if q >= F["plans"]["Today"][h] else "Agent")
    return pd.DataFrame(rows).reindex(columns=[c for c, *_ in COLS])


def write_hyper(path, data):
    kinds = {"string": SqlType.text(), "integer": SqlType.big_int(), "real": SqlType.double()}
    cast = {"string": str, "integer": int, "real": float}
    table = TableDefinition(TableName("Extract", "Extract"), [TableDefinition.Column(c, kinds[t], NULLABLE) for c, _, t in COLS])
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_config": ""}) as hyper:
        with Connection(hyper.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as con:
            con.catalog.create_schema(SchemaName("Extract"))
            con.catalog.create_table(table)
            with Inserter(con, table) as ins:
                ins.add_rows([[None if pd.isna(v) else cast[t](v) for v, (_, _, t) in zip(row, COLS)]
                              for row in data.itertuples(index=False, name=None)])
                ins.execute()


# ====================== fields ======================
# Numbers are turned into text by formula, so they look the same whatever the computer's regional settings.
def whole(expr):
    v = f"INT(ROUND({expr}))"
    return f"(IF {v} >= 1000 THEN STR(INT({v} / 1000)) + ',' + RIGHT('00' + STR({v} % 1000), 3) ELSE STR({v}) END)"


SHARE = "INT(ROUND(100 * SUM([n]) / SUM([base]) + 0.000001))"
only = lambda test: f"IF {test} THEN MIN([label]) ELSE '' END"
NOW, PART = "MIN([month]) = [Parameters].[Month]", "MIN([part])"
CALCS = {  # name: (caption, type, formula, table calculation?)
    "in_month": ("In selected month", "boolean", "[month] = [Parameters].[Month]", False),
    "px": ("Position x", "real", "AVG([x])", False),
    "py": ("Position y", "real", "AVG([y])", False),
    "py2": ("Position y (labels)", "real", "AVG([y]) + 0", False),
    "paint": ("Selected month color", "string", f"IF {NOW} THEN 'Selected ' + MIN([tone]) ELSE MIN([tone]) END", False),
    "met": ("On time", "string", "IF MIN([order]) <= ROUND(20 * SUM([n]) / SUM([base]) + 0.000001) THEN 'On time' ELSE 'Late or open' END", False),
    "total": ("Tickets", "string", whole("SUM([n])"), False),
    "share": ("Share of tickets", "string", f"STR({SHARE}) + '%'", False),
    "skip_text": ("Without open tickets", "string", f"'Leave out open tickets and it looks like ' + STR({SHARE}) + '%'", False),
    "speed_tip": ("Count", "string", whole("AVG([n])") + " + ' of ' + " + whole("AVG([base])") + " + ' tickets'", False),
    "t_month": ("Month name", "string", only(f"{PART} = 'month' AND NOT ({NOW})"), False),
    "t_month_now": ("Selected month name", "string", only(f"{PART} = 'month' AND {NOW}"), False),
    "t_open": ("Open at the start", "string", only(f"{PART} = 'open' AND {NOW}"), False),
    "t_close": ("Open at the end", "string", only(f"{PART} = 'close' AND {NOW}"), False),
    "t_open_dot": ("Start dot", "string", only(f"{PART} = 'open dot' AND {NOW}"), False),
    "t_close_dot": ("End dot", "string", only(f"{PART} = 'close dot' AND {NOW}"), False),
    "t_count": ("Open tickets", "string", only(f"{PART} = 'count'"), False),
    "t_change": ("Change", "string", only(f"{PART} = 'change'"), False),
    "t_flat": ("Change, no growth", "string", only(f"{PART} = 'no growth'"), False),
    "t_value": ("New tickets per hour", "string", only(f"{PART} = 'value'"), False),
    "t_hour": ("Hour", "string", only(f"{PART} = 'hour'"), False),
}
USES_MONTH = {k for k, v in CALCS.items() if "[Parameters]" in v[2]}
TYPES = {c: t for c, _, t in COLS}
DIMS = {c for c, _, t in COLS if t == "string"} | {"order", "vertex", "in_month"}
MONTH_PARAM = ("<column caption='Month' datatype='string' name='[Month]' param-domain-type='list' role='measure' type='nominal' value='&quot;Sep 2026&quot;'>"
               "<calculation class='tableau' formula='&quot;Sep 2026&quot;'/><members>"
               + "".join(f"<member value='&quot;{m}&quot;'/>" for m in MONTHS.values()) + "</members></column>")


def column_xml(f):
    if f in CALCS:
        caption, dtype, formula, table_calc = CALCS[f]
        role, kind = ("dimension", "nominal") if dtype == "boolean" else ("measure", "nominal") if dtype == "string" else ("measure", "quantitative")
        inner = "<table-calc ordering-type='Columns'/>" if table_calc else ""
        return (f"<column caption={quoteattr(caption)} datatype='{dtype}' name='[{f}]' role='{role}' type='{kind}'>"
                f"<calculation class='tableau' formula={quoteattr(formula)}>{inner}</calculation></column>")
    caption = next(cap for c, cap, _ in COLS if c == f)
    role, kind = ("dimension", "ordinal" if TYPES[f] == "integer" else "nominal") if f in DIMS else ("measure", "quantitative")
    return f"<column caption={quoteattr(caption)} datatype='{TYPES[f]}' name='[{f}]' role='{role}' type='{kind}'/>"


def inst(f):
    if f == "in_month":
        kind, key, deriv, inner = "nominal", "[none:in_month:nk]", "None", ""
    elif f in CALCS:
        kind, code = ("nominal", "nk") if CALCS[f][1] == "string" else ("quantitative", "qk")
        key, deriv = f"[usr:{f}:{code}]", "User"
        inner = "<table-calc ordering-type='Columns'/>" if CALCS[f][3] else ""
    elif f in DIMS:
        kind, code = ("ordinal", "ok") if TYPES[f] == "integer" else ("nominal", "nk")
        key, deriv, inner = f"[none:{f}:{code}]", "None", ""
    elif f in ("x", "y", "kx", "ky"):
        kind, key, deriv, inner = "quantitative", f"[avg:{f}:qk]", "Avg", ""
    else:
        kind, key, deriv, inner = "quantitative", f"[sum:{f}:qk]", "Sum", ""
    return key, f"<column-instance column='[{f}]' derivation='{deriv}' name='{key}' pivot='key' type='{kind}'>{inner}</column-instance>"


ref = lambda f: f"[{DS}].{inst(f)[0]}"
uid = lambda s: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "punchwell-queue/" + s)).upper() + "}"


# ====================== worksheets ======================
def member(field, value, group=None):
    key = inst(field)[0]
    shared = f" filter-group='{group}'" if group else ""
    if field == "in_month":
        body = (f"<groupfilter function='member' level='{key}' member='true' user:ui-domain='relevant' "
                "user:ui-enumeration='inclusive' user:ui-marker='enumerate'/>")
    elif value is None:
        body = f"<groupfilter function='level-members' level='{key}' user:ui-enumeration='all' user:ui-marker='enumerate'/>"
    else:
        body = (f"<groupfilter function='member' level='{key}' member='&quot;{escape(value)}&quot;' user:ui-domain='database' "
                "user:ui-enumeration='inclusive' user:ui-marker='enumerate'/>")
    return f"<filter class='categorical' column='{ref(field)}'{shared}>{body}</filter>"


IN_MONTH = ("in_month", True, None)
fmt = lambda attr, value, **kw: "<format attr='%s'%s value='%s'/>" % (attr, "".join(f" {k.strip('_')}='{v}'" for k, v in kw.items()), value)
rule = lambda element, *formats: f"<style-rule element='{element}'>{''.join(formats)}</style-rule>"


def run(content, size=11, color=INK, bold=False):
    b = " bold='true'" if bold else ""
    return f"<run{b} fontcolor='{color}' fontname='{FONT}' fontsize='{size}'>{escape(content)}</run>"


def field_run(f, **kw):
    return run(f"<{ref(f)}>", **kw)


def pane(mark, enc=(), label=None, color=None, axis=None, size=None, halign=None, valign=None, tooltip=None, pid=None, reflines=""):
    e = "".join(f"<{kind} column='{ref(f)}'/>" for kind, f in enc)
    marks = [fmt("mark-labels-show", "true" if label else "false")]
    if label:
        marks.append(fmt("mark-labels-cull", "false"))
    if color:
        marks.append(fmt("mark-color", color))
    if size:
        marks.append(fmt("size", size))
    align = [fmt("text-align", halign)] if halign else []
    align += [fmt("vertical-align", valign)] if valign else []
    attrs = (f" id='{pid}'" if pid is not None else "") + (f" {axis[0]}-axis-name='{ref(axis[1])}'" if axis else "")
    tip = f"<customized-tooltip><formatted-text>{tooltip}</formatted-text></customized-tooltip>" if tooltip else ""
    text = f"<customized-label><formatted-text>{label}</formatted-text></customized-label>" if label else ""
    cell = rule("cell", *align) if align else ""
    dl = rule("datalabel", fmt("font-family", FONT), fmt("color-mode", "user"), *align) if label else ""
    return (f"<pane{attrs} selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto'/></view><mark class='{mark}'/>"
            f"<encodings>{e}</encodings>{reflines}{tip}{text}<style>{cell}{dl}{rule('mark', *marks)}</style></pane>")


def axis_range(f, scope, low, high, **kw):
    extra = "".join(f" {k.replace('_', '-')}='{v}'" for k, v in kw.items())
    return (f"<encoding attr='space' class='0' field='{ref(f)}' field-type='quantitative' max='{high}' min='{low}' "
            f"range-type='fixed' scope='{scope}' type='space'{extra}/>")


HIDE_LINES = [rule(e, fmt("line-visibility", "off", scope="rows"), fmt("line-visibility", "off", scope="cols"))
              for e in ("gridline", "zeroline")]
HIDE_LINES += [rule(e, fmt("stroke-size", "0", scope="rows"), fmt("stroke-size", "0", scope="cols"),
                    fmt("line-visibility", "off", scope="rows"), fmt("line-visibility", "off", scope="cols"))
               for e in ("table-div", "header-div")]
HIDE_LINES += [rule(e, fmt("border-width", "0"), fmt("border-style", "none")) for e in ("pane", "header")]
NO_LABELS = rule("worksheet", fmt("display-field-labels", "false", scope="rows"), fmt("display-field-labels", "false", scope="cols"),
                 fmt("font-family", FONT), fmt("color", INK))
NO_BANDS = rule("pane", fmt("band-size", "0", scope="rows"), fmt("band-size", "0", scope="cols"))
hide_axis = lambda f, scope: fmt("display", "false", class_="0", field=ref(f), scope=scope)
hide_header = lambda f: rule("label", fmt("display", "false", field=ref(f)))


def worksheet(name, view, rows, cols, panes, filters=(), extra=(), axis=(), fields=(), back=CARD):
    filters = [("view", view, None), *filters]
    used = list(dict.fromkeys([*fields, *[f[0] for f in filters]]))
    needed = list(dict.fromkeys([*used, *[c for c, *_ in COLS]]))
    deps = "".join(column_xml(f) for f in needed) + "".join(inst(f)[1] for f in used)
    slices = "".join(f"<column>{ref(f[0])}</column>" for f in filters)
    param = f"<datasource-dependencies datasource='Parameters'>{MONTH_PARAM}</datasource-dependencies>" if set(used) & USES_MONTH else ""
    param_source = "<datasource name='Parameters'/>" if param else ""
    plain = rule("table", fmt("background-color", back)) + NO_BANDS
    style = rule("axis", *axis) if axis else ""
    return f"""<worksheet name={quoteattr(name)}>
<table><view>
<datasources><datasource caption='Support tickets' name='{DS}'/>{param_source}</datasources>{param}
<datasource-dependencies datasource='{DS}'>{deps}</datasource-dependencies>
{''.join(member(*f) for f in filters)}<slices>{slices}</slices><aggregation value='true'/></view>
<style>{style}{''.join(extra)}{NO_LABELS}{plain}{''.join(HIDE_LINES)}</style>
<panes>{''.join(panes)}</panes>
<rows>{rows}</rows><cols>{cols}</cols></table>
<simple-id uuid='{uid(name)}'/></worksheet>"""


def tip(*lines):
    out = []
    for i, parts in enumerate(lines):
        out += ([run("\u00c6\n", 10)] if i else []) + parts
    return "".join(out)


def shapes(name, view, w, h, polygons, texts=None, filters=(), x="px", y="py", y2="py2", reflines="", extra=(), more=()):
    """Polygons on a pixel canvas of w x h, with an optional second layer of text on top."""
    fields = [x, y, *[f for _, f in polygons["enc"]], *more]
    axis = [axis_range(x, "cols", 0, w), axis_range(y, "rows", 0, h), hide_axis(x, "cols"), hide_axis(y, "rows")]
    on_tip = [("tooltip", f) for f in more]      # a tooltip line is dropped unless its field is on the marks
    base = pane("Polygon", polygons["enc"] + on_tip, tooltip=polygons.get("tip"), axis=("y", y) if texts else None, pid=1 if texts else None, reflines=reflines)
    if not texts:
        return worksheet(name, view, ref(y), ref(x), [base], filters, extra, axis, fields)
    fields += [y2, *[f for _, f in texts["enc"]]]
    axis += [axis_range(y2, "rows", 0, h, fold="true", synchronized="true"), hide_axis(y2, "rows")]
    top = pane("Text", texts["enc"] + on_tip, label=texts["label"], tooltip=polygons.get("tip"), axis=("y", y2), pid=2, halign="center", valign="center")
    return worksheet(name, view, f"({ref(y)} + {ref(y2)})", ref(x), [pane("Automatic", pid=0), base, top], filters, extra, axis, fields)


def table(name, view, f, size, color=INK, bold=True, halign="right", by="rows", filters=(), back=CARD):
    """A plain list of texts, one per value of the sort order."""
    rows, cols = (ref("order"), "") if by == "rows" else ("", ref("order"))
    return worksheet(name, view, rows, cols, [pane("Text", [("text", f)], label=field_run(f, size=size, color=color, bold=bold), halign=halign, valign="center",
                                                   tooltip=field_run(f, size=11, bold=True))],
                     filters, [hide_header("order")], fields=["order", f], back=back)


outline = lambda color, detail=("item", "part"): [("color", color), *[("lod", d) for d in detail], ("path", "vertex")]
part = lambda f: tip([field_run(f, size=11, bold=True)])
labels = lambda *fields: {"enc": [("lod", "item"), ("lod", "part"), *[("text", f) for f, *_ in fields]], "label": "".join(field_run(f, size=s, color=c, bold=b) for f, s, c, b in fields)}
daily = labels(("t_month", 10, GREY, False), ("t_month_now", 10, INK, True), ("t_open", 13, MID, True), ("t_close", 16, RED, True), ("t_open_dot", 16, MID, True), ("t_close_dot", 16, RED, True))
daily["enc"][0] = ("lod", "month")
SHEETS = {
    **{f"Total {k}": table(f"Total {k}", "sum", "total", 32, WHITE if k == "close" else INK, True, "center", filters=[IN_MONTH, ("item", k, None)], back=RED if k == "close" else CARD)
       for k in ("open", "came", "solved", "close")},
    "Day by day": shapes("Day by day", "daily", 698, 396, {"enc": outline("paint", ("month", "part")), "tip": part("month")}, daily),
    "Share answered": table("Share answered", "rate", "share", 28, halign="left", filters=[IN_MONTH, ("item", "answered", None)]),
    "Share solved": table("Share solved", "rate", "share", 28, halign="left", filters=[IN_MONTH, ("item", "fast", None)]),
    "On time tickets": shapes("On time tickets", "speed", 350, 250, {"enc": outline("met"), "tip": part("speed_tip")}, filters=[IN_MONTH], more=("speed_tip",)),
    "Without open": table("Without open", "skip", "skip_text", 9, GREY, False, "left", filters=[IN_MONTH]),
    "Pile": shapes("Pile", "pile", 572, 510, {"enc": outline("tone"), "tip": tip([field_run("item", size=11, bold=True)], [field_run("tone", size=10)])},
                   labels(("t_count", 18, INK, True), ("t_change", 12, RED, True), ("t_flat", 12, GREY, True)), [IN_MONTH]),
    "Topics": shapes("Topics", "topics", 500, 236, {"enc": outline("tone"), "tip": tip([field_run("item", size=11, bold=True)], [field_run("tone", size=10)])},
                     labels(("t_change", 11, INK, True)), [IN_MONTH]),
    "Gap": shapes("Gap", "gap", 396, 220, {"enc": outline("tone"), "tip": part("item")}),
    "New per hour": shapes("New per hour", "hours", 690, 176, {"enc": outline("tone"), "tip": tip([run("New tickets in this hour, average day", 10)])},
                           labels(("t_value", 9, INK, True), ("t_hour", 8, GREY, False))),
    **{f"Agents {k.lower()}": shapes(f"Agents {k.lower()}", "agents", 690, 160, {"enc": outline("tone"), "tip": part("tone")}, filters=[("item", k, None)]) for k in F["plans"]},
}

# ====================== dashboards (1300 x 760, floating objects) ======================
W, H = 1300, 760
PAGES = [("Queue", "Is the line getting longer?", "bg-queue"), ("Cause", "Where does it pile up?", "bg-cause"),
         ("Plan", "How do we shorten it?", "bg-plan"), ("Plan after", "How do we shorten it?", "bg-plan-after")]


class Page:
    def __init__(self, index):
        self.index, self.zones, self.sheets, self.next = index, [], [], 2
        self.image(PAGES[index][2], 0, 0, W, H)
        self.text(30, 14, 800, 54, run(PAGES[index][1], 22, WHITE, True))
        self.text(30, 722, 800, 28, run(FOOT, 8, SOFT))
        for i, target in enumerate(("Queue", "Cause", "Plan")):
            self.button(target, 1200, 84 + i * 104, 96, 92, CARD if i == min(index, 2) else TAB, False)  # the name is drawn in the image; this caption blends in, for screen readers

    def zone(self, x, y, w, h, attrs="", inner="", bg=None):
        px = lambda v, total: round(v * 100000 / total)
        style = [fmt("border-color", "#000000"), fmt("border-style", "none"), fmt("border-width", "0"), fmt("margin", "0"), fmt("padding", "0")]
        if bg:
            style.append(fmt("background-color", bg))
        self.zones.append(f"<zone h='{px(h, H)}' id='{self.next}' {attrs} w='{px(w, W)}' x='{px(x, W)}' y='{px(y, H)}'>{inner}"
                          f"<zone-style>{''.join(style)}</zone-style></zone>")
        self.next += 1

    def text(self, x, y, w, h, *runs, align="left"):
        code = {"left": "0", "center": "1", "right": "2"}[align]
        inner = "".join(r.replace("<run", f"<run fontalignment='{code}'", 1) for r in runs)
        self.zone(x, y, w, h, "type-v2='text'", f"<formatted-text>{inner}</formatted-text>")

    def image(self, name, x, y, w, h):
        self.zone(x, y, w, h, f"is-centered='1' is-scaled='1' param='Image/{name}.png' type-v2='bitmap'")

    def sheet(self, name, x, y, w, h):
        self.sheets.append(name)
        self.zone(x, y, w, h, f"name={quoteattr(name)} show-title='false'")

    def button(self, target, x, y, w, h, color, bold, caption=None):
        """A see-through button over the shape drawn in the background; wide, because Tableau shortens captions early."""
        self.zone(x, y, w, h, "type-v2='dashboard-object'",
                  f"<button action='tabdoc:goto-sheet window-id=&quot;{uid('window ' + target)}&quot;' button-type='text'><button-visual-state>"
                  f"<caption>{caption or target}</caption><button-caption-font-style fontcolor='{color}' fontname='{FONT}' fontsize='10' bold='{'true' if bold else 'false'}'/>"
                  f"{fmt('background-color', '#00000000')}</button-visual-state></button>")

    def xml(self):
        name = PAGES[self.index][0]
        param = self.index < 2
        root = "<zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'><zone-style>" + fmt("background-color", FRAME) + "</zone-style></zone>"
        control = rule("parameter-ctrl", fmt("color", WHITE), fmt("background-color", TAB), fmt("font-size", "11"), fmt("font-family", FONT)) if param else ""
        sources = ("<datasources><datasource name='Parameters'/></datasources>"
                   f"<datasource-dependencies datasource='Parameters'>{MONTH_PARAM}</datasource-dependencies>") if param else ""
        return f"""<dashboard name='{name}'><style>{rule('table', fmt('background-color', FRAME))}{control}</style>
<size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed'/>
{sources}<zones>{root}{''.join(self.zones)}</zones><simple-id uuid='{uid('dashboard ' + name)}'/></dashboard>"""


def build_pages():
    pages = [Page(i) for i in range(4)]
    one, two = pages[:2]
    title = lambda page, x, y, content, w=460: page.text(x, y, w, 32, run(content, 12, INK, True))
    for page in (one, two):
        page.zone(1040, 30, 140, 28, "mode='compact' param='[Parameters].[Month]' show-title='false' type-v2='paramctrl'", bg=TAB)
    # Queue
    for i, (k, label) in enumerate((("open", "already waiting"), ("came", "came in"), ("solved", "solved"), ("close", "still open"))):
        x = 34 + i * 896 / 3
        one.sheet(f"Total {k}", x + 24, 104, 202, 66)
        one.text(x + 24, 174, 202, 32, run(label, 11, WHITE if i == 3 else INK), align="center")
        if i: one.text(x - 46, 130, 44, 50, run("+\u2212="[i - 1], 20, WHITE, True), align="center")
    title(one, 58, 262, "Tickets waiting, day by day"); one.sheet("Day by day", 48, 300, 698, 396)
    title(one, 804, 262, "Are we fast enough?", 340)
    one.sheet("On time tickets", 806, 374, 350, 250)
    for y, sheet, label in ((310, "Share answered", "answered within 4 hours"), (506, "Share solved", "solved within 24 hours")):
        one.sheet(sheet, 806, y, 134, 58); one.text(936, y + 18, 240, 32, run(label, 10, INK))
    one.sheet("Without open", 804, 640, 374, 30)
    # Cause
    title(two, 58, 102, "Each mark is one open ticket")
    two.text(58, 136, 560, 30, run("\u25a0 ", 13, PALE), run("open when the month began       ", 9, GREY), run("\u25a0 ", 13, RED), run("net increase", 9, GREY))
    two.sheet("Pile", 54, 190, 572, 510)
    for t, y in zip(TEAMS, (194, 453, 586)): two.text(58, y, 300, 38, run(t, 13, INK, True))
    title(two, 684, 102, "Payroll exports lead the pile"); two.sheet("Topics", 672, 140, 500, 236)
    for i, t in enumerate(TOPICS): two.text(672, 143 + i * 37, 182, 30, run(t, 9, INK), align="right")
    title(two, 684, 422, "Same 3 agents, far more tickets"); two.text(684, 450, 300, 28, run("Integrations, per month", 9, GREY)); two.sheet("Gap", 680, 480, 396, 220)
    for i, m in enumerate("Apr May Jun Jul Aug Sep".split()): two.text(704 + i * 71 - 28, 674, 56, 26, run(m, 9, GREY), align="center")
    Y = lambda v: 664 - (v - 180) / 170 * 172
    two.text(676, Y(F["came"][0]) - 34, 56, 28, run(str(F["came"][0]), 10, INK, True), align="center")
    for k, label, color in (("came", "came in", INK), ("solved", "solved", MID)):
        two.text(1062, Y(F[k][-1]) - 17, 114, 34, run(f"{F[k][-1]} ", 12, color, True), run(label, 8, color))
    # Plan, today and after the move
    for page, plan, head in zip(pages[2:], F["plans"], ("Tickets peak in the morning. Agents peak after noon.", "Two agents start four hours earlier")):
        after = plan != "Today"
        title(page, 58, 102, head, 660)
        page.button("Plan", 62, 140, 150, 40, INK if after else WHITE, True, "Today"); page.button("Plan after", 212, 140, 180, 40, WHITE if after else INK, True, "After the move")
        for i, (v, name) in enumerate(zip(F["load"][plan], ("Morning", "Early afternoon", "Evening"))):
            x, c = 62 + i * 224, INK if i else WHITE
            page.text(x + 8, 204, 62, 48, run(f"{v:.1f}", 19, c, True)); page.text(x + 68, 204, 146, 48, run(name, 9, c, True), run("\u00c6\n", 8), run("per agent, every hour", 7, c))
        page.text(58, 270, 300, 28, run("New tickets per hour", 9, GREY)); page.sheet("New per hour", 54, 304, 690, 176); page.sheet(f"Agents {plan.lower()}", 54, 482, 690, 160)
        page.text(58, 656, 400, 30, run("Agents on shift", 9, GREY), *([run("     \u25a0 ", 11, TEAL), run("moved", 9, TEAL, True)] if after else []))
        title(page, 804, 102, "Two extra agents, 3 months", 370)
        w = 344 * F["hold"] / (F["hold"] + F["clear"])
        for x, v, label in ((808, F["hold"], "stop the growth"), (810 + w, F["clear"], "clear the pile")):
            page.text(x + 10, 152, 90, 44, run(f"{v:.1f}", 16, WHITE, True)); page.text(x - 4, 208, 160, 30, run(label, 10, INK))
        page.text(804, 246, 340, 28, run("For Integrations only", 9, GREY))
        page.text(776, 294, 380, 34, run("Goals for December 31", 12, WHITE, True))
        for i, (name, unit, now, goal) in enumerate(F["goals"]):
            y, c = 332 + i * 128, WHITE if i == 2 else INK
            page.text(804, y + 28, 200, 64, run(name, 9, c, True), run("\u00c6\n", 9), run(unit, 9, c))
            page.text(972, y + 38, 70, 40, run(now, 13, c), align="right"); page.text(1066, y + 32, 98, 52, run(goal, 21, c, True), align="right")
    return pages


def windows(pages):
    cards = ("<cards><edge name='left'><strip size='160'><card type='pages'/><card type='filters'/><card type='marks'/></strip></edge>"
             "<edge name='top'><strip size='2147483647'><card type='columns'/></strip><strip size='2147483647'><card type='rows'/></strip>"
             "<strip size='31'><card type='title'/></strip></edge></cards>")
    out = ""
    for i, page in enumerate(pages):
        name = PAGES[i][0]
        views = "".join(f"<viewpoint name={quoteattr(s)}><zoom type='entire-view'/></viewpoint>" for s in page.sheets)
        top = " maximized='true'" if i == 0 else ""
        out += f"<window class='dashboard'{top} name='{name}'><viewpoints>{views}</viewpoints><active id='-1'/><simple-id uuid='{uid('window ' + name)}'/></window>"
    out += "".join(f"<window class='worksheet' hidden='true' name={quoteattr(n)}>{cards}<simple-id uuid='{uid('window ' + n)}'/></window>" for n in SHEETS)
    return f"<windows source-height='30'>{out}</windows>"


def palette(field, mapping):
    maps = "".join(f"<map to='{c}'><bucket>&quot;{v}&quot;</bucket></map>" for v, c in mapping.items())
    return f"<encoding attr='color' field='{inst(field)[0]}' type='palette'>{maps}</encoding>"


def workbook():
    kinds = {"string": ("129", "Count"), "integer": ("20", "Sum"), "real": ("5", "Sum")}
    metadata = "".join(
        f"<metadata-record class='column'><remote-name>{c}</remote-name><remote-type>{kinds[t][0]}</remote-type><local-name>[{c}]</local-name>"
        f"<parent-name>[Extract]</parent-name><remote-alias>{c}</remote-alias><ordinal>{i}</ordinal><local-type>{t}</local-type>"
        f"<aggregation>{kinds[t][1]}</aggregation><contains-null>true</contains-null></metadata-record>" for i, (c, _, t) in enumerate(COLS))
    paints = {"area": PALE, "line": MID, "Selected area": BLUSH, "Selected line": RED}
    tones = {"Open before": PALE, "Net increase": RED, "Gap": BLUSH, "Came in": INK, "Solved": MID, "Morning": MID, "Later": PALE, "Agent": INK, "Moved agent": TEAL}
    colors = palette("paint", paints) + palette("met", {"On time": MID, "Late or open": PALE}) + palette("tone", tones)
    pages = build_pages()
    colored = "".join(inst(f)[1] for f in ("paint", "met", "tone"))
    return f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook locale='en_US' original-version='18.1' source-build='2024.1.0 (20241.24.0312.1557)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
<document-format-change-manifest>{''.join(f'<{f} />' for f in FEATURES)}</document-format-change-manifest>
<preferences><preference name='ui.encoding.shelf.height' value='24'/><preference name='ui.shelf.height' value='26'/></preferences>
<datasources><datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes'/>{MONTH_PARAM}</datasource>
<datasource caption='Support tickets' inline='true' name='{DS}' version='18.1'>
<connection class='federated'><named-connections><named-connection caption='{NAME}' name='hyper.supportbacklog'>
<connection authentication='auth-none' author-locale='en_US' class='hyper' dbname='Data/{NAME}.hyper' default-settings='yes' schema='Extract' sslmode='' tablename='Extract' username='tableau_internal_user'/>
</named-connection></named-connections>
<relation connection='hyper.supportbacklog' name='Extract' table='[Extract].[Extract]' type='table'/>
<metadata-records>{metadata}</metadata-records></connection>
<aliases enabled='yes'/>
{''.join(column_xml(c) for c, *_ in COLS)}{''.join(column_xml(c) for c in CALCS)}{colored}
<layout dim-ordering='alphabetic' dim-percentage='0.5' measure-ordering='alphabetic' measure-percentage='0.4' show-structure='true'/>
<style><style-rule element='mark'>{colors}</style-rule></style>
</datasource></datasources>
<worksheets>{''.join(SHEETS.values())}</worksheets>
<dashboards>{''.join(p.xml() for p in pages)}</dashboards>
{windows(pages)}
</workbook>
"""


if __name__ == "__main__":
    data = build_rows()
    out = ROOT / "tableau" / f"{NAME}.twbx"
    with tempfile.TemporaryDirectory() as tmp:
        hyper = Path(tmp) / f"{NAME}.hyper"
        write_hyper(hyper, data)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(f"{NAME}.twb", workbook())
            z.write(hyper, f"Data/{NAME}.hyper")
            for icon in sorted((ROOT / "tableau/images").glob("*.png")):
                z.write(icon, f"Image/{icon.name}")
    print(f"{out.relative_to(ROOT)} written, {len(data):,} rows")
