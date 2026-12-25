"""Million by million (charts.html#milestones): on which day the ice passed every whole million km², for every year.

After a chart that Jim Pettit made in 2017. Reads only the daily values that the season scripts save. Run from inside charts/. Writes:
  milestones/milestones.json          per source: melting (from the maximum down) and freezing (from the minimum up)
  milestones/NSIDC melting.png        the same as pictures, for the forum
  milestones/NSIDC freezing.png
A day counts when the ice was below (above) the million for the first time after the maximum (minimum). Daily values, not smoothed.
"""
import datetime as dt
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path("milestones")
SOURCES = {"NSIDC": "NSIDC_Extent.csv", "JAXA": "JAXA_Extent.csv", "OSI SAF": "OSI_SAF_Extent.csv"}
# the colour of the ice between N and N+1 million: dark blue is much ice, red is little
COLOURS = {15: "#0b2f55", 14: "#1d5a93", 13: "#3f86bf", 12: "#7fb2d8", 11: "#b5d4e9", 10: "#dbe9f0", 9: "#f4eccb", 8: "#f9d999", 7: "#f7b76a", 6: "#ef8a4a", 5: "#dc5a35", 4: "#b8302a", 3: "#7c1420", 16: "#061a33", 17: "#061a33"}
INK, RED = "#13293d", "#e10600"


def series(path):
    t = pd.read_csv(path, parse_dates=["date"]).dropna()
    s = pd.Series(t["extent"].values / 1e6, index=t["date"])
    s = s[~s.index.duplicated()].sort_index()
    hole = s.index.to_series().diff().dt.days                      # the winter of 1987-88 has a hole of six weeks
    return s.asfreq("D").interpolate(), [(b - pd.Timedelta(days=int(n)), b) for b, n in hole.items() if n > 5]


def one(s, holes, start, end, down, running):
    """From the turning point at the start to the one at the end: the day of each million."""
    w = s[start[0]:end[1]].dropna()
    first = s[start[0]:start[1]].dropna()
    last = s[end[0]:end[1]].dropna()
    if len(first) < 20 or (not running and len(last) < 40):
        return None
    a = first.idxmax() if down else first.idxmin()
    b = None if running else (last.idxmin() if down else last.idxmax())
    w = w[a:b]
    steps = []
    n = int(w.iloc[0]) if down else int(w.iloc[0]) + 1
    while True:
        hit = w[w < n] if down else w[w >= n]
        if hit.empty:
            break
        d = hit.index[0]
        steps.append([n, str(d.date())] + ([1] if any(x < d <= y for x, y in holes) else []))      # 1: inside a hole, so worked out
        n += -1 if down else 1
    return {"year": int((b if b is not None else a).year) if down else int(a.year), "start": [str(a.date()), round(float(w.iloc[0]), 3)],
            "end": [str(w.index[-1].date()), round(float(w.iloc[-1]), 3)], "running": b is None, "steps": steps}


def seasons(s, holes):
    newest, out = s.index[-1], {"melting": [], "freezing": []}
    D = pd.Timestamp
    for y in range(s.index[0].year, newest.year + 1):
        if newest >= D(y, 4, 1):                                    # the melting season is worth a row from April
            r = one(s, holes, (D(y, 2, 1), D(y, 4, 10)), (D(y, 8, 15), D(y, 10, 10)), True, newest < D(y, 10, 11))
            if r: out["melting"].append(r)
        if newest >= D(y, 10, 1):
            r = one(s, holes, (D(y, 8, 15), D(y, 10, 10)), (D(y + 1, 2, 1), D(y + 1, 4, 10)), False, newest < D(y + 1, 4, 11))
            if r: out["freezing"].append(r)
    return out


def day(r, d, down):
    """Days since 1 January (melting) or 1 July (freezing), leap days left out of the count."""
    d = dt.date.fromisoformat(d); base = 2001 if down or d.month > 6 else 2002
    d = dt.date(base, d.month, 28 if (d.month, d.day) == (2, 29) else d.day)
    return (d - dt.date(2001, 1 if down else 7, 1)).days


