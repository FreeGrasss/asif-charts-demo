#!/usr/bin/env python3
"""
Temperature at weather stations around the Arctic and on Antarctica (asked for on the forum, December 2026).

Two sources, both from NOAA and both free to download:
- What the stations report every hour (METAR), from the US National Weather Service. Each run reads the last 24 hours
  and adds them to charts/stations/obs.csv (kept five days); the daily means made from them go into
  charts/stations/daily.csv, which keeps 400 days. That is the 'now' and the last year.
- The long record of each station (GHCN-Daily, NOAA NCEI): the normal for every day of the year (1991-2020) and the
  daily values up to a few weeks ago, and the mean of every year and every month of the record. Read once a month and
  kept in charts/stations/normals.csv, ghcn_recent.csv, annual.csv and monthly.csv (one line a year, twelve months).

- The days of the past year that neither of these has: NOAA's archive of hourly reports (GHCN-Hourly, about five days
  behind). Asked once for each station, and again after a week while days of the last month are missing
  (charts/stations/filled.json); the daily means go into daily.csv.

The daily feed many station pages were built on (NOAA's Global Summary of the Day) stopped in August 2025.
Stations that do not report in the hourly feed (the Russian Arctic coast and islands, Jan Mayen, Vostok and others) are in LATE.

Writes charts/stations/stations.json and two pictures. Run from inside charts/.
"""
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = "stations"
NAVY, BG, RED, BLUE = "#13293d", "#eaf3f8", "#e10600", "#1d4f91"
AGENT = "ASIF Charts (forum.arctic-sea-ice.net companion site)"
METAR = "https://tgftp.nws.noaa.gov/data/observations/metar/cycles/{:02d}Z.TXT"
GHCNH = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/"
GHCN_LIST = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt"
GHCN = "https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/{}.csv"
KEEP_DAYS = 400                   # daily values are kept this long, so the pictures can show a whole year
KEEP_HOURLY = 5                   # the hourly reports themselves only a few days: enough to make the daily means
VERSION = 9                       # raise it to have the normals made again at the next run

# name, place, ICAO code of the hourly reports, WMO number (to find the long record), latitude, longitude, region
STATIONS = [
    ("Alert", "Ellesmere Island, Canada", "CYLT", "71082", 82.50, -62.33, "Arctic"),
    ("Eureka", "Ellesmere Island, Canada", "CWEU", "71917", 79.98, -85.93, "Arctic"),
    ("Longyearbyen", "Svalbard", "ENSB", "01008", 78.25, 15.47, "Arctic"),
    ("Pituffik (Thule)", "North-west Greenland", "BGTL", "04202", 76.53, -68.70, "Arctic"),
    ("Resolute", "Canadian Archipelago", "CYRB", "71924", 74.72, -94.97, "Arctic"),
    ("Utqiaġvik (Barrow)", "Alaska, Beaufort and Chukchi Sea", "PABR", "70026", 71.29, -156.77, "Arctic"),
    ("Deadhorse", "Alaska, Beaufort Sea", "PASC", "70637", 70.19, -148.48, "Arctic", ["DEADHORSE"]),
    ("Tromsø", "Northern Norway", "ENTC", "01025", 69.68, 18.92, "Arctic"),
    ("Norilsk", "Siberia, near the Kara Sea", "UOOO", "23078", 69.31, 87.33, "Arctic", ["NORIL"]),
    ("Ilulissat", "West Greenland, Disko Bay", "BGJN", "04221", 69.24, -51.06, "Arctic", ["ILULISSAT", "JAKOBSHAVN"]),
    ("Cambridge Bay", "Canadian Archipelago", "CYCB", "71925", 69.11, -105.14, "Arctic"),
    ("Murmansk", "Russia, Barents Sea", "ULMM", "22113", 68.78, 32.75, "Arctic"),
    ("Kangerlussuaq", "West Greenland", "BGSF", "04231", 67.01, -50.71, "Arctic", ["KANGERLUSSUAQ", "STROMFJORD"]),
    ("Kotzebue", "Alaska, Chukchi Sea", "PAOT", "70133", 66.88, -162.60, "Arctic"),
    ("Salekhard", "Siberia, on the Ob", "USDD", "23330", 66.59, 66.61, "Arctic"),
    ("Akureyri", "North Iceland", "BIAR", "04063", 65.66, -18.07, "Arctic"),
    ("Kulusuk / Tasiilaq", "East Greenland: reports from Kulusuk airport, long record from Tasiilaq, 20 km away", "BGKK", "04361", 65.57, -37.12, "Arctic", ["KULUSUK", "TASIILAQ", "ANGMAGSSALIK"]),
    ("Anadyr", "Chukotka, Bering Sea", "UHMA", "25563", 64.73, 177.74, "Arctic"),
    ("Nome", "Alaska, Bering Sea", "PAOM", "70200", 64.51, -165.44, "Arctic"),
    ("Nuuk", "South-west Greenland", "BGGH", "04250", 64.19, -51.68, "Arctic"),
    ("Iqaluit", "Baffin Island, Canada", "CYFB", "71909", 63.76, -68.56, "Arctic"),
    ("Yakutsk", "Siberia, the cold pole of the north", "UERR", "24959", 62.09, 129.77, "Arctic"),
    ("Amundsen-Scott", "South Pole", "NZSP", "89009", -90.0, 0.0, "Antarctic"),
    ("McMurdo", "Ross Sea", "NZCM", "89664", -77.85, 166.67, "Antarctic"),
    ("Marambio", "Antarctic Peninsula, Weddell Sea side", "SAWB", "89055", -64.23, -56.72, "Antarctic"),
    ("Frei", "King George Island, off the Antarctic Peninsula", "SCRM", "89056", -62.19, -58.98, "Antarctic"),
]

