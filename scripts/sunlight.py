"""Extra sunlight (regional.html#sunlight): how much more sun every Arctic sea takes in because it has less ice than normal.

The idea of the albedo-warming potential, which Nico Sun works out per grid cell (cryospherecomputing.com). This is our own, simpler version, per sea:
  sun of the day at the top of the air, at the latitude of the sea            (geometry: latitude, date, distance to the sun)
  x the part that reaches the ground on a clear day                            CLEAR
  x the difference in reflection between ice and open water                    ICE - WATER
  x how much less of the sea is covered by ice than on the same date of 2000-2019
From 20 March to 22 September. Megajoule per square metre of the sea. Reads regional/regional_seas_nsidc_5day_average.csv (5-day trailing
averages). Run from inside charts/, after regional.py. Writes sunlight/sunlight.json, which the page draws, and sunlight/Extra sunlight.png.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path("sunlight")
CLEAR, ICE, WATER = .70, .60, .07          # ice: between fresh snow (over 0.8) and ice with melt ponds (0.3 to 0.5)
BASE = (2000, 2019)
FIRST, LAST = (3, 20), (9, 22)
MELT = 1 / (917 * .334)                     # metres of ice that one MJ per m2 can melt: density 917 kg/m3, 0.334 MJ/kg
# name, column, mean latitude of the sea, colour, dash
SEAS = [("Sea of Okhotsk", "sea_of_okhotsk", 55, "#2f7d32", ""), ("Bering Sea", "bering_sea", 60, "#2bb3b8", ""), ("Hudson Bay", "hudson_bay", 60, "#7cb518", ""), ("Baffin Bay", "baffin_bay", 68, "#a8135a", ""),
        ("Greenland Sea", "greenland_sea", 74, "#7d868c", ""), ("Barents Sea", "barents_sea", 76, "#d6a800", ""), ("Kara Sea", "kara_sea", 75, "#d62020", ""), ("Laptev Sea", "laptev_sea", 76, "#5a1a78", ""),
        ("East Siberian Sea", "east_siberian_sea", 73, "#17359c", ""), ("Chukchi Sea", "chukchi_sea", 71, "#86490f", ""), ("Beaufort Sea", "beaufort_sea", 74, "#f07800", ""), ("Canadian Archipelago", "canadian_archipelago", 74, "#e055d6", ""),
        ("Central Arctic", "central_arctic", 84, "#111111", "")]


# NSIDC leaves the circle that the satellites can't see out of the area; it changed with every generation of satellites (million km2, user guide
# of the Sea Ice Index v4, table 8). It is full of ice, so it is added to the Central Arctic: otherwise 2008 and 2025 look like jumps in the ice.
HOLE = [("1978-10-01", 1.19), ("1987-08-01", .31), ("2008-01-01", .029), ("2025-01-01", .064)]


def sun(lat, doy):
    """Mean sunlight of a day at the top of the atmosphere, MJ per m2 (the standard formula)."""
    g = 2 * np.pi * doy / 365; dist = 1 + .033 * np.cos(g); dec = np.radians(23.44) * np.sin(2 * np.pi * (doy - 80.5) / 365)
    p = np.radians(lat); h = np.arccos(np.clip(-np.tan(p) * np.tan(dec), -1, 1))
    return 1361 * 86400 / np.pi * dist * (h * np.sin(p) * np.sin(dec) + np.cos(p) * np.cos(dec) * np.sin(h)) / 1e6


def main():
    OUT.mkdir(exist_ok=True)
    d = pd.read_csv("regional/regional_seas_nsidc_5day_average.csv", parse_dates=["date"]).set_index("date").asfreq("D").interpolate(limit=4)
    for i, (a, v) in enumerate(HOLE):
        d.loc[a:(pd.Timestamp(HOLE[i + 1][0]) - pd.Timedelta(days=1)) if i + 1 < len(HOLE) else None, "central_arctic_area_km2"] += v * 1e6
    days = pd.date_range(f"2001-{FIRST[0]}-{FIRST[1]}", f"2001-{LAST[0]}-{LAST[1]}"); n = len(days); doy = days.dayofyear.values
    newest = d.index[-1]; seas, lines, total = [], {}, None
    for name, col, lat, colour, dash in SEAS:
        size = d[col + "_extent_km2"].max(); c = d[col + "_area_km2"] / size
        t = pd.DataFrame({y: [c.get(pd.Timestamp(y, x.month, x.day), np.nan) for x in days] for y in range(1979, newest.year + 1)})
        s = sun(lat, doy) * CLEAR * (ICE - WATER)
        gain = (t.loc[:, BASE[0]:BASE[1]].mean(axis=1).values[:, None] - t.values) * s[:, None]
        q = pd.DataFrame(gain, columns=t.columns); whole = q.columns[q.notna().sum() >= n - 5]
        run = q[whole].fillna(0).cumsum()
        seas.append({"name": name, "colour": colour, "size": round(size / 1e6, 2), "end": {int(y): round(float(run[y].iloc[-1]), 1) for y in whole},
                     "sum": {int(y): [round(float(v)) for v in run[y].iloc[::3]] for y in whole if y >= 2005}})
        lines[name] = run
        e = q[whole].fillna(0) * size * 1e6 / 1e12                 # exajoule: MJ/m2 x m2
        total = e if total is None else total + e
    y = int(max(seas[0]["end"]))
    data = {"first": "03-20", "days": n, "step": 3, "year": y, "base": BASE, "clear": CLEAR, "ice": ICE, "water": WATER, "melt": round(MELT, 5), "seas": seas, "total": {int(k): round(float(v), 1) for k, v in total.sum().items()}}
    (OUT / "sunlight.json").write_text(json.dumps(data, separators=(",", ":")))
    fig, ax = plt.subplots(figsize=(12, 7.2)); ax.set_facecolor("#eaf3f8"); ax.grid(True, ls="--", color="#9fb7c6", alpha=.6); ax.axhline(0, color="#13293d", lw=1.3)
    x = pd.date_range(f"{y}-03-20", periods=n); ends = []
    for s in seas:
        v = lines[s["name"]][y].values; ax.plot(x, v, color=s["colour"], lw=2.3); ends.append([v[-1], s])
    ends.sort(key=lambda e: e[0]); gap = (ends[-1][0] - ends[0][0]) * .043; at = [e[0] for e in ends]
    for _ in range(200):
        for i in range(1, len(at)):
            if at[i] - at[i - 1] < gap: m = (at[i] + at[i - 1]) / 2; at[i - 1], at[i] = m - gap / 2, m + gap / 2
    for (v, s), p in zip(ends, at): ax.annotate(f"{s['name']} {v:+.0f}".replace("-", "−"), (x[-1], v), xytext=(x[-1] + pd.Timedelta(days=4), p), fontsize=10.5, color=s["colour"], fontweight="bold", va="center", arrowprops=dict(arrowstyle="-", lw=.6, color=s["colour"]))
    import matplotlib.dates as md
    ax.xaxis.set_major_locator(md.MonthLocator(bymonth=range(4, 10))); ax.xaxis.set_major_formatter(md.DateFormatter("%b")); ax.set_xlim(x[0], x[-1] + pd.Timedelta(days=46)); ax.tick_params(labelsize=11)
    ax.set_ylabel("Extra sun taken in, MJ per m² of sea, added up", fontsize=12); ax.set_title(f"Extra sunlight per sea in {y}, compared with 2000-2019", fontsize=16, fontweight="bold", color="#13293d", loc="left")
    fig.text(.5, .012, "Clear-sky estimate from the ice area of NSIDC (Sea Ice Index v4, 5-day averages). After the albedo-warming potential of Nico Sun. Calculation and chart: ASIF Charts", ha="center", fontsize=8.5, style="italic", color="#555")
    fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(OUT / "Extra sunlight.png", dpi=150, facecolor="white"); plt.close(fig)
    print("[sunlight] done", y, data["total"].get(y))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[sunlight] failed, the last charts stay: {e}")
