"""The climate through history, for history.html: from 800,000 years of ice cores to this year's thermometers.

Writes (run from inside charts/):
  history/Ice cores 800000 years.png   CO2 and Antarctic temperature from ice cores, with today's CO2
  history/Last 12000 years.png         global and Arctic temperature since the last ice age (Temp12k) + thermometers
  history/Last 2000 years.png          global temperature (PAGES 2k) + thermometers
  history/Since 1850.png               the thermometer record (HadCRUT5)
  history/Central England.png          the longest thermometer series in the world, since 1659
  history/Sea ice since 1850.png       Arctic sea ice extent in March and September since 1850 (Walsh et al. + Sea Ice Index)
  history/history_status.json          numbers for the page

Sources: NOAA World Data Service for Paleoclimatology (EPICA Dome C, Antarctic CO2 composite, Temp12k, PAGES 2k),
NOAA GML (Mauna Loa), Met Office Hadley Centre (HadCRUT5, HadCET).
"""
import io
import json
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path("history")
INK, BG, GRID, RED, BLUE, ORANGE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0", "#d98c1f"
PALEO = "https://www.ncei.noaa.gov/pub/data/paleo/"
EPICA = PALEO + "icecore/antarctica/epica_domec/edc3deuttemp2007.txt"
CO2_ICE = PALEO + "icecore/antarctica/antarctica2015co2composite.txt"
TEMP12K = PALEO + "reconstructions/kaufman2020/temp12k_allmethods_percentiles.csv"
PAGES2K = PALEO + "pages2k/neukom2019temp/recons/Full_ensemble_median_and_95pct_range.txt"
MLO = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_mlo.csv"
HADCRUT_HOME = "https://www.metoffice.gov.uk/hadobs/hadcrut5/"
HADCRUT = HADCRUT_HOME + "data/{v}/analysis/diagnostics/{v}.analysis.summary_series.global.monthly.csv"
HADCRUT_KNOWN = ["HadCRUT.5.2.0.0", "HadCRUT.5.1.0.0"]       # tried if the home page can't be read
WALSH = "https://noaadata.apps.nsidc.org/NOAA/G10010_V2/G10010_SIBT1850_V2.zip"
HADCET = "https://www.metoffice.gov.uk/hadobs/hadcet/data/meantemp_monthly_totals.txt"


def fetch(url):
    for i in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            print(f"[history] {url}: {e}")
            time.sleep(4 + 2 * i)
    raise RuntimeError(f"could not download {url}")


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def style(ax):
    ax.set_facecolor(BG)
    ax.grid(True, ls="--", color=GRID, alpha=.6)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors=INK)


def finish(fig, ax, name, credit, note=""):
    if note:
        ax.annotate(note, xy=(0, 0), xycoords="axes fraction", xytext=(0, -38), textcoords="offset points",
                    ha="left", va="top", fontsize=8.5, color=INK, annotation_clip=False)
    ax.annotate(credit, xy=(1, 0), xycoords="axes fraction", xytext=(0, -38 - (26 if note else 0)), textcoords="offset points",
                ha="right", va="top", fontsize=8, style="italic", color=INK, annotation_clip=False)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------- the data ----------
def hadcrut_monthly():
    """Monthly global temperature since 1850 (compared with 1961-1990), from the newest HadCRUT5 version.

    The Met Office starts a new folder for every version and the old ones stop updating (5.0.2.0 froze in
    February 2025), so the version is read from their home page."""
    import re
    versions = []
    try:
        versions = re.findall(r"data/(HadCRUT\.[0-9.]+[0-9])/download\.html", fetch(HADCRUT_HOME))
    except Exception as e:
        print(f"[history] HadCRUT home page: {e}")
    for v in list(dict.fromkeys(versions + HADCRUT_KNOWN)):
        try:
            df = pd.read_csv(io.StringIO(fetch(HADCRUT.format(v=v)))).iloc[:, :2]
            print(f"[history] using {v}")
            df.columns = ["month", "t"]
            df["year"] = df.month.str[:4].astype(int)
            return df
        except Exception as e:
            print(f"[history] {v}: {e}")
    raise RuntimeError("no HadCRUT5 version could be downloaded")


