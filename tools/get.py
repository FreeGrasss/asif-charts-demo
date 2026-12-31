"""the weather that was forecast, and the warmth of the sea, for learning where new ice comes: get.py first last step name"""
import sys, datetime as D, json, time, urllib.request, os, io, numpy as np
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import eccodes as ec
a, b, step, name = sys.argv[1:5]; day = lambda s: D.datetime.strptime(s, "%Y%m%d"); T0 = time.time()
def get(u, p=None, n=None, tries=4, t=40):
    for g in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ASIF Charts", **({"Range": f"bytes={p}-{'' if n is None else p+n-1}"} if p is not None else {})}), timeout=t).read()
        except Exception as e:
            if "404" in repr(e) or g == tries-1: raise
            time.sleep(1.5*(g+1))
def grib(x):
    h = ec.codes_new_from_message(x); v = ec.codes_get_values(h).reshape(181, 360); la = ec.codes_get(h, "latitudeOfFirstGridPointInDegrees"); ec.codes_release(h); return (v if la > 0 else v[::-1])[:52].astype(np.float32)      # 90 to 39 north
def field(r, s):
    u = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{r:%Y%m%d}/00/atmos/gfs.t00z.pgrb2.1p00.f{s:03d}"; q = [l.split(":") for l in get(u+".idx").decode().splitlines()]; out = []
    w = {("TMP", "2 m above ground"): 0, ("UGRD", "10 m above ground"): 1, ("VGRD", "10 m above ground"): 2}; pos = {}
    for i, l in enumerate(q):
        if (l[3], l[4]) in w: pos[w[l[3], l[4]]] = (int(l[1]), int(q[i+1][1]) if i+1 < len(q) else None)
    lo, hi = min(p[0] for p in pos.values()), max(p[1] for p in pos.values())
    if hi-lo < 1500000: x = get(u, lo, hi-lo); return [grib(x[pos[k][0]-lo:pos[k][1]-lo]) for k in range(3)]
    return [grib(get(u, pos[k][0], pos[k][1]-pos[k][0])) for k in range(3)]
def one(d):      # d: the day of the last ice map; the run is that of 00 UTC the day after
    r = d+D.timedelta(days=1)
    try:
        with ThreadPoolExecutor(12) as ex: F = list(ex.map(lambda s: field(r, s), range(12, 145, 12)))
        F = np.array(F); m = (F[0::2]+F[1::2])/2; T = np.clip(np.round((m[:, 0]-273.15)*2)+128, 0, 255).astype(np.uint8); W = np.clip(np.round(m[:, 1:]*4)+128, 0, 255).astype(np.uint8)
    except Exception as e: return d, None, None, repr(e)[:80]
    S = None
    for back in (2, 1, 3, 4):      # the sea is a day or two late, as it is every day
        q = d-D.timedelta(days=back-1)
        try:
            import h5py; x = get(f"https://noaa-cdr-sea-surface-temp-optimum-interpolation-pds.s3.amazonaws.com/data/v2.1/avhrr/{q:%Y%m}/oisst-avhrr-v02r01.{q:%Y%m%d}.nc", tries=2)
            v = h5py.File(io.BytesIO(x))["sst"][0, 0][::-1][:204].astype(float); bad = v < -900; v[bad] = np.nan; import warnings; warnings.simplefilter("ignore"); v = np.nanmean(v.reshape(102, 2, 720, 2), (1, 3))/100; S = np.where(np.isnan(v), 255, np.clip(np.round((v+3)*8), 0, 254)).astype(np.uint8); break
        except Exception as e: err = repr(e)[:80]
    return d, np.concatenate([T[:, None], W], 1), S, "" if S is not None else "no sea "+err
if __name__ == "__main__":
    L = []; t = day(a)
    while t <= day(b): L.append(t); t += D.timedelta(days=int(step))
    R = []; part = 0
    def save():
        global R, part
        if R: np.savez_compressed(f"fx_{name}_{part}.npz", days=np.array([f"{q[0]:%Y%m%d}" for q in R]), f=np.array([q[1] for q in R]), sst=np.array([q[2] if q[2] is not None else np.full((102, 720), 255, np.uint8) for q in R])); os.rename(f"fx_{name}_{part}.npz", f"fx_{name}_{part}.npz.json"); print("saved", part, len(R), round(time.time()-T0), "s", flush=True); part += 1; R = []
    bad = 0
    with ProcessPoolExecutor(4) as ex:
        for q in ex.map(one, L):
            if q[3]: print(f"{q[0]:%Y%m%d}", q[3], flush=True); bad += 1
            if q[1] is not None: R.append(q)
            if len(R) == 110: save()
    save(); print("done", len(L), "bad", bad, round(time.time()-T0), "s")