def averages(rows, down):
    """Per ten years: the mean day of every million that all of those years reached."""
    out = []
    for ten in range(1980, 2030, 10):
        q = [r for r in rows if ten <= r["year"] < ten + 10 and not r["running"]]
        if len(q) < 5:
            continue
        mean = lambda v: round(sum(v) / len(v), 1)
        steps = []
        for n in sorted({x[0] for r in q for x in r["steps"]}, reverse=down):
            v = [day(r, x[1], down) for r in q for x in r["steps"] if x[0] == n]
            if len(v) == len(q):
                steps.append([n, mean(v)])
        out.append({"name": f"{ten}s", "years": [q[0]["year"], q[-1]["year"]] if len(q) < 10 else None, "start": [mean([day(r, r["start"][0], down) for r in q]), round(sum(r["start"][1] for r in q) / len(q), 2)],
                    "end": [mean([day(r, r["end"][0], down) for r in q]), round(sum(r["end"][1] for r in q) / len(q), 2)], "steps": steps})
    return out[::-1]


def parts(start, steps, end, down):
    """The pieces of a bar: [from, to, the million it is in]. The start can be just above a million: then the first piece is short."""
    out, at = [], start
    for i, (n, d) in enumerate(steps):
        out.append([at, d, n if down else n - 1]); at = d
    if end > at or not out:
        out.append([at, end, (steps[-1][0] - 1 if down else steps[-1][0]) if steps else None])
    return out