def hadcrut():
    """Yearly global temperature since 1850. Only complete years count as a year; the months of the running
    year come back separately."""
    df = hadcrut_monthly()
    n = df.groupby("year").t.count()
    yearly = df.groupby("year").t.mean()
    had = yearly[n == 12].reset_index()            # t: compared with 1961-1990, as published
    base = had[(had.year >= 1850) & (had.year <= 1900)].t.mean()
    had["pre"] = had.t - base                      # compared with 1850-1900, the usual 'pre-industrial' yardstick
    running = None
    last = int(n.index[-1])
    if n.iloc[-1] < 12:
        running = {"year": last, "months": int(n.iloc[-1]), "through": str(df.month.iloc[-1]),
                   "t": float(yearly.iloc[-1]), "pre": float(yearly.iloc[-1] - base)}
    return had, running


def mauna_loa():
    df = pd.read_csv(io.StringIO(fetch(MLO)), comment="#")
    return df[["year", "mean"]].dropna()


def ice_core_co2():
    rows = []
    for l in fetch(CO2_ICE).splitlines():
        p = l.split()
        if len(p) >= 2 and not l.startswith("#"):
            try:
                rows.append((float(p[0]), float(p[1])))
            except ValueError:
                continue
    return pd.DataFrame(rows, columns=["age", "co2"])       # age: years before 1950


def epica():
    rows = []
    for l in fetch(EPICA).splitlines():
        p = l.split()
        if len(p) == 5:
            try:
                rows.append((float(p[2]), float(p[4])))
            except ValueError:
                continue
    return pd.DataFrame(rows, columns=["age", "t"])


# ---------- the charts ----------
def ice_cores(status):
    co2, temp, mlo = ice_core_co2(), epica(), mauna_loa()
    now = float(mlo["mean"].iloc[-1])
    top = float(co2[co2.age > 200].co2.max())
    fig, (a, b) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw={"height_ratios": [1.15, 1], "hspace": 0.08})
    for ax in (a, b):
        style(ax)
    a.plot(co2.age / 1000, co2.co2, color=INK, lw=1.3)
    a.plot([0.0, 0.0], [co2.co2.iloc[0], now], color=RED, lw=2.5)
    a.scatter([0], [now], color=RED, s=45, zorder=5)
    a.annotate(f"{int(mlo.year.iloc[-1])}: {now:.0f} ppm", xy=(0, now), xytext=(-12, 0), textcoords="offset points", ha="right", va="center",
               color=RED, fontsize=11, fontweight="bold")
    a.axhline(top, color=ORANGE, lw=1, ls="--")
    a.annotate(f"Highest in 800,000 years before the industrial age: {top:.0f} ppm", xy=(790, top), xytext=(0, 5), textcoords="offset points",
               fontsize=9, color=INK)
    a.set_ylabel("CO2 in the air (ppm)", color=INK)
    a.set_ylim(160, now + 25)
    b.plot(temp.age / 1000, temp.t, color=BLUE, lw=0.9)
    b.axhline(0, color=INK, lw=0.7)
    b.set_ylabel("Temperature in Antarctica (°C,\ncompared with the last 1,000 years)", color=INK)
    b.set_xlabel("Thousands of years ago", color=INK)
    b.set_xlim(805, -12)
    a.set_title(f"800,000 years of ice: CO2 and temperature | CO2 in {int(mlo.year.iloc[-1])}: {now:.0f} ppm", fontsize=12, fontweight="bold", color=INK, pad=12)
    finish(fig, b, "Ice cores 800000 years.png",
           "Data: EPICA Dome C and the Antarctic CO2 composite (NOAA Paleoclimatology), Mauna Loa (NOAA GML) · Chart: ASIF Charts",
           "Air bubbles in Antarctic ice hold the air of the past. Eight ice ages came and went, and CO2 and temperature moved together every time.")
    status["co2_now"], status["co2_year"], status["co2_ice_max"] = round(now, 1), int(mlo.year.iloc[-1]), round(top, 1)


