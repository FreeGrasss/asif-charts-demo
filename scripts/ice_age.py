"""How old is the ice? NSIDC's weekly sea ice age, for maps.html.

Writes (run from inside charts/):
  iceage/Ice age map.png        the newest weekly map: first-year ice up to ice of five years and older
  iceage/Ice age history.png    how much ice of every age there was, at the end of winter and of summer, every year since 1984
  iceage/ice_age_weekly.csv     the area of every age class for every week (our own summary; kept so old years are read only once)
  iceage/ice_age_status.json

Source: NSIDC "EASE-Grid Sea Ice Age" (NSIDC-0611, one file a year) and its quicklook for the running year
(NSIDC-0749). Both need the Earthdata login (GitHub secrets, see icesat2.py).
"""
import datetime as dt
import json
import re
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

import icesat2

OUT = Path("iceage")
INK, BG, GRID = "#13293d", "#eaf3f8", "#9fb7c6"
BASE = "https://daacdata.apps.nsidc.org/pub/DATASETS/"
FOLDERS = ["nsidc0611_seaice_age_v4/data/", "nsidc0749_ql_iceage/", "nsidc0749_ql_iceage/data/"]
CLASSES = ["1", "2", "3", "4", "5+"]
NAMES = ["First-year ice (up to 1 year)", "1 to 2 years", "2 to 3 years", "3 to 4 years", "Older than 4 years"]
COLOURS = ["#2b5c9e", "#59b4d9", "#69c26b", "#f2c230", "#d7301f"]
CELL = 12.5 * 12.5 / 1e6            # million km² per grid cell
CREDIT = "Data: NSIDC EASE-Grid Sea Ice Age v4 and quicklook (Tschudi et al.) · Chart: ASIF Charts"


def get(url, dest=None):
    """This server answers 401 first and only then accepts the login, so no curl -f (see glaciers.py)."""
    jar = Path(tempfile.gettempdir()) / "earthdata_cookies"
    dest = dest or Path(tempfile.gettempdir()) / "nsidc_listing.html"
    subprocess.run(["curl", "-s", "-n", "-L", "-b", str(jar), "-c", str(jar), "--max-time", "300", "-o", str(dest), url], check=True)
    return dest


def files():
    """Every yearly file on the server: {year: address}. The quicklook wins for a year both folders have."""
    found = {}
    for folder in FOLDERS:
        try:
            page = get(BASE + folder).read_text(errors="replace")
        except Exception as e:
            print(f"[ice_age] {folder}: {e}")
            continue
        for name in sorted(set(re.findall(r'href="([^"/?]+\.nc)"', page))):
            m = re.search(r"_(\d{4})\d{4}_\d{8}", name)
            if m:
                found[int(m.group(1))] = BASE + folder + name
    return found


def read(url):
    """Area of every age class for every week in one file, and the newest map in it."""
    dest = Path(tempfile.gettempdir()) / "iceage.nc"
    get(url, dest)
    ds = xr.open_dataset(dest)
    age = ds["age_of_sea_ice"].values
    times = [pd.Timestamp(str(t)[:10]) for t in ds["time"].values]       # the files use a Julian calendar object
    rows = []
    for k in range(age.shape[0]):
        a = age[k]
        t = times[k]
        day = dt.date(int(t.year), int(t.month), int(t.day))
        counts = [int((a == v).sum()) for v in (1, 2, 3, 4)] + [int(((a >= 5) & (a < 20)).sum())]
        if sum(counts):
            rows.append([day.isoformat()] + [round(c * CELL, 4) for c in counts])
    last = None
    for k in range(age.shape[0] - 1, -1, -1):
        if ((age[k] >= 1) & (age[k] < 20)).sum():
            t = times[k]
            last = (dt.date(int(t.year), int(t.month), int(t.day)), age[k].copy(), ds["latitude"].values)
            break
    ds.close()
    return rows, last


