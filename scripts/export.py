#!/usr/bin/env python3
"""How much ice leaves the Arctic Ocean: export.html (Freegrass, 24 December 2026). Run from the charts folder.

  python ../scripts/export.py              adds the missing days (a few minutes), then the summary and the pictures
  python ../scripts/export.py --history 90   the whole history, for at most so many minutes (run it again until it says it is complete)
  python ../scripts/export.py --draw       only the summary and the pictures

The numbers come from the US Navy's model ESPC-D V02 (HYCOM + CICE), since 10 August 2024, read from HYCOM.org. Across every strait a line is laid along a row
or a column of the model's own grid (0.04 by 0.08 degrees), from coast to coast. For every cell on it:
  volume = ice thickness x speed of the ice across the line x width of the cell
  area   = ice concentration x the same speed x the same width
The thickness in the files (sih) is the mean over the whole cell, open water included: at the edge of the ice it goes to zero together with the concentration
(tested on 24 December 2026; it is also how CICE writes it, "grid cell mean ice thickness"). So it must NOT be multiplied by the concentration.
A day is the mean of 00, 06, 12 and 18 UTC, so that the tides are out of it. Positive = out of the Arctic Ocean.
  export/daily.csv      per day and strait: volume in km3, area in km2
  export/export.json    what the page shows: the last week, this season, other seasons, the months
  export/<strait>.png   the pictures for the forum
"""
import datetime as dt, json, os, sys, tempfile, time
from pathlib import Path
import numpy as np
import pandas as pd

URL, T0, R, OUT = "https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice", pd.Timestamp("2000-01-01"), 6371.0, Path("export")
CSV, START = OUT / "daily.csv", time.time()
# strait: the lines across it: along a row ("row", latitude, from longitude, to longitude, sign) or a column ("col", longitude, from latitude, to latitude, sign).
# The sign makes out of the Arctic positive: -1 on a row means south, +1 on a column means east
GATES = {
    "fram": [("row", 79.0, -22, 12.5, -1)],
    "barents": [("row", 80.2, 25.0, 47.3, -1)],
    "nares": [("row", 80.5, -73, -64, -1)],
    "qei": [("row", 77.35, -117, -112.0, -1), ("col", -112.0, 77.9, 78.5, 1), ("row", 78.5, -110.5, -104.0, -1), ("row", 79.05, -102.0, -91.0, -1)],
    "mclure": [("col", -122.0, 74.2, 76.25, 1)],
    "bering": [("row", 66.0, -171, -166, -1)],
    "davis": [("row", 66.7, -64, -52, -1)]}
REAL = {"sih": (-.01, 60), "sic": (-.01, 1.01), "siu": (-6, 6), "siv": (-6, 6)}


class Late(Exception):
    pass


