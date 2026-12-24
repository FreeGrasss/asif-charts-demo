"""Drifting buoys of the International Arctic Buoy Programme (IABP), for buoys.html.

Writes (run from inside charts/):
  buoys/Buoy tracks 30 days.png   where every buoy on the ice went in the last 30 days
  buoys/Buoy tracks 90 days.png   the same for 90 days
  buoys/tracks.csv                one position a day for every buoy, the last 100 days (our own summary: a day is downloaded only once)
  buoys/buoys.json                the buoys for the table on the page (name, owner, position, drift, temperature, pressure)

Source: IABP, University of Washington: one file a day with every report of every buoy (Daily_Full_Res_Data),
and the current table for names and owners.
"""
import datetime as dt
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import ice_maps

OUT = Path("buoys")
INK = "#13293d"
DAILY = "https://iabp.apl.uw.edu/Data_Products/Daily_Full_Res_Data/Arctic/FR_{day:%Y%m%d}.dat"
TABLE = "https://iabp.apl.uw.edu/TABLES/ArcticTable_Current.txt"
KEEP = 100
CREDIT = "Data: International Arctic Buoy Programme (IABP), University of Washington · Ice: NSIDC · Map: ASIF Charts"


def one_day(day):
    """The last report of every buoy on one day."""
    df = pd.read_csv(io.BytesIO(ice_maps.fetch(DAILY.format(day=day))), sep=";", dtype={"BuoyID": str}, na_values=["NA", "-999", "-999.00"])
    df.columns = [c.strip() for c in df.columns]
    for c in ("BP", "Ts", "Ta"):
        if c not in df:
            df[c] = np.nan
    df = df[(df.Lat >= 55) & (df.Lat <= 90) & (df.Lon.abs() <= 360)].sort_values("POS_DOY")
    last = df.groupby("BuoyID").tail(1)
    out = pd.DataFrame({"date": day.isoformat(), "id": last.BuoyID.str.strip(), "lat": last.Lat.round(4), "lon": last.Lon.round(4),
                        "bp": last.BP.where((last.BP > 900) & (last.BP < 1080)).round(1),
                        "ts": last.Ts.where(last.Ts.abs() < 60).round(1), "ta": last.Ta.where(last.Ta.abs() < 70).round(1)})
    return out


def grid(lat, lon):
    """Position on the NSIDC 25 km polar stereographic grid (true at 70°N, 45°W straight down), as in ice_maps.buoy_map."""
    r = 6371.0 * (1 + np.sin(np.deg2rad(70))) * np.tan(np.deg2rad(90 - np.asarray(lat, float)) / 2)
    a = np.deg2rad(np.asarray(lon, float) + 45)
    return (r * np.sin(a) + 3850) / 25, (5850 + r * np.cos(a)) / 25


def km(lat1, lon1, lat2, lon2):
    p1, p2 = np.deg2rad(lat1), np.deg2rad(lat2)
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.deg2rad(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(h))


def track_map(tracks, days, conc, land, ice_day):
    end = tracks.date.max()
    start = (pd.Timestamp(end) - pd.Timedelta(days=days)).date().isoformat()
    sel = tracks[tracks.date >= start]
    fig, ax = ice_maps.base_map(land, f"Where the buoys drifted: the last {days} days | to {pd.Timestamp(end):%d %b %Y}")
    ax.imshow(np.where(conc >= 15, 1, np.nan), cmap=mcolors.ListedColormap(["#e8eef2"]), interpolation="nearest")
    cmap = plt.get_cmap("turbo")
    shown, far = 0, []
    for k, (bid, g) in enumerate(sel.groupby("id")):
        g = g.sort_values("date")
        if len(g) < 3 or g.lat.iloc[-1] < 66 or g.date.iloc[-1] < (pd.Timestamp(end) - pd.Timedelta(days=3)).date().isoformat():
            continue
        step = km(g.lat.values[:-1], g.lon.values[:-1], g.lat.values[1:], g.lon.values[1:])
        gap = np.diff(pd.to_datetime(g.date).values).astype("timedelta64[D]").astype(int)
        if (step / np.maximum(gap, 1) > 90).any():                 # more than 90 km a day: a position error or a buoy on a ship
            continue
        col, row = grid(g.lat, g.lon)
        colour = cmap((sum(ord(ch) * (i + 3) for i, ch in enumerate(bid)) % 97) / 96)     # the same colour for a buoy on every run
        ax.plot(col, row, color=colour, lw=1.5, alpha=.9, zorder=4)
        ax.scatter(col[-1:], row[-1:], s=22, color=colour, edgecolor=INK, linewidth=.6, zorder=5)
        shown += 1
        far.append(float(step.sum()))
    ax.set_xlim(40, land.shape[1] - 30)
    ax.set_ylim(land.shape[0] - 110, 60)
    ice_maps.OUT, old = OUT, ice_maps.OUT
    try:
        ice_maps.save(fig, f"Buoy tracks {days} days.png", CREDIT,
                      f"{shown} buoys north of 66°N. The dot is where a buoy is now, the line where it came from. Pale: ice cover on {ice_day:%d %b}.")
    finally:
        ice_maps.OUT = old
    return shown, (round(float(np.median(far))) if far else None)


