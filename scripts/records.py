#!/usr/bin/env python3
"""
Lows and highs tracker (asked for on the forum, December 2026; gerontocrat used to keep these counts by hand).

For sea ice extent and area in the Arctic, the Antarctic and the two together, from JAXA, NSIDC and OSI SAF:
- how many days of this year were the lowest (or highest) for the date since measurements began,
- the same count for every earlier year, for the whole year and up to today's date,
- which year holds the lowest for each date now,
- the same for the monthly means.

Reads the CSVs the season scripts save (Arctic) and downloads the Antarctic series itself.
Writes charts/records/records.json and the pictures next to it. Run from inside charts/.
"""
import datetime as dt
import io
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import global_ice
import more_ice

OUT = "records"
NAVY, BG, RED = "#13293d", "#eaf3f8", "#e10600"
FIRST = 1979                      # first whole year of the satellite series
SHOW_FROM = 1990                  # the counts per year are shown from here: in the first years almost every day was 'the lowest so far'
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
JAXA_S = "https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/seasonal_s.csv"
NSIDC_S_AREA = "https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/S_Sea_Ice_Index_Regional_Daily_Data_G02135_v4.0.xlsx"


# ---------------------------------------------------------------- data
def saved(name, col):
    d = pd.read_csv(name, parse_dates=["date"])
    return pd.Series(d[col].values, index=d["date"]).dropna()


def jaxa_south():
    """JAXA's Antarctic extent: one row per calendar day, one column per year (the same layout as the Arctic file)."""
    raw = pd.read_csv(io.StringIO(more_ice.fetch(JAXA_S)))
    rows = {}
    for _, r in raw.iterrows():
        try:
            m, d = int(r.iloc[0]), int(r.iloc[1])
        except (ValueError, TypeError):
            continue
        for col in raw.columns[2:]:
            try:
                y, v = int(col), float(r[col])
            except (ValueError, TypeError):
                continue
            if not np.isfinite(v) or v < 0:
                continue
            try:
                rows[pd.Timestamp(y, m, d)] = v * (1e6 if v < 50 else 1e4 if v < 50000 else 1)
            except ValueError:
                continue
    return pd.Series(rows).sort_index()


def nsidc_south_area():
    """NSIDC's Antarctic area: the sum of the regions in the daily regional workbook, as the season script does for the Arctic."""
    import urllib.request
    req = urllib.request.Request(NSIDC_S_AREA, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
    with urllib.request.urlopen(req, timeout=300) as r:
        book = pd.read_excel(io.BytesIO(r.read()), sheet_name=None, engine="openpyxl")
    names = {m.lower(): i + 1 for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                                     "September", "October", "November", "December"])}
    parts = []
    for sheet, df in book.items():
        if not sheet.endswith("-Area-km^2"):
            continue
        df = df.copy()
        df["month"] = df["month"].ffill()
        long = df.melt(id_vars=["month", "day"], var_name="year", value_name="v")
        long["year"] = pd.to_numeric(long["year"], errors="coerce")
        long["v"] = pd.to_numeric(long["v"], errors="coerce")
        parts.append(long.dropna(subset=["year", "v", "day"]))
    if not parts:
        raise RuntimeError("no area sheets in the workbook")
    tot = pd.concat(parts)
    n_regions = tot.groupby(["year", "month", "day"])["v"].count()
    tot = tot.groupby(["year", "month", "day"])["v"].sum()[n_regions == n_regions.max()].reset_index()
    rows = {}
    for y, m, d, v in tot.itertuples(index=False):
        mm = names.get(str(m).strip().lower())
        try:
            rows[pd.Timestamp(int(y), mm, int(d))] = float(v)
        except (ValueError, TypeError):
            continue
    s = pd.Series(rows).sort_index()
    return s[s > 0]


def daily(s):
    """One value a day; the early years have one every other day, those gaps are filled in. Longer gaps stay empty."""
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s = s.resample("D").mean().interpolate(limit=2, limit_area="inside")
    return s[s.index.year >= FIRST]


ORDER = ["JAXA extent", "NSIDC extent", "OSI SAF extent", "NSIDC area", "OSI SAF area"]


COLUMN = {"JAXA extent": "jaxa_extent_km2", "NSIDC extent": "nsidc_extent_km2", "OSI SAF extent": "osisaf_extent_km2",
          "NSIDC area": "nsidc_area_5day_average_km2", "OSI SAF area": "osisaf_area_km2"}