def last_12000(status, had):
    df = pd.read_csv(io.StringIO(fetch(TEMP12K)))
    df.columns = [c.strip() for c in df.columns]
    year = 1950 - df["ages"]
    fig, ax = plt.subplots(figsize=(12, 6.4))
    style(ax)
    ax.fill_between(year, df["global_5"], df["global_95"], color=INK, alpha=.15, lw=0, label="Global: where 9 in 10 reconstructions fall")
    ax.plot(year, df["60N_to_90N_median"], color=BLUE, lw=1.4, label="The Arctic (60-90°N)")
    ax.plot(year, df["global_median"], color=INK, lw=2.4, label="Global")
    ax.plot(had.year, had.pre, color=RED, lw=1.6, label="Thermometers since 1850")
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_xlim(-10100, 2150)
    ax.set_xticks(range(-10000, 2001, 2000))
    ax.set_xticklabels([f"{-x:,} BC" if x < 0 else ("0" if x == 0 else f"{x} AD") for x in range(-10000, 2001, 2000)])
    ax.set_ylabel("°C compared with the 19th century", color=INK)
    ax.set_title(f"Since the last ice age: 12,000 years of temperature | {int(had.year.iloc[-1])}: {had.pre.iloc[-1]:+.2f} °C",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="lower center", ncol=2, fontsize=9, frameon=False)
    finish(fig, ax, "Last 12000 years.png",
           "Data: Temp12k, Kaufman et al. 2020 (NOAA Paleoclimatology); HadCRUT5 (Met Office) · Chart: ASIF Charts",
           "The reconstruction shows averages over a century or more, the red line single years: a short warm spell in the past would be smoothed out.\n"
           "The Arctic was warmer than in the 19th century for thousands of years after the ice age, when summer sunshine in the north was stronger.")
    status["holocene_max"] = round(float(df["global_median"].max()), 2)