def picture(rows, avg, down, name, date):
    lo, hi = (31, 285) if down else (45, 275)
    n = len(rows) + len(avg) + 1
    fig, ax = plt.subplots(figsize=(13, n * .235 + 2.5)); ax.set_facecolor("#eaf3f8")
    label = lambda v: dt.date.fromisoformat(v).strftime("%-d %b")
    low, high = min(r["end" if down else "start"][1] for r in rows), max(r["start" if down else "end"][1] for r in rows if not (r["running"] and not down))
    def bar(y, p, faint=1):
        for a, b, m in p:
            c = COLOURS.get(m, "#ccc"); ax.barh(y, b - a, left=a, height=.82, color=c, lw=.5, edgecolor="white")
            if b - a >= 4: ax.text((a + b) / 2, y, f"{b - a:.0f}", ha="center", va="center", fontsize=8, color="white" if m in (17, 16, 15, 14, 13, 5, 4, 3) else INK)
    for i, r in enumerate(rows[::-1]):
        y = -i; bar(y, parts(day(r, r["start"][0], down), [[x[0], day(r, x[1], down)] for x in r["steps"]], day(r, r["end"][0], down), down))
        ax.text(lo - 2, y, str(r["year"]) if down else f"{r['year']}-{(r['year'] + 1) % 100:02d}" + ("*" if any(len(x) > 2 for x in r["steps"]) else ""), ha="right", va="center", fontsize=9, color=RED if r["running"] or (down and i == 0) else INK, fontweight="bold" if i == 0 else "normal")
        a, b = (r["start"], r["end"])
        for x, (d, v), side in ((hi + 26, a, "start"), (hi + 52, b, "end")):
            if side == "end" and r["running"]: ax.text(x, y, "…", ha="right", va="center", fontsize=8.5, color=INK); continue
            is_low = v == low if (side == "end") == down else False; is_max = (side == "start") == down
            best = v == (min(q["start" if down else "end"][1] for q in rows if not (q["running"] and not down)) if is_max else low)
            ax.text(x, y, f"{v:.2f}", ha="right", va="center", fontsize=8.5, color=RED if best else INK, fontweight="bold" if best else "normal")
            ax.text(x - 12, y, label(d), ha="right", va="center", fontsize=7.5, color="#5b7084")
    for i, r in enumerate(avg):
        y = -len(rows) - .7 - i; bar(y, parts(r["start"][0], r["steps"], r["end"][0], down)); ax.text(lo - 2, y, r["name"], ha="right", va="center", fontsize=9, fontweight="bold", color=INK)
        ax.text(hi + 26, y, f"{r['start'][1]:.2f}", ha="right", va="center", fontsize=8.5, color=INK); ax.text(hi + 52, y, f"{r['end'][1]:.2f}", ha="right", va="center", fontsize=8.5, color=INK)
    ax.axhline(-len(rows) + .15, color=INK, lw=1)
    for x, t in ((hi + 26, "Maximum" if down else "Minimum"), (hi + 52, "Minimum" if down else "Maximum")): ax.text(x, .95, t, ha="right", va="bottom", fontsize=9, fontweight="bold", color=INK, clip_on=False)
    base = dt.date(2001, 1 if down else 7, 1); ticks = [(dt.date(2001 + (m - 1) // 12, (m - 1) % 12 + 1, 1) - base).days for m in (range(2, 12) if down else range(8, 18))]
    names = [(base + dt.timedelta(days=t)).strftime("%b") for t in ticks]
    for t, m in zip(ticks, names):
        if lo <= t < hi:
            ax.axvline(t, color="#8aa3b5", lw=.8, ls="--", zorder=0)
            if t < hi - 8: ax.text(t + 2, .95, m, fontsize=9.5, color=INK, va="bottom")
    ax.set_xlim(lo, hi + 53); ax.set_ylim(-n + .2, .8); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.axvspan(hi + 1, hi + 53, color="white", zorder=0)
    ax.set_title(f"Million by million: how many days the {'melting' if down else 'freezing'} takes. {name}, to {date.day} {date:%B %Y}", fontsize=15, fontweight="bold", color=INK, loc="left", pad=24)
    used = sorted({p[2] for r in rows for p in parts(0, [[x[0], 1] for x in r["steps"]], 2, down) if p[2]}, reverse=True)
    h = [plt.Rectangle((0, 0), 1, 1, color=COLOURS[m]) for m in used]
    fig.legend(h, [f"{m}-{m + 1}" for m in used], loc="lower center", ncols=len(used), frameon=False, fontsize=9, bbox_to_anchor=(.5, .021), title="Between … million km²", title_fontsize=9, handlelength=1.3, columnspacing=1.1)
    fig.text(.5, .008, f"Number in a bar: days until the next million. Bottom rows: the mean of ten years. {'' if down else '* No data from 3 December 1987 to 12 January 1988. '}Data: NSIDC Sea Ice Index v4, daily extent. After a chart by Jim Pettit (2017). Chart: ASIF Charts", ha="center", fontsize=8, style="italic", color="#555")
    fig.subplots_adjust(left=.045 if down else .06, right=.995, top=1 - 1.0 / (n * .235 + 2.5), bottom=.95 / (n * .235 + 2.5))
    fig.savefig(OUT / f"{name} {'melting' if down else 'freezing'}.png", dpi=150, facecolor="white"); plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    data = {"colours": COLOURS, "sources": {}}
    for name, path in SOURCES.items():
        try:
            s, holes = series(path); q = seasons(s, holes)
            data["sources"][name] = {"day": str(s.index[-1].date()), **{k: {"rows": q[k][::-1], "averages": averages(q[k], k == "melting")} for k in q}}
            if name == "NSIDC":
                for k in q: picture(q[k], averages(q[k], k == "melting"), k == "melting", name, s.index[-1])
        except Exception as e:
            print(f"[milestones] {name}: {e}")
    if data["sources"]:
        (OUT / "milestones.json").write_text(json.dumps(data, separators=(",", ":")))
        print("[milestones] done", {k: v["day"] for k, v in data["sources"].items()})


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[milestones] failed, the last charts stay: {e}")