def save_series(raw):
    """One file per region with all sources side by side, in km². Only when every source answered, so a column never goes missing."""
    for region, series in raw.items():
        if len(series) < len(ORDER):
            print(f"[records] {region}: not every source answered, the download file stays as it was")
            continue
        df = pd.DataFrame({COLUMN[k]: series[k].round() for k in ORDER}).dropna(how="all").astype("Int64")
        df.index.name = "date"
        os.makedirs(OUT, exist_ok=True)
        df.to_csv(os.path.join(OUT, f"{region}_daily.csv"), date_format="%Y-%m-%d")


def load():
    out = {"arctic": {}, "antarctic": {}, "global": {}}
    offline = os.environ.get("RECORDS_OFFLINE")
    raw = {"arctic": {}, "antarctic": {}, "global": {}}      # as the institutes give them, for the downloads

    def add(region, key, getter):
        try:
            given = getter()
            s = daily(given)
            if len(s.dropna()) < 3650:
                raise RuntimeError("fewer than ten years of data")
            out[region][key] = s
            raw[region][key] = given[~given.index.duplicated(keep="last")].sort_index()
            print(f"[records] {region} {key}: {s.dropna().index[0].date()} to {s.dropna().index[-1].date()}")
        except Exception as e:
            print(f"[records] {region} {key} left out: {e}")

    add("arctic", "JAXA extent", lambda: saved("JAXA_Extent.csv", "extent"))
    add("arctic", "NSIDC extent", lambda: saved("NSIDC_Extent.csv", "extent"))
    add("arctic", "OSI SAF extent", lambda: saved("OSI_SAF_Extent.csv", "extent"))
    add("arctic", "NSIDC area", lambda: saved("NSIDC_Area.csv", "area"))
    add("arctic", "OSI SAF area", lambda: saved("OSI_SAF_Area.csv", "area"))
    if offline:
        return out
    add("antarctic", "JAXA extent", jaxa_south)
    add("antarctic", "NSIDC extent", lambda: more_ice.nsidc("south") * 1e6)
    add("antarctic", "OSI SAF extent", lambda: global_ice.osi("sh", "extent") * 1e6)
    add("antarctic", "NSIDC area", nsidc_south_area)
    add("antarctic", "OSI SAF area", lambda: global_ice.osi("sh", "area") * 1e6)
    for key in ORDER:
        if key in out["arctic"] and key in out["antarctic"]:
            g = (out["arctic"][key] + out["antarctic"][key]).dropna()
            out["global"][key] = g.resample("D").mean()
            raw["global"][key] = (raw["arctic"][key] + raw["antarctic"][key]).dropna()
    try:
        save_series(raw)
    except Exception as e:
        print(f"[records] files for the downloads not written: {e}")
    return out


# ---------------------------------------------------------------- counting
def table(s):
    """Rows: day of the year (1-365, 29 February left out). Columns: years."""
    s = s.dropna()
    s = s[~((s.index.month == 2) & (s.index.day == 29))]
    doy = s.index.dayofyear - ((s.index.is_leap_year) & (s.index.month > 2)).astype(int)
    return pd.DataFrame({"y": s.index.year, "d": doy, "v": s.values}).pivot(index="d", columns="y", values="v").reindex(range(1, 366))


def at_the_time(t, low=True, need=5):
    """True where a day was lower (higher) than the same date in every earlier year: a new low (high) when it happened."""
    vals = t.values
    out = np.zeros(vals.shape, bool)
    for j in range(vals.shape[1]):
        before = vals[:, :j]
        enough = np.sum(np.isfinite(before), axis=1) >= need
        with np.errstate(all="ignore"):
            edge = np.nanmin(before, axis=1) if low and j else np.nanmax(before, axis=1) if j else np.full(len(vals), np.nan)
        cur = vals[:, j]
        out[:, j] = enough & np.isfinite(cur) & ((cur < edge) if low else (cur > edge))
    return pd.DataFrame(out, index=t.index, columns=t.columns)


def longest_run(flags):
    best = run = 0
    end = None
    for i, f in enumerate(flags):
        run = run + 1 if f else 0
        if run > best:
            best, end = run, i
    return best, end


def day_label(year, d):
    return (dt.date(2023, 1, 1) + dt.timedelta(days=int(d) - 1)).replace(year=int(year)).strftime("%-d %b")