def base_picture(conc, land):
    """A bare map without title or margins, for the page to draw one buoy's track on. Returns where it sits on the grid."""
    c0, c1, r0, r1 = 40, land.shape[1] - 30, 60, land.shape[0] - 110
    rgb = np.empty(land.shape + (3,), np.uint8)
    rgb[:] = (203, 222, 235)                                   # open water
    rgb[np.nan_to_num(conc) >= 15] = (244, 247, 249)           # ice
    yy, xx = np.ogrid[:land.shape[0], :land.shape[1]]
    rgb[np.isnan(conc) & (np.hypot(xx - 154, yy - 234) < 10)] = (244, 247, 249)     # the small circle at the Pole the satellite cannot see
    rgb[np.asarray(land, bool)] = (176, 170, 158)              # land
    part = rgb[r0:r1, c0:c1]
    from PIL import Image
    Image.fromarray(part).resize((part.shape[1] * 4, part.shape[0] * 4), Image.BILINEAR).save(OUT / "Buoy base map.png")
    return {"file": "Buoy base map.png", "col0": c0, "col1": c1, "row0": r0, "row1": r1}


def broken_sensors(rows):
    """A thermometer that is far from all its neighbours is broken, or lies in a warm room: leave its temperature out, and say so ("odd"). The same for a pressure that no weather map has."""
    warm = [r for r in rows if r["active"] and r["temp"] is not None]
    for r in rows:
        if r["pressure"] is not None and not 935 <= r["pressure"] <= 1070:
            r["pressure"] = None
    for r in warm:
        near = sorted((float(km(r["lat"], r["lon"], q["lat"], q["lon"])), q["temp"]) for q in warm if q is not r)[:9]
        near = [t for d, t in near if d < 1200]
        gap = r["temp"] - float(np.median(near)) if len(near) >= 4 else 0
        if not -22 <= gap <= 18 or r["ice"] and gap > 10 and r["temp"] > 5:
            r["odd"] = r["temp"]
    for r in warm:
        if "odd" in r:
            r["temp"] = None
    print("[buoys] thermometers left out:", [(r["name"], r["type"], r["odd"]) for r in warm if "odd" in r])


