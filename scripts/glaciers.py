"""Glaciers and ice sheets, for glaciers.html.

Writes (run from inside charts/):
  glaciers/World glaciers.png     yearly and added-up mass balance of the world's reference glaciers (WGMS)
  glaciers/Ice sheets.png         mass of the Greenland and Antarctic ice sheets since 2002 (GRACE and GRACE-FO)
  glaciers/Sea level.png          global mean sea level since 1993 (NASA satellite altimeters)
  glaciers/Amundsen Sea.jpg       the newest daylight picture of Pine Island Bay (NASA Worldview)
  glaciers/glaciers_status.json   numbers for the page

Sources: World Glacier Monitoring Service (the series behind their "global glacier state" page) and NASA JPL
(GRACE/GRACE-FO mascon time series at PO.DAAC; needs the Earthdata secrets, like icesat2.py).
"""
import io
import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import history
import icesat2

OUT = Path("glaciers")
INK, BG, GRID, RED, BLUE, ORANGE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0", "#d98c1f"
WGMS = "https://wgms.ch/data/faq/mb_ref.csv"
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json?short_name={name}&page_size=5&sort_key=-start_date"
SHEETS = {"Greenland": "GREENLAND_MASS_TELLUS_MASCON_CRI_TIME_SERIES_RL06.3_V4",
          "Antarctica": "ANTARCTICA_MASS_TELLUS_MASCON_CRI_TIME_SERIES_RL06.3_V4"}
SEA_LEVEL = "https://archive.podaac.earthdata.nasa.gov/podaac-ops-cumulus-protected/NASA_SSH_GMSL_INDICATOR/NASA_SSH_GMSL_INDICATOR.txt"
WORLDVIEW = ("https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={day}&CRS=EPSG:3031&FORMAT=image/jpeg"
             "&LAYERS={layer},Coastlines&BBOX=-1750000,-650000,-1400000,-150000&WIDTH=1050&HEIGHT=1500")
GT_PER_MM = 362.0          # gigatonnes of ice that raise the world's oceans by one millimetre


def style(ax):
    ax.set_facecolor(BG)
    ax.grid(True, ls="--", color=GRID, alpha=.6)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors=INK)


