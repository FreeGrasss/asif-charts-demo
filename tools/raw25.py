"""AWI's own map of every day (12 to 24 UTC), brought to 25 km, nothing mixed in from the days around it: raw25.py 2021 2022"""
import sys, re, io, time, ftplib, datetime as D, numpy as np, tifffile, os
A, B, T0 = int(sys.argv[1]), int(sys.argv[2]), time.time()
def login(): f = ftplib.FTP("ftp.awi.de", timeout=90); f.login(); return f
f = login(); names = {}
for y in range(A, B+1):
    for m in range(1, 13):
        try:
            for l in f.nlst(f"/sea_ice/product/amsr2/v110/nh/{y}/{m:02d}"):
                q = re.search(r"nh_SIC-LEADS_(\d{8})12_\d+\.tiff$", l)
                if q: names[q[1]] = l
        except ftplib.error_perm: pass
print(len(names), "files", flush=True); days, out, codes = [], [], set()
for n, d in enumerate(sorted(names)):
    for go in range(4):
        try: b = io.BytesIO(); f.retrbinary("RETR "+names[d], b.write); a = tifffile.imread(io.BytesIO(b.getvalue())).astype(np.float32); break
        except Exception as e:
            print("again", d, repr(e)[:80], flush=True); time.sleep(15*(go+1)); a = None
            try: f = login()
            except Exception: pass
    if a is None or a.shape != (3584, 2432): print("no", d, None if a is None else a.shape); continue
    if n % 200 == 0: codes |= set(np.unique(a[a > 100]).tolist())
    g = (a <= 100).astype(np.float32); s = lambda z: z.reshape(448, 8, 304, 8).sum((1, 3)); w = s(g); c = np.where(w > 5, s(np.where(a <= 100, a, 0))/np.maximum(w, 1), 255); days.append(d); out.append(np.round(c).astype(np.uint8))
    if n % 100 == 0: print(d, n, round(time.time()-T0), "s", flush=True)
np.savez_compressed("r.npz", days=np.array(days), ice=np.array(out)); os.rename("r.npz", f"raw_{A}.npz.json"); print("done", len(days), "codes", codes, round(time.time()-T0), "s")