class Model:
    def __init__(s, minutes):
        s.end, s.ds = START + minutes * 60, None

    def left(s):
        if time.time() > s.end:
            raise Late()

    def open(s):
        import xarray as xr
        for k in range(8):
            s.left()
            try:
                s.ds = xr.open_dataset(URL, decode_times=False)
                since = pd.Timestamp(s.ds.time.attrs["units"].split("since")[1].replace("UTC", "").strip())
                s.hour = np.round(s.ds.time.values.astype(float) + (since - T0) / pd.Timedelta(hours=1)).astype(int)
                s.lat, s.lon = s.ds.lat.values.astype(float), (s.ds.lon.values.astype(float) + 180) % 360 - 180
                return
            except Exception as e:
                print(f"[export] the server, attempt {k + 1}: {str(e)[:90]}", flush=True); time.sleep(20 * (k + 1))
        raise RuntimeError("HYCOM.org does not answer")

    def read(s, var, at, **sel):
        """a block, checked: the server sometimes breaks off in the middle of an answer and the library then gives rubbish without an error"""
        for k in range(6):
            s.left(); sys.stderr.flush(); keep, said, err = os.dup(2), "", None
            with tempfile.TemporaryFile() as log:
                os.dup2(log.fileno(), 2)
                try:
                    x = s.ds[var].isel(time=at, **sel).values.astype("f8")
                except Exception as e:
                    err = e
                finally:
                    os.dup2(keep, 2); os.close(keep)
                log.seek(0); said = log.read().decode("utf8", "replace")
            if err is None and "ERR" not in said and "short" not in said:
                q, (lo, hi) = x[np.isfinite(x)], REAL[var]
                if not q.size or (q.min() >= lo and q.max() <= hi):
                    return np.nan_to_num(x)
                err = f"numbers from {q.min():.3g} to {q.max():.3g}"
            print(f"[export] {var}: broken answer, attempt {k + 1}: {str(err or said)[:100]}", flush=True); time.sleep(10 * (k + 1))
            if k:                                                        # after an "I/O failure" the old connection never comes back
                s.open()
        raise RuntimeError(f"{var} did not come in whole")

    def flow(s, line, at):
        """volume (km3 a day) and area (km2 a day) through one line, for every moment in at"""
        kind, fixed, a, b, sign = line; vol = area = 0
        if kind == "row":
            j, i = int(np.argmin(abs(s.lat - fixed))), np.where((s.lon >= a) & (s.lon <= b))[0]
            wide = R * np.cos(np.radians(s.lat[j])) * np.radians(360 / len(s.lon))
            blocks, speed = [dict(lat=j, lon=slice(int(p[0]), int(p[-1]) + 1)) for p in np.split(i, np.where(np.diff(i) > 1)[0] + 1)], "siv"
        else:
            i, j = int(np.argmin(abs(s.lon - fixed))), np.where((s.lat >= a) & (s.lat <= b))[0]
            wide, blocks, speed = R * np.radians(float(np.median(np.diff(s.lat)))), [dict(lon=i, lat=slice(int(j[0]), int(j[-1]) + 1))], "siu"
        for q in blocks:                                                 # the line over Greenwich comes in two blocks
            h, c, v = (s.read(k, at, **q) for k in ("sih", "sic", speed)); v = sign * v * 86.4 * wide      # km a day times km
            vol, area = vol + (h / 1000 * v).sum(-1), area + (c * v).sum(-1)
        return vol, area


def table():
    return pd.read_csv(CSV, parse_dates=["date"]).set_index("date") if CSV.exists() else pd.DataFrame()


def fill(minutes, most=None):
    """the missing days, the newest first; in blocks of 30 days"""
    m, done = Model(minutes), 0
    try:
        m.open(); hours = {h: i for i, h in enumerate(m.hour)}; first, last = m.hour[0] // 24 + 1, m.hour[-1] // 24 - (m.hour[-1] % 24 < 18)
        full = [d for d in range(first, last + 1) if all(d * 24 + h in hours for h in (0, 6, 12, 18))]
        day = lambda d: T0 + pd.Timedelta(days=int(d)); t = table(); newest = set(t.index[-3:]) if len(t) else set()
        for name, lines in GATES.items():
            col = f"{name}_km3"; have = set(t.index[t[col].notna()]) - newest if col in t else set()      # the last three days once more: the model's newest hours are still a forecast at first
            todo = [d for d in full if day(d) not in have][-(most or 10 ** 6):]
            while todo:
                block = [d for d in todo if d > todo[-1] - 30]; todo = todo[:-len(block)]; at = [hours[d * 24 + h] for d in block for h in (0, 6, 12, 18)]
                step = at[1] - at[0] if len(at) > 1 else 1; at = slice(at[0], at[-1] + 1, step) if len(set(np.diff(at))) == 1 else at      # a slice is much faster than a list
                try:
                    vol, area = (sum(q) for q in zip(*(m.flow(l, at) for l in lines)))
                except RuntimeError as e:
                    print(f"[export] {name}, {day(block[0]):%d %b %Y}: left for the next run ({e})", flush=True); m.open(); continue
                new = pd.DataFrame({col: vol.reshape(-1, 4).mean(1).round(4), f"{name}_km2": area.reshape(-1, 4).mean(1).round(1)}, index=[day(d) for d in block])
                t = new.combine_first(t).sort_index(); t.index.name = "date"; OUT.mkdir(exist_ok=True); t.to_csv(CSV, date_format="%Y-%m-%d"); done += len(block)
                print(f"[export] {name}: {day(block[0]):%d %b %Y} to {day(block[-1]):%d %b %Y}, mean {new[col].mean():.2f} km3 a day, {time.time() - START:.0f} s", flush=True)
        print("[export] complete")
    except Late:
        print("[export] out of time; the next run goes on")
    print(f"[export] {done} days of straits added")