def analyse(s, year):
    t = table(s)
    if year not in t.columns:
        return None
    cur = t[year]
    days = cur.dropna().index
    last_d = int(days.max())
    # this year's place among all years, day by day (1 = lowest)
    rank_low = t.rank(axis=1, method="min")[year]
    rank_high = t.rank(axis=1, method="min", ascending=False)[year]
    n_years = t.notna().sum(axis=1)
    lows, highs = at_the_time(t, True), at_the_time(t, False)
    upto = t.index <= last_d
    per_year, month_of = [], (pd.Timestamp("2023-01-01") + pd.to_timedelta(t.index - 1, unit="D")).month
    for y in t.columns:
        if y < SHOW_FROM:
            continue
        per_year.append({"year": int(y), "low_ytd": int(lows.loc[upto, y].sum()), "low": int(lows[y].sum()),
                         "high_ytd": int(highs.loc[upto, y].sum()), "high": int(highs[y].sum()),
                         "low_m": [int(lows[y].values[month_of == m].sum()) for m in range(1, 13)], "high_m": [int(highs[y].values[month_of == m].sum()) for m in range(1, 13)]})
    # who holds each date now
    hold_low = t.idxmin(axis=1).dropna().astype(int).value_counts()
    hold_high = t.idxmax(axis=1).dropna().astype(int).value_counts()
    run, end = longest_run([bool(x) for x in (rank_low.reindex(range(1, last_d + 1)) == 1)])
    low_days = [int(d) for d in days if rank_low[d] == 1]
    high_days = [int(d) for d in days if rank_high[d] == 1]
    info = {
        "last_date": s.dropna().index[-1].strftime("%Y-%m-%d"), "last_value": round(float(s.dropna().iloc[-1]) / 1e6, 3),
        "last_rank": int(rank_low[last_d]), "years": int(n_years[last_d]), "first_year": int(t.columns.min()),
        "days": int(len(days)),
        "low": [int((rank_low[days] == k).sum()) for k in (1, 2, 3)],
        "high": [int((rank_high[days] == k).sum()) for k in (1, 2, 3)],
        "last_low": day_label(year, low_days[-1]) if low_days else None,
        "last_high": day_label(year, high_days[-1]) if high_days else None,
        "run": int(run), "run_from": day_label(year, end - run + 2) if run else None, "run_to": day_label(year, end + 1) if run else None,
        "per_year": per_year,
        "hold_low": [[int(y), int(n)] for y, n in hold_low.items()][:8],
        "hold_high": [[int(y), int(n)] for y, n in hold_high.items()][:8],
    }
    # months
    sd = s.dropna()
    sd = sd[~((sd.index.month == 2) & (sd.index.day == 29))]
    last = sd.index[-1]
    months, by_year = [], {}
    for m in range(1, 13):
        part = sd[sd.index.month == m]
        running = m == last.month and (last + pd.Timedelta(days=1)).month == m
        if m > last.month:
            continue
        if running:
            part = part[part.index.day <= last.day]          # the month so far, against the same days of earlier years
        need = last.day if running else 25
        g = part.groupby(part.index.year)
        mean = g.mean()[g.count() >= min(need, 25) if not running else g.count() >= need]
        if year not in mean.index or len(mean) < 10:
            continue
        r_low = int(mean.rank(method="min")[year])
        others = mean.drop(year)
        months.append({"month": MONTHS[m - 1], "so_far": bool(running), "days": int(last.day) if running else None,
                       "mean": round(float(mean[year]) / 1e6, 3), "rank": r_low, "of": int(len(mean)),
                       "low_year": int(others.idxmin()), "low": round(float(others.min()) / 1e6, 3),
                       "high_year": int(others.idxmax()), "high": round(float(others.max()) / 1e6, 3),
                       "all": [[int(y), round(float(v) / 1e6, 2)] for y, v in mean.items()]})
    # new monthly lows per year, whole months only
    full = sd.groupby([sd.index.year, sd.index.month]).agg(["mean", "count"])
    full = full[full["count"] >= 25]["mean"].unstack()
    whole_months = [m for m in range(1, 13) if m < last.month or (m == last.month and (last + pd.Timedelta(days=1)).month != m)]
    mlow = []
    for y in full.index:
        if y < SHOW_FROM:
            continue
        before = full[full.index < y]
        n_ytd = n_all = 0
        for m in full.columns:
            v = full.loc[y, m]
            if np.isfinite(v) and before[m].notna().sum() >= 5 and v < before[m].min():
                n_all += 1
                n_ytd += m in whole_months
        if n_all:
            mlow.append([int(y), int(n_ytd), int(n_all)])
    info["months"] = months
    info["monthly_lows"] = mlow
    info["whole_months"] = len(whole_months)
    return info, rank_low, rank_high, n_years


