"""Try-lane probe: which forecast and station sources answer, and what is in them."""
import json, subprocess, sys, os, datetime as dt, urllib.request
import eccodes

def get(url, out=None, t=120, head=False):
    cmd = ["curl", "-s", "-L", "-m", str(t), "-A", "ASIF Charts (forum.arctic-sea-ice.net)", "-w", "%{http_code} %{size_download}", "-o", out or "/dev/null"]
    if head: cmd.insert(1, "-I")
    r = subprocess.run(cmd + [url], capture_output=True, text=True)
    return r.stdout.strip()

def describe(path, limit=40):
    n = 0
    with open(path, "rb") as f:
        while True:
            gid = eccodes.codes_grib_new_from_file(f)
            if gid is None: break
            n += 1
            if n <= limit:
                k = {key: eccodes.codes_get(gid, key) for key in ("shortName", "typeOfLevel", "level", "stepRange", "gridType", "Ni", "Nj",
                     "latitudeOfFirstGridPointInDegrees", "latitudeOfLastGridPointInDegrees", "longitudeOfFirstGridPointInDegrees",
                     "longitudeOfLastGridPointInDegrees", "jScansPositively", "packingType", "dataDate", "dataTime", "units")}
                v = eccodes.codes_get_values(gid)
                print("   ", k, "min %.2f max %.2f" % (v.min(), v.max()))
            eccodes.codes_release(gid)
    print("    messages:", n)

print("=== ECMWF open data")
try:
    from ecmwf.opendata import Client
    for src in ("ecmwf", "aws"):
        try:
            c = Client(source=src)
            run = c.latest(type="fc", step=240, param="2t")
            print(src, "latest run with step 240:", run)
        except Exception as e:
            print(src, "latest failed:", repr(e)[:300]); continue
        d, h = run.strftime("%Y%m%d"), run.strftime("%H")
        base = {"ecmwf": "https://data.ecmwf.int/forecasts", "aws": "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com"}[src]
        url = f"{base}/{d}/{h}z/ifs/0p25/oper/{d}{h}0000-24h-oper-fc.index"
        print(url, get(url, f"idx_{src}.txt"))
        try:
            rows = [json.loads(l) for l in open(f"idx_{src}.txt") if l.strip().startswith("{")]
            print("  fields at step 24:", len(rows))
            print("  sfc:", sorted({r["param"] for r in rows if r.get("levtype") == "sfc"}))
            print("  pl params:", sorted({r["param"] for r in rows if r.get("levtype") == "pl"}), "levels:", sorted({int(r["levelist"]) for r in rows if r.get("levtype") == "pl"}))
            print("  other levtypes:", sorted({r.get("levtype") for r in rows}))
            print("  sizes MB:", {r["param"]: round(r["_length"] / 1e6, 2) for r in rows if r.get("levtype") == "sfc"})
        except Exception as e:
            print("  index not read:", repr(e)[:200])
        try:
            c.retrieve(date=d, time=int(h), type="fc", step=[24], param=["msl", "2t"], target=f"ec_{src}.grib2")
            print("  retrieved", os.path.getsize(f"ec_{src}.grib2"), "bytes"); describe(f"ec_{src}.grib2")
        except Exception as e:
            print("  retrieve failed:", repr(e)[:300])
        try:
            c.retrieve(date=d, time=int(h), type="fc", step=[24], levelist=[850, 500], param=["t", "gh"], target=f"ecpl_{src}.grib2")
            describe(f"ecpl_{src}.grib2")
        except Exception as e:
            print("  pl retrieve failed:", repr(e)[:300])
        # which steps exist
        for st in (0, 3, 141, 144, 150, 240, 360):
            print("  step", st, get(f"{base}/{d}/{h}z/ifs/0p25/oper/{d}{h}0000-{st}h-oper-fc.index", head=True))
        # AIFS, ECMWF's machine-learning model
        for name in ("aifs-single", "aifs"):
            print("  ", name, get(f"{base}/{d}/{h}z/{name}/0p25/oper/{d}{h}0000-24h-oper-fc.index", f"idx_{name}.txt"))
            try:
                rows = [json.loads(l) for l in open(f"idx_{name}.txt") if l.strip().startswith("{")]
                print("   sfc:", sorted({r["param"] for r in rows if r.get("levtype") == "sfc"}))
            except Exception as e:
                pass
except Exception as e:
    print("ECMWF probe failed:", repr(e)[:300])

