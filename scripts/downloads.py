#!/usr/bin/env python3
"""The list of files visitors can download (data.html). Run from the charts folder, after all other scripts.

CATALOGUE says what is in every file; this script adds the period, the number of lines and the size, and writes
downloads.json. To offer another file, save it from its own script and add a line here. A file that is missing is left out.
"""
import json
import os
import re

NSIDC, OSI = "https://nsidc.org/data/seaice_index", "https://osi-saf.eumetsat.int/products/osi-420"
JAXA, NCEI = "https://ads.nipr.ac.jp/vishop/", "https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily"
ALL5 = [["JAXA", JAXA], ["NSIDC", NSIDC], ["EUMETSAT OSI SAF", OSI]]
ANALYZER = [["Climate Reanalyzer", "https://climatereanalyzer.org/"]]
GML = [["NOAA GML", "https://gml.noaa.gov/ccgg/trends/"]]
AVG = "NSIDC's area is a 5-day trailing average: that is how NSIDC gives it in the file it comes from."
HOLE = " It is the sum of NSIDC's 14 seas plus the hole around the Pole that the satellites cannot see (1.19 million km² to 20 August 1987, 310,770 km² to 2007, 29,234 km² to 2024, 63,779 km² since)."

# (group, [(file, name, what is in it, sources)])
CATALOGUE = [
    ("Sea ice extent and area", [
        ("records/arctic_daily.csv", "Arctic, all sources side by side", "Extent and area per day in km²: JAXA, NSIDC and OSI SAF. " + AVG + HOLE, ALL5),
        ("records/antarctic_daily.csv", "Antarctic, all sources side by side", "The same for the Antarctic. " + AVG, ALL5),
        ("records/global_daily.csv", "Global, all sources side by side", "Arctic and Antarctic added up, for the days that have both. " + AVG + " It includes the hole around the North Pole, as in the Arctic file.", ALL5),
        ("more/bremen_extent.csv", "Arctic extent, University of Bremen", "Per day in km². Days on which Bremen's file misses part of the ice are left out.", [["University of Bremen", "https://seaice.uni-bremen.de/"]]),
        ("more/bremen_area.csv", "Arctic area, University of Bremen", "Per day in km². Days on which Bremen's file misses part of the ice are left out.", [["University of Bremen", "https://seaice.uni-bremen.de/"]]),
        ("more/masie.csv", "Arctic extent, MASIE", "Per day in km², from the 4 km ice charts.", [["NSIDC / US National Ice Center", "https://nsidc.org/data/masie"]]),
        ("history/sea_ice_since_1850.csv", "Arctic extent since 1850", "Per month in million km²: the reconstruction of Walsh et al., which ends in 2017.", [["NSIDC", "https://nsidc.org/data/g10010"]]),
    ]),
    ("The seas of the Arctic", [
        ("regional/regional_seas_nsidc_5day_average.csv", "14 seas, NSIDC", "Extent and area of every sea per day in km². In this file NSIDC gives 5-day trailing averages for both, also for the extent. (NSIDC's extent of the whole Arctic comes from another file and is a value per single day.) The area of the Central Arctic does not include the hole around the Pole that the satellites cannot see.", [["NSIDC", NSIDC]]),
        ("regional/regional_seas_osisaf.csv", "14 seas, OSI SAF", "Extent and area of every sea per day in km².", [["EUMETSAT OSI SAF", OSI]]),
    ]),
    ("Volume, thickness and age", [
        ("volume/hycom_volume_all.csv", "Arctic ice volume, US Navy model", "Per day: volume in 1000 km³, extent and area in million km². Worked out by this site from the model's fields.", [["HYCOM.org", "https://www.hycom.org/"]]),
        ("thickness/volume.csv", "Ice thickness and volume from space, CryoSat-2 + SMOS", "Volume in 1000 km³, mean thickness in metres and ice area in million km², mid October to mid April. One line a week, and one a day since October 2026; the date is the middle of seven days of measurements. Added up by this site from the maps.", [["AWI / ESA", "https://spaces.awi.de/confluence/x/DwVmEQ"]]),
        ("PIOMAS_Volume.csv", "Arctic ice volume, PIOMAS", "Per day in 1000 km³.", [["Polar Science Center", "https://psc.apl.uw.edu/research/projects/arctic-sea-ice-volume-anomaly/"]]),
        ("volume/icesat2_monthly.csv", "Ice thickness from space, ICESat-2", "Mean thickness per month in metres, September to April, and the number of measured cells. Averaged by this site.", [["NASA / NSIDC", "https://nsidc.org/data/is2sitmogr4"]]),
        ("iceage/ice_age_weekly.csv", "Ice by age", "Per week in million km²: ice in its first, second, third, fourth, and fifth or later year.", [["NSIDC", "https://nsidc.org/data/nsidc-0611"]]),
    ]),
    ("Temperature", [
        ("ERA5_Arctic_T2.csv", "Arctic air temperature", "Daily mean at 2 m in °C. A line per day of the year, a column per year.", ANALYZER),
        ("climate/ERA5_World_T2.csv", "World air temperature", "Daily mean at 2 m in °C. A line per day of the year, a column per year.", ANALYZER),
        ("other/sst_world.csv", "World sea surface temperature", "Daily mean in °C. A line per day of the year, a column per year.", ANALYZER),
        ("climate/north_atlantic_sst.csv", "North Atlantic sea surface temperature", "Daily mean in °C. A line per day of the year, a column per year.", ANALYZER),
    ]),
    ("Greenhouse gases", [
        ("climate/co2_daily.csv", "Carbon dioxide at Mauna Loa, per day", "Parts per million.", GML),
        ("climate/co2_monthly.csv", "Carbon dioxide at Mauna Loa, per month", "Parts per million.", GML),
        ("climate/ch4_monthly.csv", "Methane, world average", "Per month in parts per billion.", GML),
        ("climate/n2o_monthly.csv", "Nitrous oxide, world average", "Per month in parts per billion.", GML),
        ("climate/sf6_monthly.csv", "Sulphur hexafluoride, world average", "Per month in parts per trillion.", GML),
    ]),
    ("Snow, wind and El Niño", [
        ("other/snow_weekly.csv", "Snow cover, Northern Hemisphere", "Per week in million km².", [["Rutgers Global Snow Lab", "https://climate.rutgers.edu/snowcover/"]]),
        ("other/ao.csv", "Arctic Oscillation", "Index per day.", [["NOAA CPC", "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/ao.shtml"]]),
        ("climate/oni.csv", "Oceanic Niño Index", "Three-month mean in °C, dated in the middle month.", [["NOAA CPC", "https://www.cpc.ncep.noaa.gov/"]]),
        ("climate/roni.csv", "Relative Oceanic Niño Index", "NOAA's official El Niño index since February 2026. Three-month mean in °C, dated in the middle month.", [["NOAA CPC", "https://www.cpc.ncep.noaa.gov/"]]),
        ("climate/enso_wind_clouds.csv", "Trade winds and clouds over the Pacific", "Monthly difference from normal: wind at 850 hPa (175°W-140°W, m/s) and outgoing longwave radiation at the date line (W/m²).", [["NOAA CPC", "https://www.cpc.ncep.noaa.gov/"]]),
        ("climate/nino34_weekly.csv", "Niño 3.4, week by week", "Difference from normal in °C.", [["NOAA CPC", "https://www.cpc.ncep.noaa.gov/"]]),
    ]),
]