# Not in the list on purpose: Kunlun (89577), whose thermometer is being buried: its Decembers fell from -32 to -46 degrees in ten years.
# Stations that are not in the hourly feed: their days come from NOAA's archives, some days behind, or stop where those stop
# (the Russian ones on 24 August 2025). They have a code of their own here: W and the WMO number.
LATE = [(name, place, "W" + wmo, wmo, lat, lon, region) for name, place, wmo, lat, lon, region in [
    ("Heiss Island (Krenkel)", "Franz Josef Land, Russia", "20046", 80.60, 58.00, "Arctic"),
    ("Golomyanny", "Severnaya Zemlya, Russia", "20087", 79.55, 90.62, "Arctic"),
    ("Vize Island", "Kara Sea, Russia", "20069", 79.50, 76.98, "Arctic"),
    ("Cape Chelyuskin", "The northern tip of Siberia", "20292", 77.72, 104.30, "Arctic"),
    ("Kotelny Island", "New Siberian Islands, Russia", "21432", 76.00, 137.87, "Arctic"),
    ("Bjørnøya (Bear Island)", "Barents Sea, Norway", "01028", 74.52, 19.02, "Arctic"),
    ("Dikson", "Kara Sea coast, Russia", "20674", 73.50, 80.40, "Arctic"),
    ("Malye Karmakuly", "Novaya Zemlya, Russia", "20744", 72.38, 52.73, "Arctic"),
    ("Tiksi", "Laptev Sea coast, Russia", "21824", 71.58, 128.92, "Arctic"),
    ("Wrangel Island", "Chukchi Sea, Russia", "21982", 70.98, -178.48, "Arctic"),
    ("Jan Mayen", "Greenland Sea, Norway", "01001", 70.93, -8.67, "Arctic"),
    ("Davis", "East Antarctica, coast", "89571", -68.58, 77.95, "Antarctic"),
    ("Mirny", "East Antarctica, coast", "89592", -66.55, 93.02, "Antarctic"),
    ("Casey", "East Antarctica, coast", "89611", -66.28, 110.52, "Antarctic"),
    ("Neumayer", "Weddell Sea, ice shelf", "89002", -70.67, -8.25, "Antarctic"),
    ("Vostok", "High on the East Antarctic ice sheet, the coldest place on Earth", "89606", -78.45, 106.87, "Antarctic"),
    ("Orcadas", "Antarctic Peninsula and islands, Argentina", "88968", -60.74, -44.74, "Antarctic"),
    ("Artigas", "Antarctic Peninsula and islands, Uruguay", "89054", -62.19, -58.90, "Antarctic"),
    ("Bellingshausen", "Antarctic Peninsula and islands, Russia", "89050", -62.20, -58.96, "Antarctic"),
    ("King Sejong", "Antarctic Peninsula and islands, South Korea", "89251", -62.22, -58.78, "Antarctic"),
    ("Great Wall", "Antarctic Peninsula and islands, China", "89058", -62.22, -58.96, "Antarctic"),
    ("Carlini", "Antarctic Peninsula and islands, Argentina", "89053", -62.24, -58.67, "Antarctic"),
    ("Arturo Prat", "Antarctic Peninsula and islands, Chile", "89057", -62.48, -59.66, "Antarctic"),
    ("O'Higgins", "Antarctic Peninsula and islands, Chile", "89059", -63.32, -57.90, "Antarctic"),
    ("Esperanza", "Antarctic Peninsula and islands, Argentina", "88963", -63.40, -57.00, "Antarctic"),
    ("Vernadsky", "Antarctic Peninsula and islands, Ukraine", "89063", -65.25, -64.26, "Antarctic"),
    ("Dumont d'Urville", "East Antarctica, France", "89642", -66.66, 140.00, "Antarctic"),
    ("Mawson", "East Antarctica, Australia", "89564", -67.60, 62.87, "Antarctic"),
    ("Molodezhnaya", "East Antarctica, Russia", "89542", -67.67, 45.84, "Antarctic"),
    ("San Martín", "Antarctic Peninsula and islands, Argentina", "89066", -68.13, -67.10, "Antarctic"),
    ("Syowa", "East Antarctica, Japan", "89532", -69.00, 39.58, "Antarctic"),
    ("Zhongshan", "East Antarctica, China", "89573", -69.37, 76.37, "Antarctic"),
    ("Progress", "East Antarctica, Russia", "89574", -69.38, 76.39, "Antarctic"),
    ("Druzhnaya IV", "East Antarctica, Russia", "89575", -69.75, 73.71, "Antarctic"),
    ("Maitri", "East Antarctica, India", "89514", -70.77, 11.73, "Antarctic"),
    ("Novolazarevskaya", "East Antarctica, Russia", "89512", -70.78, 11.83, "Antarctic"),
    ("SANAE IV", "East Antarctica, South Africa", "89004", -71.67, -2.84, "Antarctic"),
    ("Troll", "East Antarctica, Norway", "89504", -72.01, 2.53, "Antarctic"),
    ("Mario Zucchelli", "Ross Sea, Italy", "89662", -74.69, 164.11, "Antarctic"),
    ("Concordia", "High on the ice sheet, Italy", "89828", -75.10, 123.33, "Antarctic"),
    ("Halley VI", "Weddell Sea, United Kingdom", "89022", -75.57, -25.47, "Antarctic"),
    ("Dome Fuji", "High on the ice sheet, Japan", "89734", -77.32, 39.70, "Antarctic"),
    ("Belgrano II", "Weddell Sea, Argentina", "89034", -77.87, -34.63, "Antarctic"),
]]
STATIONS += LATE
SLOW = {s[2] for s in LATE}


def log(*a):
    print("[stations]", *a, flush=True)


