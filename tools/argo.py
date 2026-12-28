"""The diving robots (story "robots" on the globe, 28 December 2026): where every Argo float is, every year since 2000, and what they measured under El Nino. By hand in the test lane, every January.
Data: Argo, from the official copy that the Argo data centre keeps on Amazon (argo-gdac-sandbox, open data; the server of Ifremer keeps robots out, so not that one). Credit: "These data were collected and made freely available by the International Argo Program and the national programs that contribute to it", doi 10.17882/42182, CC BY 4.0.
Writes stories/robots/robots.json and floats.bin (Int16: longitude and latitude times 100, year after year)."""
import concurrent.futures as cf, datetime as dt, gzip, io, json, sys, urllib.request
from pathlib import Path
import numpy as np, pandas as pd, xarray as xr
S = "https://argo-gdac-sandbox.s3.eu-west-3.amazonaws.com/pub/"; OUT = Path("robots"); OUT.mkdir(exist_ok=True)
BOX = (-2, 2, -120, -90)          # the equator west of Galapagos: the middle of the warm water under El Nino


def get(u, n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(S + u, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"}), timeout=200).read()
        except Exception as e: err = e
    print("no", u, repr(err)[:100])


d = pd.read_csv(io.BytesIO(gzip.decompress(get("idx/ar_index_global_prof.txt.gz"))), comment="#", usecols=["file", "date", "latitude", "longitude", "date_update"]).dropna(subset=["date", "latitude", "longitude"])
d = d[(d.latitude.abs() <= 90) & (d.longitude.abs() <= 180)]; d["t"] = pd.to_datetime(d.date.astype("int64").astype(str), format="%Y%m%d%H%M%S", errors="coerce"); d = d.dropna(subset=["t"]); d["id"] = d.file.str.split("/").str[1]
now = min(d.t[d.t <= pd.Timestamp.utcnow().tz_localize(None)].max(), pd.Timestamp.utcnow().tz_localize(None)); d = d[d.t <= now]
years, raw, md = [], [], (now.month, now.day)
for y in range(2000, now.year + 1):
    end = pd.Timestamp(y, *md) + pd.Timedelta(days=1); q = d[(d.t > end - pd.Timedelta(days=30)) & (d.t <= end)].sort_values("t").drop_duplicates("id", keep="last")
    years.append([y, len(q), int((d.t <= end).sum())]); raw.append(np.column_stack([q.longitude * 100, q.latitude * 100]).round().astype("<i2"))
(OUT / "floats.bin").write_bytes(np.concatenate(raw).tobytes()); print(years[-1], years[0], "floats ever", d.id.nunique(), "profiles", len(d), now)
print("last 10/15/20/30 days", [d[d.t > now - pd.Timedelta(days=k)].id.nunique() for k in (10, 12, 15, 20, 30)])

LEV = np.arange(5, 401, 5.)
b = d[d.latitude.between(*BOX[:2]) & d.longitude.between(*BOX[2:]) & (((d.t.dt.month == 11) & (d.t.dt.year >= 2005)) | (d.t.dt.year == now.year))]; print("profiles in the box", len(b))


def prof(f):
    r = get("dac/" + f, 2)
    if not r: return None
    try:
        with xr.open_dataset(io.BytesIO(r), engine="h5netcdf" if r[:4] == b"\x89HDF" else "scipy", decode_times=False) as x:
            for a in ("_ADJUSTED", ""):
                p, t, q = (x[k].values[0] for k in ("PRES" + a, "TEMP" + a, f"TEMP{a}_QC")); ok = np.isfinite(p) & np.isfinite(t) & np.isin(q.astype(str), ["1", "2"])
                if ok.sum() > 15: break
            else: return None
            p, t = p[ok], t[ok]; o = np.argsort(p); p, t = p[o], t[o]
            return None if p[0] > 15 or p[-1] < 300 else np.interp(LEV, p, t, right=np.nan)
    except Exception as e: print(f, repr(e)[:90])


with cf.ThreadPoolExecutor(12) as ex: P = list(ex.map(prof, b.file))
b = b.assign(k=range(len(b))); good = [i for i, p in enumerate(P) if p is not None]; g = b.iloc[good]; A = np.array([P[i] for i in good]); print("good", len(good))
nov = {y: A[((g.t.dt.year == y) & (g.t.dt.month == 11)).values] for y in range(2005, now.year + 1)}; cnt = {y: len(v) for y, v in nov.items()}; print(cnt)
means = {y: v.mean(0) for y, v in nov.items() if len(v) >= 4}; past = [v for y, v in means.items() if y < now.year]; normal = np.mean(past, 0)
for y in (2015, 2023, now.year):
    if y in means: a = means[y] - normal; print(y, "largest", a.max().round(2), "at", LEV[a.argmax()], [round(float(v), 1) for v in a[1::6]])
one = nov[now.year] - normal; print("single profiles, largest", np.round(one.max(1), 1), LEV[one.argmax(1)])
mon = {m: A[((g.t.dt.year == now.year) & (g.t.dt.month == m)).values] for m in range(1, 13)}
c = g[g.t.dt.year == now.year].groupby("id").size().sort_values(ascending=False); print(c.head(8))
json.dump({"now": f"{now:%Y-%m-%d}", "years": years, "ever": int(d.id.nunique()), "profiles": int(len(d)), "box": BOX, "depth": LEV.tolist(), "normal": [round(float(v), 2) for v in normal], "from": min(means), "n": cnt,
           "nov": {str(y): [round(float(v), 2) for v in means[y]] for y in means}, "month": {str(m): [round(float(x), 2) for x in v.mean(0)] for m, v in mon.items() if len(v) >= 3}, "per_month": {m: len(v) for m, v in mon.items()}}, open(OUT / "robots.json", "w"), separators=(",", ":"))