def draw_map(day, a, lat):
    n = a.shape[0]
    half = 230                                              # 230 cells of 12.5 km either side of the Pole
    c = n // 2
    a = a[c - half:c + half, c - half:c + half]
    img = np.zeros(a.shape + (3,))
    img[:] = mcolors.to_rgb("#1d3d5c")                      # open water
    for v, colour in enumerate(COLOURS, start=1):
        img[(a == v) if v < 5 else ((a >= 5) & (a < 20))] = mcolors.to_rgb(colour)
    img[a == 20] = mcolors.to_rgb("#c9c2b4")                # land
    img[a == 21] = mcolors.to_rgb("#b5ad9d")                # coast
    fig = plt.figure(figsize=(8.6, 9.6))
    ax = fig.add_axes([0.02, 0.1, 0.96, 0.82])
    ax.imshow(img, origin="upper" if lat[0, n // 2] > lat[-1, n // 2] else "lower", interpolation="nearest")
    ax.axis("off")
    fig.text(0.5, 0.955, f"How old is the ice? | week of {day:%d %b %Y}", ha="center", fontsize=13, fontweight="bold", color=INK)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLOURS]
    fig.legend(handles, NAMES, loc="lower center", ncol=3, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.03))
    fig.text(0.985, 0.012, CREDIT, ha="right", fontsize=7.5, style="italic", color=INK)
    fig.savefig(OUT / "Ice age map.png", dpi=150, facecolor="white")
    plt.close(fig)


def history(df):
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["year"], df["week"] = df.date.dt.year, df.date.dt.isocalendar().week.astype(int)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 6), sharey=True)
    for ax, week, name in ((axes[0], 11, "End of winter (mid March)"), (axes[1], 38, "End of summer (mid September)")):
        sel = df.loc[(df.week - week).abs().groupby(df.year).idxmin()]
        sel = sel[(sel.week - week).abs() <= 2].sort_values("year")
        ax.set_facecolor(BG)
        ax.stackplot(sel.year, [sel[c] for c in CLASSES][::-1], colors=COLOURS[::-1], labels=NAMES[::-1], lw=0)
        ax.grid(True, ls="--", color=GRID, alpha=.6)
        for s in ax.spines.values():
            s.set_color(GRID)
        ax.tick_params(colors=INK)
        if len(sel):
            old = sel.iloc[-1]["5+"]
            ax.set_title(f"{name}\n{int(sel.year.iloc[-1])}: {old:.2f} million km² is older than 4 years (was {sel.iloc[0]['5+']:.2f} in {int(sel.year.iloc[0])})",
                         fontsize=10.5, fontweight="bold", color=INK, pad=8)
        ax.set_xlim(sel.year.min(), sel.year.max())
    axes[0].set_ylabel("Million km²", color=INK)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h[::-1], l[::-1], loc="lower center", ncol=5, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.045))
    fig.suptitle("The old ice is disappearing: sea ice by age, every year since 1984", fontsize=12.5, fontweight="bold", color=INK)
    fig.text(0.985, 0.012, CREDIT + " · Arctic Ocean and the seas around it", ha="right", fontsize=8, style="italic", color=INK)
    fig.tight_layout(rect=(0, 0.1, 1, 0.97))
    fig.savefig(OUT / "Ice age history.png", dpi=150, facecolor="white")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    icesat2.netrc()
    table = OUT / "ice_age_weekly.csv"
    cols = ["date"] + CLASSES
    df = pd.read_csv(table, dtype={"date": str}) if table.exists() else pd.DataFrame(columns=cols)
    have = df.date.str[:4].astype(int).value_counts() if len(df) else {}
    available = files()
    if not available:
        raise RuntimeError("no ice age files found on the NSIDC server")
    newest = max(available)
    latest = None
    for year, url in sorted(available.items()):
        if year != newest and have.get(year, 0) >= 50:      # finished years are read only once
            continue
        try:
            rows, last = read(url)
        except Exception as e:
            print(f"[ice_age] {year} failed: {e}")
            continue
        df = pd.concat([df[df.date.str[:4] != str(year)], pd.DataFrame(rows, columns=cols)], ignore_index=True)
        if last and (latest is None or last[0] > latest[0]):
            latest = last
        print(f"[ice_age] {year}: {len(rows)} weeks")
    df = df.sort_values("date").reset_index(drop=True)
    df[CLASSES] = df[CLASSES].astype(float)
    df.to_csv(table, index=False)
    status = {}
    if latest:
        draw_map(*latest)
        status["map"] = latest[0].isoformat()
    history(df)
    row = df.iloc[-1]
    total = float(sum(row[c] for c in CLASSES))
    status.update(date=row["date"], total=round(total, 2), old=round(float(row["5+"]), 2), first_year=round(float(row["1"]), 2),
                  old_share=round(100 * float(row["5+"]) / total, 1) if total else None, weeks=int(len(df)))
    (OUT / "ice_age_status.json").write_text(json.dumps(status, indent=1))
    print(f"[ice_age] {status}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[ice_age] failed, keeping the previous charts: {e}")