def get(url, t=180, tries=3):
    for i in range(tries):
        r = subprocess.run(["curl", "-s", "-L", "-f", "-m", str(t), "-A", AGENT, url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"could not download {url}")


# ---------------------------------------------------------------- the hourly reports
TEMP = re.compile(r"\s(M?\d\d)/(M?\d\d)?(?=\s|$)")
EXACT = re.compile(r"\sT([01])(\d{3})[01]\d{3}")


def read_cycles():
    wanted = {s[2] for s in STATIONS}
    rows = []
    ok = 0
    for hour in range(24):
        try:
            text = get(METAR.format(hour), t=90, tries=2).decode("latin-1")
            ok += 1
        except Exception as e:
            log(f"hour {hour:02d}: {e}")
            continue
        stamp = None
        for line in text.splitlines():
            if len(line) == 16 and line[4] == "/" and line[13] == ":":
                stamp = line
                continue
            code = line[:4]
            if stamp is None or code not in wanted or len(line) < 12 or line[4] != " ":
                continue
            m = re.match(r"^[A-Z]{4} (\d\d)(\d\d)(\d\d)Z", line)
            if not m:
                continue
            body = line.split(" RMK")[0]
            if " TEMPO" in body:
                body = body.split(" TEMPO")[0]
            t = TEMP.search(body)
            if not t:
                continue
            temp = float(t.group(1).replace("M", "-"))
            exact = EXACT.search(line)
            if exact:
                temp = (-1 if exact.group(1) == "1" else 1) * int(exact.group(2)) / 10
            try:
                filed = dt.datetime.strptime(stamp, "%Y/%m/%d %H:%M")
                day, hh, mm = int(m.group(1)), int(m.group(2)), int(m.group(3))
                when = filed.replace(day=day, hour=hh, minute=mm) if day == filed.day else None
                if when is None:                       # the report is of the day before or after the file stamp
                    for delta in (-1, 1):
                        other = filed + dt.timedelta(days=delta)
                        if other.day == day:
                            when = other.replace(hour=hh, minute=mm)
                if when is None or abs((when - filed).total_seconds()) > 36 * 3600 or not -75 <= temp <= 45:
                    continue
            except ValueError:
                continue
            rows.append((code, when.strftime("%Y-%m-%d %H:%M"), temp))
    log(f"hourly reports: {ok} of 24 files read, {len(rows)} reports of our stations")
    return pd.DataFrame(rows, columns=["icao", "time", "temp"]).drop_duplicates(["icao", "time"])


def update_obs():
    path = os.path.join(OUT, "obs.csv")
    old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=["icao", "time", "temp"])
    new = read_cycles()
    obs = pd.concat([old, new]).drop_duplicates(["icao", "time"], keep="last")
    obs["time"] = pd.to_datetime(obs["time"])
    newest = obs["time"].max()
    if pd.isna(newest):
        raise RuntimeError("no hourly reports at all")
    obs = obs[obs["time"] >= newest - pd.Timedelta(days=KEEP_HOURLY)].sort_values(["icao", "time"])
    out = obs.copy()
    out["time"] = out["time"].dt.strftime("%Y-%m-%d %H:%M")
    out.to_csv(path, index=False)
    return obs, len(new)


def day_means(times, temps, icao):
    """Whole days with reports in at least 12 different hours; the South Pole reports a few times a day, and has no day and night."""
    hourly = pd.Series(np.asarray(temps, dtype=float), index=pd.DatetimeIndex(times))
    hourly = hourly.groupby(hourly.index.floor("h")).mean()
    per_day = hourly.groupby(hourly.index.normalize()).agg(["mean", "count"])
    return per_day[per_day["count"] >= (4 if icao == "NZSP" else 12)]["mean"]


def quarter_means(times, temps):
    """For the archive, where some stations report every three or six hours: every quarter of the day must be there, and counts the same."""
    t = pd.Series(np.asarray(temps, dtype=float), index=pd.DatetimeIndex(times))
    q = t.groupby(t.index.floor("6h")).mean()
    day = q.groupby(q.index.normalize()).agg(["mean", "count"])
    return day[day["count"] == 4]["mean"]


def hourly_ids(listing, icao, wmo, lat, lon):
    """Numbers a station may have in GHCN-Hourly: by its codes first, then whatever stands within some 15 km."""
    near = listing[(listing["LATITUDE"] - lat).abs().lt(0.14) & (((listing["LONGITUDE"] - lon + 180) % 360 - 180).abs() * np.cos(np.radians(lat))).lt(0.14)]
    first = listing[(listing["ICAO"] == icao) | (listing["WMO_ID"].str.zfill(5) == wmo)]
    ids = pd.concat([first[first["ICAO"] == icao], first, near])["GHCN_ID"]
    guess = [c + "I0000" + icao for c in {str(i)[:2] for i in ids}]      # how the archive numbers stations it knows by their airport code
    # 89056, the number of Frei, carries the values of a much warmer place since 2025 (11 degrees when its neighbours have 2)
    return [i for i in dict.fromkeys(list(ids)[:1] + guess + list(ids)) if i != "AYM00089056"][:16]