NAMES = {"fram": "Fram Strait", "barents": "Svalbard to Franz Josef Land", "nares": "Nares Strait", "qei": "Queen Elizabeth Islands", "mclure": "M'Clure Strait", "bering": "Bering Strait", "davis": "Davis Strait"}
ARCTIC = ["fram", "barents", "nares", "qei", "mclure", "bering"]      # together: out of the Arctic Ocean. Davis Strait is not one of them: that is where the ice leaves Baffin Bay
INK, RED, BLUE, PALE = "#13293d", "#e10600", "#1f6f9c", "#eaf3f8"
year_of = lambda i: i.year + (i.month >= 10)                               # an ice year runs from 1 October to 30 September, as in the studies


def summary(t):
    """what the page shows"""
    v = t[[f"{k}_km3" for k in NAMES]].set_axis(list(NAMES), axis=1); a = t[[f"{k}_km2" for k in NAMES]].set_axis(list(NAMES), axis=1)
    v["all"], a["all"] = v[ARCTIC].sum(axis=1, min_count=len(ARCTIC)), a[ARCTIC].sum(axis=1, min_count=len(ARCTIC))
    last = v.dropna().index[-1]; v, a = v[:last], a[:last]; now, out = year_of(last), {"day": str(last.date()), "first": str(v.index[0].date()), "gates": {}}
    for k in v:
        y = v[k].groupby([year_of(i) for i in v.index]); q = {"day": round(float(v[k].iloc[-1]), 2), "week": round(float(v[k].iloc[-7:].mean()), 2), "years": []}
        for n, s in y:
            b = pd.Timestamp(n - 1, 10, 1); same = s[:b + (last - pd.Timestamp(now - 1, 10, 1))]; whole = len(s) >= 364; part = b in s.index
            if not part:                                                 # the model began on 10 August 2024: that year is not complete
                continue
            q["years"].append({"year": f"{n - 1}/{str(n)[2:]}", "same": round(float(same.sum())), "total": round(float(s.sum())) if whole else None,
                               "area_same": round(float(a[k][same.index].sum())), "area_total": round(float(a[k][s.index].sum())) if whole else None})
        m = v[k].groupby(v.index.to_period("M")).agg(["sum", "count"]); q["months"] = [[str(p), round(float(r["sum"]), 1), int(r["count"])] for p, r in m.iterrows() if r["count"] >= 25 or p == last.to_period("M")]
        top = v[k].idxmax(); q["most"] = [str(top.date()), round(float(v[k].max()), 1)]; out["gates"][k] = q
    (OUT / "export.json").write_text(json.dumps(out, indent=1))
    w = v.rolling(7, min_periods=5).mean().round(3); w.index.name = "date"; w.to_csv(OUT / "week.csv", date_format="%Y-%m-%d")      # for the chart in the page
    return v, out


