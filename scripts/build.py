#!/usr/bin/env python3
"""Build index.html for Milton from the JSON files in data/.

Usage: python3 scripts/build.py
Reads data/current.json, data/history.json, data/calendar.json and writes index.html.
No third-party packages needed. Charts are inline SVG.
"""
import datetime as dt
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUR = json.loads((ROOT / "data/current.json").read_text())
HIST = json.loads((ROOT / "data/history.json").read_text())
CAL = json.loads((ROOT / "data/calendar.json").read_text())

E = html.escape


def fmt_date(s, short=False):
    d = dt.date.fromisoformat(s)
    return d.strftime("%-d %b %Y") if not short else d.strftime("%-d %b")


def pct(x, nd=2):
    return f"{x:.{nd}f}%"


# ---------------------------------------------------------------- tooltips
def tip(text):
    return f' data-tip="{E(text)}" tabindex="0"'


# ---------------------------------------------------------------- charts
def chart_inflation():
    d = CUR["inflation_monthly"]
    months, vals = d["months"], d["headline"]
    W, H, L, R, T, B = 1000, 320, 44, 20, 24, 36
    ymin, ymax = 0, max(5, max(vals) + 0.5)
    n = len(vals)
    x = lambda i: L + i * (W - L - R) / (n - 1)
    y = lambda v: T + (ymax - v) * (H - T - B) / (ymax - ymin)
    g = []
    for t in range(int(ymin), int(ymax) + 1):
        g.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>'
                 f'<text class="tick" x="{L-8}" y="{y(t)+4:.1f}" text-anchor="end">{t}%</text>')
    g.append(f'<line class="target" x1="{L}" x2="{W-R}" y1="{y(2):.1f}" y2="{y(2):.1f}"/>'
             f'<text class="annot" x="{W-R}" y="{y(2)-6:.1f}" text-anchor="end">2% target</text>')
    pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals))
    area = f"{x(0):.1f},{y(2):.1f} " + " ".join(f"{x(i):.1f},{y(max(v,2)):.1f}" for i, v in enumerate(vals)) + f" {x(n-1):.1f},{y(2):.1f}"
    g.append(f'<polygon class="overshoot" points="{area}"/>')
    g.append(f'<polyline class="line s-ecb" points="{pts}"/>')
    for i, (m, v) in enumerate(zip(months, vals)):
        flash = " (flash)" if (i == n - 1 and d.get("last_is_flash")) else ""
        if i % 2 == 1 or i == n - 1:
            g.append(f'<text class="tick" x="{x(i):.1f}" y="{H-12}" text-anchor="middle">{E(m)}</text>')
        g.append(f'<circle class="dot s-ecb" cx="{x(i):.1f}" cy="{y(v):.1f}" r="{5 if i==n-1 else 3.5}"/>')
        g.append(f'<circle class="hit" cx="{x(i):.1f}" cy="{y(v):.1f}" r="14"{tip(f"{m}: {v:.1f}%{flash}")}/>')
    peak = max(range(n), key=lambda i: vals[i])
    g.append(f'<text class="label" x="{x(peak):.1f}" y="{y(vals[peak])-12:.1f}" text-anchor="middle">{vals[peak]:.1f}% peak</text>')
    g.append(f'<text class="label" x="{x(n-1)-8:.1f}" y="{y(vals[-1])+20:.1f}" text-anchor="end">{vals[-1]:.1f}%</text>')
    return svg(W, H, "".join(g), "Euro area HICP inflation, year on year, December 2025 to November 2026")


def chart_forecast():
    f = CUR["milton"]["forecast"]
    years = f["years"]
    panels = []
    for s in f["series"]:
        W, H, L, R, T, B = 300, 220, 30, 8, 26, 30
        vals = s["milton"] + s["staff"]
        ymax = max(4, max(vals) + 0.6)
        y = lambda v: T + (ymax - v) * (H - T - B) / ymax
        gw = (W - L - R) / len(years)
        bw = 22
        g = [f'<text class="ptitle" x="{L}" y="14">{E(s["name"])}</text>']
        for t in range(0, int(ymax) + 1):
            g.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>'
                     f'<text class="tick" x="{L-6}" y="{y(t)+4:.1f}" text-anchor="end">{t}</text>')
        if "HICP" in s["name"]:
            g.append(f'<line class="target" x1="{L}" x2="{W-R}" y1="{y(2):.1f}" y2="{y(2):.1f}"/>')
        for i, yr in enumerate(years):
            cx = L + gw * i + gw / 2
            for j, (key, cls, who) in enumerate([("milton", "s-milton", "Milton"), ("staff", "s-ecb", "ECB staff (Sep)")]):
                v = s[key][i]
                bx = cx - bw - 1 + j * (bw + 2)
                g.append(bar(bx, y(v), bw, y(0) - y(v), cls))
                g.append(f'<text class="vlabel" x="{bx+bw/2:.1f}" y="{y(v)-4:.1f}" text-anchor="middle">{v:.1f}</text>')
                g.append(f'<rect class="hitr" x="{bx:.1f}" y="{T}" width="{bw}" height="{H-T-B}"{tip(f"{s["name"]} {yr} — {who}: {v:.1f}%")}/>')
            g.append(f'<text class="tick" x="{cx:.1f}" y="{H-10}" text-anchor="middle">{yr}</text>')
        panels.append(svg(W, H, "".join(g), f'{s["name"]} forecast: Milton vs ECB staff'))
    legend = legend_html([("s-milton", "Milton"), ("s-ecb", "ECB staff, Sep 2026")])
    return legend + '<div class="multiples">' + "".join(panels) + "</div>"


def bar(x, y, w, h, cls):
    """Bar with 4px rounded top, square base."""
    r = min(4, h, w / 2)
    if h <= 0:
        return ""
    return (f'<path class="bar {cls}" d="M{x:.1f},{y+h:.1f} V{y+r:.1f} Q{x:.1f},{y:.1f} {x+r:.1f},{y:.1f} '
            f'H{x+w-r:.1f} Q{x+w:.1f},{y:.1f} {x+w:.1f},{y+r:.1f} V{y+h:.1f} Z"/>')