def finish(fig, ax, name, credit, note):
    ax.annotate(note, xy=(0, 0), xycoords="axes fraction", xytext=(0, -34), textcoords="offset points",
                ha="left", va="top", fontsize=8.5, color=INK, annotation_clip=False)
    ax.annotate(credit, xy=(1, 0), xycoords="axes fraction", xytext=(0, -72), textcoords="offset points",
                ha="right", va="top", fontsize=8, style="italic", color=INK, annotation_clip=False)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def world_glaciers(status):
    df = pd.read_csv(io.StringIO(history.fetch(WGMS)))
    df.columns = ["year", "count", "mb", "cum"]
    df["mb"] /= 1000.0                      # millimetres to metres of water
    df["cum"] /= 1000.0                     # WGMS adds the years up with 1970 as zero
    last = df.iloc[-1]
    rank = int((df.mb < last.mb).sum()) + 1
    fig, ax = plt.subplots(figsize=(12, 6.2))
    style(ax)
    ax.bar(df.year, df.mb, width=0.85, color=np.where(df.mb >= 0, "#2f7ca3", "#d9534f"), label="Each year")
    ax.bar([last.year], [last.mb], width=0.85, color=RED, label=f"{int(last.year)}, the newest year")
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_ylabel("Metres of water gained or lost in the year", color=INK)
    ax2 = ax.twinx()
    ax2.plot(df.year, df.cum, color=INK, lw=2.6, label="All years added up (1970 = 0)")
    ax2.set_ylabel("All years added up (metres of water, 1970 = 0)", color=INK)
    ax2.tick_params(colors=INK)
    for s in ax2.spines.values():
        s.set_color(GRID)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="lower left", fontsize=9, frameon=True, facecolor="#eaf3f8", edgecolor="none", framealpha=.9)
    ax.set_title(f"The world's reference glaciers | {int(last.year)}: {last.mb:+.2f} metres of water "
                 f"({'most negative' if rank == 1 else history.ordinal(rank) + ' most negative'} of {len(df)} years)",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    finish(fig, ax, "World glaciers.png", "Data: World Glacier Monitoring Service (WGMS), reference glaciers · Chart: ASIF Charts",
           f"About {int(last['count'])} glaciers in mountain ranges around the world that have been measured every year for decades.\n"
           "A metre of water means: as if a layer of water one metre deep was taken off the whole glacier. Ice is lighter, so that is about 1.1 m of ice.")
    status["world"] = {"year": int(last.year), "balance": round(float(last.mb), 2), "rank_negative": rank, "years": int(len(df)),
                       "since_1970": round(float(last.cum), 1), "glaciers": int(last["count"]),
                       "last_positive": int(df[df.mb > 0].year.max())}


def podaac(url, dest):
    """Download from NASA's PO.DAAC with the Earthdata login. Not icesat2.download(): this server answers 401 first
    and only then accepts the login, which curl -f treats as a failure."""
    jar = Path(tempfile.gettempdir()) / "earthdata_cookies"
    subprocess.run(["curl", "-s", "-n", "-L", "-b", str(jar), "-c", str(jar), "--max-time", "300", "-o", str(dest), url], check=True)


def ice_sheet(name):
    with urllib.request.urlopen(CMR.format(name=SHEETS[name]), timeout=60) as r:
        entries = json.load(r)["feed"]["entry"]
    links = [l["href"] for e in entries for l in e.get("links", []) if l["href"].startswith("https") and l["href"].endswith(".txt")]
    if not links:
        raise RuntimeError(f"no data file listed for {name}")
    dest = Path(tempfile.gettempdir()) / f"{name}_mass.txt"
    podaac(links[0], dest)
    rows = []
    for l in dest.read_text().splitlines():
        p = l.split()
        if len(p) >= 2 and not l.startswith("HDR"):
            try:
                rows.append((float(p[0]), float(p[1])))
            except ValueError:
                continue
    df = pd.DataFrame(rows, columns=["t", "mass"])
    if len(df) < 50:
        raise RuntimeError(f"{name}: the file could not be read ({len(df)} rows)")
    df["mass"] -= df["mass"].iloc[0]
    return df


def ice_sheets(status):
    icesat2.netrc()
    data = {n: ice_sheet(n) for n in SHEETS}
    fig, ax = plt.subplots(figsize=(12, 6.2))
    style(ax)
    for (name, df), colour in zip(data.items(), (BLUE, ORANGE)):
        gap = df.t.diff() > 0.5                        # the year between the two satellite missions
        y = df.mass.mask(gap)
        rate = float(np.polyfit(df.t, df.mass, 1)[0])
        ax.plot(df.t, y, color=colour, lw=2.2, label=f"{name}: {rate:+.0f} gigatonnes a year on average")
        ax.scatter(df.t.iloc[-1:], df.mass.iloc[-1:], color=colour, s=30, zorder=5)
        status[name.lower()] = {"since": round(float(df.t.iloc[0]), 1), "through": round(float(df.t.iloc[-1]), 2),
                                "total_gt": round(float(df.mass.iloc[-1])), "rate_gt": round(rate),
                                "sea_level_mm": round(-float(df.mass.iloc[-1]) / GT_PER_MM, 1)}
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_ylabel("Gigatonnes of ice, compared with 2002", color=INK)
    sec = ax.secondary_yaxis("right", functions=(lambda g: -g / GT_PER_MM, lambda m: -m * GT_PER_MM))
    sec.set_ylabel("Sea level rise it caused (mm)", color=INK)
    sec.tick_params(colors=INK)
    t = max(d.t.iloc[-1] for d in data.values())
    month = pd.Timestamp(year=int(t), month=min(12, int((t % 1) * 12) + 1), day=1)
    both = sum(s["total_gt"] for k, s in status.items() if k in ("greenland", "antarctica"))
    ax.set_title(f"The two ice sheets, weighed from space | through {month:%b %Y}: {both:+,.0f} gigatonnes of ice since 2002",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="lower left", fontsize=9.5, frameon=False)
    finish(fig, ax, "Ice sheets.png", "Data: NASA JPL GRACE and GRACE-FO mascons (RL06.3), via PO.DAAC · Chart: ASIF Charts",
           "Two satellites flying in formation feel the pull of the ice below them: less ice, less pull. A gigatonne is a billion tonnes,\n"
           "a cube of ice of about one kilometre. The break in 2017-18 is the gap between the first pair of satellites and the second.")
    status["both_sea_level_mm"] = round(-both / GT_PER_MM, 1)


def sea_level(status):
    """Where the meltwater goes: NASA's weekly global mean sea level from the satellite altimeters."""
    icesat2.netrc()
    dest = Path(tempfile.gettempdir()) / "gmsl.txt"
    podaac(SEA_LEVEL, dest)
    rows = []
    for l in dest.read_text().splitlines():
        p = l.split()
        if len(p) >= 3 and not l.startswith("HDR"):
            try:
                v = [float(x) for x in p[:3]]
            except ValueError:
                continue
            if abs(v[1]) < 1e6 and abs(v[2]) < 1e6:
                rows.append(v)
    df = pd.DataFrame(rows, columns=["t", "cm", "smooth"])
    if len(df) < 500:
        raise RuntimeError(f"sea level file could not be read ({len(df)} rows)")
    rate = float(np.polyfit(df.t, df.cm, 1)[0]) * 10
    recent = df[df.t >= df.t.iloc[-1] - 10]
    rate10 = float(np.polyfit(recent.t, recent.cm, 1)[0]) * 10
    t = df.t.iloc[-1]
    month = pd.Timestamp(year=int(t), month=min(12, int((t % 1) * 12) + 1), day=1)
    fig, ax = plt.subplots(figsize=(12, 6))
    style(ax)
    ax.plot(df.t, df.cm, color="#8aa3b5", lw=0.8, label="Every week")
    ax.plot(df.t, df.smooth, color=INK, lw=2.4, label="Smoothed over 60 days")
    ax.scatter(df.t.iloc[-1:], df.smooth.iloc[-1:], color=RED, s=40, zorder=5)
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_ylabel("Centimetres, compared with 1993", color=INK)
    ax.set_title(f"Global sea level, measured from space | {month:%b %Y}: {df.smooth.iloc[-1]:+.1f} cm since 1993",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper left", fontsize=9.5, frameon=False)
    finish(fig, ax, "Sea level.png", "Data: NASA-SSH Global Mean Sea Level indicator, via PO.DAAC · Chart: ASIF Charts",
           f"Rising {rate:.1f} mm a year on average since 1993, and {rate10:.1f} mm a year over the last ten years. About a third comes from the oceans\n"
           "warming and expanding; most of the rest is meltwater from glaciers and the two ice sheets.")
    status["sea_level"] = {"through": round(float(t), 2), "cm": round(float(df.smooth.iloc[-1]), 1), "rate_mm": round(rate, 1), "rate10_mm": round(rate10, 1)}


def satellite(status):
    """Yesterday's picture of the Amundsen Sea coast, where the Pine Island and Thwaites glaciers reach the sea.
    Daylight only (October to March); in the dark months the previous picture simply stays."""
    import datetime as dt
    from PIL import Image
    today = dt.datetime.now(dt.timezone.utc).date()
    for back in range(1, 6):
        day = today - dt.timedelta(days=back)
        for layer, sat in (("VIIRS_NOAA20_CorrectedReflectance_TrueColor", "VIIRS on NOAA-20"), ("MODIS_Aqua_CorrectedReflectance_TrueColor", "MODIS on Aqua")):
            try:
                req = urllib.request.Request(WORLDVIEW.format(day=day, layer=layer), headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    im = Image.open(io.BytesIO(r.read())).convert("RGB")
            except Exception as e:
                print(f"[glaciers] {day} {layer}: {e}")
                continue
            if (np.asarray(im).sum(axis=2) > 60).mean() < 0.9:          # black gaps: the day is not complete yet
                continue
            fig = plt.figure(figsize=(7.2, 10.9))
            ax = fig.add_axes([0.02, 0.06, 0.96, 0.89])
            ax.imshow(im)
            ax.axis("off")
            fig.text(0.5, 0.968, f"Pine Island Bay, West Antarctica, from space | {day:%d %b %Y}", ha="center", fontsize=12, fontweight="bold", color=INK)
            fig.text(0.02, 0.04, "About 350 by 500 km. Black is open water, the thin line is the coast as mapped. Clouds often hide the view.", fontsize=8.5, color=INK, va="top")
            fig.text(0.98, 0.012, f"Image: NASA Worldview Snapshots, {sat} · ASIF Charts", ha="right", fontsize=8, style="italic", color=INK)
            fig.savefig(OUT / "Amundsen Sea.jpg", dpi=150, facecolor="white", pil_kwargs={"quality": 88})
            plt.close(fig)
            status["satellite"] = {"date": day.isoformat(), "sensor": sat}
            return
    print("[glaciers] no complete satellite picture in the last five days, keeping the previous one")


def main():
    OUT.mkdir(exist_ok=True)
    f = OUT / "glaciers_status.json"
    status = json.loads(f.read_text()) if f.exists() else {}
    for name, job in (("world glaciers", world_glaciers), ("ice sheets", ice_sheets), ("sea level", sea_level), ("satellite picture", satellite)):
        try:
            job(status)
        except Exception as e:
            print(f"[glaciers] {name} failed, keeping the previous chart: {e}")
    f.write_text(json.dumps(status, indent=1))
    print(f"[glaciers] {status}")


if __name__ == "__main__":
    main()
