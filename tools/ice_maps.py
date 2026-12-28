"""Our own sea ice maps from gridded data (no login needed).

  NSIDC Sea Ice Index daily concentration (25 km GeoTIFF):
    maps/NSIDC concentration.png     today
    maps/NSIDC change 7 days.png     where ice grew and retreated in the last 7 days
    maps/NSIDC vs last year.png      today compared with the same date last year
  EUMETSAT OSI SAF daily ice type (10 km netCDF), the near-real-time stand-in for ice age:
    maps/OSI SAF ice type.png        first-year and multi-year ice today
  EUMETSAT OSI SAF ice drift (62.5 km, measured over two days):
    maps/OSI SAF ice drift.png       where the ice is moving, and how fast
The Arctic maps are painted on real land with the snow of the day (polar.py, since 26 December 2026), as .png, .webp and "... small.webp".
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

import polar

OUT = Path("maps")
CACHE = OUT / "cache"
INK, OCEAN, LAND, RED, BLUE = "#13293d", "#1d3d5c", "#c9c2b4", "#e10600", "#2b6cb0"
NSIDC = "https://noaadata.apps.nsidc.org/NOAA/G02135/{hemi}/daily/geotiff/{y}/{m:02d}_{mon}/{H}_{d}_concentration_v4.0.tif"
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
def nsidc(day, hemi="north"):
    raw = fetch(NSIDC.format(hemi=hemi, H=hemi[0].upper(), y=day.year, m=day.month, mon=day.strftime("%b"), d=day.strftime("%Y%m%d")))
    if raw is None:
        return None
    try:
        import tifffile          # reads the older files too (stored with a colour palette, which Pillow refuses)
        a = tifffile.imread(io.BytesIO(raw)).astype(float)
    except Exception:
        a = None
    try:
        if a is None:
            a = np.array(Image.open(io.BytesIO(raw))).astype(float)
    except Exception as e:
        print(f"[ice_maps] unreadable NSIDC file for {day} ({len(raw)} bytes, starts {raw[:12]!r}): {e}")
        return None
    land = a >= 2530                         # 2530 coast, 2540 land, 2550 missing
    hole = (a > 1000) & (a < 2530)           # pole hole
    conc = np.where(a <= 1000, a / 10, np.nan)
    conc[hole] = 100                         # the hole is always ice-covered
    return conc, land


_LATEST = {}


def latest_nsidc(hemi="north"):
    if hemi in _LATEST:
        return _LATEST[hemi]
    day = dt.date.today()
    for _ in range(8):
        got = nsidc(day, hemi)
        if got:
            _LATEST[hemi] = (day, got)
            return day, got
        day -= dt.timedelta(days=1)
    raise RuntimeError("no NSIDC concentration file in the last 8 days")


def frame(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def base_map(land, title, size=None):
    rows, cols = land.shape
    fig, ax = plt.subplots(figsize=size or (8.6, 6.3 * rows / cols / 0.89))   # fits the grid, no empty bands
    fig.subplots_adjust(top=0.95, bottom=0.07)
    ax.imshow(np.where(land, 1, np.nan), cmap=mcolors.ListedColormap([LAND]), interpolation="nearest")
    ax.set_facecolor(OCEAN)
    frame(ax)
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=INK, pad=10)
    return fig, ax


def save(fig, name, credit, note=""):
    fig.text(0.98, 0.008, credit, ha="right", fontsize=7.5, style="italic", color=INK)
    if note:
        fig.text(0.02, 0.035, note, ha="left", fontsize=8.5, color=INK)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def on_map(c, conc, land):
    """NSIDC's concentration on the grid of polar.py"""
    return c.take(conc, -3850, 5850, 25, ~land & np.isfinite(conc))


