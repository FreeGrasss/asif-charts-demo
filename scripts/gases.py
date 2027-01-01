"""Other greenhouse gases for climate.html: methane, nitrous oxide and SF6.

Global monthly means from NOAA's Global Monitoring Laboratory (marine surface
sites), plus the yearly increase. Run from inside charts/. Writes
climate/CH4 1.png, climate/N2O 1.png, climate/SF6 1.png and climate/gases_status.json.
"""
import io
import json
import re
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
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
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ASIF-Charts"}), timeout=30) as r:
                return r.read().decode()
        except Exception as e:
            print(f"[gases] {url}: {e}")
            time.sleep(3 + i)
    raise RuntimeError(f"could not download {url}")


def table(text):
    return pd.read_csv(io.StringIO(text), comment="#", skipinitialspace=True)


def chart(key, name, unit):
    mm = table(fetch(BASE.format(g=key, kind="mm")))
    mm.columns = [c.strip().lower() for c in mm.columns]
    mm = mm[mm["average"] > 0]
    mm["date"] = pd.to_datetime(dict(year=mm["year"], month=mm["month"], day=15))
    mm[["date", "average"]].to_csv(OUT / f"{key}_monthly.csv", index=False)        # for the charts with a choice of period (timechart.js)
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
    a2.set_ylim(top=top * 1.22)
    a2.legend(handles=[Patch(color=RED, label=f"The strongest rise: {int(gr.loc[gr[inc].idxmax(), 'year'])}"), Patch(color="#3f5e78", label="All other years")], loc="upper left", ncol=2, frameon=False, fontsize=9)
    a2.annotate(CREDIT, xy=(1, 0), xycoords="axes fraction", xytext=(0, -34), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=TITLE)
    fig.tight_layout()
    fig.savefig(OUT / f"{key.upper()} 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    yr = gr.iloc[-1]
    return {"month": f"{last['date']:%Y-%m}", "value": round(float(last["average"]), 2), "unit": unit,
            "growth_year": int(yr["year"]), "growth": round(float(yr[inc]), 2),
            "growth_rank": int((gr[inc] > yr[inc]).sum()) + 1, "years": int(len(gr))}


STATIONS = [  # code, name, colour
    ("alt", "Alert, Canada (82°N)", "#e10600"),
    ("zep", "Ny-Ålesund, Svalbard (79°N)", "#d98c1f"),
    ("sum", "Summit, Greenland (73°N)", "#7a5c99"),
    ("brw", "Utqiaġvik (Barrow), Alaska (71°N)", "#2f7ca3"),
    ("mlo", "Mauna Loa, Hawaii (20°N)", "#13293d"),
]
GML = "https://gml.noaa.gov/aftp/data/trace_gases/{g}/{kind}/surface/txt/{g}_{s}_surface-{kind2}_1_ccgg_{res}.txt"


def gml_table(url):
    rows = [l.split() for l in fetch(url).splitlines() if l.strip() and not l.startswith("#")]
    head = None
    for l in fetch(url).splitlines()[:300]:
        if "data_fields" in l:
            head = l.split(":", 1)[1].split()
    if rows and not re.match(r"^-?[\d.]+$", rows[0][1]):
        head, rows = rows[0], rows[1:]
    df = pd.DataFrame(rows)
    if head and len(head) == df.shape[1]:
        df.columns = head
    else:  # flask month files: site year month value
        df = df.iloc[:, :4]; df.columns = ["site_code", "year", "month", "value"]
    for c in df.columns[1:]:
        if c not in ("qcflag", "datetime", "midpoint_time"):
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df["value"] > 0]
    if "qcflag" in df:
        df = df[df["qcflag"].astype(str).str[0] == "."]
    day = df["day"] if "day" in df else 15
    df["date"] = pd.to_datetime(dict(year=df["year"], month=df["month"], day=day), errors="coerce")
    return df.dropna(subset=["date"])


