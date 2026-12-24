"""When does the new data come out? Looks at the files of JAXA, NSIDC and OSI SAF and writes down when each new day appeared
(data/arrivals.json), so the site can say when new data is usually out and whether it is late. Only the standard library.

  python scripts/arrivals.py --check    changes nothing; prints go=true when a source has a newer day than our charts
  python scripts/arrivals.py            writes the new days down
  python scripts/arrivals.py --made     after the charts: writes down when a day was in our charts for the FIRST time ("made"). The page shows that time:
                                        the charts are drawn again every few hours, and that must not hide how early we had them (Freegrass, 24 December 2026)

"out" is the time the institute's server gives for the file (Last-Modified), so it is right even when we look later. NSIDC's days
before 23 December 2026 were read from the times of its daily picture files (geotiff): that is the last time the file was saved
that day, so a late hour there can also be a second, corrected edition. Freegrass's idea, 23 December 2026."""
import csv, datetime as dt, email.utils, io, json, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "arrivals.json"
KEEP = 400                                                    # days in the list of each source


def jaxa(text):
    rows = list(csv.reader(io.StringIO(text))); years = [(n, int(y)) for n, y in enumerate(rows[0]) if n > 1 and y.strip().isdigit()]; last = None      # the other columns are averages
    for r in rows[1:]:
        if not (r and r[0].strip().isdigit()):
            continue
        for n, y in years:
            try:
                if float(r[n]) > 0:
                    d = dt.date(y, int(r[0]), int(r[1])); last = max(last or d, d)
            except (ValueError, IndexError):
                pass
    return last


def nsidc(text):
    d = [dt.date(int(a), int(b), int(c)) for a, b, c in re.findall(r"^\s*(\d{4}),\s*(\d+),\s*(\d+),\s*\d+\.\d+", text, re.M)]
    return max(d) if d else None


def osisaf(text):
    d = [dt.date(int(a), int(b), int(c)) for a, b, c, v in re.findall(r"^\s*\d{4}\.\d+\s+(\d{4})\s+(\d+)\s+(\d+)\s+(-?\d+)", text, re.M) if int(v) > 0]
    return max(d) if d else None


SOURCES = {
    "JAXA": ("https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/seasonal_n.csv", jaxa, "JAXA_Extent.csv"),
    "NSIDC": ("https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/data/N_seaice_extent_daily_v4.0.csv", nsidc, "NSIDC_Extent.csv"),
    "OSI SAF": ("https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/nh/ice_extent_nh_sii-v3p0_daily.txt", osisaf, "OSI_SAF_Extent.csv"),
}


def ours(name):
    """The newest day in our own file."""
    try:
        return dt.date.fromisoformat((ROOT / "charts" / name).read_text().strip().splitlines()[-1][:10])
    except Exception:
        return None


def save(data):
    FILE.write_text("{\n" + ",\n".join(f' {json.dumps(k)}: [\n  ' + ",\n  ".join(json.dumps(x) for x in v) + "\n ]" for k, v in data.items()) + "\n}\n")


def values(text):
    return {l.split(",")[0][:10]: float(l.split(",")[1]) for l in text.strip().splitlines()[1:] if l.count(",") and l.split(",")[1].strip()}


def made():
    """After the charts. Another run can have saved its times in the meantime: those of the newest version online count.
    "fixed": the days that the institute changed since our last charts, [day, old, new] in km2 (OSI SAF does that every day with one day about two weeks back)."""
    run = lambda *c: subprocess.run(["git", *c], cwd=ROOT, capture_output=True, text=True).stdout
    data = json.loads(FILE.read_text()); run("fetch", "-q", "--depth", "1", "origin", "main"); online = run("show", "FETCH_HEAD:data/arrivals.json"); online = json.loads(online) if online else {}
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    for name, (_, _, file) in SOURCES.items():
        known = {x["day"]: x for x in online.get(name, [])}
        for x in data.get(name, [])[-5:]:
            for k in ("made", "fixed", "fixed_at"):
                if k in known.get(x["day"], {}):
                    x[k] = known[x["day"]][k]
            if x["day"] != str(ours(file)):
                continue
            if "made" not in x:
                x["made"] = now; print(f"[arrivals] {name}: {x['day']} is in our charts now")
            old, new = run("show", f"FETCH_HEAD:charts/{file}"), values((ROOT / "charts" / file).read_text())
            old = values(old) if old else {}
            fixed = [[d, round(old[d]), round(v)] for d, v in new.items() if d in old and abs(old[d] - v) >= 1]
            if fixed:
                x["fixed"], x["fixed_at"] = fixed[-40:], now; print(f"[arrivals] {name}: {len(fixed)} days corrected")
    save(data)


def main():
    check = "--check" in sys.argv
    now = dt.datetime.now(dt.timezone.utc)
    stamp = lambda t: t.strftime("%Y-%m-%dT%H:%MZ")
    data = json.loads(FILE.read_text()) if FILE.exists() else {}
    go, changed = [], False
    for name, (url, newest, file) in SOURCES.items():
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (ASIF Charts)"}), timeout=60) as r:
                out = email.utils.parsedate_to_datetime(r.headers["Last-Modified"]) if r.headers["Last-Modified"] else now
                last = newest(r.read().decode("utf-8", "replace"))
        except Exception as e:
            print(f"[arrivals] {name}: no answer ({e!r})", file=sys.stderr)
            continue
        if last and last > now.date():                        # never believe a day that is still to come
            last = None
        if not last:
            print(f"[arrivals] {name}: no day found in the file", file=sys.stderr)
            continue
        mine = ours(file)
        print(f"[arrivals] {name}: newest day {last}, saved {stamp(out)}; in our charts {mine}", file=sys.stderr)
        if mine is None or last > mine:
            go.append(name)
        log = data.setdefault(name, [])
        if not log or str(last) > log[-1]["day"]:
            log.append({"day": str(last), "out": stamp(out), "seen": stamp(now)})
            data[name] = log[-KEEP:]
            changed = True
    if check:
        print(f"go={'true' if go else 'false'}")
    elif changed:
        save(data)


if __name__ == "__main__":
    made() if "--made" in sys.argv else main()