def fill_year(kept, rec, today, normals):
    """The days of the past year that are missing, from NOAA's archive of hourly reports."""
    path = os.path.join(OUT, "filled.json")
    try:
        asked = json.load(open(path))
    except Exception:
        asked = {}
    year = pd.date_range(today - pd.Timedelta(days=366), today - pd.Timedelta(days=1))
    new, listing, start = [], None, time.time()
    for name, _, icao, wmo, lat, lon, *_ in STATIONS:
        have = set(kept.loc[kept["icao"] == icao, "date"]) | set(rec.loc[rec["icao"] == icao, "date"])
        missing = {d for d in year if d not in have}
        if icao in asked:
            lately = [d for d in missing if d >= today - pd.Timedelta(days=30)]
            if icao in SLOW and not asked[icao].get("days") and (today - pd.Timestamp(asked[icao]["asked"])).days < 14:
                continue                                     # nothing there last time: ask less often
            if not lately or (today - pd.Timestamp(asked[icao]["asked"])).days < (3 if icao in SLOW else 7):
                continue
            missing = set(lately)
        if not missing:
            continue
        if time.time() - start > 420:                          # the rest at the next run
            log("missing days: the other stations at the next run")
            break
        try:
            if listing is None:
                listing = pd.read_csv(io.BytesIO(get(GHCNH + "doc/ghcnh-station-list.csv")), dtype=str)
                listing.columns = [c.strip().lstrip("\ufeff") for c in listing.columns]
                for c in ("LATITUDE", "LONGITUDE"):
                    listing[c] = pd.to_numeric(listing[c], errors="coerce")
                listing[["ICAO", "WMO_ID"]] = listing[["ICAO", "WMO_ID"]].fillna("").apply(lambda c: c.str.strip())
            best, best_id = {}, ""
            for gid in hourly_ids(listing, icao, wmo, lat, lon):
                got = {}
                for y in sorted({d.year for d in missing}):
                    q = subprocess.run(["curl", "-s", "-L", "-f", "-m", "120", "-A", AGENT, f"{GHCNH}access/by-year/{y}/psv/GHCNh_{gid}_{y}.psv"], capture_output=True)
                    if q.returncode or not q.stdout:           # most numbers have no file for this year
                        continue
                    df = pd.read_csv(io.BytesIO(q.stdout), sep="|", usecols=["DATE", "temperature"], low_memory=False)
                    df["temperature"] = pd.to_numeric(df["temperature"], errors="coerce")
                    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
                    df = df.dropna()
                    df = df[df["temperature"].between(-90, 45)]
                    if len(df):
                        got.update({d: round(float(v), 1) for d, v in (day_means(df["DATE"], df["temperature"], icao) if icao == "NZSP" else quarter_means(df["DATE"], df["temperature"])).items() if d in missing})
                # A number can hold another place (Frei: 13 degrees in April) or a neighbour on other ground: compare with the normal.
                if got and normals.get(icao) is not None:
                    off = float(np.mean([v - normals[icao].loc[doy_of(d), "mean"] for d, v in got.items()]))
                    if abs(off) > (3 if len(got) > 200 else 10):
                        log(f"{name}: {gid} is {off:+.1f} degrees from normal over {len(got)} days: not used")
                        continue
                if len(got) > len(best):
                    best, best_id = got, gid
                if len(best) >= 0.9 * len(missing) - 6:
                    break
            new += [(icao, d, v) for d, v in best.items()]
            named = listing.loc[listing["GHCN_ID"] == best_id, "NAME"]
            old = asked.get(icao, {})
            asked[icao] = {"asked": today.strftime("%Y-%m-%d"), "days": old.get("days", 0) + len(best), "id": best_id or old.get("id", ""),
                           "name": str(named.iloc[0]).strip().title() if len(named) else old.get("name", "")}
            log(f"{name}: {len(missing)} days missing, {len(best)} filled from GHCN-Hourly {best_id}")
        except Exception as e:
            log(f"{name}: the archive of hourly reports was not read ({e!r})")
    with open(path, "w") as f:
        json.dump(asked, f, indent=1)
    return pd.DataFrame(new, columns=["icao", "date", "mean"])


# ---------------------------------------------------------------- Greenland: the Danish weather service itself
DMI_URL = "https://opendataapi.dmi.dk/v2/climateData/collections/stationValue/items?stationId={}&parameterId={}&timeResolution=day&datetime={}T00:00:00Z/{}T00:00:00Z&limit=100000"
DMI = {"BGGH": "04250", "BGJN": "04221", "BGSF": "04231", "BGKK": "04360"}      # Nuuk, Ilulissat, Kangerlussuaq, Tasiilaq; open data, CC BY 4.0, no key


def dmi_series(station, parameter, start, end):
    """One value a day; DMI's day runs from 06 to 06 UTC and is named after the day it starts. Days made from only a few reports are left out."""
    out = {}
    for a in range(start.year, end.year + 1, 10):
        first, last = max(start, pd.Timestamp(a, 1, 1)), min(end, pd.Timestamp(a + 9, 12, 31) + pd.Timedelta(days=1))
        for f in json.loads(get(DMI_URL.format(station, parameter, f"{first:%Y-%m-%d}", f"{last:%Y-%m-%d}")))["features"]:
            p = f["properties"]
            d = pd.Timestamp(p["from"][:10])
            need = 20 if d >= end - pd.Timedelta(days=5) else 8            # the newest day may still be running
            if d < end and p.get("validity", True) and (parameter == "acc_precip" or (p.get("noValuesInCalculation") or 0) >= need):
                out[d] = float(p["value"])
    return pd.Series(out, dtype=float).sort_index()


def dmi_record(icao, today):
    col = {n: dmi_series(DMI[icao], p, pd.Timestamp(1950, 1, 1), today) for n, p in (("mean", "mean_temp"), ("TMAX", "max_temp_w_date"), ("TMIN", "min_temp"), ("PRCP", "acc_precip"))}
    df = pd.DataFrame(col).rename_axis("DATE").reset_index()
    df["SNWD"] = np.nan
    return df


def dmi_recent(today):
    """The past year of the Greenland stations, new at every run."""
    rows = []
    for icao, number in DMI.items():
        try:
            s = dmi_series(number, "mean_temp", today - pd.Timedelta(days=KEEP_DAYS), today)
            rows += [(icao, d, round(v, 1), "DMI") for d, v in s.items() if -90 < v < 50]
            log(f"{icao}: {len(s)} days from DMI, to {s.index.max():%Y-%m-%d}")
        except Exception as e:
            log(f"{icao}: DMI not read ({e!r})")
    return pd.DataFrame(rows, columns=["icao", "date", "mean", "source"])


# ---------------------------------------------------------------- this year among all years
NEIGHBOUR = {"SCRM", "BIAR"}        # their past year comes from a station next door (see fill_year): not fair to rank