def arctic_chart(status):
    fig, axes = plt.subplots(2, 1, figsize=(12, 9.5), sharex=True)
    last = None
    for ax, (g, label, unit) in zip(axes, [("co2", "CO2", "ppm"), ("ch4", "Methane (CH4)", "ppb")]):
        ax.set_facecolor(BG); ax.grid(True, ls="--", color=GRID, alpha=0.6)
        for code, name, color in STATIONS:
            try:
                d = gml_table(GML.format(g=g, kind="flask", kind2="flask", s=code, res="month"))
            except Exception as e:
                print(f"[gases] {g} {code}: {e}")
                continue
            d = d[d["date"] >= "1985-01-01"].set_index("date")["value"]
            d = d.resample("MS").mean().reset_index()   # gaps stay gaps instead of straight lines
            ax.plot(d["date"], d["value"], color=color, lw=2.4 if code == "mlo" else 1.3, label=name)
            if code == "brw":
                last = d["date"].max()
                status.setdefault("arctic", {})[g] = {"station": "Utqiagvik", "month": f"{last:%Y-%m}", "value": round(float(d["value"].iloc[-1]), 1)}
        ax.set_ylabel(f"{label} ({unit})", color=TITLE)
    axes[0].legend(loc="upper left", fontsize=9, frameon=False)
    axes[0].set_title(f"Greenhouse gases at Arctic stations and Mauna Loa, monthly flask samples"
                      + (f" | to {last:%b %Y}" if last is not None else ""), fontsize=13, fontweight="bold", color=TITLE, pad=12)
    axes[1].annotate("Data: NOAA Global Monitoring Laboratory, Carbon Cycle Greenhouse Gases flask network · Arctic air carries a bigger seasonal swing and more methane",
                     xy=(1, 0), xycoords="axes fraction", xytext=(0, -38), textcoords="offset points", ha="right", fontsize=8, style="italic", color=TITLE)
    fig.tight_layout()
    fig.savefig(OUT / "Arctic gases.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def utqiagvik_chart():
    fig, axes = plt.subplots(2, 1, figsize=(12, 9), sharex=True)
    start = pd.Timestamp.today() - pd.Timedelta(days=3 * 365)
    end = None
    for ax, (g, label, unit) in zip(axes, [("co2", "CO2", "ppm"), ("ch4", "Methane (CH4)", "ppb")]):
        ax.set_facecolor(BG); ax.grid(True, ls="--", color=GRID, alpha=0.6)
        for code, name, color in [("brw", "Utqiaġvik (Barrow), Alaska", RED), ("mlo", "Mauna Loa, Hawaii", TITLE)]:
            d = gml_table(GML.format(g=g, kind="in-situ", kind2="insitu", s=code, res="DailyData"))
            d = d[d["date"] >= start]
            ax.plot(d["date"], d["value"], color=color, lw=1.2, label=name)
            end = max(end or d["date"].max(), d["date"].max())
        ax.set_ylabel(f"{label} ({unit})", color=TITLE)
    axes[0].legend(loc="upper left", fontsize=9, frameon=False)
    axes[0].set_title(f"Daily CO2 and methane in the Arctic air at Utqiaġvik | to {end:%d %b %Y}",
                      fontsize=13, fontweight="bold", color=TITLE, pad=12)
    axes[1].annotate("Data: NOAA Global Monitoring Laboratory, continuous in-situ measurements (daily means)",
                     xy=(1, 0), xycoords="axes fraction", xytext=(0, -38), textcoords="offset points", ha="right", fontsize=8, style="italic", color=TITLE)
    fig.tight_layout()
    fig.savefig(OUT / "Utqiagvik daily.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    old = OUT / "gases_status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    for key, name, unit in GASES:
        try:
            status[key] = chart(key, name, unit)
        except Exception as e:
            print(f"[gases] {key} failed, keeping the previous chart: {e}")
    for name, fn in [("Arctic stations", lambda: arctic_chart(status)), ("Utqiagvik daily", utqiagvik_chart)]:
        try:
            fn()
        except Exception as e:
            print(f"[gases] {name} failed, keeping the previous chart: {e}")
    if status:
        (OUT / "gases_status.json").write_text(json.dumps(status, indent=1))
    print(f"[gases] {status}")


if __name__ == "__main__":
    main()