def chart_rule():
    rule = CUR["milton"]["rule"]
    rows = rule["rows"]
    cur, prop = CUR["rates"]["dfr"], CUR["milton"]["new_dfr"]
    W, L, R, T, rowh = 1000, 220, 90, 34, 40
    H = T + rowh * len(rows) + 30
    lo, hi = 1.5, 5.5
    x = lambda v: L + (v - lo) * (W - L - R) / (hi - lo)
    g = []
    for t in [2, 3, 4, 5]:
        g.append(f'<line class="grid" x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{T-6}" y2="{H-26}"/>'
                 f'<text class="tick" x="{x(t):.1f}" y="{H-10}" text-anchor="middle">{t}%</text>')
    for i, r in enumerate(rows):
        cy = T + rowh * i + rowh / 2
        g.append(f'<text class="label" x="{L-12}" y="{cy+4:.1f}" text-anchor="end">{E(r["label"])}</text>')
        g.append(f'<rect class="range" x="{x(r["low"]):.1f}" y="{cy-7:.1f}" width="{x(r["high"])-x(r["low"]):.1f}" height="14" rx="7"/>')
        g.append(f'<text class="vlabel" x="{x(r["high"])+6:.1f}" y="{cy+4:.1f}">{r["low"]:.1f}–{r["high"]:.1f}%</text>')
        g.append(f'<rect class="hitr" x="{x(r["low"]):.1f}" y="{cy-14:.1f}" width="{x(r["high"])-x(r["low"]):.1f}" height="28"{tip(r["label"] + f": rule prescribes {r["low"]:.1f}–{r["high"]:.1f}%")}/>')
    for v, cls, lab, anchor, dy in [(cur, "s-ecb", f"Today {cur:.2f}%", "end", 0), (prop, "s-milton", f"Milton {prop:.2f}%", "start", 0)]:
        g.append(f'<line class="refline {cls}" x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{T-12}" y2="{H-26}"/>')
        g.append(f'<text class="label" x="{x(v)+(-5 if anchor=="end" else 5):.1f}" y="{T-14}" text-anchor="{anchor}">{lab}</text>')
    return svg(W, H, "".join(g), "Taylor-rule prescriptions compared with today's deposit rate and Milton's proposal")


def chart_odds():
    outs = CUR["council"]["outcomes"]
    W, L, R, T, rowh = 1000, 220, 70, 8, 40
    H = T + rowh * len(outs) + 4
    x = lambda p: L + p * (W - L - R) / 100
    top = max(o["p"] for o in outs)
    g = []
    for i, o in enumerate(outs):
        cy = T + rowh * i + rowh / 2
        w = x(o["p"]) - L
        cls = "s-council" if o["p"] == top else "s-council muted"
        g.append(f'<text class="label{" strong" if o["p"]==top else ""}" x="{L-12}" y="{cy+4:.1f}" text-anchor="end">{E(o["label"])}</text>')
        g.append(f'<rect class="track" x="{L}" y="{cy-9:.1f}" width="{W-L-R}" height="18" rx="4"/>')
        if w > 0:
            g.append(f'<rect class="bar {cls}" x="{L}" y="{cy-9:.1f}" width="{max(w,4):.1f}" height="18" rx="4"/>')
        g.append(f'<text class="vlabel big" x="{x(o["p"])+8:.1f}" y="{cy+5:.1f}">{o["p"]}%</text>')
        g.append(f'<rect class="hitr" x="{L}" y="{cy-14:.1f}" width="{W-L-R}" height="28"{tip(f"{o["label"]}: {o["p"]}%")}/>')
    return svg(W, H, "".join(g), "Milton's probabilities for the Governing Council decision")


def chart_voices():
    vs = CUR["council"]["voices"]
    W, H, L, R = 1000, 60 + 34 * max(1, len(vs)), 90, 90
    x = lambda s: L + (s + 2) * (W - L - R) / 4
    g = [f'<line class="axis" x1="{L}" x2="{W-R}" y1="34" y2="34"/>']
    for s, lab in [(-2, "Argues to hold / cut"), (-1, "Leans hold"), (0, "Open"), (1, "Leans hike"), (2, "Argues to hike")]:
        g.append(f'<line class="grid" x1="{x(s):.1f}" x2="{x(s):.1f}" y1="34" y2="{H-6}"/>'
                 f'<text class="tick" x="{x(s):.1f}" y="22" text-anchor="middle">{lab}</text>')
    for i, v in enumerate(sorted(vs, key=lambda v: -v["score"])):
        cy = 58 + 34 * i
        cx = x(v["score"])
        anchor, dx = ("end", -14) if v["score"] >= 1 else ("start", 14)
        g.append(f'<circle class="dot s-council" cx="{cx:.1f}" cy="{cy}" r="7"/>')
        g.append(f'<text class="label" x="{cx+dx:.1f}" y="{cy+4}" text-anchor="{anchor}">{E(v["member"])} <tspan class="tick">· {E(v["role"])}</tspan></text>')
        g.append(f'<circle class="hit" cx="{cx:.1f}" cy="{cy}" r="16"{tip(v["member"] + " — " + v["note"])}/>')
    return svg(W, H, "".join(g), "Hawk–dove map of Governing Council members with recent public statements")


