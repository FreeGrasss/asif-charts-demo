#!/usr/bin/env python3
"""Arctic air temperature charts for ASIF Charts.

  DMI 80N 1.png    - DMI daily mean temperature north of 80N (this year, recent
                     years, and DMI's 1958-2002 climate curve)
  ERA5 Arctic 1.png - ERA5 daily mean 2 m temperature for the Arctic
                     (66.5-90N) from Climate Reanalyzer, with the 1991-2020
                     average and the 1979-now range
"""
import datetime
import io
import json
import tarfile
import urllib.request

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
DMI = "https://download.dmi.dk/pub/plus80N_temperatureindex/"
ERA5_ARCTIC = "https://climatereanalyzer.org/clim/t2_daily/json/era5_arctic_t2_day.json"

INK = "#13293d"
RECENT = ["#7a5c99", "#4c7a9e", "#9e5c7a"]
CURRENT = "#e10600"
BASE = datetime.datetime(2001, 1, 1)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
        return r.read()


def doy_x(days):
    return [BASE + datetime.timedelta(days=int(d) - 1) for d in days]


def style(ax, title, credit):
    ax.set_title(title, fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK)
    ax.set_ylabel("Temperature (°C)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(BASE, BASE + datetime.timedelta(days=364))
    ax.annotate(credit, xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=6, frameon=False, fontsize=9)


def read_dmi_year(year):
    txt = fetch(f"{DMI}meanT{year}_running.txt").decode()
    df = pd.read_csv(io.StringIO(txt), sep=r"\s+", skiprows=1, names=["date", "doy", "temp"])
    df["temp"] = df["temp"] - 273.15
    return df


def dmi_chart():
    year = datetime.date.today().year
    cur = None
    for y in (year, year - 1):
        try:
            cur = read_dmi_year(y)
            year = y
            break
        except Exception:
            continue
    if cur is None:
        raise RuntimeError("No DMI data found")

    # DMI's climate curve (1958-2002) is column 4 of the temp_clim_plus80 files.
    tar = tarfile.open(fileobj=io.BytesIO(fetch(DMI + "plus80n_temperatureindex_1958_2019.tar")))
    member = next(m for m in tar.getmembers() if m.name.endswith("temp_clim_plus80_2001.txt"))
    clim = pd.read_csv(tar.extractfile(member), sep=r"\s+", header=None)
    clim_doy, clim_t = clim[1], clim[3] - 273.15

    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.plot(doy_x(clim_doy), clim_t, color="#2e9e5b", lw=2.2, label="DMI climate (1958-2002)")
    for i, y in enumerate((year - 3, year - 2, year - 1)):
        try:
            d = read_dmi_year(y)
            ax.plot(doy_x(d.doy), d.temp, color=RECENT[i], lw=1.2, ls=":", label=str(y))
        except Exception:
            pass
    ax.plot(doy_x(cur.doy), cur.temp, color=CURRENT, lw=2.6, label=str(year))
    ax.axhline(0, color="#7f97ab", lw=1)
    last = cur.iloc[-1]
    last_date = datetime.datetime.strptime(str(int(last.date)), "%Y%m%d")
    # the date of the newest value, written at the end of the line; and said out loud when DMI is behind
    behind = (datetime.datetime.utcnow() - last_date).days
    ax.plot(doy_x([last.doy]), [last.temp], "o", color=CURRENT, ms=6, zorder=6)
    ax.annotate(f"{last_date:%-d %b}", (doy_x([last.doy])[0], last.temp), xytext=(8, 8), textcoords="offset points", color=CURRENT,
                fontweight="bold", fontsize=11, zorder=6, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
    if behind > 5:
        ax.text(0.57, 0.03, f"DMI has not added new days since {last_date:%-d %B}: the red line stops there ({behind} days ago)", transform=ax.transAxes,
                ha="center", va="bottom", fontsize=10.5, color="#8a4b00", bbox=dict(boxstyle="round,pad=0.35", fc="#fff4de", ec="#e0b060"))
    style(ax, f"DMI daily mean temperature north of 80°N | Latest: {last_date:%d-%b-%Y}, {last.temp:.1f} °C",
          "Data: Danish Meteorological Institute (DMI)")
    fig.savefig("DMI 80N 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    cur.assign(date=cur.date.astype(int)).to_csv("DMI_80N.csv", index=False)
    print(f"[DMI 80N] Latest: {last_date:%Y-%m-%d}")


def era5_chart():
    data = json.loads(fetch(ERA5_ARCTIC))
    series = {d["name"]: np.array([np.nan if v is None else v for v in d["data"]], dtype=float) for d in data}
    years = sorted(int(k) for k in series if k.isdigit())
    cur = years[-1]
    days = np.arange(1, 367)

    past = np.array([series[str(y)][:366] for y in years if 1979 <= y < cur])
    lo, hi = np.nanmin(past, axis=0), np.nanmax(past, axis=0)

    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.fill_between(doy_x(days), lo, hi, color="#9ccbe0", alpha=0.45, lw=0, label=f"Range 1979-{cur - 1}")
    if "1991-2020" in series:
        ax.plot(doy_x(days), series["1991-2020"][:366], color="#2f7ca3", lw=2.2, label="1991-2020 average")
    for i, y in enumerate((cur - 3, cur - 2, cur - 1)):
        ax.plot(doy_x(days), series[str(y)][:366], color=RECENT[i], lw=1.2, ls=":", label=str(y))
    c = series[str(cur)][:366]
    ax.plot(doy_x(days), c, color=CURRENT, lw=2.6, label=str(cur))
    ax.axhline(0, color="#7f97ab", lw=1)

    valid = np.where(~np.isnan(c))[0]
    last_i = valid[-1]
    last_date = BASE.replace(year=cur) + datetime.timedelta(days=int(last_i))
    style(ax, f"ERA5 Arctic (66.5-90°N) daily 2 m temperature | Latest: {last_date:%d-%b-%Y}, {c[last_i]:.1f} °C",
          "Data: ERA5 via Climate Reanalyzer, University of Maine")
    fig.savefig("ERA5 Arctic 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    pd.DataFrame({str(y): series[str(y)][:366] for y in years}, index=days).to_csv("ERA5_Arctic_T2.csv", index_label="day")
    vals = {y: series[str(y)][last_i] for y in years if y >= 1979 and not np.isnan(series[str(y)][last_i])}
    clim_v = series["1991-2020"][last_i] if "1991-2020" in series else np.nan
    json.dump({"date": f"{last_date:%Y-%m-%d}", "value": round(float(c[last_i]), 2),
               "anomaly": None if np.isnan(clim_v) else round(float(c[last_i] - clim_v), 2),
               "rank_warm": 1 + sum(1 for y, v in vals.items() if y != cur and v > c[last_i]), "years": len(vals)},
              open("ERA5_Arctic_status.json", "w"), indent=1)
    print(f"[ERA5 Arctic] Latest: {last_date:%Y-%m-%d}")


if __name__ == "__main__":
    for job in (dmi_chart, era5_chart):
        try:
            job()
        except Exception as e:
            print(f"[!] {job.__name__} failed: {e}")