def year_place(icao, days, norm, today):
    """How warm the year is so far, against the same part of every earlier year. Every day is compared with its own normal first, so
    a few missing days do not tilt the result; a year counts when nine days in ten are there. In January: the whole year before."""
    year, upto = (today.year, doy_of(today) - 1) if doy_of(today) > 31 else (today.year - 1, 365)
    try:
        full = pd.read_csv(os.path.join(OUT, "full", icao + ".csv"), usecols=["date", "mean_C"], parse_dates=["date"]).dropna().set_index("date")["mean_C"]
    except Exception:
        return None
    s = pd.concat([days, full[~full.index.isin(days.index)]]).sort_index()
    k = np.array([doy_of(d) for d in s.index])
    dev = pd.Series(s.values - norm["mean"].reindex(k).values, index=s.index)
    dev = dev[(k <= upto) & (dev.abs().values < 25)]
    g = dev.groupby(dev.index.year).agg(["mean", "count"])
    g = g[g["count"] >= 0.9 * upto]["mean"]
    if year not in g.index or len(g) < 20:
        return None
    others = g.drop(year)
    usual = float(norm["mean"].loc[1:upto].mean())
    return {"year": year, "to": upto, "anomaly": round(float(g[year]), 2), "mean": round(usual + float(g[year]), 1), "place": int((others > g[year]).sum()) + 1, "of": int(len(g)),
            "since": int(g.index.min()), "recent": year - 1991, "missing": sum(y not in g.index for y in range(1991, year)), "warmest": int(others.idxmax()), "warmest_anomaly": round(float(others.max()), 2)}


# ---------------------------------------------------------------- the long records
def save_record(icao, df):
    """The whole record of a station, a line a day, for the downloads. Values that failed one of NOAA's checks are left out."""
    d = df.dropna(subset=["DATE"]).drop_duplicates("DATE").sort_values("DATE")
    for c in ("TMIN", "TMAX", "mean"):
        d[c] = d[c].where((d[c] > -90) & (d[c] < 50))
    d = d.dropna(subset=["TMIN", "TMAX", "mean", "PRCP", "SNWD"], how="all")
    d["source"] = d["source"] if "source" in d else "GHCN-Daily"
    out = pd.DataFrame({"date": d["DATE"].dt.strftime("%Y-%m-%d"), "min_C": d["TMIN"].round(1), "max_C": d["TMAX"].round(1), "mean_C": d["mean"].round(1),
                        "precipitation_mm": d["PRCP"].round(1), "snow_depth_cm": d["SNWD"].round(1), "source": d["source"]})
    os.makedirs(os.path.join(OUT, "full"), exist_ok=True)
    out.to_csv(os.path.join(OUT, "full", icao + ".csv"), index=False)