# ---------------------------------------------------------------- pictures
def style(ax):
    ax.set_facecolor(BG)
    ax.grid(True, linestyle="--", alpha=0.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def bars(info, title, name, year, date_text):
    rows = info["per_year"]
    yrs = [r["year"] for r in rows]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    style(ax)
    ax.bar(yrs, [r["low"] for r in rows], color="#f3b3ae", width=0.8, label="Lowest for the date: whole year")
    ax.bar(yrs, [r["low_ytd"] for r in rows], color=["#b3261e" if y != year else RED for y in yrs], width=0.8, label=f"… up to {date_text}")
    ax.bar(yrs, [-r["high"] for r in rows], color="#b9d3ea", width=0.8, label="Highest for the date: whole year")
    ax.bar(yrs, [-r["high_ytd"] for r in rows], color="#2f6fa8", width=0.8, label=f"… up to {date_text}")
    ax.axhline(0, color=NAVY, lw=0.8)
    top = max([r["low"] for r in rows] + [10])
    bottom = max([r["high"] for r in rows] + [top * 0.14])
    ax.set_ylim(-bottom * 1.12, top * 1.22)
    ax.set_yticks([t for t in ax.get_yticks() if -bottom * 1.12 <= t <= top * 1.22])
    ax.set_yticklabels([f"{abs(int(t))}" for t in ax.get_yticks()])
    ax.set_ylabel("Days")
    ax.set_xlim(SHOW_FROM - 0.7, year + 0.9)
    cur = rows[-1]
    ax.annotate(f"{cur['low_ytd']}", (year, cur["low_ytd"]), xytext=(0, 4), textcoords="offset points", ha="center", color=RED, fontweight="bold", fontsize=9)
    if cur["high_ytd"]:
        ax.annotate(f"{cur['high_ytd']}", (year, -cur["high_ytd"]), xytext=(0, -11), textcoords="offset points", ha="center", color="#2f6fa8", fontweight="bold", fontsize=9)
    ax.set_title(title, fontweight="bold", color=NAVY, fontsize=13, loc="left")
    ax.legend(loc="upper left", ncol=2, fontsize=8.5, frameon=True, framealpha=0.9)
    fig.text(0.99, 0.01, f"A day counts when it was lower (higher) than the same date in every earlier year since {info['first_year']}. Data: {name.rsplit(' ', 1)[0]}{' (5-day trailing average)' if name == 'NSIDC area' else ''}. ASIF Charts",
             ha="right", va="bottom", fontsize=7.5, style="italic", color="#4a5b6a")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    return fig


STRIP_COLOURS = ["#7f0d0b", "#d7261c", "#f58a4b", "#f7c98b", "#e3e8ec", "#b9d3ea", "#6fa3d2", "#2f6fa8", "#123c69"]
STRIP_LABELS = ["Lowest", "2nd lowest", "3rd lowest", "4th or 5th lowest", "In between", "4th or 5th highest", "3rd highest", "2nd highest", "Highest"]


def strip(ranks, region, year, date_text):
    """One row per series, one cell per day of the year: this year's place among all years."""
    keys = list(ranks)
    grid = np.full((len(keys), 365), np.nan)
    for i, k in enumerate(keys):
        low, high, n = ranks[k]
        for d in range(1, 366):
            lo, hi = low.get(d, np.nan), high.get(d, np.nan)
            if not np.isfinite(lo):
                continue
            grid[i, d - 1] = 0 if lo == 1 else 1 if lo == 2 else 2 if lo == 3 else 3 if lo <= 5 else 8 if hi == 1 else 7 if hi == 2 else 6 if hi == 3 else 5 if hi <= 5 else 4
    height = 1.35 + 0.62 * len(keys)
    fig = plt.figure(figsize=(11, height))
    ax = fig.add_axes([0.115, 0.78 / height, 0.87, 0.62 * len(keys) / height])
    ax.set_facecolor("white")
    ax.imshow(np.ma.masked_invalid(grid), aspect="auto", cmap=ListedColormap(STRIP_COLOURS), vmin=-0.5, vmax=8.5,
              extent=(0.5, 365.5, len(keys) - 0.5, -0.5), interpolation="nearest")
    starts = [dt.date(2023, m, 1).timetuple().tm_yday for m in range(1, 13)]
    for x in starts[1:]:
        ax.axvline(x - 0.5, color="white", lw=1.2)
    for y in range(1, len(keys)):
        ax.axhline(y - 0.5, color="white", lw=3)
    ax.set_xticks([s + 14 for s in starts])
    ax.set_xticklabels(MONTHS)
    ax.tick_params(length=0)
    ax.set_yticks(range(len(keys)))
    ax.set_yticklabels(keys)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title(f"{region} sea ice in {year}, day by day: its place among all years since {FIRST} (to {date_text})",
                 fontweight="bold", color=NAVY, fontsize=12, loc="left")
    fig.legend(handles=[Patch(color=c, label=l) for c, l in zip(STRIP_COLOURS, STRIP_LABELS)], loc="lower left",
               bbox_to_anchor=(0.01, 0.16 / height), ncol=9, fontsize=7.5, frameon=False, handlelength=1.2, columnspacing=1.0)
    fig.text(0.99, 0.03 / height, "Data: JAXA, NSIDC, EUMETSAT OSI SAF. NSIDC area: 5-day trailing average. ASIF Charts", ha="right", va="bottom", fontsize=7.5, style="italic", color="#4a5b6a")
    return fig


def main():
    os.makedirs(OUT, exist_ok=True)
    data = load()
    year = max(s.dropna().index[-1].year for r in data.values() for s in r.values())
    names = {"arctic": "Arctic", "antarctic": "Antarctic", "global": "Global"}
    result = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "year": int(year), "show_from": SHOW_FROM, "regions": []}
    for region, series in data.items():
        if not series:
            continue
        block = {"key": region, "name": names[region], "series": []}
        ranks = {}
        last_dates = []
        for key in [k for k in ORDER if k in series]:
            s = series[key]
            try:
                res = analyse(s, year)
                if res is None:
                    continue
                info, low, high, n = res
                source, metric = key.rsplit(" ", 1)
                date_text = pd.Timestamp(info["last_date"]).strftime("%-d %B")
                info.update({"key": key, "source": source, "metric": metric, "chart": f"{names[region]} {key} days.png"})
                fig = bars(info, f"{names[region]} sea ice {metric}, {source}: days that were the lowest or highest for the date", key, year, date_text)
                fig.savefig(os.path.join(OUT, info["chart"]), dpi=150, facecolor="white")
                plt.close(fig)
                if pd.Timestamp(info["last_date"]).dayofyear < 32 and (old := analyse(s[: f"{year - 1}-12-31"], year - 1)):
                    low, high, n = old[1:]               # in January the strip still shows the whole year before
                ranks[key] = (low.to_dict(), high.to_dict(), n)
                last_dates.append(info["last_date"])
                block["series"].append(info)
                print(f"[records] {region} {key}: {info['low'][0]} days lowest, {info['high'][0]} highest of {info['days']} in {year}; last value {info['last_value']} is {info['last_rank']} lowest of {info['years']}")
            except Exception as e:
                print(f"[records] {region} {key} failed: {e!r}")
        if not block["series"]:
            continue
        try:
            block["strip"] = f"{names[region]} this year.png"
            early = pd.Timestamp(max(last_dates)).dayofyear < 32; block["strip_year"] = int(year - early)
            fig = strip(ranks, names[region], year - early, "31 December" if early else pd.Timestamp(max(last_dates)).strftime("%-d %B"))
            fig.savefig(os.path.join(OUT, block["strip"]), dpi=150, facecolor="white")
            plt.close(fig)
        except Exception as e:
            print(f"[records] strip for {region} failed: {e!r}")
            block.pop("strip", None)
        result["regions"].append(block)
    if not result["regions"]:
        print("[records] nothing could be made; keeping the previous output")
        return
    with open(os.path.join(OUT, "records.json"), "w") as f:
        json.dump(result, f, separators=(",", ":"))
    print("[records] done")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[records] failed, keeping the previous output: {e!r}")