def chart_compare():
    """The key figure: official DFR vs Milton's proposals vs Milton's probability distribution."""
    path = CUR["dfr_path"]
    meetings = {m["date"]: m for m in HIST["meetings"]}
    nxt = CUR["next_meeting"]["date"]
    dates = [p["date"] for p in path]
    for d in sorted(meetings):
        if d not in dates:
            dates.append(d)
    if nxt not in dates:
        dates.append(nxt)
    fol = CUR["milton"].get("following")
    if fol and fol["meeting"] not in dates:
        dates.append(fol["meeting"])
    dates = sorted(dates)
    official = {p["date"]: p["dfr"] for p in path}
    for d, m in meetings.items():
        if m.get("official_dfr") is not None:
            official[d] = m["official_dfr"]
    cur_probs = {float(k): v for k, v in _probs_from_current().items()}

    levels = set(official.values())
    for d, m in meetings.items():
        levels |= {float(k) for k in m["probs"]}
        if m.get("milton_dfr") is not None:
            levels.add(m["milton_dfr"])
    levels |= set(cur_probs)
    if CUR["milton"].get("following"):
        levels.add(CUR["milton"]["following"]["dfr"])
    ymin = min(levels) - 0.25
    ymax = max(levels) + 0.25
    W, H, L, R, T, B = 1000, 400, 56, 70, 24, 52
    n = len(dates)
    x = lambda i: L + 30 + i * (W - L - R - 60) / max(1, n - 1)
    y = lambda v: T + (ymax - v) * (H - T - B) / (ymax - ymin)
    g = []
    v = ymin
    while v <= ymax + 1e-9:
        if abs(v * 4 - round(v * 4)) < 1e-9:
            g.append(f'<line class="grid" x1="{L}" x2="{W-R+40}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                     f'<text class="tick" x="{L-8}" y="{y(v)+4:.1f}" text-anchor="end">{v:.2f}%</text>')
        v += 0.25
    # official step line
    pts = []
    known = [(i, d) for i, d in enumerate(dates) if d in official]
    for k, (i, d) in enumerate(known):
        if k > 0:
            pts.append(f"{x(i):.1f},{y(official[known[k-1][1]]):.1f}")
        pts.append(f"{x(i):.1f},{y(official[d]):.1f}")
    g.append(f'<polyline class="step s-ecb" points="{" ".join(pts)}"/>')
    for i, d in known:
        g.append(f'<circle class="dot s-ecb" cx="{x(i):.1f}" cy="{y(official[d]):.1f}" r="4"/>')
        g.append(f'<circle class="hit" cx="{x(i):.1f}" cy="{y(official[d]):.1f}" r="12"{tip(f"{fmt_date(d)} — official DFR {official[d]:.2f}%")}/>')
    # pending: dashed continuation from last official to next meeting
    if nxt not in official and known:
        li = known[-1][0]
        g.append(f'<line class="pending s-ecb" x1="{x(li):.1f}" y1="{y(official[known[-1][1]]):.1f}" x2="{x(dates.index(nxt)):.1f}" y2="{y(official[known[-1][1]]):.1f}"/>')
    # probability bubbles + Milton diamonds
    for i, d in enumerate(dates):
        m = meetings.get(d)
        probs = cur_probs if d == nxt else ({float(k): v for k, v in m["probs"].items()} if m else None)
        milton = CUR["milton"]["new_dfr"] if d == nxt else (m.get("milton_dfr") if m else None)
        if probs:
            ev = sum(k * p for k, p in probs.items()) / sum(probs.values())
            for lvl, p in sorted(probs.items()):
                r = max(3, 18 * (p / 100) ** 0.5)
                g.append(f'<circle class="bubble s-council" cx="{x(i)+18:.1f}" cy="{y(lvl):.1f}" r="{r:.1f}"/>')
                g.append(f'<text class="vlabel" x="{x(i)+18+r+4:.1f}" y="{y(lvl)+4:.1f}">{p}%</text>')
                g.append(f'<circle class="hit" cx="{x(i)+18:.1f}" cy="{y(lvl):.1f}" r="{max(r,10):.1f}"{tip(f"{fmt_date(d)} — Milton probability of DFR {lvl:.2f}%: {p}%")}/>')
            g.append(f'<line class="ev s-council" x1="{x(i)+6:.1f}" x2="{x(i)+30:.1f}" y1="{y(ev):.1f}" y2="{y(ev):.1f}"/>')
        prov = False
        if fol and d == fol["meeting"]:
            milton, prov = fol["dfr"], True
        if milton is not None:
            cx, cy, s = x(i) - 14, y(milton), 8
            g.append(f'<path class="diamond s-milton{" prov" if prov else ""}" d="M{cx:.1f},{cy-s:.1f} L{cx+s:.1f},{cy:.1f} L{cx:.1f},{cy+s:.1f} L{cx-s:.1f},{cy:.1f} Z"/>')
            g.append(f'<circle class="hit" cx="{cx:.1f}" cy="{cy:.1f}" r="12"{tip(f"{fmt_date(d)} — Milton {'provisionally ' if prov else ''}proposes DFR {milton:.2f}%")}/>')
        lab = fmt_date(d, short=True) + (" · next" if d == nxt else (" · provisional" if prov else ""))
        yr = d[2:4]
        g.append(f'<text class="tick{" strong" if d==nxt else ""}" x="{x(i):.1f}" y="{H-B+20}" text-anchor="middle">{E(lab)}</text>'
                 f'<text class="tick" x="{x(i):.1f}" y="{H-B+34}" text-anchor="middle">’{yr}</text>')
    legend = legend_html([("s-ecb", "Official DFR"), ("s-milton", "Milton's proposal", "diamond"), ("s-milton prov", "Provisional proposal", "diamond"),
                          ("s-council", "Milton's odds for the Council (area ∝ probability)", "bubble"),
                          ("s-council", "Expected DFR under those odds", "ev")])
    return legend + svg(W, H, "".join(g), "Official deposit facility rate, Milton's proposals and Milton's probability distribution for each meeting")


def _probs_from_current():
    m = {"hold": 0.0, "hike25": 0.25, "hike50": 0.50, "cut25": -0.25, "cut50": -0.50}
    base = CUR["rates"]["dfr"]
    out = {}
    for o in CUR["council"]["outcomes"]:
        lvl = round(base + m.get(o["key"], 0), 2)
        out[f"{lvl:.2f}"] = out.get(f"{lvl:.2f}", 0) + o["p"]
    return out


def chart_odds_history():
    eds = [e for e in HIST["editions"] if e.get("probs")]
    if len(eds) < 2:
        return '<p class="empty">This chart starts once there are two editions: it will show how the odds for each outcome move from one update to the next.</p>'
    levels = sorted({k for e in eds for k in e["probs"]}, key=float)
    W, H, L, R, T, B = 1000, 260, 44, 130, 16, 34
    n = len(eds)
    x = lambda i: L + i * (W - L - R) / (n - 1)
    y = lambda p: T + (100 - p) * (H - T - B) / 100
    g = []
    for t in [0, 25, 50, 75, 100]:
        g.append(f'<line class="grid" x1="{L}" x2="{W-R}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>'
                 f'<text class="tick" x="{L-6}" y="{y(t)+4:.1f}" text-anchor="end">{t}%</text>')
    classes = ["s-council", "s-ecb", "s-milton"]
    for j, lvl in enumerate(levels[:3]):
        cls = classes[j]
        pts = " ".join(f"{x(i):.1f},{y(e['probs'].get(lvl, 0)):.1f}" for i, e in enumerate(eds))
        g.append(f'<polyline class="line {cls}" points="{pts}"/>')
        last = eds[-1]["probs"].get(lvl, 0)
        g.append(f'<text class="label" x="{x(n-1)+8:.1f}" y="{y(last)+4:.1f}">DFR {float(lvl):.2f}%</text>')
        for i, e in enumerate(eds):
            p = e["probs"].get(lvl, 0)
            g.append(f'<circle class="dot {cls}" cx="{x(i):.1f}" cy="{y(p):.1f}" r="3.5"/>')
            g.append(f'<circle class="hit" cx="{x(i):.1f}" cy="{y(p):.1f}" r="10"{tip(f"{fmt_date(e["date"])}: DFR {float(lvl):.2f}% — {p}%")}/>')
    for i, e in enumerate(eds):
        g.append(f'<text class="tick" x="{x(i):.1f}" y="{H-12}" text-anchor="middle">{fmt_date(e["date"], True)}</text>')
    return svg(W, H, "".join(g), "How Milton's odds have moved across editions")


def svg(W, H, body, label):
    return (f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{E(label)}" '
            f'preserveAspectRatio="xMidYMid meet">{body}</svg>')


def legend_html(items):
    out = []
    for it in items:
        cls, text = it[0], it[1]
        kind = it[2] if len(it) > 2 else "line"
        out.append(f'<span class="lg"><i class="sw sw-{kind} {cls}"></i>{E(text)}</span>')
    return '<div class="legend">' + "".join(out) + "</div>"


# ---------------------------------------------------------------- sections
def tiles():
    arrows = {"up": "▲", "down": "▼", "flat": "■"}
    out = []
    for t in CUR["tiles"]:
        out.append(f'<div class="tile"><div class="t-label">{E(t["label"])}</div>'
                   f'<div class="t-value">{E(t["value"])} <span class="t-trend {t["trend"]}" aria-label="{t["trend"]}">{arrows[t["trend"]]}</span></div>'
                   f'<div class="t-sub">{E(t["sub"])}</div>'
                   f'<div class="t-src{" sec" if t.get("secondary") else ""}">{"† " if t.get("secondary") else ""}{E(t.get("src", ""))}</div></div>')
    note = ('<p class="note">† Secondary source: a site that republishes or reports official data. '
            'Milton uses official sources (ECB, Eurostat, national central banks) first and flags any figure it could not read from them.</p>'
            if any(t.get("secondary") for t in CUR["tiles"]) else "")
    return '<div class="tiles">' + "".join(out) + "</div>" + note


def following_card():
    f = CUR["milton"].get("following")
    if not f:
        return ""
    verb = {"hike": "Raise", "cut": "Cut", "hold": "Keep"}[f["decision"]]
    rs = "".join(f"<li>{E(r)}</li>" for r in f["reasons"])
    sw = "".join(f"<li>{E(r)}</li>" for r in f["switch"])
    return f'''
<div class="followcard">
  <div class="cc-kicker">Looking further ahead · {E(f["label"])}</div>
  <div class="fc-big">{verb} the deposit rate at {pct(f["dfr"])} <span class="badge">Provisional</span></div>
  <p class="fc-statement">{E(f["statement"])}</p>
  <div class="grid2 text">
    <div><h4>Why</h4><ul>{rs}</ul></div>
    <div><h4>What would change it</h4><ul>{sw}</ul></div>
  </div>
  <p class="note">{E(f["note"])} {E(f["confidence"])}</p>
</div>'''


def call_card():
    m = CUR["milton"]
    cur = CUR["rates"]["dfr"]
    verb = {"hike": "Raise", "cut": "Cut", "hold": "Hold"}[m["decision"]]
    delta = f'{"+" if m["change_bp"]>0 else ""}{m["change_bp"]} bp' if m["change_bp"] else "no change"
    return f'''
<div class="callcard">
  <div class="cc-left">
    <div class="cc-kicker">Milton's monetary proposal for {E(CUR["next_meeting"]["label"])}</div>
    <div class="cc-big">{verb} <span class="cc-delta">{delta}</span></div>
    <div class="cc-rates">
      <div><span>Deposit facility</span><b>{pct(cur)} → {pct(m["new_dfr"])}</b></div>
      <div><span>Main refinancing</span><b>{pct(CUR["rates"]["mro"])} → {pct(m["new_mro"])}</b></div>
      <div><span>Marginal lending</span><b>{pct(CUR["rates"]["mlf"])} → {pct(m["new_mlf"])}</b></div>
    </div>
  </div>
  <blockquote class="cc-statement">“{E(m["statement"])}”</blockquote>
</div>'''


def reasons():
    out = []
    for i, r in enumerate(CUR["milton"]["reasons"], 1):
        out.append(f'<div class="reason"><div class="r-num">{i}</div><h4>{E(r["title"])}</h4><p>{E(r["text"])}</p></div>')
    return '<div class="reasons">' + "".join(out) + "</div>"


def inputs_table():
    rows = []
    for i in CUR["council"]["inputs"]:
        lean = {"hike": "Points to hike", "hold": "Points to hold", "neutral": "Neutral", "cut": "Points to cut"}[i["lean"]]
        rows.append(f'<tr><td><b>{E(i["name"])}</b></td><td>{E(i["reading"])}</td><td><span class="chip {i["lean"]}">{lean}</span></td></tr>')
    return '<table class="inputs"><thead><tr><th>Input</th><th>Latest reading</th><th>Direction</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def track_record():
    scored = [m for m in HIST["meetings"] if m.get("official_dfr") is not None]
    if not scored:
        return ('<p class="empty">No meeting has been scored yet. The first evaluation will appear on '
                f'the Monday after the {E(fmt_date(CUR["next_meeting"]["date"]))} decision.</p>')
    rows = []
    hits = 0
    briers = []
    for m in sorted(scored, key=lambda m: m["date"]):
        ok = m.get("milton_correct")
        top = max(m["probs"].items(), key=lambda kv: kv[1])
        p_actual = m["probs"].get(f'{m["official_dfr"]:.2f}', 0)
        hits += 1 if float(top[0]) == m["official_dfr"] else 0
        if m.get("brier") is not None:
            briers.append(m["brier"])
        rows.append(f'<tr><td>{fmt_date(m["date"])}</td><td>{pct(m["official_dfr"])}</td>'
                    f'<td>{pct(m["milton_dfr"])} {"<span class=agree>= Council</span>" if ok else "<span class=differ>≠ Council</span>"}</td>'
                    f'<td>{p_actual}%</td><td>{m["brier"]:.3f}</td></tr>')
    avg = sum(briers) / len(briers) if briers else float("nan")
    summary = (f'<div class="tiles small"><div class="tile"><div class="t-label">Meetings scored</div><div class="t-value">{len(scored)}</div></div>'
               f'<div class="tile"><div class="t-label">Most-likely outcome right</div><div class="t-value">{hits}/{len(scored)}</div></div>'
               f'<div class="tile"><div class="t-label">Average Brier score</div><div class="t-value">{avg:.3f}</div><div class="t-sub">0 = perfect · lower is better</div></div></div>')
    return summary + ('<table class="inputs"><thead><tr><th>Meeting</th><th>Council decided</th><th>Milton proposed</th>'
                      '<th>Odds Milton gave the actual outcome</th><th>Brier</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")


def evaluation():
    ev = CUR.get("evaluation")
    if not ev:
        return ""
    paras = "".join(f"<p>{E(p)}</p>" for p in ev.get("paragraphs", []))
    return f'''
<section id="evaluation" class="band">
  <div class="sec-head"><span class="sec-num">★</span><div><h2>Post-meeting evaluation · {E(fmt_date(ev["meeting"]))}</h2>
  <p class="sec-sub">{E(ev.get("headline",""))}</p></div></div>
  {paras}
</section>'''


def next_update():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from schedule import decide, load
    meetings, editions = load()
    d = dt.date.fromisoformat(CUR["edition"]["date"]) + dt.timedelta(days=1)
    for _ in range(60):
        if d.weekday() == 0:
            kind, _, _ = decide(d, meetings, editions)
            if kind != "skip":
                return d, kind
        d += dt.timedelta(days=1)
    return None, None


def about():
    a = CUR["about"]
    cr = a["creator"]
    return f'''
  <section id="about" class="about">
    <div class="ab-main">
      <div class="cc-kicker">What is Milton?</div>
      <h2>A prototype of a fully AI-based central banker</h2>
      <p>Milton does two things every time it publishes:</p>
      <ol class="ab-list">
        <li><span class="ab-n s-milton-bg">I</span><div><b>It proposes what ECB monetary policy should be.</b> Milton analyses the data, builds its own forecasts and sets the policy rates it judges optimal under the ECB's <a href="{E(a["mandate_url"])}" rel="noopener">legal mandate</a> — price stability as the primary objective, Article 127(1) of the Treaty on the Functioning of the EU — and the <a href="{E(a["strategy_url"])}" rel="noopener">monetary policy strategy approved in the 2025 strategy assessment</a>.</div></li>
        <li><span class="ab-n s-council-bg">II</span><div><b>It estimates what the human Governing Council will decide.</b> Using only public data — market pricing, analyst surveys, Council members' statements and the latest releases — Milton assigns a probability to each possible outcome of the next meeting.</div></li>
      </ol>
      <p class="ab-name"><b>Why “Milton”?</b> A homage to Milton Friedman's case for rules over discretion in monetary policy.</p>
    </div>
    <aside class="ab-creator">
      <div class="cc-kicker">Created by</div>
      <div class="ab-who"><a href="{E(cr["url"])}" rel="noopener">{E(cr["name"])}</a></div>
      <div class="ab-role">{E(cr["role"].replace("IE University", ""))}<a href="{E(cr["org_url"])}" rel="noopener">IE University</a></div>
      <p class="ab-links"><a href="{E(cr["url"])}" rel="noopener">galonuno.com</a> · <a href="{E(cr["org_url"])}" rel="noopener">ie.edu</a></p>
      <p class="fine">Analysis generated by Claude (Anthropic). Updated on Mondays.</p>
    </aside>
  </section>'''


def chart_yield():
    yc = CUR["yield_curve"]
    mats = yc["maturities"]
    series = [("year_ago", "yc-1", "A year ago"), ("month_ago", "yc-2", "A month ago"), ("latest", "yc-3", "Latest")]
    vals = [v for k, _, _ in series for v in yc[k]]
    W, H, L, R, T, B = 1000, 300, 48, 110, 20, 36
    lo = min(vals + [CUR["rates"]["dfr"]]) - 0.25
    hi = max(vals) + 0.25
    lo, hi = (int(lo * 4) / 4), (int(hi * 4 + 1) / 4)
    n = len(mats)
    x = lambda i: L + 20 + i * (W - L - R - 40) / (n - 1)
    y = lambda v: T + (hi - v) * (H - T - B) / (hi - lo)
    g = []
    v = lo
    while v <= hi + 1e-9:
        if abs(v * 2 - round(v * 2)) < 1e-9:
            g.append(f'<line class="grid" x1="{L}" x2="{W-R+60}" y1="{y(v):.1f}" y2="{y(v):.1f}"/><text class="tick" x="{L-8}" y="{y(v)+4:.1f}" text-anchor="end">{v:.1f}%</text>')
        v += 0.25
    dfr = CUR["rates"]["dfr"]
    g.append(f'<line class="target" x1="{L}" x2="{W-R+60}" y1="{y(dfr):.1f}" y2="{y(dfr):.1f}"/>'
             f'<text class="annot" x="{W-R+60}" y="{y(dfr)+16:.1f}" text-anchor="end">ECB deposit rate {dfr:.2f}%</text>')
    for k, cls, name in series:
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(yc[k]))
        g.append(f'<polyline class="line {cls}" points="{pts}"/>')
        for i, v in enumerate(yc[k]):
            g.append(f'<circle class="dot {cls}" cx="{x(i):.1f}" cy="{y(v):.1f}" r="{4 if k=="latest" else 3}"/>')
            g.append(f'<circle class="hit" cx="{x(i):.1f}" cy="{y(v):.1f}" r="11"{tip(f"{mats[i]} — {name.lower()}: {v:.2f}%")}/>')
        g.append(f'<text class="label{" strong" if k=="latest" else ""}" x="{x(n-1)+12:.1f}" y="{y(yc[k][-1]) + {"latest": -6, "month_ago": 14, "year_ago": 4}[k]:.1f}">{name}</text>')
    for i, m in enumerate(mats):
        g.append(f'<text class="tick" x="{x(i):.1f}" y="{H-12}" text-anchor="middle">{m}</text>')
    return legend_html([("yc-1", "A year ago"), ("yc-2", "A month ago"), ("yc-3", "Latest")]) + svg(W, H, "".join(g), "Euro area AAA government yield curve: latest, one month ago and one year ago")


# ---------------------------------------------------------------- page
def page():
    ed = CUR["edition"]
    nd, nk = next_update()
    nk_label = {"pre-meeting": "pre-meeting edition", "post-meeting": "post-meeting evaluation", "regular": "regular update"}.get(nk, "")
    days_to = (dt.date.fromisoformat(CUR["next_meeting"]["date"]) - dt.date.fromisoformat(ed["date"])).days
    kinds = [("official", "Official sources", "ECB, Eurostat and national central banks"),
             ("news", "News and market reports", "used only for market pricing, analyst polls and what officials say"),
             ("secondary", "Secondary sources †", "sites that republish official data, used only where the official source could not be read")]
    srcs = ""
    for k, title, desc in kinds:
        items = [s for s in CUR["sources"] if s.get("kind", "news") == k]
        if items:
            srcs += (f'<h4 class="src-h"><span class="srcb {k}">{E(title)}</span> <span class="tick-t">{E(desc)}</span></h4><ol class="sources">'
                     + "".join(f'<li><a href="{E(s["url"])}" rel="noopener">{E(s["title"])}</a></li>' for s in items) + "</ol>")
    mind = "".join(f"<li>{E(c)}</li>" for c in CUR["milton"]["change_mind"])
    top = max(CUR["council"]["outcomes"], key=lambda o: o["p"])
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Milton — a prototype AI central banker for the euro area</title>
<meta name="description" content="Milton, created by Galo Nuño (IE University): a prototype of a fully AI-based central banker. It proposes ECB monetary policy and estimates what the Governing Council will decide. Updated on Mondays.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<header class="mast">
  <div class="wrap">
    <div class="brand"><span class="logo">M</span><div><h1>Milton</h1><p>A prototype of a fully AI-based central banker for the euro area.</p></div></div>
    <div class="meta">
      <div><span>Edition</span><b>{E(fmt_date(ed["date"]))} · {E(ed["label"])}{(" · updated " + E(fmt_date(ed["updated"], True))) if ed.get("updated") else ""}</b></div>
      <div><span>Next ECB decision</span><b>{E(fmt_date(CUR["next_meeting"]["date"]))} · in {days_to} days</b></div>
      <div><span>Next update</span><b>{E(fmt_date(nd.isoformat())) if nd else "—"} · {E(nk_label)}</b></div>
    </div>
  </div>
</header>

<main class="wrap">
  <nav class="toc"><a href="#about">What is Milton?</a><a href="#part1">I · Milton's monetary proposal</a><a href="#part2">II · The Council's likely decision</a><a href="#compare">III · Milton vs the ECB</a><a href="#data">IV · Latest data</a><a href="#method">Method</a></nav>

  {about()}
  {evaluation()}
  <section id="part1">
    <div class="sec-head"><span class="sec-num">I</span><div><h2>Milton's monetary proposal</h2><p class="sec-sub">The decision Milton judges optimal under the ECB's <a href="{E(CUR['about']['mandate_url'])}" rel="noopener">legal mandate</a> and its <a href="{E(CUR['about']['strategy_url'])}" rel="noopener">2025 strategy assessment</a>.</p></div></div>
    {call_card()}
    {reasons()}
    {following_card()}
    <div class="grid2">
      <figure class="card"><figcaption><b>Milton's forecast vs ECB staff</b><span>Annual averages, % · {E(CUR["milton"]["forecast"]["note"])}</span></figcaption>{chart_forecast()}</figure>
    </div>
    <figure class="card"><figcaption><b>Where would a policy rule put rates?</b><span>{E(CUR["milton"]["rule"]["formula"])} · {E(CUR["milton"]["rule"]["assumptions"])}</span></figcaption>{chart_rule()}<p class="note">{E(CUR["milton"]["rule"]["comment"])}</p></figure>
    <div class="grid2 text">
      <div class="card"><h3>Communication</h3><p>{E(CUR["milton"]["guidance"])}</p></div>
      <div class="card"><h3>What would change my mind</h3><ul>{mind}</ul></div>
    </div>
  </section>

  <section id="part2">
    <div class="sec-head"><span class="sec-num">II</span><div><h2>What the Governing Council will likely decide</h2><p class="sec-sub">Milton's probabilities for the {E(fmt_date(CUR["next_meeting"]["date"]))} decision. Most likely: <b>{E(top["label"])}</b> ({top["p"]}%).</p></div></div>
    <figure class="card"><figcaption><b>Probability of each outcome</b><span>Sums to 100%</span></figcaption>{chart_odds()}<p class="note">{E(CUR["council"]["summary"])}</p></figure>
    <figure class="card"><figcaption><b>What goes into the odds</b><span>Each input and the direction it points</span></figcaption>{inputs_table()}</figure>
    <figure class="card"><figcaption><b>Hawk–dove map</b><span>Members' public stance on the next decision · {E(CUR["council"]["voices_note"])}</span></figcaption>{chart_voices()}</figure>
    <figure class="card"><figcaption><b>How the odds have moved</b><span>Probability of each deposit-rate level, by edition</span></figcaption>{chart_odds_history()}</figure>
  </section>

  <section id="compare">
    <div class="sec-head"><span class="sec-num">III</span><div><h2>Milton vs the ECB</h2><p class="sec-sub">The official deposit rate, Milton's proposal for each meeting (Part I) and Milton's probability distribution for the Council's decision (Part II).</p></div></div>
    <figure class="card hero timeline"><figcaption><b>Deposit facility rate: official, proposed and expected</b><span>Each meeting column shows the official rate, Milton's proposal (diamond) and Milton's odds (bubbles, with the expected rate as a short bar)</span></figcaption>{chart_compare()}</figure>
    <figure class="card"><figcaption><b>Scoreboard</b><span>How Milton's calls and odds compare with what the Council decided</span></figcaption>{track_record()}</figure>
  </section>

  <section id="data">
    <div class="sec-head"><span class="sec-num">IV</span><div><h2>Latest data</h2><p class="sec-sub">The euro area readings and market prices that feed both parts of the page.</p></div></div>
    {tiles()}
    <figure class="card timeline"><figcaption><b>Headline inflation, last 12 months</b><span>HICP, % year on year · shaded area is the overshoot above 2%</span></figcaption>{chart_inflation()}</figure>
    <figure class="card"><figcaption><b>Yield curve</b><span>{E(CUR["yield_curve"]["label"])} · % · latest {E(fmt_date(CUR["yield_curve"]["as_of"]))}, one month and one year earlier{(" · † " + E(CUR["yield_curve"]["secondary_note"])) if CUR["yield_curve"].get("secondary") else ""}</span></figcaption>{chart_yield()}</figure>
  </section>

  <section id="method" class="card text">
    <h3>How Milton works</h3>
    <p><b>Part I</b> asks what the Governing Council <i>should</i> do: price stability first, a symmetric 2% medium-term target, and — following the 2025 strategy assessment — a forceful or persistent response to large, sustained deviations in either direction, checked against scenarios rather than a single forecast. The forecast starts from the latest Eurosystem/ECB staff projections and is adjusted judgmentally for data released since. Simple policy rules are a cross-check, not the answer. Milton also gives a provisional proposal for the meeting after next, revisited in every edition.</p>
    <p><b>Sources.</b> Data come first from official sources — the ECB, Eurostat and national central banks. News and market reports are used only for market pricing, analyst polls and what officials say. When an official figure cannot be read directly, Milton uses a site that republishes it and marks the figure with †.</p>
    <p><b>Part II</b> asks what the Council <i>will</i> do. It combines market pricing, analyst polls, public statements by Council members, the meeting accounts and data surprises. The probabilities are Milton's own, not the market's.</p>
    <p><b>Schedule.</b> Updated on Mondays: every two weeks, plus the Monday of each meeting week (final call) and the Monday after each decision (evaluation and scoring with the Brier score).</p>
    <p class="fine">Milton was created by <a href="{E(CUR['about']['creator']['url'])}" rel="noopener">{E(CUR['about']['creator']['name'])}</a> and its analysis is generated by Claude, Anthropic's AI model. It is an independent research prototype — not affiliated with the ECB, and not investment advice. Figures come from the public sources listed below; check them before relying on them.</p>
    <h3>Sources for this edition</h3>
    {srcs}
  </section>
</main>
<footer class="wrap foot">Milton · created by <a href="{E(CUR['about']['creator']['url'])}" rel="noopener">Galo Nuño</a>, <a href="{E(CUR['about']['creator']['org_url'])}" rel="noopener">IE University</a> · named in homage to Milton Friedman's case for rules in monetary policy · <a href="https://github.com/galonuno/galonuno.github.io">source on GitHub</a></footer>
<div id="tt" role="status" aria-live="polite"></div>
<script>{JS}</script>
</body>
</html>
'''


CSS = r"""
:root{
  --bg:#f6f3ee; --surface:#ffffff; --ink:#191919; --ink-2:#5c5c5c; --ink-3:#8a8a8a;
  --rule:#e4dfd6; --grid:#ece8e1; --accent:#14365c;
  --ecb:#257de0; --milton:#f47230; --council:#00b894;
  --ecb-ink:#1b64be; --milton-ink:#b8501c; --council-ink:#00785f;
  --hike:#b8501c; --hold:#1b64be; --neutral:#666;
  --yc1:#84b9f3; --yc2:#2370cd; --yc3:#0e3d7e;
}
@media (prefers-color-scheme: dark){
  :root{
    --bg:#121212; --surface:#191919; --ink:#efefef; --ink-2:#b0b0b0; --ink-3:#8a8a8a;
    --rule:#2c2c2c; --grid:#262626; --accent:#9cc3f5;
    --ecb:#338ced; --milton:#e76624; --council:#00a888;
    --ecb-ink:#84b9f3; --milton-ink:#f39a6c; --council-ink:#3fd1b0;
    --hike:#f39a6c; --hold:#84b9f3; --neutral:#aaa;
    --yc1:#1757ac; --yc2:#338ced; --yc3:#b6d5f8;
  }
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,-apple-system,Segoe UI,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent)}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
h1,h2,h3,h4,.cc-big{font-family:Fraunces,Georgia,serif;letter-spacing:-.01em}
.mast{background:var(--accent);color:#fff;padding:28px 0 24px}
@media (prefers-color-scheme: dark){.mast{background:#0d2440}}
.mast .wrap{display:flex;flex-wrap:wrap;gap:24px;justify-content:space-between;align-items:flex-end}
.brand{display:flex;gap:16px;align-items:center}
.logo{width:56px;height:56px;border-radius:14px;background:#fff;color:#14365c;display:grid;place-items:center;font:700 34px Fraunces,Georgia,serif}
.brand h1{margin:0;font-size:40px;line-height:1}
.brand p{margin:6px 0 0;opacity:.85;max-width:420px}
.meta{display:grid;gap:4px;font-size:14px}
.meta div{display:flex;gap:10px}.meta span{opacity:.7;min-width:130px}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 8px}
.toc a{font-size:14px;text-decoration:none;padding:6px 12px;border:1px solid var(--rule);border-radius:999px;background:var(--surface);color:var(--ink)}
section{margin:36px 0}
.sec-head{display:flex;gap:16px;align-items:flex-start;margin-bottom:16px}
.sec-num{flex:none;width:44px;height:44px;border-radius:50%;border:2px solid var(--accent);color:var(--accent);display:grid;place-items:center;font:700 18px Fraunces,Georgia,serif}
.sec-head h2{margin:0;font-size:30px}
.sec-sub{margin:4px 0 0;color:var(--ink-2)}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:14px;padding:20px;margin:16px 0}
figure.card{margin:16px 0}
figcaption{display:flex;flex-direction:column;margin-bottom:10px}
figcaption b{font-size:17px}
figcaption span{color:var(--ink-2);font-size:13px}
.note{color:var(--ink-2);font-size:14px;margin:8px 0 0}
.fine{color:var(--ink-3);font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.tile{background:var(--surface);border:1px solid var(--rule);border-radius:12px;padding:14px}
.t-label{font-size:13px;color:var(--ink-2)}
.t-value{font:600 28px Fraunces,Georgia,serif;margin:2px 0}
.t-sub{font-size:12px;color:var(--ink-3)}
.t-trend{font-size:13px;vertical-align:middle;color:var(--ink-3)}
.callcard{display:grid;grid-template-columns:minmax(260px,1fr) 1.4fr;gap:24px;background:var(--surface);border:1px solid var(--rule);border-left:6px solid var(--milton);border-radius:14px;padding:24px}
@media (max-width:760px){.callcard{grid-template-columns:1fr}}
.cc-kicker{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--ink-2)}
.cc-big{font-size:46px;font-weight:700;line-height:1.1;margin:6px 0 14px}
.cc-delta{color:var(--milton-ink)}
.cc-rates div{display:flex;justify-content:space-between;border-top:1px solid var(--rule);padding:6px 0;font-size:14px}
.cc-rates span{color:var(--ink-2)}
.cc-statement{margin:0;font:400 22px/1.45 Fraunces,Georgia,serif;align-self:center}
.reasons{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin-top:16px}
.reason{background:var(--surface);border:1px solid var(--rule);border-radius:12px;padding:16px}
.reason h4{margin:6px 0;font-size:18px}.reason p{margin:0;font-size:14px;color:var(--ink-2)}
.r-num{width:26px;height:26px;border-radius:50%;background:var(--milton);color:#fff;display:grid;place-items:center;font-weight:600;font-size:14px}
.grid2{display:grid;grid-template-columns:1fr;gap:0 16px}
.grid2.text{grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.card h3{margin:0 0 6px;font-size:20px}
.card ul{margin:0;padding-left:20px}.card li{margin:4px 0}
.multiples{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--ink-2);margin:0 0 8px}
.lg{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block}
.sw-line{width:18px;height:3px;border-radius:2px}
.sw-diamond{width:10px;height:10px;transform:rotate(45deg);border-radius:1px}
.sw-bubble{width:12px;height:12px;border-radius:50%;opacity:.55}
.sw-ev{width:16px;height:3px}
.sw.s-ecb{background:var(--ecb)}.sw.s-milton{background:var(--milton)}.sw.s-council{background:var(--council)}
table.inputs{width:100%;border-collapse:collapse;font-size:14px}
.inputs th{text-align:left;font-weight:600;color:var(--ink-2);border-bottom:1px solid var(--rule);padding:8px}
.inputs td{border-bottom:1px solid var(--rule);padding:10px 8px;vertical-align:top}
.chip{display:inline-block;font-size:12px;padding:2px 10px;border-radius:999px;border:1px solid currentColor;white-space:nowrap}
.chip.hike{color:var(--hike)}.chip.hold{color:var(--hold)}.chip.neutral{color:var(--neutral)}.chip.cut{color:var(--hold)}
.agree{color:var(--council-ink);font-weight:600}.differ{color:var(--milton-ink);font-weight:600}
.empty{color:var(--ink-2);font-style:italic;margin:4px 0}
.sources{font-size:13px;color:var(--ink-2);padding-left:20px}
.foot{color:var(--ink-3);font-size:13px;padding:24px 20px 40px}
.band{background:var(--surface);border:1px solid var(--rule);border-left:6px solid var(--council);border-radius:14px;padding:20px}
/* charts */
svg.chart{width:100%;height:auto;display:block;overflow:visible}
.chart text{font-family:Inter,system-ui,sans-serif}
.grid{stroke:var(--grid);stroke-width:1}
.axis{stroke:var(--ink-3);stroke-width:1}
.tick{fill:var(--ink-3);font-size:11px}
.tick.strong{fill:var(--ink);font-weight:600}
.label{fill:var(--ink);font-size:12.5px}
.label.strong{font-weight:600}
.annot{fill:var(--ink-2);font-size:11px}
.ptitle{fill:var(--ink);font-size:13px;font-weight:600}
.vlabel{fill:var(--ink-2);font-size:11px}
.vlabel.big{fill:var(--ink);font-size:14px;font-weight:600}
.target{stroke:var(--ink-2);stroke-width:1.2;stroke-dasharray:4 4}
.overshoot{fill:var(--ecb);opacity:.10}
.line{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.step{fill:none;stroke-width:2.5;stroke-linejoin:round}
.pending{stroke-width:2;stroke-dasharray:3 5;opacity:.6}
.line.s-ecb,.step.s-ecb,.pending.s-ecb,.refline.s-ecb{stroke:var(--ecb)}
.line.s-milton,.refline.s-milton{stroke:var(--milton)}
.line.s-council{stroke:var(--council)}
.refline{stroke-width:2}
.dot{stroke:var(--surface);stroke-width:2}
.dot.s-ecb{fill:var(--ecb)}.dot.s-council{fill:var(--council)}.dot.s-milton{fill:var(--milton)}
.bar{stroke:var(--surface);stroke-width:1}
.bar.s-ecb{fill:var(--ecb)}.bar.s-milton{fill:var(--milton)}.bar.s-council{fill:var(--council)}
.bar.muted{opacity:.45}
.track{fill:var(--grid)}
.range{fill:var(--ecb);opacity:.35}
.bubble{fill:var(--council);fill-opacity:.45;stroke:var(--council);stroke-width:1.5}
.ev{stroke:var(--council-ink);stroke-width:3;stroke-linecap:round}
.diamond{fill:var(--milton);stroke:var(--surface);stroke-width:2}
.hit,.hitr{fill:transparent;cursor:default;outline:none}
.hit:focus,.hitr:focus{stroke:var(--ink-3);stroke-width:1}
#tt{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);font-size:13px;padding:6px 10px;border-radius:8px;max-width:300px;opacity:0;transition:opacity .1s;z-index:10}
#tt.on{opacity:1}
.t-src{font-size:11px;color:var(--ink-3);margin-top:4px}.t-src.sec{color:var(--milton-ink)}
.followcard{background:var(--surface);border:1px dashed var(--milton);border-radius:14px;padding:20px 24px;margin-top:16px}
.fc-big{font:700 28px Fraunces,Georgia,serif;margin:4px 0}
.fc-statement{font:400 18px/1.5 Fraunces,Georgia,serif;margin:6px 0 10px}
.followcard h4{margin:4px 0;font-size:15px}.followcard ul{margin:0;padding-left:18px;font-size:14px;color:var(--ink-2)}
.badge{font:600 12px Inter,system-ui,sans-serif;vertical-align:middle;padding:3px 10px;border-radius:999px;border:1px solid var(--milton);color:var(--milton-ink)}
.diamond.prov{fill:var(--surface);stroke:var(--milton);stroke-width:2.5;stroke-dasharray:3 2}
.sw-diamond.prov{background:transparent;border:2px dashed var(--milton)}
.src-h{margin:14px 0 4px;font:600 14px Inter,system-ui,sans-serif}.tick-t{font-weight:400;color:var(--ink-3);font-size:12px}
.srcb{font-size:12px;padding:2px 10px;border-radius:999px;border:1px solid currentColor}
.srcb.official{color:var(--ecb-ink)}.srcb.news{color:var(--ink-2)}.srcb.secondary{color:var(--milton-ink)}
.about{display:grid;grid-template-columns:1.7fr 1fr;gap:20px;background:var(--surface);border:1px solid var(--rule);border-radius:14px;padding:24px;margin-top:20px}
@media (max-width:820px){.about{grid-template-columns:1fr}}
.about h2{margin:4px 0 10px;font-size:30px}
.ab-list{list-style:none;padding:0;margin:8px 0 14px;display:grid;gap:12px}
.ab-list li{display:flex;gap:12px;align-items:flex-start}
.ab-n{flex:none;width:30px;height:30px;border-radius:50%;color:#fff;display:grid;place-items:center;font:700 14px Fraunces,Georgia,serif}
.s-milton-bg{background:var(--milton)}.s-council-bg{background:var(--council)}
.ab-name{border-top:1px solid var(--rule);padding-top:10px;margin-bottom:0;font-size:13px;color:var(--ink-2)}
.ab-creator{border-left:1px solid var(--rule);padding-left:20px}
@media (max-width:820px){.ab-creator{border-left:0;padding-left:0;border-top:1px solid var(--rule);padding-top:14px}}
.ab-who{font:700 26px Fraunces,Georgia,serif;margin:4px 0}
.ab-who a{color:var(--ink);text-decoration:none}
.ab-role{color:var(--ink-2)}
.ab-links{font-size:14px}
.line.yc-1,.sw.yc-1{stroke:var(--yc1)}.line.yc-2{stroke:var(--yc2)}.line.yc-3{stroke:var(--yc3)}
.dot.yc-1{fill:var(--yc1)}.dot.yc-2{fill:var(--yc2)}.dot.yc-3{fill:var(--yc3)}
.sw.yc-1{background:var(--yc1)}.sw.yc-2{background:var(--yc2)}.sw.yc-3{background:var(--yc3)}
@media (max-width:700px){figure.card{overflow-x:auto}figure.card>svg.chart{min-width:660px}.multiples svg.chart{min-width:0}.brand h1{font-size:32px}.cc-big{font-size:38px}.sec-head h2{font-size:24px}}
"""

JS = r"""
(function(){
  document.querySelectorAll('figure.timeline').forEach(function(f){f.scrollLeft=f.scrollWidth});
  var tt=document.getElementById('tt');
  function show(e,el){tt.textContent=el.getAttribute('data-tip');tt.classList.add('on');move(e)}
  function move(e){var x=(e.clientX||0)+14,y=(e.clientY||0)+14;
    if(x+tt.offsetWidth>window.innerWidth-8)x=window.innerWidth-tt.offsetWidth-8;
    tt.style.left=x+'px';tt.style.top=y+'px'}
  document.querySelectorAll('[data-tip]').forEach(function(el){
    el.addEventListener('mouseenter',function(e){show(e,el)});
    el.addEventListener('mousemove',move);
    el.addEventListener('mouseleave',function(){tt.classList.remove('on')});
    el.addEventListener('focus',function(){var r=el.getBoundingClientRect();show({clientX:r.right,clientY:r.top},el)});
    el.addEventListener('blur',function(){tt.classList.remove('on')});
    el.addEventListener('touchstart',function(ev){var t=ev.touches[0];show({clientX:t.clientX,clientY:t.clientY},el)},{passive:true});
  });
})();
"""

if __name__ == "__main__":
    (ROOT / "index.html").write_text(page())
    print("wrote", ROOT / "index.html")