def build_normals():
    """Once a month: the normal for each day of the year and the latest daily values, from GHCN-Daily."""
    listing = get(GHCN_LIST, t=300).decode("latin-1").splitlines()
    by_wmo = {}
    for line in listing:
        wmo = line[80:85].strip()
        if wmo:
            by_wmo.setdefault(wmo, []).append(line[:11])
    normals, recent, annual, monthly, info = [], [], [], [], {}
    for name, place, icao, wmo, lat, lon, region, *hints in STATIONS:
        best = None
        ids = list(by_wmo.get(wmo, []))
        for hint in (hints[0] if hints else []):
            ids += [l[:11] for l in listing if hint in l[41:71].upper() and abs(float(l[12:20]) - lat) < 1.5 and l[:11] not in ids][:4]
        for gid in ids:
            try:
                df = pd.read_csv(io.BytesIO(get(GHCN.format(gid), t=300)), usecols=lambda c: c == "DATE" or c.replace("_ATTRIBUTES", "") in ("TMAX", "TMIN", "TAVG", "PRCP", "SNWD"), low_memory=False)
            except Exception as e:
                log(f"{name}: {gid} not read ({e})")
                continue
            df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
            for c in ("TMAX", "TMIN", "TAVG", "PRCP", "SNWD"):   # tenths of a degree, tenths of a mm, snow depth in mm (so: cm)
                df[c] = pd.to_numeric(df[c], errors="coerce") / 10 if c in df else np.nan
                if c + "_ATTRIBUTES" in df:                 # second field: NOAA's quality flag; anything there means the value failed a check
                    flag = df[c + "_ATTRIBUTES"].astype(str).str.split(",").str[1].fillna("")
                    df.loc[flag.str.strip() != "", c] = np.nan
            df["mean"] = df["TAVG"].where(df["TAVG"].notna(), (df["TMAX"] + df["TMIN"]) / 2)
            s = df.dropna(subset=["DATE", "mean"]).set_index("DATE")["mean"]
            s = s[(s > -90) & (s < 50)]
            base = s[(s.index.year >= 1991) & (s.index.year <= 2020)]
            if best is None or len(base) > len(best[1]):
                best = (gid, base, s, df)
        if icao in DMI:                                      # Greenland: the days NOAA does not have, from the Danish weather service
            try:
                more = dmi_record(icao, pd.Timestamp.utcnow().tz_localize(None).normalize())
                mine = more.dropna(subset=["mean"]).set_index("DATE")["mean"]
                mine = mine[(mine > -90) & (mine < 50)]
                gid, _, s, df = best or ("DMI " + DMI[icao], None, pd.Series(dtype=float), pd.DataFrame(columns=more.columns))
                both = (mine - s).dropna()
                if len(both) and abs(both.mean()) > 1:
                    raise RuntimeError(f"differs {both.mean():+.1f} degrees from NOAA's record")
                s = pd.concat([s, mine[~mine.index.isin(s.index)]]).sort_index()
                df = df.dropna(subset=["mean"]) if len(df) else df
                df = pd.concat([x for x in (df.assign(source="GHCN-Daily"), more[~more["DATE"].isin(df["DATE"])].assign(source="DMI")) if len(x)])
                best = (gid, s[(s.index.year >= 1991) & (s.index.year <= 2020)], s, df)
                log(f"{name}: {(df['source'] == 'DMI').sum()} days added from DMI; {len(both)} days in both, DMI {both.mean() if len(both) else 0:+.2f} degrees")
            except Exception as e:
                log(f"{name}: DMI's record not used ({e!r})")
        if best is None or len(best[1]) < 3650:
            log(f"{name}: no long record found (WMO {wmo})")
            continue
        gid, base, s, whole = best
        doy = base.index.dayofyear - ((base.index.is_leap_year) & (base.index.month > 2)).astype(int)
        doy = np.where((base.index.month == 2) & (base.index.day == 29), 59, doy)
        g = pd.Series(base.values, index=doy).groupby(level=0)
        stats = pd.DataFrame({"mean": g.mean(), "low": g.quantile(0.1), "high": g.quantile(0.9)}).reindex(range(1, 366)).interpolate(limit_direction="both")
        # a running mean of 15 days, around the turn of the year too
        wrap = pd.concat([stats.iloc[-15:], stats, stats.iloc[:15]])
        smooth = wrap.rolling(15, center=True, min_periods=8).mean().iloc[15:-15]
        for d, r in smooth.iterrows():
            normals.append((icao, int(d), round(r["mean"], 2), round(r["low"], 2), round(r["high"], 2)))
        last = s[s.index >= s.index.max() - pd.Timedelta(days=KEEP_DAYS)]
        # A station number is sometimes reused for another place: if the latest values sit far from this station's
        # own normal on average, they are not this station (seen for Frei in December 2026) and are left out.
        off = float(np.mean([v - smooth.loc[doy_of(d), "mean"] for d, v in last.items()])) if len(last) else 0.0
        if abs(off) > 8:
            log(f"{name}: latest values of the long record are {off:+.1f} degrees from normal on average: not used")
            s = s[s.index < last.index.min()]                 # nor in the means of the months and years
            whole = whole[whole["DATE"] < last.index.min()]
        elif s.index.max() > pd.Timestamp.utcnow().tz_localize(None) - pd.Timedelta(days=200):
            recent += [(icao, d.strftime("%Y-%m-%d"), round(v, 1)) for d, v in last.items()]
        per_year = s.groupby(s.index.year).agg(["mean", "count"])
        annual += [(icao, int(y), round(float(r["mean"]), 2)) for y, r in per_year.iterrows() if r["count"] >= 350 and y < pd.Timestamp.utcnow().year]   # never the running year
        per_month = s.groupby([s.index.year, s.index.month]).agg(["mean", "count"])
        per_month = per_month[per_month["count"] >= 25]["mean"].unstack().reindex(columns=range(1, 13))
        monthly += [[icao, int(y)] + ["" if pd.isna(v) else round(float(v), 1) for v in r] for y, r in per_month.iterrows()]
        save_record(icao, whole)
        info[icao] = {"ghcn": gid, "years": int(base.index.year.nunique()), "ghcn_last": s.index.max().strftime("%Y-%m-%d")}
        log(f"{name}: {gid}, {info[icao]['years']} years in 1991-2020, long record to {info[icao]['ghcn_last']}")
    if not normals:
        raise RuntimeError("no long record could be read")
    pd.DataFrame(normals, columns=["icao", "doy", "mean", "low", "high"]).to_csv(os.path.join(OUT, "normals.csv"), index=False)
    pd.DataFrame(recent, columns=["icao", "date", "mean"]).to_csv(os.path.join(OUT, "ghcn_recent.csv"), index=False)
    pd.DataFrame(annual, columns=["icao", "year", "mean"]).to_csv(os.path.join(OUT, "annual.csv"), index=False)
    pd.DataFrame(monthly, columns=["icao", "year"] + [f"m{m}" for m in range(1, 13)]).to_csv(os.path.join(OUT, "monthly.csv"), index=False)
    with open(os.path.join(OUT, "normals_info.json"), "w") as f:
        json.dump({"made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"), "version": VERSION, "stations": info}, f, indent=1)


def normals_fresh():
    try:
        saved = json.load(open(os.path.join(OUT, "normals_info.json")))
        made = saved["made"]
        return saved.get("version") == VERSION and (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.datetime.strptime(made, "%Y-%m-%d")).days < 30 \
            and os.path.exists(os.path.join(OUT, "normals.csv"))
    except Exception:
        return False


def doy_of(d):
    d = pd.Timestamp(d)
    if d.month == 2 and d.day == 29:
        return 59
    return d.dayofyear - (1 if d.is_leap_year and d.month > 2 else 0)


