"""Other greenhouse gases for climate.html: methane, nitrous oxide and SF6.

Global monthly means from NOAA's Global Monitoring Laboratory (marine surface
sites), plus the yearly increase. Run from inside charts/. Writes
climate/CH4 1.png, climate/N2O 1.png, climate/SF6 1.png and climate/gases_status.json.
"""
import io
import json
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

TITLE, BG, GRID, RED = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600"
OUT = Path("climate")
BASE = "https://gml.noaa.gov/webdata/ccgg/trends/{g}/{g}_{kind}_gl.csv"
GASES = [  # key, name, unit
    ("ch4", "Methane (CH4)", "ppb"),
    ("n2o", "Nitrous oxide (N2O)", "ppb"),
    ("sf6", "Sulfur hexafluoride (SF6)", "ppt"),
]
CREDIT = "Data: NOAA Global Monitoring Laboratory, global average of marine surface sites"


def fetch(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ASIF-Charts"}), timeout=60) as r:
                return r.read().decode()
        except Exception as e:
            print(f"[gases] {url}: {e}")
            time.sleep(10 * (i + 1))
    raise RuntimeError(f"could not download {url}")


def table(text):
    return pd.read_csv(io.StringIO(text), comment="#", skipinitialspace=True)


def chart(key, name, unit):
    mm = table(fetch(BASE.format(g=key, kind="mm")))
    mm.columns = [c.strip().lower() for c in mm.columns]
    mm = mm[mm["average"] > 0]
    mm["date"] = pd.to_datetime(dict(year=mm["year"], month=mm["month"], day=15))
    gr = table(fetch(BASE.format(g=key, kind="gr")))
    gr.columns = [c.strip().lower() for c in gr.columns]
    inc = [c for c in gr.columns if "inc" in c][0]

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8.5), height_ratios=[2.2, 1], sharex=False)
    for ax in (a1, a2):
        ax.set_facecolor(BG)
        ax.grid(True, ls="--", color=GRID, alpha=0.6)
        for s in ax.spines.values():
            s.set_color(GRID)
    last = mm.iloc[-1]
    a1.plot(mm["date"], mm["average"], color=RED, lw=1.4, label="Monthly average")
    if "trend" in mm:
        a1.plot(mm["date"], mm["trend"], color=TITLE, lw=1.6, label="Trend (seasonal cycle removed)")
    a1.set_ylabel(unit, color=TITLE)
    a1.legend(loc="upper left", frameon=False)
    a1.set_title(f"{name} in the atmosphere, global average | {last['date']:%B %Y}: {last['average']:.1f} {unit}",
                 fontsize=13, fontweight="bold", color=TITLE, pad=12)
    top = gr[inc].max()
    a2.bar(gr["year"], gr[inc], color=[RED if v == top else "#3f5e78" for v in gr[inc]], width=0.8)
    a2.set_ylabel(f"Rise per year ({unit})", color=TITLE)
    a2.annotate(CREDIT, xy=(1, 0), xycoords="axes fraction", xytext=(0, -34), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=TITLE)
    fig.tight_layout()
    fig.savefig(OUT / f"{key.upper()} 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    yr = gr.iloc[-1]
    return {"month": f"{last['date']:%Y-%m}", "value": round(float(last["average"]), 2), "unit": unit,
            "growth_year": int(yr["year"]), "growth": round(float(yr[inc]), 2),
            "growth_rank": int((gr[inc] > yr[inc]).sum()) + 1, "years": int(len(gr))}


def main():
    OUT.mkdir(exist_ok=True)
    status = {}
    for key, name, unit in GASES:
        try:
            status[key] = chart(key, name, unit)
        except Exception as e:
            print(f"[gases] {key} failed, keeping the previous chart: {e}")
    if status:
        (OUT / "gases_status.json").write_text(json.dumps(status, indent=1))
    print(f"[gases] {status}")


if __name__ == "__main__":
    main()
