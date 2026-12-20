"""Our own sea ice maps from gridded data (no login needed).

  NSIDC Sea Ice Index daily concentration (25 km GeoTIFF):
    maps/NSIDC concentration.png     today
    maps/NSIDC change 7 days.png     where ice grew and retreated in the last 7 days
    maps/NSIDC vs last year.png      today compared with the same date last year
  EUMETSAT OSI SAF daily ice type (10 km netCDF), the near-real-time stand-in for ice age:
    maps/OSI SAF ice type.png        first-year and multi-year ice today
    maps/OSI SAF multi-year ice.png  multi-year ice area on this date, every year since 2005
Run from inside charts/. Writes maps/maps_status.json for the highlights.
"""
import datetime as dt
import io
import json
import re
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

OUT = Path("maps")
CACHE = OUT / "cache"
INK, OCEAN, LAND, RED, BLUE = "#13293d", "#1d3d5c", "#c9c2b4", "#e10600", "#2b6cb0"
NSIDC = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/geotiff/{y}/{m:02d}_{mon}/N_{d}_concentration_v4.0.tif"
OSI = "https://thredds.met.no/thredds/fileServer/osisaf/met.no/ice/{kind}/{y}/{m:02d}/"
OSI_CAT = "https://thredds.met.no/thredds/catalog/osisaf/met.no/ice/{kind}/{y}/{m:02d}/catalog.html"
ICE = mcolors.LinearSegmentedColormap.from_list("ice", ["#3a78a8", "#8fbfdc", "#dcecf5", "#ffffff"])


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            print(f"[ice_maps] {url}: {e}")
        except Exception as e:
            print(f"[ice_maps] {url}: {e}")
        time.sleep(5 * (i + 1))
    return None


# ---------- NSIDC ----------
def nsidc(day):
    raw = fetch(NSIDC.format(y=day.year, m=day.month, mon=day.strftime("%b"), d=day.strftime("%Y%m%d")))
    if raw is None:
        return None
    a = np.array(Image.open(io.BytesIO(raw))).astype(float)
    land = a >= 2530                         # 2530 coast, 2540 land, 2550 missing
    hole = (a > 1000) & (a < 2530)           # pole hole
    conc = np.where(a <= 1000, a / 10, np.nan)
    conc[hole] = 100                         # the hole is always ice-covered
    return conc, land


def latest_nsidc():
    day = dt.date.today()
    for _ in range(8):
        got = nsidc(day)
        if got:
            return day, got
        day -= dt.timedelta(days=1)
    raise RuntimeError("no NSIDC concentration file in the last 8 days")


def frame(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def base_map(land, title, size=(8.6, 10.6)):
    fig, ax = plt.subplots(figsize=size)
    ax.imshow(np.where(land, 1, np.nan), cmap=mcolors.ListedColormap([LAND]), interpolation="nearest")
    ax.set_facecolor(OCEAN)
    frame(ax)
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=INK, pad=10)
    return fig, ax