def nsidc_maps(status, hemi="north"):
    """Concentration today, 7-day change and the same date last year. hemi "south" makes the Antarctic set."""
    north = hemi == "north"
    place, prefix, key = ("Arctic", "NSIDC", "nsidc") if north else ("Antarctic", "Antarctic", "nsidc_south")
    day, (conc, land) = latest_nsidc(hemi)
    ext = np.nansum(conc >= 15) * 625 / 1e6
    C = polar.Canvas if north else polar.South; base = C(day); lay = on_map if north else (lambda c, v, l: c.take(v, -3950, 4350, 25, ~l & np.isfinite(v))); fine = lay(base, conc, land); full = "Ice: NSIDC Sea Ice Index v4 (25 km) · Land: NASA, NOAA" + (" · Snow: IMS" if north else "") + " · Map: ASIF Charts"
    base.paint(fine >= 15, polar.rgb(polar.FULL, fine / 100)); base.done(OUT / f"{prefix} concentration", f"{place} sea ice concentration | {day:%d %b %Y}", full, "Less than 15% ice counts as open water", scale=(polar.FULL, 0, 100, [0, 25, 50, 75, 100], "% ice"))

    def diff_map(other, name, title, note):
        got = nsidc(other, hemi)
        if not got:
            print(f"[ice_maps] no NSIDC file for {other}")
            return None
        c0 = got[0]
        a, b = np.nan_to_num(conc), np.nan_to_num(c0)
        d = np.where((a >= 15) | (b >= 15), a - b, np.nan)
        d[land] = np.nan
        gained = np.nansum((a >= 15) & (b < 15)) * 625 / 1e3
        lost = np.nansum((a < 15) & (b >= 15)) * 625 / 1e3
        c = C(day); u, v = fine, lay(c, c0, got[1]); w = u - v; ice = (np.nan_to_num(u) >= 15) | (np.nan_to_num(v) >= 15); c.paint(ice & (np.abs(np.nan_to_num(w)) < 10) & (np.nan_to_num(u) >= 15), polar.PALE); c.paint(ice & (np.abs(np.nan_to_num(w)) >= 10), polar.rgb(polar.CHANGE, w / 160 + .5))
        c.done(OUT / name[:-4], title, full, note.format(g=gained, l=lost), scale=(polar.CHANGE, -80, 80, [-80, -40, 0, 40, 80], "points of concentration"))
        return round(gained), round(lost)

    wk = diff_map(day - dt.timedelta(days=7), f"{prefix} change 7 days.png",
                  f"{'Where the ice' if north else 'Antarctica: where the ice'} grew and retreated: {day - dt.timedelta(days=7):%d %b} to {day:%d %b %Y}",
                  "Blue: more ice. Red: less ice. White: little change.  New ice: +{g:,.0f}k km², lost: -{l:,.0f}k km²")
    ly = diff_map(day.replace(year=day.year - 1), f"{prefix} vs last year.png",
                  f"{place} sea ice on {day:%d %b %Y} compared with {day:%d %b} {day.year - 1}",
                  "Blue: more ice than a year ago. Red: less.  Ice now where there was none: {g:,.0f}k km², missing: {l:,.0f}k km²")
    status[key] = {"date": f"{day}", "extent_mkm2": round(float(ext), 2),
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
    """Ice type grid (1 open water, 2 first-year, 3 multi-year, 4 uncertain) and the latitude of every cell."""
    import xarray as xr
    raw = osi_file("type", day)
    if raw is None:
        return None
    ds = xr.open_dataset(_tmp(raw))
    t = ds["ice_type"].values.squeeze().astype(float)
    lat = ds["lat"].values.astype(float)
    ds.close()
    return t, lat


def _tmp(raw):
    p = CACHE / "_tmp.nc"
    p.write_bytes(raw)
    return p


def type_areas(t):
    cell = 100.0  # km2, 10 km grid
    return {"myi": float(np.sum(t == 3) * cell / 1e6), "fyi": float(np.sum(t == 2) * cell / 1e6),
            "amb": float(np.sum(t == 4) * cell / 1e6)}


def osi_type_maps(status):
    day = dt.date.today()
    got = None
    for _ in range(6):
        got = ice_type(day)
        if got is not None:
            break
        day -= dt.timedelta(days=1)
    if got is None:
        raise RuntimeError("no OSI SAF ice type file in the last 6 days")
    t, lat = got
    ar = type_areas(t)
    # The satellites can't see the last bit around the Pole: colour that gap like the ice around it.
    # (the product also draws a thin border around that gap, which goes too)
    ring = t[(lat > 87) & (lat < 88.2) & np.isin(t, [2, 3])]
    if ring.size:
        t = t.copy()
        t[lat > 88.2] = 3 if (ring == 3).mean() >= 0.5 else 2
    r0, c0 = np.unravel_index(np.nanargmax(lat), lat.shape)          # the Pole; cells of 10 km, Greenland down
    c = polar.Canvas(day); v = c.take(t, -(c0 + .5) * 10, (r0 + .5) * 10, 10, np.isin(t, [1, 2, 3, 4]), order=0, reach=150)
    kinds = [("#ffffff", f"Multi-year ice: {ar['myi']:.2f} million km²"), ("#6fa9df", f"First-year ice: {ar['fyi']:.2f} million km²"), ("#b9d3ea", "The satellites can't tell")]
    for k, (colour, _) in zip((3, 2, 4), kinds):
        c.paint(v == k, [int(colour[i:i + 2], 16) for i in (1, 3, 5)])
    c.done(OUT / "OSI SAF ice type", f"First-year and multi-year sea ice | {day:%d %b %Y}", "Ice: EUMETSAT OSI SAF ice type (OSI-403), 10 km · Land: NASA, NOAA · Snow: IMS · Map: ASIF Charts",
           "Multi-year ice survived at least one summer. The gap at the Pole has the colour of the ice around it", box=polar.INNER, legend=kinds)
    # Year-to-year comparison left out on purpose: the ice type record changed algorithms over the
    # years, so a bar per year would compare different products. NSIDC ice age (Earthdata) does that job.
    status["osi_type"] = {"date": f"{day}", "myi_mkm2": round(ar["myi"], 3), "fyi_mkm2": round(ar["fyi"], 3)}


def osi_nc(kind, day):
    import xarray as xr
    raw = osi_file(kind, day) if kind != "drift_lr/merged" else None
    if kind == "drift_lr/merged":
        cat = fetch(OSI_CAT.format(kind=kind, y=day.year, m=day.month), tries=2)
        names = sorted(set(re.findall(r"ice_drift_nh_[\w.-]*-" + day.strftime("%Y%m%d") + r"1200\.nc", cat.decode(errors="ignore")))) if cat else []
        raw = fetch(OSI.format(kind=kind, y=day.year, m=day.month) + names[0], tries=2) if names else None
    if raw is None:
        return None
    p = CACHE / f"_{kind.split('/')[0]}.nc"
    p.write_bytes(raw)
    ds = xr.open_dataset(p)
    ds.load()
    ds.close()
    p.unlink(missing_ok=True)
    return ds


def osi_drift_map(status):
    day = dt.date.today()
    dr = None
    for _ in range(6):
        dr = osi_nc("drift_lr/merged", day)
        if dr is not None:
            break
        day -= dt.timedelta(days=1)
    if dr is None:
        raise RuntimeError("no OSI SAF drift file in the last 6 days")
    # the ice itself comes out a day later than the drift, and a day can miss a part: the newest one there is, its gaps filled with the days before
    v = None
    for b in range(6):
        cc = osi_nc("conc", day - dt.timedelta(days=b))
        if cc is None: continue
        a = cc["ice_conc"].values.squeeze()
        if v is None: v, x, y, days = a, cc["xc"].values, cc["yc"].values, 1
        else: v, days = np.where(np.isfinite(v), v, a), days + 1
        if days == 3: break
    c = polar.Canvas(day)
    dx, dy = dr["dX"].values.squeeze(), dr["dY"].values.squeeze()     # km over 48 hours, along the grid axes
    gx, gy = dr["xc"].values, dr["yc"].values
    xs, ys = np.meshgrid(gx, gy)
    hours = 48.0
    speed = np.hypot(dx, dy) / hours * 24                              # km per day
    ok = np.isfinite(speed)
    # the speed is the colour of the ice, the arrows only show the way (Freegrass, 28 December 2026: "isn't very clear. The arrows are a little big")
    heat = mcolors.LinearSegmentedColormap.from_list("drift", ["#f4f8fb", "#cfe3ef", "#f6d77a", "#f2a035", "#e2552c", "#a5122c"])
    step = gx[1] - gx[0]
    a = speed if gy[0] > gy[-1] else speed[::-1]
    f = c.take(a, gx[0] - step / 2, max(gy) + step / 2, step, np.isfinite(a), reach=70)
    if v is not None:
        if y[0] < y[-1]: v, y = v[::-1], y[::-1]
        ice = c.take(v, x[0] - (x[1] - x[0]) / 2, y[0] + (x[1] - x[0]) / 2, x[1] - x[0], np.isfinite(v), reach=150) >= 15
        c.paint(ice, np.array([176, 194, 207]))                        # ice without a measurement of the drift
        c.paint(ice & np.isfinite(f), polar.rgb(heat, f / 25))
    else:
        c.paint(np.isfinite(f), polar.rgb(heat, f / 25))
    some = ok & (speed >= 1) & (np.add.outer(np.arange(len(gy)), np.arange(len(gx))) % 2 == 0)      # every second one, and none where the ice hardly moves
    c.done(OUT / "OSI SAF ice drift", f"Sea ice drift over two days, measured from space | to {day:%d %b %Y}", "Drift: EUMETSAT OSI SAF (OSI-405), 62.5 km · Land: NASA, NOAA · Snow: IMS · Map: ASIF Charts",
           "Colour: how fast. Arrows: which way, three times as long as the real way in 48 hours. Grey: ice, not measured", box=(-3300, 3000, -3600, 3300), scale=(heat, 0, 25, [0, 5, 10, 15, 20, 25], "km a day"),
           more=lambda ax: ax.quiver(xs[some], ys[some], dx[some], dy[some], color="#13293d", angles="xy", scale_units="xy", scale=1 / 3, width=0.00125, headwidth=4.2, headlength=4.6, headaxislength=4.1, minlength=0, pivot="mid"))
    status["osi_drift"] = {"date": f"{day}", "mean_speed_km_day": round(float(np.nanmean(speed)), 1),
                           "max_speed_km_day": round(float(np.nanmax(speed)), 1)}


# ---------- this date in other years ----------
def past_years(status):
    """The ice on this date in earlier years, side by side (the old ASIG 'concentration maps' pages)."""
    day, (conc, land) = latest_nsidc()
    years = [1980, 1990, 2000, 2007, 2012, 2016, 2020, day.year - 1, day.year]
    fig, axes = plt.subplots(3, 3, figsize=(15, 20.6))
    fig.subplots_adjust(left=.008, right=.992, top=.945, bottom=.028, wspace=.025, hspace=.065)
    box = (-3850, 3750, -4400, 5350); edge = on_map(polar.Canvas(day, snow=False), conc, land)
    shown = 0
    for ax, y in zip(axes.ravel(), years):
        frame(ax)
        ax.set_facecolor(OCEAN)
        got, d = (conc, land), day
        if y != day.year:
            got = None
            for off in (0, 1, -1, 2, -2):            # before 1987 the satellite measured every other day
                d = day.replace(year=y) + dt.timedelta(days=off)
                got = nsidc(d)
                if got:
                    break
        if not got:
            ax.set_title(f"{y}: no data", fontsize=11, color=INK)
            continue
        c, l = got
        m = polar.Canvas(day, snow=False); v = on_map(m, c, l); m.paint(v >= 15, polar.rgb(polar.FULL, v / 100)); cut = m.cut(box)
        ax.imshow(m.picture()[cut], interpolation="antialiased")
        ax.contour(np.where(m.sea, np.nan_to_num(edge), np.nan)[cut], levels=[15], colors=["#ff5a36"], linewidths=1.1)      # this year's ice edge, for comparison
        ext = np.nansum(c >= 15) * 625 / 1e6
        ax.set_title(f"{d:%d %b %Y} · {ext:.1f} million km²", fontsize=15, fontweight="bold" if y == day.year else "normal", color=INK)
        shown += 1
    fig.suptitle(f"The ice on {day:%d %B} through the years (red line: the ice edge in {day.year})", fontsize=19, fontweight="bold", color=INK, y=.982)
    fig.text(0.99, 0.008, "Data: NSIDC Sea Ice Index v4 (25 km), daily concentration · Extent counted on the grid, 15% and more · Land (without its snow): NASA, NOAA · Map: ASIF Charts",
             ha="right", fontsize=10.5, style="italic", color=INK)
    b = io.BytesIO(); fig.savefig(b, dpi=130, facecolor="white"); big = Image.open(b).convert("RGB"); big.save(OUT / "NSIDC past years.webp", quality=88, method=6)
    small = big.resize((1000, round(big.height * 1000 / big.width)), Image.LANCZOS); small.save(OUT / "NSIDC past years small.webp", quality=86, method=6); small.quantize(256).save(OUT / "NSIDC past years.png", optimize=True)
    plt.close(fig)
    status["past_years"] = {"date": f"{day}", "maps": shown}


# ---------- buoys ----------
def buoy_map(status):
    """Where the drifting buoys of the International Arctic Buoy Programme are right now, and the air temperature they report."""
    day, (conc, land) = latest_nsidc()
    rows = []
    for line in fetch("https://iabp.apl.uw.edu/TABLES/ArcticTable_Current.txt").decode("utf-8", "replace").splitlines():
        p = line.split(";")
        if len(p) < 11:
            continue
        try:
            when = dt.datetime.strptime(p[6], "%m/%d/%Y %H:%M:%S")
            lat, lon = float(p[7]), float(p[8])
            temp = float(p[10]) if p[10] not in ("NA", "") else np.nan
        except ValueError:
            continue
        if lat >= 60 and (dt.datetime.utcnow() - when).days <= 3:
            rows.append((lat, lon, temp))
    if not rows:
        raise RuntimeError("no recent buoys in the IABP table")
    try:                                                         # broken thermometers get a grey dot, like on the page Drifting buoys
        import buoys
        q = [{"active": True, "ice": True, "lat": a, "lon": b, "temp": None if np.isnan(c) else c, "pressure": None, "name": "", "type": ""} for a, b, c in rows]
        buoys.broken_sensors(q); rows = [(r["lat"], r["lon"], np.nan if r["temp"] is None else r["temp"]) for r in q]
    except Exception as e:
        print("  buoys not checked:", e)
    lat, lon, temp = map(np.array, zip(*rows))
    x, y = polar.km(lat, lon); c = polar.Canvas(day); c.paint(on_map(c, conc, land) >= 15, polar.PALE); cold = np.isfinite(temp) & (temp < 5) & (temp > -60); warm = matplotlib.colormaps["RdYlBu_r"]
    def dots(ax):
        ax.scatter(x[~cold], y[~cold], s=42, color="#8a8f98", edgecolor=INK, linewidth=.7, zorder=4)
        ax.scatter(x[cold], y[cold], c=temp[cold], cmap=warm, vmin=-40, vmax=0, s=78, edgecolor=INK, linewidth=.9, zorder=5)
    c.done(OUT / "IABP buoys", f"Drifting buoys in the Arctic | {day:%d %b %Y}", "Buoys: IABP, University of Washington · Ice: NSIDC · Land: NASA, NOAA · Snow: IMS · Map: ASIF Charts",
           f"{len(lat)} buoys north of 60°N in the last 3 days. Grey dots: no temperature", box=polar.INNER, scale=(warm, -40, 0, [-40, -30, -20, -10, 0], "°C at the buoy"), more=dots)
    status["buoys"] = {"date": f"{day}", "count": int(len(lat)),
                       "coldest": round(float(np.nanmin(temp[cold])), 1) if cold.any() else None}


# ---------- IMS snow and ice ----------
def ims_map(status):
    """Today's snow and ice over the whole Northern Hemisphere, from the US National Ice Center's analysts (IMS, 24 km)."""
    import gzip
    import matplotlib.patches as mpatches
    day = dt.date.today()
    grid = None
    for _ in range(6):
        url = f"https://noaadata.apps.nsidc.org/NOAA/G02156/24km/{day:%Y}/ims{day:%Y%j}_00UTC_24km_v1.3.asc.gz"
        raw = fetch(url, tries=2)
        if raw:
            rows = [l.strip() for l in gzip.decompress(raw).decode("ascii", "ignore").splitlines()]
            rows = [l for l in rows if len(l) == 1024 and l.isdigit()]
            if len(rows) == 1024:
                grid = np.array([np.frombuffer(r.encode(), dtype=np.uint8) - 48 for r in rows])
                break
        day -= dt.timedelta(days=1)
    if grid is None:
        raise RuntimeError("no IMS file in the last 6 days")
    g = grid[150:874, 150:874]
    colors = ["#0e2238", OCEAN, "#8a917c", "#ffffff", "#cfe6f5"]       # outside, water, land, sea ice, snow
    fig, ax = plt.subplots(figsize=(8.6, 8.9))
    fig.subplots_adjust(top=0.95, bottom=0.07, left=0.02, right=0.98)
    ax.imshow(g, cmap=mcolors.ListedColormap(colors), vmin=-0.5, vmax=4.5, origin="lower", interpolation="nearest")
    frame(ax)
    ax.set_title(f"Snow and ice on the Northern Hemisphere | {day:%d %b %Y}", fontsize=12.5, fontweight="bold", color=INK, pad=10)
    ax.legend(handles=[mpatches.Patch(fc="#ffffff", ec="#999", label="Sea and lake ice"), mpatches.Patch(color="#cfe6f5", label="Snow on land"),
                       mpatches.Patch(color="#8a917c", label="Land without snow")], loc="lower left", fontsize=9, framealpha=.92)
    save(fig, "IMS snow and ice.png", "Data: US National Ice Center / NSIDC, IMS daily snow and ice analysis (24 km) · Map: ASIF Charts",
         "Drawn every day by ice analysts from many satellites.")
    status["ims"] = {"date": f"{day}"}


def main():
    OUT.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    old = OUT / "maps_status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    for name, fn in [("NSIDC maps", nsidc_maps), ("OSI SAF ice type", osi_type_maps), ("OSI SAF ice drift", osi_drift_map),
                     ("This date in other years", past_years), ("IMS snow and ice", ims_map), ("Buoys", buoy_map)]:
        try:
            fn(status)
        except Exception as e:
            print(f"[ice_maps] {name} failed, keeping the previous maps: {e}")
    (CACHE / "_tmp.nc").unlink(missing_ok=True)
    (OUT / "maps_status.json").write_text(json.dumps(status, indent=1))
    print(f"[ice_maps] {status}")


if __name__ == "__main__":
    main()