# ---------------------------------------------------------------- pictures
def panel(ax, name, days, norm, last_day, show_from):
    ax.set_facecolor(BG)
    ax.grid(True, linestyle="--", alpha=0.5)
    dates = pd.date_range(show_from, last_day)
    if norm is not None:
        n = norm.reindex([doy_of(d) for d in dates])
        ax.fill_between(dates, n["low"].values, n["high"].values, color="#c7e3ef", label="Usual range (1991-2020)")
        ax.plot(dates, n["mean"].values, color=NAVY, lw=1, label="Normal")
    part = days[days.index >= show_from]
    line = part.reindex(pd.date_range(part.index.min(), part.index.max())) if len(part) else part     # gaps stay gaps
    ax.plot(line.index, line.values, color=RED, lw=1.1, label="Daily mean")
    if len(part):
        ax.plot(part.index[-1], part.values[-1], "o", color=RED, ms=3.5)
    ax.axhline(0, color="#5b1a8c", lw=0.7, linestyle="dashed")
    ax.set_title(name, fontsize=9.5, fontweight="bold", color=NAVY, loc="left", pad=3)
    ax.tick_params(labelsize=7.5)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(show_from, last_day + pd.Timedelta(days=3))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def picture(region, rows, daily, normals, last_day):
    rows = [r for r in rows if len(daily.get(r["icao"], [])) and (daily[r["icao"]].index >= last_day - pd.Timedelta(days=365)).sum() >= 5]
    if not rows:
        return
    n = len(rows)
    cols = 4 if n > 4 else n
    lines = int(np.ceil(n / cols))
    fig, axes = plt.subplots(lines, cols, figsize=(13.2, 2.35 * lines + (0.9 if lines > 1 else 1.3)), squeeze=False)   # always the full width: title and legend share the top line
    show_from = last_day - pd.Timedelta(days=365)
    for ax, r in zip(axes.ravel(), rows):
        panel(ax, r["name"], daily.get(r["icao"], pd.Series(dtype=float)), normals.get(r["icao"]), last_day, show_from)
    for ax in axes.ravel()[n:]:
        ax.set_axis_off()
    handles, labels = axes.ravel()[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=3, fontsize=8, frameon=False, bbox_to_anchor=(0.995, 0.995))
    fig.suptitle(f"{region} stations: the last twelve months day by day, °C, to {last_day:%-d %B %Y}", fontweight="bold", color=NAVY, fontsize=13, x=0.01, ha="left")
    fig.text(0.99, 0.004, "Daily means of the hourly reports (NOAA NWS, GHCN-Hourly) and the long station records (GHCN-Daily). North to south. ASIF Charts",
             ha="right", va="bottom", fontsize=7.5, style="italic", color="#4a5b6a")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97 if lines > 2 else 0.93 if lines == 2 else 0.9))
    fig.savefig(os.path.join(OUT, f"{region} stations.png"), dpi=150, facecolor="white")
    plt.close(fig)