def save(fig, name, credit, note=""):
    fig.text(0.98, 0.012, credit, ha="right", fontsize=7.5, style="italic", color=INK)
    if note:
        fig.text(0.02, 0.012, note, ha="left", fontsize=8, color=INK)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def nsidc_maps(status):
    day, (conc, land) = latest_nsidc()
    credit = "Data: NSIDC Sea Ice Index v4 (25 km), daily concentration · Map: ASIF Charts"
    ext = np.nansum(conc >= 15) * 625 / 1e6
    fig, ax = base_map(land, f"Arctic sea ice concentration | {day:%d %b %Y}")
    im = ax.imshow(np.where(conc >= 15, conc, np.nan), cmap=ICE, vmin=15, vmax=100, interpolation="nearest")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, shrink=.7).set_label("Ice concentration (%)", color=INK)
    save(fig, "NSIDC concentration.png", credit, "Dark blue: open water. Grey: land.")

    def diff_map(other, name, title, note):
        got = nsidc(other)
        if not got:
            print(f"[ice_maps] no NSIDC file for {other}")
            return None
        c0 = got[0]
        a, b = np.nan_to_num(conc), np.nan_to_num(c0)
        d = np.where((a >= 15) | (b >= 15), a - b, np.nan)
        d[land] = np.nan
        fig, ax = base_map(land, title)
        ax.imshow(np.where((a >= 15) & (np.abs(np.nan_to_num(d)) < 10), 1, np.nan),
                  cmap=mcolors.ListedColormap(["#e8eef2"]), interpolation="nearest")
        im = ax.imshow(np.where(np.abs(d) >= 10, d, np.nan), cmap="RdBu", vmin=-80, vmax=80, interpolation="nearest")
        cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, shrink=.7, extend="both")
        cb.set_label("Change in concentration (percentage points)", color=INK)
        gained = np.nansum((a >= 15) & (b < 15)) * 625 / 1e3
        lost = np.nansum((a < 15) & (b >= 15)) * 625 / 1e3
        save(fig, name, credit, note.format(g=gained, l=lost))
        return round(gained), round(lost)

    wk = diff_map(day - dt.timedelta(days=7), "NSIDC change 7 days.png",
                  f"Where the ice grew and retreated: {day - dt.timedelta(days=7):%d %b} to {day:%d %b %Y}",
                  "Blue: more ice. Red: less ice. Light grey: little change.  New ice edge: +{g:,.0f}k km², lost: -{l:,.0f}k km²")
    ly = diff_map(day.replace(year=day.year - 1), "NSIDC vs last year.png",
                  f"Sea ice on {day:%d %b %Y} compared with {day:%d %b} {day.year - 1}",
                  "Blue: more ice than a year ago. Red: less.  Ice now where there was none: {g:,.0f}k km², missing: {l:,.0f}k km²")
    status["nsidc"] = {"date": f"{day}", "extent_mkm2": round(ext, 2),
                       "week_gained_kkm2": wk[0] if wk else None, "week_lost_kkm2": wk[1] if wk else None,
                       "vs_last_year_more_kkm2": ly[0] if ly else None, "vs_last_year_less_kkm2": ly[1] if ly else None}


# ---------- OSI SAF ice type ----------
def osi_file(kind, day):
    """Find the daily OSI SAF file for a date (file names changed over the years)."""
    tag = day.strftime("%Y%m%d")
    for name in (f"ice_{kind}_nh_polstere-100_multi_{tag}1200.nc",):
        raw = fetch(OSI.format(kind=kind, y=day.year, m=day.month) + name, tries=2)
        if raw:
            return raw
    cat = fetch(OSI_CAT.format(kind=kind, y=day.year, m=day.month), tries=2)
    if cat:
        names = sorted(set(re.findall(rf"[\w.-]*_nh_[\w.-]*{tag}\d*\.nc", cat.decode(errors="ignore"))))
        if names:
            return fetch(OSI.format(kind=kind, y=day.year, m=day.month) + names[0], tries=2)
    return None


def ice_type(day):
    import xarray as xr
    raw = osi_file("type", day)
    if raw is None:
        return None
    ds = xr.open_dataset(_tmp(raw))
    t = ds["ice_type"].values.squeeze().astype(float)
    ds.close()
    return t


def _tmp(raw):
    p = CACHE / "_tmp.nc"
    p.write_bytes(raw)
    return p


def type_areas(t):
    cell = 100.0  # km2, 10 km grid
    return {"myi": float(np.sum(t == 3) * cell / 1e6), "fyi": float(np.sum(t == 2) * cell / 1e6),
            "amb": float(np.sum(t == 4) * cell / 1e6)}


