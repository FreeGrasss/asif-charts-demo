"""All the years behind us, one job a year (Freegrass, 30 December 2026: "Lets first get all that leads data from as far back as we can"). AWI's maps begin on 2 July 2012.
  python tools/icemove/history.py n 2017        from the main folder; writes hist/ice_n2017.tar and hist/ice_n2017.json
In the tar, for every day: n<day>h.webp (3 km), n<day>.webp (6 km), made like the maps of the globe (icemove.py), and w<day>.webp: how far the ice went until the next day (right and up on the map, km, 180 by 180, 12 bits a number as in way/), only when the pattern could really be followed: in summer and round Antarctica it mostly can't.
In the json: which days are there, and how well the pattern fits without and with the motion.
One connection to AWI's server per job, one file at a time; the workflow runs at most three jobs together. The results stand with the releases of asif-globe (tag ice-history), so nothing has to be asked twice."""
import datetime as D, ftplib, io, json, re, sys, tarfile, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "."); import numpy as np, icemove as I
from PIL import Image
H, Y = sys.argv[1], int(sys.argv[2]); O = Path("hist"); M = O / "maps"; M.mkdir(parents=True, exist_ok=True); t0 = time.time(); A, B = D.date(Y, 1, 1) - D.timedelta(days=2), min(D.date(Y, 12, 31) + D.timedelta(days=3), D.date.today() - D.timedelta(days=1))
if len(sys.argv) > 3: A = D.date.fromisoformat(sys.argv[3]); B = A + D.timedelta(days=14)      # two weeks, for a test
box = I.W / H; box.mkdir(parents=True, exist_ok=True)


def fetch():
    names = {}
    def login():
        q = ftplib.FTP("ftp.awi.de", timeout=90); q.login(); return q
    f = login(); m = D.date(A.year, A.month, 1)
    while m <= B:
        try:
            for l in f.nlst(f"/sea_ice/product/amsr2/v110/{H}h/{m.year}/{m.month:02d}"):
                q = re.search(rf"{H}h_SIC-LEADS_(\d{{8}})12_\d+\.tiff$", l)
                if q and A.strftime("%Y%m%d") <= q[1] <= B.strftime("%Y%m%d"): names[q[1]] = l
        except ftplib.error_perm: pass
        m = (m + D.timedelta(days=32)).replace(day=1)
    for n, d in enumerate(sorted(names)):
        p = box / f"{d}.tiff"
        if p.exists(): continue
        for go in range(4):
            try: b = io.BytesIO(); f.retrbinary("RETR " + names[d], b.write); p.write_bytes(b.getvalue()); break
            except Exception as e:
                print("again", d, repr(e)[:90], flush=True); time.sleep(20 * (go + 1))
                try: f = login()
                except Exception as x: print("no connection", repr(x)[:80], flush=True)
        if n % 60 == 0: print(d, n, "of", len(names), f"{time.time() - t0:.0f} s", flush=True)
    try: f.quit()
    except Exception: pass
    out = []
    for d in sorted(names):                                                    # a file that can't be read is left out
        try: I.read(H, d); out.append(d)
        except Exception as e: print("not readable", d, repr(e)[:80], flush=True)
    return out


def main():
    L = fetch(); at = {d: D.datetime.strptime(d, "%Y%m%d") + D.timedelta(hours=18) for d in L}; print(len(L), "files", L[:1], L[-1:], f"{time.time() - t0:.0f} s", flush=True)
    pairs = [(H, a, b) for a, b in zip(L, L[1:]) if (at[b] - at[a]).days == 1]; Z, fit = {}, {}
    with ProcessPoolExecutor(4) as ex:
        for n, (d, z, f) in enumerate(ex.map(I.step, pairs)):
            fit[d] = [round(float(q), 3) for q in f]
            if f[1] > .55 and f[1] - f[0] > .08: Z[d] = (z.astype(complex), f)
            if n % 60 == 0: print("motion", d, fit[d], f"{time.time() - t0:.0f} s", flush=True)
    land = None
    for d in L[:: max(1, len(L) // 14)]: q = I.read(H, d) > 100; land = q if land is None else land & q       # what is never sea; a missing piece of one day is not land
    day, from_, near = I.maker(H, at, Z, M, land, L, []); mine = [d for d in L if d.startswith(str(Y))]
    def one(d):
        try: return day(d)
        except Exception as e: print("no map", d, repr(e)[:120], flush=True)
    with ThreadPoolExecutor(4) as ex: done = [d for d in ex.map(one, mine) if d]
    c = 2 * I.LIM / I.NW; j, i = np.indices((I.NW, I.NW)); px, py = -I.LIM + c * (i + .5), I.CY[H] + I.LIM - c * (j + .5); gy, gx = ((I.Y0[H] - py) / 3.125 - .5 - I.K // 2) / I.K, ((px - I.X0[H]) / 3.125 - .5 - I.K // 2) / I.K; g = lambda r: I.nd.map_coordinates(r, [gy, gx], order=1, mode="nearest")
    for d in mine:
        if d not in Z: continue
        r, u = (np.clip(np.round((g(q) + 512) * 4), 0, 4095).astype(int) for q in (Z[d][0].real, Z[d][0].imag)); Image.fromarray(np.stack([r >> 4, u >> 4, (r & 15) << 4 | u & 15], -1).astype(np.uint8)).save(M / f"w{d}.webp", lossless=True, method=6)
    (O / f"ice_{H}{Y}.json").write_text(json.dumps({"year": Y, "days": done, "ways": [d for d in mine if d in Z], "fit": {d: fit[d] for d in mine if d in fit}, "source": "AWI AMSR2 sea ice concentration v110, SIC-LEADS, ftp.awi.de (Lars Kaleschke)"}, separators=(",", ":")))
    with tarfile.open(O / f"ice_{H}{Y}.tar", "w") as t:
        for p in sorted(M.glob("*.webp")): t.add(p, p.name)
    print(H, Y, len(done), "maps,", sum(d in Z for d in mine), "with their motion,", round((O / f"ice_{H}{Y}.tar").stat().st_size / 1e6), "MB", f"{time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__": main()