def last_2000(status, had):
    rows = []
    for l in fetch(PAGES2K).splitlines()[1:]:
        p = l.split("\t") if "\t" in l else l.split()
        try:
            rows.append((int(p[0]), float(p[2]), float(p[3]), float(p[4])))
        except (ValueError, IndexError):
            continue
    df = pd.DataFrame(rows, columns=["year", "med", "lo", "hi"])
    fig, ax = plt.subplots(figsize=(12, 6.2))
    style(ax)
    ax.fill_between(df.year, df.lo, df.hi, color=INK, alpha=.15, lw=0, label="Where 95 in 100 reconstructions fall")
    ax.plot(df.year, df.med.rolling(11, center=True, min_periods=1).mean(), color=INK, lw=1.8, label="Reconstruction from tree rings, corals, ice and sediments")
    ax.plot(had.year, had.t, color=RED, lw=1.8, label="Thermometers since 1850")
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_xlim(0, 2040)
    ax.set_ylabel("°C compared with 1961-1990", color=INK)
    ax.set_title(f"The last 2,000 years of global temperature | {int(had.year.iloc[-1])}: {had.t.iloc[-1]:+.2f} °C",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    finish(fig, ax, "Last 2000 years.png",
           "Data: PAGES 2k Consortium 2019 (NOAA Paleoclimatology); HadCRUT5 (Met Office) · Chart: ASIF Charts",
           "Two thousand years of slow cooling, with dips after big volcanic eruptions, and then the last 150 years.")
    status["pages2k_warmest_before_1850"] = round(float(df[df.year < 1850].med.rolling(11, center=True, min_periods=1).mean().max()), 2)


def since_1850(status, had, running):
    fig, ax = plt.subplots(figsize=(12, 6))
    style(ax)
    ax.bar(had.year, had.pre, width=0.9, color=np.where(had.pre >= 0, "#d9534f", "#2f7ca3"))
    ax.bar(had.year.iloc[-1:], had.pre.iloc[-1:], width=0.9, color=RED, label=f"{int(had.year.iloc[-1])}, the newest whole year")
    ax.plot(had.year, had.pre.rolling(10, min_periods=5).mean(), color=INK, lw=2.2, label="Average of the 10 years before")
    if running:
        ax.bar([running["year"]], [running["pre"]], width=0.9, facecolor="none", edgecolor=RED, hatch="////", lw=1,
               label=f"{running['year']} so far ({running['months']} months): {running['pre']:+.2f} °C")
        status["running"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in running.items()}
    for level in (1.5, 2.0):
        ax.axhline(level, color=ORANGE, lw=1, ls="--")
        ax.annotate(f"{level:.1f} °C: Paris Agreement", xy=(1851, level), xytext=(0, 4), textcoords="offset points", fontsize=8.5, color=INK)
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_ylim(top=2.3)
    ax.set_ylabel("°C compared with 1850-1900", color=INK)
    warmest = had.loc[had.pre.idxmax()]
    ax.set_title(f"Global temperature since 1850, measured | {int(had.year.iloc[-1])}: {had.pre.iloc[-1]:+.2f} °C (warmest year: {int(warmest.year)})",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper center", ncol=2, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 1.0))
    finish(fig, ax, "Since 1850.png", "Data: HadCRUT5, Met Office Hadley Centre and University of East Anglia · Chart: ASIF Charts",
           "Every bar is one year. Land and sea together, compared with the second half of the 19th century.")
    status.update(latest_year=int(had.year.iloc[-1]), latest=round(float(had.pre.iloc[-1]), 2), warmest_year=int(warmest.year),
                  warmest=round(float(warmest.pre), 2), ten_year=round(float(had.pre.iloc[-10:].mean()), 2))


def central_england(status):
    rows = []
    for l in fetch(HADCET).splitlines():
        p = l.split()
        if len(p) == 14 and p[0].isdigit():
            v = float(p[13])
            if v > -90:
                rows.append((int(p[0]), v))
    df = pd.DataFrame(rows, columns=["year", "t"])
    fig, ax = plt.subplots(figsize=(12, 6))
    style(ax)
    ax.plot(df.year, df.t, color="#8aa3b5", lw=0.9, label="Every year")
    ax.plot(df.year, df.t.rolling(10, min_periods=5).mean(), color=INK, lw=2.4, label="Average of the 10 years before")
    ax.scatter(df.year.iloc[-1:], df.t.iloc[-1:], color=RED, s=45, zorder=5, label=str(int(df.year.iloc[-1])))
    rank = int((df.t > df.t.iloc[-1]).sum()) + 1
    ax.set_ylabel("Yearly average temperature (°C)", color=INK)
    ax.set_title(f"Central England: the longest thermometer record in the world | {int(df.year.iloc[-1])}: {df.t.iloc[-1]:.2f} °C "
                 f"({'warmest' if rank == 1 else ordinal(rank) + ' warmest'} of {len(df)} years)",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper left", ncol=3, fontsize=9, frameon=False)
    finish(fig, ax, "Central England.png", "Data: HadCET, Met Office Hadley Centre (Manley 1974; Parker et al. 1992) · Chart: ASIF Charts",
           "Thermometers in the English Midlands, read since 1659. One small region, so it jumps around more than the world as a whole.")
    status["cet"] = {"year": int(df.year.iloc[-1]), "value": round(float(df.t.iloc[-1]), 2), "rank_warm": rank, "years": int(len(df))}


def sea_ice_1850(status):
    """Arctic sea ice since 1850: the Walsh et al. reconstruction (ship logs, whaling records, ice charts, then satellites;
    ends 2017), continued with the NSIDC Sea Ice Index. The reconstruction never changes, so its table is taken out of
    NSIDC's 73 MB archive once and kept as history/sea_ice_since_1850.csv."""
    import zipfile
    kept = OUT / "sea_ice_since_1850.csv"
    if not kept.exists():
        req = urllib.request.Request(WALSH, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
        with urllib.request.urlopen(req, timeout=600) as r:
            archive = zipfile.ZipFile(io.BytesIO(r.read()))
        rows = []
        for l in archive.read("sibt_extents_v2.csv").decode("utf-8", "replace").splitlines():
            p = l.split(",")
            if len(p) > 2 and p[0].isdigit() and len(p[0]) == 7:
                day = pd.Timestamp(year=int(p[0][:4]), month=1, day=1) + pd.Timedelta(days=int(p[0][4:]) - 1)
                rows.append((day.year, day.month, round(float(p[1]) / 1e6, 4)))
        pd.DataFrame(rows, columns=["year", "month", "extent"]).to_csv(kept, index=False)
    old = pd.read_csv(kept)
    now = pd.read_csv("NSIDC_Extent.csv", parse_dates=["date"]).dropna()
    daily = pd.Series(now.iloc[:, 1].values / 1e6, index=now["date"])
    daily = daily[daily > 0]
    n = daily.resample("MS").count()
    monthly = daily.resample("MS").mean()[n >= 10]
    if daily.index[-1].day < daily.index[-1].days_in_month - 2:
        monthly = monthly[monthly.index < daily.index[-1].replace(day=1)]
    fig, ax = plt.subplots(figsize=(12, 6.2))
    style(ax)
    for month, name, colour in ((3, "March, the yearly maximum", BLUE), (9, "September, the yearly minimum", RED)):
        a = old[old.month == month].set_index("year").extent
        b = monthly[monthly.index.month == month]
        b = pd.Series(b.values, index=b.index.year)
        both = a.index.intersection(b.index)
        both = both[both >= 2008]
        b = b + (a[both] - b[both]).mean()              # the two series measure slightly differently: line them up over 2008-2017
        full = pd.concat([a, b[b.index > a.index.max()]])
        ax.plot(full.index, full.values, color=colour, lw=1.1, alpha=.55)
        ax.plot(full.index, full.rolling(10, min_periods=5).mean(), color=colour, lw=2.6, label=name)
        ax.scatter(full.index[-1:], full.values[-1:], color=colour, s=36, zorder=5)
        ax.annotate(f"{int(full.index[-1])}: {full.iloc[-1]:.1f}", xy=(full.index[-1], full.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=colour, fontweight="bold")
        status["sea_ice_" + ("march" if month == 3 else "september")] = {
            "year": int(full.index[-1]), "extent": round(float(full.iloc[-1]), 2),
            "before_1950": round(float(full[full.index < 1950].mean()), 2), "lowest_before_1979": round(float(full[full.index < 1979].min()), 2)}
    ax.axvline(1979, color=INK, lw=0.8, ls=":")
    ax.annotate("satellites", xy=(1979, 1), xycoords=("data", "axes fraction"), xytext=(4, -12), textcoords="offset points", fontsize=8.5, color=INK)
    ax.set_xlim(1848, full.index[-1] + 9)
    ax.set_ylabel("Million km²", color=INK)
    sep = status["sea_ice_september"]
    ax.set_title(f"Arctic sea ice since 1850 | September {sep['year']}: {sep['extent']:.1f} million km² (before 1950 on average {sep['before_1950']:.1f})",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="lower left", fontsize=9.5, frameon=False, title="Thick lines: average of the 10 years before", title_fontsize=8.5)
    finish(fig, ax, "Sea ice since 1850.png",
           "Data: Walsh et al., NSIDC G10010 v2 (1850-2017); NSIDC Sea Ice Index v4 after that · Chart: ASIF Charts",
           "Before the satellites: ship logs, whaling records, coastal reports and national ice charts, pieced together month by month. The early\n"
           "decades are the least certain. From 2018 the Sea Ice Index is used, shifted to line up with the years they share.")


def main():
    OUT.mkdir(exist_ok=True)
    old = OUT / "history_status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    had = running = None
    try:
        had, running = hadcrut()
    except Exception as e:
        print(f"[history] HadCRUT5 failed: {e}")
    jobs = [("ice cores", lambda: ice_cores(status)), ("Central England", lambda: central_england(status)),
            ("sea ice since 1850", lambda: sea_ice_1850(status))]
    if had is not None:
        jobs += [("12,000 years", lambda: last_12000(status, had)), ("2,000 years", lambda: last_2000(status, had)),
                 ("since 1850", lambda: since_1850(status, had, running))]
    for name, job in jobs:
        try:
            job()
        except Exception as e:
            print(f"[history] {name} failed, keeping the previous chart: {e}")
    if status:
        (OUT / "history_status.json").write_text(json.dumps(status, indent=1))
    print(f"[history] {status}")


if __name__ == "__main__":
    main()
