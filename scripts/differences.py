"""Why the numbers differ (differences.html): the institutes' Arctic series laid beside each other.

Reads only the CSV files that other scripts save. Run from inside charts/, after more_ice.py and the season scripts. Writes:
  differences/By season.png       each source minus NSIDC, day by day: mean and spread of 2016-2025, and this year
  differences/September.png       the mean extent of every September, per source
  differences/differences.json    the tables on the page: the newest common day, the months, September
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path("differences")
INK, BG, GRID, RED = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600"
FIRST, LAST = 2016, 2025                                       # the ten years that everything is compared over
EXTENT = {"NSIDC": ("NSIDC_Extent.csv", "extent"), "JAXA": ("JAXA_Extent.csv", "extent"), "OSI SAF": ("OSI_SAF_Extent.csv", "extent"),
          "Bremen": ("more/bremen_extent.csv", "km2"), "MASIE": ("more/masie.csv", "km2")}
AREA = {"NSIDC": ("NSIDC_Area.csv", "area"), "OSI SAF": ("OSI_SAF_Area.csv", "area"), "Bremen": ("more/bremen_area.csv", "km2")}
CREDIT = "Data: NSIDC Sea Ice Index v4 and MASIE-NH, JAXA/ADS-NIPR VISHOP, EUMETSAT OSI SAF Sea Ice Index v3, University of Bremen. Chart: ASIF Charts"


def table(files):
    got = {}
    for name, (path, col) in files.items():
        t = pd.read_csv(path)
        s = pd.Series(t[col].values / 1e6, index=pd.to_datetime(t["date"]))
        got[name] = s[~s.index.duplicated()]
    return pd.DataFrame(got).sort_index()


def months(d):
    return {c: [None if pd.isna(v) else round(float(v), 2) for v in d[c].groupby(d.index.month).mean().reindex(range(1, 13))] for c in d}


def by_season(ext):
    diff = ext.sub(ext["NSIDC"], axis=0).drop(columns="NSIDC")
    this = int(ext["NSIDC"].last_valid_index().year)
    past = diff.loc[str(FIRST):str(LAST)]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.6), sharex=True, sharey=True)
    for ax, name in zip(axes.flat, ["OSI SAF", "MASIE", "JAXA", "Bremen"]):
        s = past[name].dropna()
        s = s[~((s.index.month == 2) & (s.index.day == 29))]
        x = pd.to_datetime("2001-" + s.index.strftime("%m-%d"))
        g = s.groupby(x)
        smooth = lambda v: pd.concat([v.iloc[-7:], v, v.iloc[:7]]).rolling(15, center=True).mean().iloc[7:-7]     # the year is a circle
        mean, low, high = smooth(g.mean()), smooth(g.quantile(.1)), smooth(g.quantile(.9))
        ax.set_facecolor(BG); ax.grid(True, ls="--", color=GRID, alpha=.6)
        ax.axhline(0, color=INK, lw=1.4)
        ax.fill_between(mean.index, low, high, color="#9cc4d8", alpha=.75, lw=0, label=f"8 of 10 days, {FIRST}-{LAST}")
        ax.plot(mean.index, mean, color=INK, lw=2.4, label=f"Mean {FIRST}-{LAST}")
        n = diff[name].loc[str(this)].rolling(7, center=True, min_periods=4).mean().dropna()
        n = n[~((n.index.month == 2) & (n.index.day == 29))]
        ax.plot(pd.to_datetime("2001-" + n.index.strftime("%m-%d")), n, color=RED, lw=1.8, ls=(0, (5, 1.5)), label=f"{this} (7-day mean)")
        ax.set_title(f"{name} minus NSIDC", loc="left", fontsize=13, color=INK)
        ax.tick_params(labelsize=11)
        ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.set_xlim(pd.Timestamp("2001-01-01"), pd.Timestamp("2001-12-31"))
    for ax in axes[:, 0]:
        ax.set_ylabel("million km²", fontsize=12)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncols=3, frameon=False, fontsize=12, bbox_to_anchor=(.5, .025))
    last = diff.dropna(how="all").index.max()
    fig.suptitle(f"Arctic sea ice extent: how far each source is from NSIDC (to {last.day} {last:%B %Y})", fontsize=16, fontweight="bold", color=INK, y=.985)
    fig.text(.5, .008, CREDIT, ha="center", fontsize=8.5, style="italic", color="#555")
    fig.tight_layout(rect=(0, .065, 1, .985))
    fig.savefig(OUT / "By season.png", dpi=150, facecolor="white"); plt.close(fig)
    return this


def september(ext):
    s = ext[ext.index.month == 9]
    count = s.groupby(s.index.year).count(); mean = s.groupby(s.index.year).mean().where(count >= 12)      # until 1987 only every other day was measured
    mean = mean.loc[1979:]
    look = {"OSI SAF": ("#0b6e4f", "-", "o"), "MASIE": ("#7a4fb0", ":", "D"), "NSIDC": (INK, "-", "s"), "JAXA": ("#c46a00", "--", "^"), "Bremen": ("#1f7fc0", "-.", "v")}
    fig, ax = plt.subplots(figsize=(12, 7.2))
    ax.set_facecolor(BG); ax.grid(True, ls="--", color=GRID, alpha=.6)
    for name, (colour, ls, mark) in look.items():
        v = mean[name].dropna()
        ax.plot(v.index, v, color=colour, ls=ls, lw=2, marker=mark, ms=4.5, label=name)
    ax.set_title(f"Mean Arctic sea ice extent in September, 1979-{int(mean.dropna(how='all').index.max())}", fontsize=16, fontweight="bold", color=INK)
    ax.set_ylabel("million km²", fontsize=12); ax.tick_params(labelsize=11); ax.margins(x=.02)
    ax.legend(frameon=False, fontsize=12, loc="lower left")
    fig.text(.5, .01, CREDIT, ha="center", fontsize=8.5, style="italic", color="#555")
    fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(OUT / "September.png", dpi=150, facecolor="white"); plt.close(fig)
    rows = []
    for name in ["NSIDC", "JAXA", "OSI SAF", "Bremen"]:
        v = mean[name].dropna(); slope = np.polyfit(v.index, v, 1)[0]
        rows.append({"name": name, "from": int(v.index.min()), "to": int(v.index.max()), "mean": round(float(v.loc[FIRST:LAST].mean()), 2),
                     "trend": round(float(slope * 10), 2), "lowest": [int(y) for y in v.nsmallest(3).index],
                     "years": [[int(y), round(float(q), 2)] for y, q in v.items()]})
    return rows


def by_year(minus):
    """What opens behind a row of the two tables: the mean distance in March and in September, for every year."""
    out = {}
    for name in minus:
        s = minus[name].dropna(); out[name] = {}
        for word, m in (("march", 3), ("september", 9)):
            g = s[s.index.month == m]; g = g.groupby(g.index.year).agg(["mean", "count"])
            out[name][word] = [[int(y), round(float(r["mean"]), 2)] for y, r in g.iterrows() if r["count"] >= 12 and y >= 1979]
    return out


def pairs(ext, day):
    """What opens behind a source in the table: every other source minus this one, today, usually around this date, and per month."""
    r = lambda v: None if pd.isna(v) else round(float(v), 2)
    doy = lambda d: pd.Timestamp(2001, d.month, 28 if d.month == 2 and d.day == 29 else d.day)
    near = np.array([(((doy(d) - doy(day)).days + 182) % 365 - 182) in range(-10, 11) for d in ext.index])
    out = {}
    for a in ext:
        out[a] = {}
        for b in ext:
            if a == b:
                continue
            gap = ext[b] - ext[a]; model = "HYCOM" in (a, b)
            use = (ext.index < day - pd.Timedelta(days=60)) if model else (ext.index.year >= FIRST) & (ext.index.year <= LAST)      # the model starts in August 2024: everything there is
            past = gap[use].dropna(); around = gap[use & near].dropna()
            out[a][b] = {"today": r(gap.get(day)), "months": [r(v) for v in past.groupby(past.index.month).mean().reindex(range(1, 13))],
                         "usual": [r(around.quantile(.1)), r(around.mean()), r(around.quantile(.9))] if len(around) >= 15 else None}
    return out


def main():
    OUT.mkdir(exist_ok=True)
    ext, area = table(EXTENT), table(AREA)
    this = by_season(ext); sept = september(ext)
    day = ext.dropna().index.max(); now = ext.loc[day]
    span = slice(str(FIRST), str(LAST)); minus = lambda t: t.sub(t["NSIDC"], axis=0).loc[span]
    whole = ext.loc[span].dropna()
    spread = (whole.max(axis=1) - whole.min(axis=1)).to_frame("spread")
    data = {"day": str(day.date()), "years": [FIRST, LAST], "now": {k: round(float(v), 3) for k, v in now.items()},
            "extent": months(minus(ext)), "area": months(minus(area)), "spread": months(spread)["spread"], "september": sept, "year": this}
    gap = lambda t: t.sub(t["NSIDC"], axis=0).drop(columns="NSIDC")
    full = ext.dropna()
    data["extent_years"] = by_year(gap(ext).assign(spread=full.max(axis=1) - full.min(axis=1))); data["area_years"] = by_year(gap(area))
    try:
        h = pd.read_csv("volume/hycom_volume_all.csv", parse_dates=["date"]).set_index("date")
        if day in h.index:
            data["now"]["HYCOM"] = round(float(h.loc[day, "extent"]), 3)
            ext = ext.assign(HYCOM=h["extent"])
        v = pd.read_csv("thickness/volume.csv", parse_dates=["date"]).set_index("date")["volume"]
        both = pd.DataFrame({"satellite": v, "hycom": h["volume"]}).dropna()
        m = both.groupby(both.index.to_period("M")).agg(["mean", "count"])
        data["volume"] = [{"month": str(p), "satellite": round(float(r[("satellite", "mean")]), 1), "hycom": round(float(r[("hycom", "mean")]), 1), "days": int(r[("hycom", "count")]),
                           "list": [[str(d.date()), round(float(q["satellite"]), 1), round(float(q["hycom"]), 1)] for d, q in both[both.index.to_period("M") == p].iterrows()]}
                          for p, r in m.iterrows() if r[("hycom", "count")] >= 3]
    except Exception as e:
        print(f"[differences] the model: {e}")
    data["pairs"] = pairs(ext, day)
    (OUT / "differences.json").write_text(json.dumps(data, indent=1))
    print("[differences] done", data["day"])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[differences] failed, the last charts stay: {e}")