def pictures(v, out):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.dates as mdates
    last, credit = v.index[-1], "Model: US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org. Worked out by ASIF Charts"
    now = year_of(last); colours = {now: RED, now - 1: "#1f6f9c", now - 2: "#7aa5bf", now - 3: "#b3a06a", now - 4: "#8a7ab0"}
    for k in [*NAMES, "all"]:
        s = v[k].dropna(); title = NAMES.get(k, "The whole Arctic Ocean"); fig, (x, z) = plt.subplots(2, 1, figsize=(11, 9.4), gridspec_kw={"height_ratios": [1, 1.15], "hspace": .33}); fig.patch.set_facecolor("white")
        r = s[last - pd.Timedelta(days=119):]
        x.bar(r.index, r, width=.92, color=np.where(r >= 0, BLUE, "#e39a5b")); x.plot(r.index, s.rolling(7).mean()[r.index], color=RED, lw=2.4, label="Mean of seven days"); x.axhline(0, color=INK, lw=1); x.legend(frameon=False, loc="upper left")
        x.set_title(f"Ice export, {title} | {last:%d %b %Y}: {s.iloc[-1]:.1f} km³ in a day", fontweight="bold", color=INK, fontsize=14, pad=12); x.set_ylabel("km³ a day" + (" (below 0: into the Arctic)" if r.min() < 0 else "")); x.set_xlim(r.index[0] - pd.Timedelta(days=1), last + pd.Timedelta(days=1)); x.xaxis.set_major_locator(mdates.MonthLocator()); x.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        for n in sorted(set(year_of(i) for i in s.index)):
            q = s[[year_of(i) == n for i in s.index]]
            if q.index[0].month != 10 or q.index[0].day != 1:
                continue
            c = q.cumsum(); p = pd.to_datetime([dt.datetime(2000 + (i.month < 10), i.month, min(i.day, 28) if i.month == 2 else i.day) for i in q.index]); z.plot(p, c, color=colours.get(n, "#999"), lw=3 if n == now else 2.2, label=f"{n - 1}/{str(n)[2:]}: {c.iloc[-1]:,.0f} km³" + (" so far" if n == now else ""))
        z.axhline(0, color=INK, lw=.8); z.set_title("Added up since 1 October", fontweight="bold", color=INK, fontsize=13, pad=10); z.set_ylabel("km³"); z.set_xlim(dt.datetime(2000, 10, 1), dt.datetime(2001, 9, 30)); z.xaxis.set_major_locator(mdates.MonthLocator()); z.xaxis.set_major_formatter(mdates.DateFormatter("%b")); z.legend(frameon=False, loc="upper left")
        for q in (x, z):
            q.set_facecolor(PALE); q.grid(True, ls="--", color="#9fb7c6", alpha=.6); q.tick_params(colors=INK); [e.set_color("#9fb7c6") for e in q.spines.values()]
        fig.text(.99, .012, credit, ha="right", fontsize=9, style="italic", color=INK); fig.savefig(OUT / f"{title}.png", dpi=150, bbox_inches="tight", facecolor="white"); plt.close(fig)
    chart_map(v, out, credit)


SPOT = {"fram": (79.0, -4, 1, 10, 0), "barents": (80.2, 38, 2, 22, 0), "nares": (80.5, -67.5, -1, -14, 6), "qei": (78.6, -105, -1, -20, 6), "mclure": (75.3, -122, -1, -20, -4), "bering": (66.0, -168.6, -1, -12, 8), "davis": (66.7, -57.5, 1, 14, -4)}