def osi_type_maps(status, budget=24):
    day = dt.date.today()
    t = None
    for _ in range(6):
        t = ice_type(day)
        if t is not None:
            break
        day -= dt.timedelta(days=1)
    if t is None:
        raise RuntimeError("no OSI SAF ice type file in the last 6 days")
    ar = type_areas(t)
    land = ~np.isin(t, [1, 2, 3, 4])
    fig, ax = base_map(land, f"First-year and multi-year sea ice | {day:%d %b %Y}")
    cmap = mcolors.ListedColormap(["#8fb8de", "#ffffff", "#f0b45a"])
    shown = np.where(t == 2, 0, np.where(t == 3, 1, np.where(t == 4, 2, np.nan)))
    ax.imshow(shown, cmap=cmap, vmin=-0.5, vmax=2.5, interpolation="nearest")
    import matplotlib.patches as mpatches
    ax.legend(handles=[mpatches.Patch(color="#ffffff", ec="#999", label=f"Multi-year ice: {ar['myi']:.2f} million km²"),
                       mpatches.Patch(color="#8fb8de", label=f"First-year ice: {ar['fyi']:.2f} million km²"),
                       mpatches.Patch(color="#f0b45a", label="Uncertain")],
              loc="lower left", fontsize=9, framealpha=.9)
    save(fig, "OSI SAF ice type.png", "Data: EUMETSAT OSI SAF ice type (OSI-403), 10 km · Map: ASIF Charts",
         "Multi-year ice survived at least one summer melt.")

    # multi-year ice on this date in every year (cached, filled in a few years per run)
    cache = CACHE / "osi_myi_by_year.csv"
    df = pd.read_csv(cache) if cache.exists() else pd.DataFrame(columns=["date", "myi", "fyi"])
    df = df[df["date"] != f"{day}"]
    df.loc[len(df)] = [f"{day}", ar["myi"], ar["fyi"]]
    have = set(df["date"])
    for y in range(day.year - 1, 2004, -1):
        if budget <= 0:
            break
        d = day.replace(year=y)
        if f"{d}" in have:
            continue
        budget -= 1
        tt = ice_type(d)
        if tt is None:
            print(f"[ice_maps] no ice type file for {d}")
            df.loc[len(df)] = [f"{d}", np.nan, np.nan]
            continue
        a = type_areas(tt)
        df.loc[len(df)] = [f"{d}", a["myi"], a["fyi"]]
    df.sort_values("date").to_csv(cache, index=False)
    md = day.strftime("-%m-%d")
    same = df[df["date"].str.endswith(md)].dropna().copy()
    same["year"] = same["date"].str[:4].astype(int)
    same = same.sort_values("year")
    if len(same) >= 3:
        fig, ax = plt.subplots(figsize=(12, 6.5))
        ax.set_facecolor("#eaf3f8"); ax.grid(True, ls="--", color="#9fb7c6", alpha=.6, axis="y")
        cols = [RED if y == day.year else "#3f5e78" for y in same["year"]]
        ax.bar(same["year"], same["myi"], color=cols)
        ax.set_ylabel("Multi-year ice area (million km²)", color=INK)
        rank = int((same["myi"] < ar["myi"]).sum()) + 1
        ax.set_title(f"Multi-year sea ice on {day:%d %B}, every year | {day.year}: {ar['myi']:.2f} million km² "
                     f"({'lowest' if rank == 1 else f'{rank}th lowest'} of {len(same)})",
                     fontsize=12.5, fontweight="bold", color=INK, pad=10)
        ax.annotate("Data: EUMETSAT OSI SAF ice type (OSI-403) · Multi-year ice = ice that survived a summer · Chart: ASIF Charts",
                    xy=(1, 0), xycoords="axes fraction", xytext=(0, -36), textcoords="offset points",
                    ha="right", fontsize=8, style="italic", color=INK)
        fig.savefig(OUT / "OSI SAF multi-year ice.png", dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        status["osi_type"] = {"date": f"{day}", "myi_mkm2": round(ar["myi"], 3), "rank_low": rank, "years": int(len(same))}
    else:
        status["osi_type"] = {"date": f"{day}", "myi_mkm2": round(ar["myi"], 3)}


def main():
    OUT.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    status = {}
    for name, fn in [("NSIDC maps", nsidc_maps), ("OSI SAF ice type", osi_type_maps)]:
        try:
            fn(status)
        except Exception as e:
            print(f"[ice_maps] {name} failed, keeping the previous maps: {e}")
    (CACHE / "_tmp.nc").unlink(missing_ok=True)
    (OUT / "maps_status.json").write_text(json.dumps(status, indent=1))
    print(f"[ice_maps] {status}")


if __name__ == "__main__":
    main()