print("=== GFS through the NOMADS filter")
now = dt.datetime.utcnow() - dt.timedelta(hours=6)
for back in range(0, 4):
    run = (now - dt.timedelta(hours=6 * back)).replace(minute=0, second=0, microsecond=0)
    run = run.replace(hour=run.hour // 6 * 6)
    d, h = run.strftime("%Y%m%d"), run.strftime("%H")
    for res, tag in (("0p25", "pgrb2.0p25"), ("0p50", "pgrb2full.0p50")):
        url = (f"https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_{res}.pl?dir=%2Fgfs.{d}%2F{h}%2Fatmos&file=gfs.t{h}z.{tag}.f024"
               "&var_PRMSL=on&var_TMP=on&var_UGRD=on&var_VGRD=on&var_APCP=on&var_LAND=on&var_ICEC=on&var_HGT=on&var_SNOD=on"
               "&lev_mean_sea_level=on&lev_2_m_above_ground=on&lev_10_m_above_ground=on&lev_surface=on&lev_850_mb=on&lev_500_mb=on"
               "&subregion=&toplat=90&leftlon=0&rightlon=360&bottomlat=40")
        res_ = get(url, f"gfs_{res}.grib2")
        print(d, h, res, res_)
        if res_.startswith("200"):
            describe(f"gfs_{res}.grib2")
    if res_.startswith("200"):
        print("  f240:", get(url.replace(".f024", ".f240"), head=False), " f384:", get(url.replace(".f024", ".f384")))
        break

print("=== Canada GEM")
for url in ("https://dd.weather.gc.ca/model_gem_global/15km/grib2/lat_lon/00/024/", "https://dd.weather.gc.ca/today/model_gem_global/15km/grib2/lat_lon/00/024/",
            f"https://dd.weather.gc.ca/{dt.datetime.utcnow():%Y%m%d}/WXO-DD/model_gem_global/15km/grib2/lat_lon/00/024/"):
    print(url, get(url, "gem.html"))
    try:
        import re
        names = re.findall(r'href="([^"]+grib2)"', open("gem.html").read())
        print("  files:", len(names), [n for n in names if any(k in n for k in ("PRMSL", "TMP_TGL_2", "TMP_ISBL_850", "HGT_ISBL_500", "APCP", "UGRD_TGL_10"))][:8])
    except Exception as e:
        print("  ", e)

print("=== DWD ICON")
print(get("https://opendata.dwd.de/weather/nwp/icon/grib/00/t_2m/", "icon.html"))
try:
    names = re.findall(r'href="([^"]+bz2)"', open("icon.html").read()); print("  ", len(names), names[:2])
except Exception as e:
    print("  ", e)

print("=== Station data")
year = dt.datetime.utcnow().year
for url in (f"https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/01008099999.csv",
            f"https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/89009090001.csv",
            f"https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/71082099999.csv",
            "https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv",
            "https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/SV000001008.csv",
            "https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt"):
    name = url.split("/")[-1]
    print(url, get(url, "st_" + name, t=180))
    try:
        lines = open("st_" + name, errors="replace").read().splitlines()
        print("   lines:", len(lines)); print("   ", lines[0][:300]); print("   ", lines[-2][:300]); print("   ", lines[-1][:300])
    except Exception as e:
        print("  ", e)
try:
    hist = open("st_isd-history.csv", errors="replace").read().splitlines()
    for usaf in ("010080", "010070", "710820", "719170", "700260", "043200", "043120", "044160", "218240", "200690", "214320", "206740", "202920",
                 "219820", "010010", "010280", "042020", "042500", "719240", "719250", "890090", "896060", "896640", "896420", "896110", "895710",
                 "895640", "890220", "890020", "890620", "889630", "890550", "895320", "896250", "895120", "200460", "201070", "719090", "703980"):
        rows = [l for l in hist if l.startswith('"' + usaf)]
        for l in rows[-2:]:
            print("   ", l[:200])
except Exception as e:
    print("  ", e)

print("=== Normal temperatures for anomaly maps (NCEP R1 long-term means at NOAA PSL)")
for url in ("https://psl.noaa.gov/thredds/fileServer/Datasets/ncep.reanalysis/Dailies/surface_gauss/air.2m.gauss.day.ltm.1991-2020.nc",
            "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/surface_gauss/air.2m.gauss.day.ltm.1991-2020.nc",
            "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/surface/air.sig995.day.ltm.1991-2020.nc"):
    print(url, get(url, head=True))
