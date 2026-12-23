#!/usr/bin/env python3
"""Checks how fresh every outside source is, and writes data/sources.json.

- Live images (hotlinked on our pages) are checked with the Last-Modified date the
  server reports. Pages hide images whose source is stale (data-watch="key"), and show
  them again automatically once the source updates again.
- Our own charts are checked by the newest date in their data.
- When a stale source comes back to life, it is marked "resumed" for a week, so the
  highlights page can announce it.

To watch a new source: add it to IMAGES or DATA below, and put data-watch="key" on its
<figure> in the page.
"""
import datetime
import json
import pathlib
import urllib.request

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHARTS = ROOT / "charts"
OUT = ROOT / "data" / "sources.json"
UA = {"User-Agent": "Mozilla/5.0 (ASIF Charts source check)"}
NSIDC_IMG = "https://nsidc.org/data/seaice_index/images/daily_images/"

# key: (name, url, max age in days before it counts as stale)
IMAGES = {
    "nsidc_greenland": ("NSIDC Greenland Today melt maps", "https://nsidc.org/greenland-today/images/greenland_daily_melt.png", 4),
    "nsidc_arctic_maps": ("NSIDC Arctic concentration maps", NSIDC_IMG + "N_daily_concentration_hires.png", 4),
    "nsidc_antarctic_maps": ("NSIDC Antarctic maps", NSIDC_IMG + "S_daily_concentration_hires.png", 4),
    "nsidc_graphs": ("NSIDC extent graphs", NSIDC_IMG + "N_stddev_timeseries.png", 4),
    "cpc_sstanim": ("NOAA CPC tropical Pacific SST animation", "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_update/sstanim.gif", 10),
    "cpc_heat": ("NOAA CPC equatorial heat content", "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_update/heat-last-year.gif", 10),
    "cpc_cfs": ("NOAA CFSv2 El Niño forecast", "https://www.cpc.ncep.noaa.gov/products/CFSv2/imagesInd3/nino34Mon.gif", 5),
    "bremen_smos": ("University of Bremen SMOS thin ice map", "https://data.seaice.uni-bremen.de/smos/curent_SIT.png", 4),
    "bremen": ("University of Bremen AMSR2 maps", "https://seaice.uni-bremen.de/data/amsr2/today/Arctic_AMSR2_nic.png", 4),
    "cpc_ao": ("NOAA CPC Arctic Oscillation graphs", "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/ao.obs.gif", 5),
    "seaice_de": ("seaice.de AMSR2 leads animation", "https://seaice.de/AMSR2_Central_Arctic_SIC-LEADS.gif", 4),
    "psl_sst": ("NOAA PSL sea surface temperature anomaly map", "https://psl.noaa.gov/map/images/sst/sst.anom.month.gif", 40),
    "tara_map": ("meereisportal Tara expedition map", "https://data.meereisportal.de/maps/buoys/X/exped_map_Tara_Polaris_1_2026.png", 5),
}


def csv_last(path, col="date"):
    df = pd.read_csv(path)
    return pd.to_datetime(df[col]).max()


def piomas_last():
    df = pd.read_csv(CHARTS / "PIOMAS_Volume.csv")
    return pd.to_datetime(df["date"]).max()


def dmi_last():
    df = pd.read_csv(CHARTS / "DMI_80N.csv")
    return pd.to_datetime(df["date"].astype(str), format="%Y%m%d").max()


def status_date(path, key="date"):
    d = json.loads(pathlib.Path(path).read_text())
    return pd.Timestamp(d[key])


# key: (name, function returning the newest data date, max age in days)
DATA = {
    "piomas": ("PIOMAS ice volume", piomas_last, 45),
    "cs2smos": ("CryoSat-2 and SMOS ice thickness (AWI)", lambda: csv_last(CHARTS / "thickness" / "volume.csv"), 12),
    "dmi_80n": ("DMI temperature north of 80°N", dmi_last, 20),
    "hycom": ("US Navy HYCOM/CICE ice model", lambda: csv_last(CHARTS / "volume" / "hycom_volume.csv"), 4),
    "greenland_dmi": ("DMI Polar Portal Greenland", lambda: status_date(CHARTS / "greenland" / "greenland_status.json"), 4),
    "ascat": ("NOAA ASCAT radar images", lambda: pd.Timestamp((CHARTS / "ascat" / "ascat_date.txt").read_text().strip()), 5),
    "co2": ("NOAA Mauna Loa CO2", lambda: pd.Timestamp(json.loads((CHARTS / "climate" / "climate_status.json").read_text())["co2"]["date"]), 10),
    "tara_buoys": ("Tara Polar Station buoys", lambda: max(pd.Timestamp(b["time"]) for b in json.loads((CHARTS / "tara" / "tara_status.json").read_text())), 4),
}


def last_modified(url):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, headers=UA, method=method)
            with urllib.request.urlopen(req, timeout=40) as r:
                lm = r.headers.get("Last-Modified")
                return pd.Timestamp(datetime.datetime.strptime(lm, "%a, %d %b %Y %H:%M:%S GMT")) if lm else None
        except Exception:
            continue
    raise RuntimeError("not reachable")


def main():
    now = pd.Timestamp.utcnow().tz_localize(None)
    try:
        old = json.loads(OUT.read_text())
    except Exception:
        old = {}
    out = {}
    checks = [(k, n, (lambda u=u: last_modified(u)), m, u) for k, (n, u, m) in IMAGES.items()] + \
             [(k, n, f, m, None) for k, (n, f, m) in DATA.items()]
    for key, name, get, max_age, url in checks:
        entry = {"name": name, "url": url, "max_age_days": max_age}
        try:
            when = get()
            if when is None:
                entry.update({"last": None, "stale": False, "note": "server gives no date"})
            else:
                age = (now - when).total_seconds() / 86400
                entry.update({"last": f"{when:%Y-%m-%d}", "age_days": round(age, 1), "stale": age > max_age})
        except Exception as e:
            entry.update({"last": None, "stale": False, "note": f"could not check: {str(e)[:60]}"})
        prev = old.get(key, {})
        if prev.get("stale") and entry.get("stale") is False and entry.get("last"):
            entry["resumed"] = f"{now:%Y-%m-%d}"
        elif prev.get("resumed") and (now - pd.Timestamp(prev["resumed"])).days < 7 and not entry.get("stale"):
            entry["resumed"] = prev["resumed"]
        if entry.get("stale"):
            entry["stale_since"] = prev.get("stale_since") or entry.get("last")
        out[key] = entry
        flag = "STALE" if entry.get("stale") else "ok"
        print(f"[sources] {flag:5} {name}: last {entry.get('last')}{' (resumed!)' if entry.get('resumed') else ''}")
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