def main():
    OUT.mkdir(exist_ok=True)
    f = OUT / "tracks.csv"
    cols = ["date", "id", "lat", "lon", "bp", "ts", "ta"]
    tracks = pd.read_csv(f, dtype={"id": str, "date": str}) if f.exists() else pd.DataFrame(columns=cols)
    today = dt.datetime.now(dt.timezone.utc).date()
    have = set(tracks.date)
    new = []
    for back in range(KEEP, 0, -1):
        day = today - dt.timedelta(days=back)
        if day.isoformat() in have:
            continue
        try:
            new.append(one_day(day))
        except Exception as e:
            print(f"[buoys] {day}: {str(e)[:80]}")
    if new:
        tracks = pd.concat([tracks] + new, ignore_index=True)
    tracks = tracks[tracks.date >= (today - dt.timedelta(days=KEEP)).isoformat()].sort_values(["date", "id"])
    for c in ("lat", "lon", "bp", "ts", "ta"):
        tracks[c] = pd.to_numeric(tracks[c], errors="coerce")
    tracks.to_csv(f, index=False)
    if tracks.empty:
        raise RuntimeError("no buoy positions")
    ice_day, (conc, land) = ice_maps.latest_nsidc()
    status = {"through": tracks.date.max(), "days": int(tracks.date.nunique())}
    for days in (30, 90):
        status[f"shown_{days}"], status[f"median_km_{days}"] = track_map(tracks, days, conc, land, ice_day)

    # the table on the page: every buoy on the ice now, with its name and owner where IABP lists them
    names = {}
    try:
        for line in ice_maps.fetch(TABLE).decode("utf-8", "replace").splitlines():
            p = line.split(";")
            if len(p) > 5:
                names[p[0].strip()] = {"type": p[3].strip(), "owner": p[4].strip(), "name": p[5].strip()}
    except Exception as e:
        print(f"[buoys] names: {e}")
    end = tracks.date.max()
    month = (pd.Timestamp(end) - pd.Timedelta(days=30)).date().isoformat()
    rows = []
    for bid, g in tracks[tracks.date >= month].groupby("id"):
        g = g.sort_values("date")
        last = g.iloc[-1]
        if last.lat < 66:
            continue
        # green light: heard from in the last two days. Red: silent since, but it reported in the last 30 days
        active = last.date >= (pd.Timestamp(end) - pd.Timedelta(days=2)).date().isoformat()
        whole = tracks[tracks.id == bid]
        step = km(g.lat.values[:-1], g.lon.values[:-1], g.lat.values[1:], g.lon.values[1:]) if len(g) > 1 else np.array([0.0])
        if len(g) > 1 and (step > 180).any():
            continue
        n = names.get(bid, {})
        num = lambda v: None if pd.isna(v) else float(v)
        col, row = grid(last.lat, last.lon)                     # is there ice under it? (ships and open-water drifters report here too)
        r_, c_ = int(round(float(row))), int(round(float(col)))
        on_ice = bool(0 <= r_ < conc.shape[0] and 0 <= c_ < conc.shape[1] and np.nan_to_num(conc[r_, c_]) >= 15)
        rows.append({"id": bid, "active": bool(active), "last": last.date, "first": whole.date.min(), "days_known": int(whole.date.nunique()),
                     "ice": on_ice, "name": n.get("name", ""), "owner": n.get("owner", ""), "type": n.get("type", ""),
                     "lat": round(float(last.lat), 2), "lon": round((float(last.lon) + 180) % 360 - 180, 2), "days": int(len(g)),
                     "path_km": round(float(step.sum())), "net_km": round(float(km(g.lat.iloc[0], g.lon.iloc[0], last.lat, last.lon))),
                     "temp": num(last.ta) if not pd.isna(last.ta) else num(last.ts), "pressure": num(last.bp)})
    # the same buoy is sometimes listed under two numbers: keep the one with a name
    rows.sort(key=lambda r: (not r["active"], not r["name"], -r["lat"]))
    seen, unique = set(), []
    for r in rows:
        spot = (round(r["lat"], 2), round(r["lon"], 2))
        if spot not in seen:
            seen.add(spot)
            unique.append(r)
    rows = sorted(unique, key=lambda r: -r["lat"])
    broken_sensors(rows)
    live = [r for r in rows if r["active"]]
    status["buoys"] = len(live)
    status["silent"] = len(rows) - len(live)
    status["on_ice"] = sum(1 for r in live if r["ice"])
    drift = [r["path_km"] for r in live if r["ice"] and r["days"] >= 25]
    try:
        status["base"] = base_picture(conc, land)
    except Exception as e:
        print(f"[buoys] base map: {e}")
    status["median_km_30_ice"] = round(float(np.median(drift))) if drift else None
    (OUT / "buoys.json").write_text(json.dumps({"status": status, "buoys": rows}, indent=1))
    print(f"[buoys] {status}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[buoys] failed, keeping the previous charts: {e}")