def long_records(rows, annual):
    """The mean of every year of each station's record, with a ten-year running mean."""
    rows = [r for r in rows if (annual["icao"] == r["icao"]).sum() >= 30]
    if not rows:
        return None
    cols = 4
    lines = int(np.ceil(len(rows) / cols))
    fig, axes = plt.subplots(lines, cols, figsize=(13.2, 2.3 * lines + 0.9), squeeze=False)
    for ax, r in zip(axes.ravel(), rows):
        a = annual[annual["icao"] == r["icao"]].set_index("year")["mean"].sort_index()
        full = a.reindex(range(int(a.index.min()), int(a.index.max()) + 1))
        ax.set_facecolor(BG)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.plot(full.index, full.values, color="#7f9bb3", lw=0.9, marker="o", ms=1.8, label="Year")
        ax.plot(full.index, full.rolling(10, min_periods=7).mean().values, color=RED, lw=1.8, label="Ten-year mean")
        ax.set_title(f"{r['name']}, since {int(a.index.min())}", fontsize=9.5, fontweight="bold", color=NAVY, loc="left", pad=3)
        ax.tick_params(labelsize=7.5)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    for ax in axes.ravel()[len(rows):]:
        ax.set_axis_off()
    handles, labels = axes.ravel()[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=2, fontsize=8, frameon=False, bbox_to_anchor=(0.995, 0.995))
    last = int(annual["year"].max())
    fig.suptitle(f"The long records: mean temperature of every year, °C, to {last}", fontweight="bold", color=NAVY, fontsize=13, x=0.01, ha="left")
    fig.text(0.99, 0.004, "Years with at least 350 days of data. Each panel has its own scale. Data: NOAA GHCN-Daily. North to south. ASIF Charts",
             ha="right", va="bottom", fontsize=7.5, style="italic", color="#4a5b6a")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97 if lines > 2 else 0.93))
    fig.savefig(os.path.join(OUT, "Long records.png"), dpi=150, facecolor="white")
    plt.close(fig)
    return len(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    if not normals_fresh():
        try:
            build_normals()
        except Exception as e:
            log(f"long records not renewed: {e!r}")
    obs, n_new = update_obs()
    try:
        norm_all = pd.read_csv(os.path.join(OUT, "normals.csv"))
        normals = {k: g.set_index("doy")[["mean", "low", "high"]] for k, g in norm_all.groupby("icao")}
    except Exception:
        normals = {}
    try:
        rec = pd.read_csv(os.path.join(OUT, "ghcn_recent.csv"), parse_dates=["date"])
    except Exception:
        rec = pd.DataFrame(columns=["icao", "date", "mean"])
    try:
        info = json.load(open(os.path.join(OUT, "normals_info.json")))["stations"]
    except Exception:
        info = {}
    newest = obs["time"].max()
    today = newest.normalize()
    # our own daily means, built up run by run: whole days with reports in at least 12 different hours
    dpath = os.path.join(OUT, "daily.csv")
    try:
        kept = pd.read_csv(dpath, parse_dates=["date"])
    except Exception:
        kept = pd.DataFrame(columns=["icao", "date", "mean"])
    fresh = []
    for icao, g in obs.groupby("icao"):
        for d, v in day_means(g["time"], g["temp"], icao).items():
            if d < today:
                fresh.append((icao, d, round(float(v), 1)))
    kept = pd.concat([kept, pd.DataFrame(fresh, columns=["icao", "date", "mean"])]).drop_duplicates(["icao", "date"], keep="last")
    kept["date"] = pd.to_datetime(kept["date"])
    try:
        kept = pd.concat([kept, fill_year(kept, rec, today, normals)]).drop_duplicates(["icao", "date"], keep="first")
        kept["date"] = pd.to_datetime(kept["date"])
    except Exception as e:
        log(f"the missing days were not filled: {e!r}")
    danish = dmi_recent(today)                               # goes before our own: the same thermometer as the long record
    if "source" not in kept:
        kept["source"] = ""
    kept = pd.concat([danish, kept]).drop_duplicates(["icao", "date"], keep="first")
    kept["date"], kept["source"] = pd.to_datetime(kept["date"]), kept["source"].fillna("")
    kept = kept[kept["date"] >= today - pd.Timedelta(days=KEEP_DAYS)].sort_values(["icao", "date"])
    kept.to_csv(dpath, index=False)
    try:                                                     # when each station was last heard from, also when that is long ago
        heard = {x["icao"]: x.get("last_report") for x in json.load(open(os.path.join(OUT, "stations.json")))["stations"]}
    except Exception:
        heard = {}
    try:
        filled = json.load(open(os.path.join(OUT, "filled.json")))
    except Exception:
        filled = {}
    rows, daily = [], {}
    for name, place, icao, wmo, lat, lon, region, *_ in STATIONS:
        o = obs[obs["icao"] == icao].set_index("time")["temp"]
        # daily means of our own hourly reports: whole days with reports in at least 12 different hours
        hourly = o.groupby(o.index.floor("h")).mean()
        own = kept[kept["icao"] == icao].set_index("date")["mean"]
        long = rec[rec["icao"] == icao].set_index("date")["mean"]
        days = pd.concat([long[~long.index.isin(own.index)], own]).sort_index()
        days = days[days.index >= today - pd.Timedelta(days=KEEP_DAYS)]
        if normals.get(icao) is not None and len(days):      # a daily value 25 degrees from normal is a fault, not weather
            usual = np.array([normals[icao].loc[doy_of(d), "mean"] for d in days.index])
            days = days[np.abs(days.values - usual) < 25]
        daily[icao] = days
        norm = normals.get(icao)
        row = {"name": name, "place": place, "icao": icao, "lat": lat, "lon": lon, "region": region,
               "record_years": info.get(icao, {}).get("years")}
        row["last_report"] = o.index[-1].strftime("%Y-%m-%d %H:%M") if len(o) else heard.get(icao)
        if filled.get(icao, {}).get("days"):
            row["filled"] = {k: filled[icao][k] for k in ("days", "id", "name")}
        last = o[o.index >= newest - pd.Timedelta(hours=6)]
        if len(last):
            row.update({"now": round(float(last.iloc[-1]), 1), "now_time": last.index[-1].strftime("%Y-%m-%d %H:%M")})
        day24 = o[o.index >= newest - pd.Timedelta(hours=24)]
        if len(day24) >= 6:
            row.update({"low24": round(float(day24.min()), 1), "high24": round(float(day24.max()), 1), "mean24": round(float(hourly[hourly.index >= newest - pd.Timedelta(hours=24)].mean()), 1)})
        if norm is not None:
            nn = float(norm.loc[doy_of(today), "mean"])
            row["normal"] = round(nn, 1)
            if "mean24" in row:
                row["anomaly24"] = round(row["mean24"] - nn, 1)
            month = days[(days.index.year == today.year) & (days.index.month == today.month)]
            if len(month) >= 3:
                mn = float(np.mean([norm.loc[doy_of(d), "mean"] for d in month.index]))
                row.update({"month_mean": round(float(month.mean()), 1), "month_days": int(len(month)), "month_anomaly": round(float(month.mean()) - mn, 1)})
            f = filled.get(icao, {})                         # weeks of the year from the station next door: not fair to rank either
            if icao not in NEIGHBOUR and not (f.get("days", 0) > 30 and f.get("id", "").startswith("AY") and wmo not in f["id"]):
                try:
                    place = year_place(icao, days, norm, today)
                    if place:
                        row["year"] = place
                except Exception as e:
                    log(f"{name}: this year not placed ({e!r})")
        n_dmi = int((kept[kept["icao"] == icao]["source"] == "DMI").sum())
        if n_dmi:
            row["dmi"] = n_dmi
        if icao in SLOW:                                     # not in the hourly feed: the newest day there is
            row["late"] = True
            row["wmo"] = wmo
            got = days
            if not len(got):
                try:
                    got = pd.read_csv(os.path.join(OUT, "full", icao + ".csv"), usecols=["date", "mean_C"], parse_dates=["date"]).dropna().set_index("date")["mean_C"]
                except Exception:
                    got = days
            if len(got):
                d = got.index.max()
                row.update({"last_day": d.strftime("%Y-%m-%d"), "last_mean": round(float(got.loc[d]), 1)})
                week = got[got.index > d - pd.Timedelta(days=30)]
                if norm is not None and len(week) >= 20:
                    row["last30"] = round(float(week.mean()), 1)
                    row["last30_anomaly"] = round(float(np.mean([v - norm.loc[doy_of(x), "mean"] for x, v in week.items()])), 1)
                    row["last_normal"] = round(float(norm.loc[doy_of(max(week)), "mean"]), 1)          # the normal of the newest day itself, for the map
        rows.append(row)                                     # a silent station stays in the table, with a red light
    rows.sort(key=lambda r: -r["lat"])
    for region in ("Arctic", "Antarctic"):
        part = [r for r in rows if r["region"] == region]
        if part:
            try:
                picture(region, part, daily, normals, today - pd.Timedelta(days=1))
            except Exception as e:
                log(f"picture for {region}: {e!r}")
    try:
        n_long = long_records(rows, pd.read_csv(os.path.join(OUT, "annual.csv")))
        log(f"long records drawn for {n_long} stations")
    except Exception as e:
        log(f"long records: {e!r}")
    reporting = [r for r in rows if "now" in r]
    with open(os.path.join(OUT, "stations.json"), "w") as f:
        json.dump({"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "newest_report": newest.strftime("%Y-%m-%d %H:%M"),
                   "month": today.strftime("%B"), "stations": rows}, f, indent=1)
    cold = min(reporting, key=lambda r: r["now"]) if reporting else None
    log(f"{len(reporting)} of {len(STATIONS) - len(LATE)} stations reporting, {n_new} new reports; coldest now: {cold['name']} {cold['now']} °C" if cold else "no station reporting")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"failed, keeping the previous output: {e!r}")