def describe(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    head, body = lines[0].split(","), [l for l in lines[1:] if l]
    years = [c for c in head if re.fullmatch(r"\d{4}", c)]
    out = {"file": path, "bytes": os.path.getsize(path), "lines": len(body)}
    if len(years) > 5:
        out.update(first=years[0], last=years[-1])
    elif head[:2] == ["year", "month"]:
        out.update(first="-".join(x.zfill(2) for x in body[0].split(",")[:2]), last="-".join(x.zfill(2) for x in body[-1].split(",")[:2]))
    else:
        k = head.index("date") if "date" in head else 0
        out.update(first=body[0].split(",")[k][:10], last=body[-1].split(",")[k][:10])
    return out


def main():
    groups = []
    for title, files in CATALOGUE:
        rows = []
        for path, name, what, sources in files:
            try:
                rows.append({"name": name, "what": what, "sources": sources, **describe(path)})
            except Exception as e:
                print(f"[downloads] {path} left out: {e}")
        if rows:
            groups.append({"title": title, "files": rows})
    stations = []
    try:
        own = {}
        for l in open("stations/daily.csv").read().splitlines()[1:]:
            own.setdefault(l.split(",")[0], []).append(l.split(",")[1])
        for s in json.load(open("stations/stations.json"))["stations"]:
            path = f"stations/full/{s['icao']}.csv"
            about = {k: s[k] for k in ("icao", "name", "place", "region", "lat", "lon")}
            days = own.get(s["icao"], [])
            if os.path.exists(path):
                about.update(describe(path), noaa_last=describe(path)["last"], last=max(days + [describe(path)["last"]]))
            elif days:                                       # no long record at NOAA: only the days worked out from the hourly reports
                about.update(file=None, bytes=len(days) * 40, lines=len(days), first=min(days), last=max(days))
            else:
                continue
            stations.append(about)
    except Exception as e:
        print(f"[downloads] stations left out: {e}")
    json.dump({"groups": groups, "stations": stations}, open("downloads.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[downloads] {sum(len(g['files']) for g in groups)} files, {len(stations)} stations")


if __name__ == "__main__":
    main()
