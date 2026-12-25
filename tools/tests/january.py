#!/usr/bin/env python3
"""Lets the scripts believe that it is another day, with the data cut off at that day: does the site survive the first days of a year?
Made on 25 December 2026, a week before its first New Year. On GitHub, in the test lane (tools/tests/january.sh):
  python january.py 2026-01-04 script.py ...      runs a script on that day; the newest data are of the day before
  python january.py 2026-01-04 --files            cuts the CSV files in charts/ off at that day
As "curl" in the PATH (january.sh does that) it also cuts what the scripts fetch with curl."""
import datetime as dt, io, json, os, re, runpy, subprocess, sys
from pathlib import Path

DAY = dt.date.fromisoformat(os.environ.get("JANUARY") or sys.argv[1]); LAST = DAY - dt.timedelta(days=1)

def cut(url, raw):
    """the answer of an institute, as it was on that day"""
    if url.endswith(".xlsx") and "Regional" in url:
        import openpyxl
        b = openpyxl.load_workbook(io.BytesIO(raw))
        for s in b.worksheets:
            head = {str(c.value).strip(): c.column for c in s[1] if c.value is not None}; ys = [int(k) for k in head if re.fullmatch(r"(19|20)\d\d", k) and int(k) >= LAST.year]; names = list(dict.fromkeys(["january february march april may june july august september october november december".split()][0]))
            if not ys: continue
            month = 0
            for r in range(2, s.max_row + 1):
                m = s.cell(r, 1).value; d = s.cell(r, 2).value
                if isinstance(m, str) and m.strip().lower() in names: month = names.index(m.strip().lower()) + 1
                elif isinstance(m, (int, float)): month = int(m)
                try: day = int(d)
                except (TypeError, ValueError): continue
                for y in ys:
                    if (y, month, day) > (LAST.year, LAST.month, LAST.day): s.cell(r, head[str(y)]).value = None
        o = io.BytesIO(); b.save(o); return o.getvalue()
    if "climatereanalyzer" in url and url.endswith(".json"):
        j = json.loads(raw); n = LAST.timetuple().tm_yday; out = []
        for q in j:
            if re.fullmatch(r"\d{4}", str(q.get("name", ""))):
                y = int(q["name"])
                if y > LAST.year: continue
                if y == LAST.year: q["data"] = [v if i < n else None for i, v in enumerate(q["data"])]
            out.append(q)
        return json.dumps(out).encode()
    if "seasonal_" in url:
        rows = [l.split(",") for l in raw.decode().splitlines()]; ks = [k for k, h in enumerate(rows[0]) if re.fullmatch(r"\s*\d{4}\s*", h) and int(h) >= LAST.year]
        for r in rows[1:]:
            for k in ks:
                if k < len(r) and (int(rows[0][k]), int(r[0]), int(r[1])) > (LAST.year, LAST.month, LAST.day): r[k] = "-9999"
        return "\n".join(",".join(r) for r in rows).encode()
    how = {"extent_daily_v4.0.csv": r"^\s*(\d{4}),\s*(\d+),\s*(\d+)", "_daily.txt": r"^\S+\s+(\d{4})\s+(\d+)\s+(\d+)", "19781025-now.txt": r"^\D*(\d{4})\D?(\d\d)\D?(\d\d)", "masie_4km": r"^\s*(\d{4})(\d{3})\b"}
    for k, rule in how.items():
        if k in url:
            keep = []
            for l in raw.decode("utf-8", "replace").splitlines():
                m = re.match(rule, l)
                if m:
                    g = [int(v) for v in m.groups()]
                    if (dt.date(g[0], 1, 1) + dt.timedelta(days=g[1] - 1) if len(g) == 2 else dt.date(*g)) > LAST: continue
                keep.append(l)
            return ("\n".join(keep) + "\n").encode()
    return raw

def files():
    n = 0
    for f in Path(".").rglob("*.csv"):
        t = f.read_text(errors="replace").splitlines()
        if len(t) < 3 or not re.match(r"\d{4}-\d\d-\d\d", t[-1]): 
            if t and re.search(r",2026\b", t[0]) and re.match(r"\d+,", t[1]):       # a line per day of the year, a column per year
                k = t[0].split(",").index("2026"); f.write_text("\n".join([t[0]] + [",".join(v if i != k or int(l.split(",")[0]) <= LAST.timetuple().tm_yday else "" for i, v in enumerate(l.split(","))) for l in t[1:]]) + "\n"); n += 1
            continue
        k = [l for l in t if not (re.match(r"\d{4}-\d\d-\d\d", l) and l[:10] > str(LAST))]
        if len(k) < len(t): f.write_text("\n".join(k) + "\n"); n += 1
    print("cut off at", LAST, ":", n, "files")

if os.path.basename(sys.argv[0]) == "curl":
    a = sys.argv[1:]; url = next((x for x in a if x.startswith("http")), ""); real = "/usr/bin/curl"
    if "-o" in a:
        code = subprocess.run([real, *a]).returncode; p = Path(a[a.index("-o") + 1])
        if code == 0 and p.exists(): p.write_bytes(cut(url, p.read_bytes()))
        sys.exit(code)
    r = subprocess.run([real, *a], capture_output=True); sys.stdout.buffer.write(cut(url, r.stdout) if r.returncode == 0 else r.stdout); sys.exit(r.returncode)

if sys.argv[2] == "--files": files(); sys.exit()
import urllib.request
import pandas as pd
from freezegun import freeze_time
opened, csv, xls = urllib.request.urlopen, pd.read_csv, pd.read_excel
class Answer(io.BytesIO):
    def __init__(s, r, b): super().__init__(b); s.headers, s.status, s.url = r.headers, getattr(r, "status", 200), getattr(r, "url", "")
    def info(s): return s.headers
    def geturl(s): return s.url
    def getcode(s): return s.status
def urlopen(q, *a, **k): u = q if isinstance(q, str) else q.full_url; r = opened(q, *a, **k); return Answer(r, cut(u, r.read()))
urllib.request.urlopen = urlopen
UA = {"User-Agent": "Mozilla/5.0 (ASIF Charts)"}; web = lambda u: io.BytesIO(urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
pd.read_csv = lambda f, *a, **k: csv(web(f) if isinstance(f, str) and f.startswith("http") else f, *a, **k)
pd.read_excel = lambda f, *a, **k: xls(web(f) if isinstance(f, str) and f.startswith("http") else f, *a, **k)
now = pd.Timestamp(f"{DAY} 09:00"); pd.Timestamp.utcnow = staticmethod(lambda: now.tz_localize("UTC")); pd.Timestamp.today = staticmethod(lambda: now)
sys.argv = sys.argv[2:]; sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent))
with freeze_time(f"{DAY} 09:00", tick=True, ignore=["matplotlib", "PIL", "ssl", "openpyxl", "netCDF4"]): runpy.run_path(sys.argv[0], run_name="__main__")
