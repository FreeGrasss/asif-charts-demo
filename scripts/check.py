#!/usr/bin/env python3
"""
The site checks itself (after criticism on the forum, 21 Dec 2026: "who is going to check?").

Every run this script fetches the institutes' own files again, reads them with its own few lines of code (not the
code of the chart scripts), and lays the numbers beside what the site shows:
- the newest daily value on the site against the same day in the source file,
- the monthly means the site works out against the monthly means NSIDC publishes itself,
- today's place among all years, counted again from the source file, against what the Lows & highs page says,
- global sea ice against Arctic plus Antarctic,
- the ice we count ourselves, cell by cell from the daily maps (masks.py, masks_more.py), against the totals of the institutes.
A difference is shown as it is, green or red. Writes charts/check/check.json. Run from inside charts/, late in the run.
"""
import csv
import datetime as dt
import io
import json
import os
import subprocess
import time

OUT = "check"
AGENT = "ASIF Charts (forum.arctic-sea-ice.net companion site)"
NSIDC_DAY = "https://noaadata.apps.nsidc.org/NOAA/G02135/{h}/daily/data/{H}_seaice_extent_daily_v4.0.csv"
NSIDC_MONTH = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/monthly/data/N_{m:02d}_extent_v4.0.csv"
JAXA = "https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/seasonal_n.csv"
OSI = "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/nh/ice_{q}_nh_sii-v3p0_daily.txt"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def get(url):
    for i in range(3):
        r = subprocess.run(["curl", "-s", "-L", "-f", "-m", "120", "-A", AGENT, url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout.decode("utf-8", "replace")
        time.sleep(5 * (i + 1))
    raise RuntimeError("the source file could not be fetched")


# ---- the source files, read here in the plainest way: {date: million km2}
def nsidc_daily(h):
    out = {}
    for row in csv.reader(io.StringIO(get(NSIDC_DAY.format(h=h, H=h[0].upper())))):
        try:
            v = float(row[3])
            if v > 0:
                out[dt.date(int(row[0]), int(row[1]), int(row[2]))] = v
        except (ValueError, IndexError):
            pass
    return out


def jaxa_daily():
    rows = list(csv.reader(io.StringIO(get(JAXA))))
    years = {}
    for i, name in enumerate(rows[0]):
        if name.strip().isdigit() and len(name.strip()) == 4:
            years[i] = int(name)
    out = {}
    for row in rows[1:]:
        try:
            m, d = int(row[0]), int(row[1])
        except (ValueError, IndexError):
            continue
        for i, y in years.items():
            try:
                v = float(row[i])
                if v > 0:
                    out[dt.date(y, m, d)] = v / 1e6
            except (ValueError, IndexError):
                pass
    return out


def osi_daily(q):
    out = {}
    for line in get(OSI.format(q=q)).splitlines():
        p = line.split()
        if len(p) >= 5 and not line.startswith("#"):
            try:
                v = float(p[4])
                if v > 0:
                    out[dt.date(int(p[1]), int(p[2]), int(p[3]))] = v / 1e6
            except ValueError:
                pass
    return out


def nsidc_monthly(m):
    """{year: extent} for one month, as NSIDC publishes it."""
    out = {}
    for row in csv.reader(io.StringIO(get(NSIDC_MONTH.format(m=m)))):
        try:
            v = float(row[4])
            if v > 0:
                out[int(row[0])] = v
        except (ValueError, IndexError):
            pass
    return out


def site_csv(name):
    out = {}
    with open(name) as f:
        for row in csv.reader(f):
            try:
                out[dt.date.fromisoformat(row[0])] = float(row[1]) / 1e6
            except (ValueError, IndexError):
                pass
    return out


def place(series, day):
    """Counted again: how many years were lower on this date. Years without a value within a day are left out."""
    values = {}
    for y in range(1979, day.year + 1):
        for shift in (0, -1, 1):
            try:
                d = dt.date(y, day.month, day.day) + dt.timedelta(days=shift)
            except ValueError:
                continue
            if d in series:
                values[y] = series[d]
                break
    if day.year not in values:
        return None, 0
    return 1 + sum(1 for y, v in values.items() if y != day.year and v < values[day.year]), len(values)


def main():
    os.makedirs(OUT, exist_ok=True)
    checks, failed = [], []

    def add(group, what, ours, theirs, tolerance, unit, source, note=""):
        diff = None if ours is None or theirs is None else round(ours - theirs, 3)
        checks.append({"group": group, "what": what, "ours": ours, "theirs": theirs, "diff": diff, "tolerance": tolerance, "unit": unit,
                       "ok": diff is not None and abs(diff) <= tolerance, "source": source, "note": note})

    sources = {}
    for key, fn in (("NSIDC", lambda: nsidc_daily("north")), ("NSIDC south", lambda: nsidc_daily("south")), ("JAXA", jaxa_daily),
                    ("OSI SAF", lambda: osi_daily("extent")), ("OSI SAF area", lambda: osi_daily("area"))):
        try:
            sources[key] = fn()
        except Exception as e:
            failed.append(f"{key}: {e}")
            print(f"[check] {key}: {e}")

    # 1. the newest daily value on the site against the same day in the source file
    for key, file, label, link in (("NSIDC", "NSIDC_Extent.csv", "NSIDC Arctic extent", "https://nsidc.org/data/seaice_index"),
                                   ("JAXA", "JAXA_Extent.csv", "JAXA Arctic extent", "https://ads.nipr.ac.jp/vishop/"),
                                   ("OSI SAF", "OSI_SAF_Extent.csv", "OSI SAF Arctic extent", "https://osi-saf.eumetsat.int/"),
                                   ("OSI SAF area", "OSI_SAF_Area.csv", "OSI SAF Arctic area", "https://osi-saf.eumetsat.int/")):
        try:
            mine = site_csv(file)
            day = max(mine)
            if key in sources:
                add("Daily values", f"{label} on {day:%-d %B %Y}", round(mine[day], 3), round(sources[key][day], 3) if day in sources[key] else None,
                    0.002, "million km²", link, "" if day in sources[key] else "the source file has no value for this day (any more)")
        except Exception as e:
            print(f"[check] daily {key}: {e}")

    # 2. monthly means: the site's mean of the daily values against the monthly value NSIDC publishes
    try:
        mine = site_csv("NSIDC_Extent.csv")
        last = max(mine)
        month = dt.date(last.year, last.month, 1)
        for _ in range(6):
            month = (month - dt.timedelta(days=1)).replace(day=1)
            days = [v for d, v in mine.items() if d.year == month.year and d.month == month.month]
            try:
                theirs = nsidc_monthly(month.month).get(month.year)
            except Exception as e:
                failed.append(f"NSIDC monthly: {e}")
                break
            if len(days) >= 28:
                add("Monthly means", f"NSIDC Arctic extent, {MONTHS[month.month - 1]} {month.year}", round(sum(days) / len(days), 3),
                    None if theirs is None else round(theirs, 3), 0.03, "million km²", "https://nsidc.org/data/seaice_index",
                    "" if theirs is not None else "NSIDC has not published this month yet")
    except Exception as e:
        print(f"[check] monthly: {e}")

    # 3. today's place among all years, counted again from the source file, against the Lows & highs page
    try:
        rec = json.load(open("records/records.json"))
        arctic = next(r for r in rec["regions"] if r["key"] == "arctic")
        for key, src in (("NSIDC extent", "NSIDC"), ("JAXA extent", "JAXA"), ("OSI SAF extent", "OSI SAF"), ("OSI SAF area", "OSI SAF area")):
            s = next((x for x in arctic["series"] if x["key"] == key), None)
            if s is None or src not in sources:
                continue
            day = dt.date.fromisoformat(s["last_date"])
            again, n = place(sources[src], day)
            add("Place among all years", f"{key.replace(' ', ' Arctic ', 1) if not key.startswith('OSI') else key.replace('SAF ', 'SAF Arctic ')} on {day:%-d %B}: rank, counted from the lowest",
                s["last_rank"], again, 0, f"of {n} years", "records.html", "1 means lowest for the date")
    except Exception as e:
        print(f"[check] place: {e}")

    # 4. global sea ice is Arctic plus Antarctic
    try:
        g = json.load(open("global/global_status.json"))
        day = dt.date.fromisoformat(g["date"])
        if "NSIDC" in sources and "NSIDC south" in sources:
            both = sources["NSIDC"].get(day), sources["NSIDC south"].get(day)
            add("Global", f"Global sea ice extent on {day:%-d %B %Y}: Arctic plus Antarctic", g["value"],
                None if None in both else round(both[0] + both[1], 3), 0.002, "million km²", "https://nsidc.org/data/seaice_index")
    except Exception as e:
        print(f"[check] global: {e}")

    # 5. what we count ourselves from NSIDC's map, with NSIDC's borders, against the numbers per sea that NSIDC publishes (means of five days)
    try:
        now = json.load(open("masks/now.json"))["days"]; table = {r["date"]: r for r in csv.DictReader(open("regional/regional_seas_nsidc_5day_average.csv"))}
        names = ["central_arctic", "canadian_archipelago", "beaufort_sea", "chukchi_sea", "bering_sea", "east_siberian_sea", "laptev_sea", "kara_sea", "barents_sea", "greenland_sea", "baffin_bay", "gulf_of_st_lawrence", "hudson_bay", "sea_of_okhotsk"]
        day = max(d for d in now if d in table and all(str(dt.date.fromisoformat(d) - dt.timedelta(k)) in now for k in range(5))); five = [now[str(dt.date.fromisoformat(day) - dt.timedelta(k))]["nsidc2007"] for k in range(5)]; when = f"{dt.date.fromisoformat(day):%-d %B %Y}"
        for w, q in enumerate(("extent", "area")):
            ours = [sum(v[2 * i + w] for v in five) / 5000 for i in range(14)]; theirs = [float(table[day][f"{n}_{q}_km2"]) / 1e6 for n in names]; worst = max(range(14), key=lambda i: abs(ours[i] - theirs[i]))
            add("Counted by ourselves", f"NSIDC {q}, the 14 seas together, five days to {when}", round(sum(ours), 3), round(sum(theirs), 3), .006, "million km²", "https://nsidc.org/data/g02135")
            add("Counted by ourselves", f"NSIDC {q}, the sea with the largest difference: {names[worst].replace('_', ' ').title().replace('Of', 'of')}", round(ours[worst], 4), round(theirs[worst], 4), .0015, "million km²", "https://nsidc.org/data/g02135")
    except Exception as e:
        print(f"[check] counted ourselves: {e!r}")
    # MASIE and Bremen: counted from their maps, the mean of thirty days
    try:
        ours, own = json.load(open("masks/now-masie.json"))["days"], json.load(open("masks/now-mas.json"))["days"]; days = [d for d in sorted(ours) if d in own][-30:]; mean = lambda q: round(sum(sum(v or 0 for v in q[d]["masie"][::2]) for d in days) / len(days) / 1000, 3)
        add("Counted by ourselves", f"MASIE extent, all seas together, {len(days)} days to {dt.date.fromisoformat(days[-1]):%-d %B %Y}", mean(ours), mean(own), .05, "million km²", "https://nsidc.org/data/g02186")
    except Exception as e: print(f"[check] MASIE: {e!r}")
    try:
        ours = json.load(open("masks/now-bremen.json"))["days"]; own = {r[0][:10]: float(r[1]) / 1e6 for r in csv.reader(open("more/bremen_extent.csv")) if r[0][:1] in "12"}; days = [d for d in sorted(ours) if d in own][-30:]
        add("Counted by ourselves", f"Bremen extent, all seas together, {len(days)} days to {dt.date.fromisoformat(days[-1]):%-d %B %Y}", round(sum(sum(v or 0 for v in ours[d]["nsidc2023"][::2]) for d in days) / len(days) / 1000, 3), round(sum(own[d] for d in days) / len(days), 3), .15, "million km²",
            "https://seaice.uni-bremen.de/", "Close, not exact: Bremen adjusts its total to older satellites")
    except Exception as e: print(f"[check] Bremen: {e!r}")

    if not checks:
        print("[check] nothing could be checked; keeping the previous result")
        return
    done = [c for c in checks if c["diff"] is not None]
    result = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "checked": len(done), "agree": sum(c["ok"] for c in done),
              "not_checked": failed, "checks": checks}
    with open(os.path.join(OUT, "check.json"), "w") as f:
        json.dump(result, f, indent=1)
    print(f"[check] {result['agree']} of {result['checked']} comparisons agree; could not fetch: {failed or 'nothing'}")
    for c in checks:
        if not c["ok"]:
            print(f"[check] DIFFERENT or missing: {c['what']}: site {c['ours']}, source {c['theirs']} {c['note']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[check] failed, keeping the previous result: {e!r}")