def chart_map(v, out, credit):
    """the straits on the map, with an arrow for each: as wide as the ice that went through in the last week"""
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrow, Polygon
    P = lambda la, lo: ((90 - np.asarray(la, float)) * np.sin(np.radians(np.asarray(lo, float) + 45)), -(90 - np.asarray(la, float)) * np.cos(np.radians(np.asarray(lo, float) + 45)))
    fig = plt.figure(figsize=(10, 10.6)); x = fig.add_axes([.02, .05, .96, .88]); x.set_facecolor("#cfe3ee")
    for ring in land():
        x.add_patch(Polygon(np.c_[P(ring[:, 1], ring[:, 0])], closed=True, fc="#ece7da", ec="#8d8a7c", lw=.6))
    for la in (70, 80):
        x.plot(*P(np.full(361, la), np.arange(361)), color="#7d9bb0", lw=.7, ls=":")
    aim = {"fram": (70, -14), "barents": (74, 38), "nares": (77.6, -72.5), "qei": (76.6, -103), "mclure": (74.4, -108), "bering": (61.5, -173), "davis": (61.5, -57)}
    top = max(abs(out["gates"][k]["week"]) for k in SPOT)
    for k, (la, lo, *_) in SPOT.items():
        w = out["gates"][k]["week"]; a, b = np.array(P(la, lo)), np.array(P(*aim[k]))
        if w < 0: a, b = b, a
        d = b - a; d = d / np.hypot(*d); size = .5 + 2.6 * (abs(w) / top) ** .6; length = 2.6 + 4.2 * (abs(w) / top) ** .5; colour = RED if w > .05 else BLUE if w < -.05 else "#7d8b96"
        x.add_patch(FancyArrow(*a, *(d * length), width=size * .45, head_width=size, head_length=size * .8, length_includes_head=True, fc=colour, ec="white", lw=1.2, zorder=5))
    for k, (dx, dy, ha) in {"fram": (3.2, 1.2, "left"), "barents": (.4, 2.0, "left"), "nares": (-3.4, -3.6, "right"), "qei": (-5.2, -1.2, "right"), "mclure": (-4.8, 1.8, "right"), "bering": (3.0, 1.2, "left"), "davis": (-3.2, -1.8, "right")}.items():
        a = np.array(P(*SPOT[k][:2])); w = out["gates"][k]["week"]
        x.annotate(f"{NAMES[k]}\n{abs(w):.1f} km³ a day{' in' if w < -.05 else ''}", a, a + (dx, dy), ha=ha, va="center", fontsize=11.5, fontweight="bold", color=INK, bbox=dict(boxstyle="round,pad=.35", fc="white", ec="#9fb7c6", alpha=.94), zorder=6)
    x.set_xlim(-26, 24); x.set_ylim(-27, 25); x.set_xticks([]); x.set_yticks([]); x.set_aspect("equal")
    fig.text(.5, .955, f"Where the ice leaves the Arctic | the week to {pd.Timestamp(out['day']):%d %b %Y}", ha="center", fontsize=15, fontweight="bold", color=INK)
    fig.text(.02, .022, "Wider arrow: more ice. Red: out of the Arctic. Blue: into it.", fontsize=10, color=INK); fig.text(.98, .022, credit, ha="right", fontsize=8.5, style="italic", color=INK)
    fig.savefig(OUT / "Map.png", dpi=150, facecolor="white"); plt.close(fig)


def land():
    """the coasts (data/polar-land.json: Natural Earth in a polar map, r = tan((90 - latitude) / 2), 100 at the edge, 45 degrees west to the bottom), back to longitude and latitude"""
    import re
    d = json.loads((Path(__file__).resolve().parent.parent / "data" / "polar-land.json").read_text())["Arctic"]; k = np.tan(np.radians(90 - d["edge"]) / 2) / 100
    for part in d["path"].split("M")[1:]:
        q = np.array([[float(n) for n in xy.split()] for xy in re.sub("Z", "", part).split("L")]); yield np.c_[np.degrees(np.arctan2(q[:, 0], q[:, 1])) - 45, 90 - 2 * np.degrees(np.arctan(np.hypot(q[:, 0], q[:, 1]) * k))]


if __name__ == "__main__":
    if "--history" in sys.argv:
        fill(float(sys.argv[sys.argv.index("--history") + 1]))
    elif "--draw" not in sys.argv:
        fill(8, 12)
    t = table()
    if len(t) and all(f"{k}_km3" in t and t[f"{k}_km3"].notna().sum() > 60 for k in NAMES):
        pictures(*summary(t))
