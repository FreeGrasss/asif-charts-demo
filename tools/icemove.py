#!/usr/bin/env python3
"""The ice that visibly moves (Freegrass, 30 December 2026: "I just want to see the ice move more clearly ... without exaggerating the leads"). python icemove.py [n s]
Numbers: AWI AMSR2 ice concentration v110, SIC-LEADS (the ice concentration minus a fifth of the share of leads, 3.125 km; Kaleschke, Alfred Wegener Institute; the leads after Roehrs and Kaleschke 2012),
given away "for free without warranty" at ftp.awi.de/sea_ice/product/amsr2 (readme v110). Everything else is our own; his animation is his.
1. Only the files of 12 to 24 UTC. In those of 0 to 12 UTC 30 to 50% is filled in from the file before: there the ice seems to stand still.
2. The way of the ice from one day to the next, from the pattern itself: blocks of 140 km, normalized cross-correlation, neighbours help each other, then a second, finer look. Laid beside 3,036 daily steps of
   drifting buoys (IABP, November and December 2026): correlation 0.90, median error 1.7 km a day, 13% too slow. The test, with the comparison, is in tools/icemove.
3. The way of the ice from the wind: at every place a share of the wind and a turning, and a slow current, fitted on the last five weeks (about 2% of the wind, 27 degrees to the right in the Arctic). That carries the
   ice on after the last measured day, and shares the way of a measured day over its hours. Beside the same buoys, with the wind as it really was: correlation 0.90, median error 2.8 km a day.
4. The map of a day: its own numbers and those of the days around it, each moved to that day. What is not real ice fades, what is real stays. Openings of up to 25% are drawn up to 1.45 times as strong.
Out, in ice/m: n20261229.webp and ...h.webp (6 and 3 km, 0 to 250 = 0 to 100%), way/n20261228.webp (four pictures under each other: how far the ice went since that map after 6, 12, 18 and 24 hours) and way/n_ahead.webp
(the same after the last map, every 6 hours): 180 cells of 50 km on the frame of ice/drift, 12 bits a number, 0 to 4095 = -512 to 512 km, red and green the high 8 bits of right and up, blue the low 4 of both.
ice/drift/mn<day>.webp: our own way a day in the form of ice/drift (-90 to 90 km a day). ice.json: "move". In summer there are no leads to follow: when the pattern does not fit, nothing is written and the page
takes Bremen's maps and the Navy's drift, as before."""
import datetime as D, ftplib, io, json, re, sys, time, urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from scipy import ndimage as nd
W = Path("work_move"); W.mkdir(exist_ok=True); S = "https://freegrasss.github.io/asif-globe/"; DAYS, SHOW, FINE, AHEAD, FIT = 95, 92, 7, 27, 36      # files kept, maps shown (three months, Freegrass, 30 December 2026), at 3 km, steps ahead, days that the share of the wind is worked out from
NW, LIM, CY = 180, 4500., {"n": 900., "s": 0.}; K = 16
X0, Y0 = {"n": -3850., "s": -3950.}, {"n": 5850., "s": 4350.}; cv2.setNumThreads(1)
A9, E9 = 6378.273, .081816153; TS = lambda f: np.tan(np.pi / 4 - f / 2) / ((1 - E9 * np.sin(f)) / (1 + E9 * np.sin(f))) ** (E9 / 2); T70, M70 = TS(np.radians(70)), np.cos(np.radians(70)) / np.sqrt(1 - (E9 * np.sin(np.radians(70))) ** 2)
def earth(H, x, y):
    """kilometres on the map to longitude and latitude (polar stereographic, true at 70 degrees, Hughes 1980)"""
    k = np.pi / 2 - 2 * np.arctan(np.hypot(x, y) * T70 / (A9 * M70)); E = E9 ** 2; f = np.degrees(k + (E / 2 + 5 * E ** 2 / 24 + E ** 3 / 12) * np.sin(2 * k) + (7 * E ** 2 / 48 + 29 * E ** 3 / 240) * np.sin(4 * k))
    return (np.degrees(np.arctan2(x, -y)) - 45, f) if H == "n" else (np.degrees(np.arctan2(x, y)), -f)
def files(H, now):
    """the last files of 12 to 24 UTC, kept in the workflow's cache"""
    f = ftplib.FTP("ftp.awi.de", timeout=60); f.login(); names = {}
    for back in (0, 1, 2, 3):
        y, m = (now.year * 12 + now.month - 1 - back) // 12, (now.year * 12 + now.month - 1 - back) % 12 + 1
        try:
            for l in f.nlst(f"/sea_ice/product/amsr2/v110/{H}h/{y}/{m:02d}"):
                q = re.search(rf"{H}h_SIC-LEADS_(\d{{8}})12_\d+\.tiff$", l)
                if q: names[q[1]] = l
        except ftplib.error_perm: pass
    want = sorted(names)[-(DAYS if H == "n" else 36):]; box = W / H; box.mkdir(exist_ok=True)
    for p in box.glob("*.tiff"):
        if p.stem < want[0]: p.unlink(); p.with_suffix(".bremen").unlink(missing_ok=True)
    for d in want:
        p = box / f"{d}.tiff"; lent = p.with_suffix(".bremen")
        if lent.exists():      # AWI has filled its hole: away with what we borrowed
            for q in (lent, p, *box.glob(f"{d}_*.npz"), *box.glob(f"*_{d}.npz")): q.unlink(missing_ok=True)
        if not p.exists(): b = io.BytesIO(); f.retrbinary("RETR " + names[d], b.write); p.write_bytes(b.getvalue())
    f.close(); return want
def holes(H, L):
    """days that AWI does not have (19 October to 17 November 2026, for instance): the map of Bremen, from the same satellite and on the same grid, but with hardly any leads in it. Gives back which days these are"""
    import netCDF4 as nc, tifffile; from ice import BREMEN, fetch; day = lambda q: D.datetime.strptime(q, "%Y%m%d"); made = holes.made = []; around = {}
    def where(d):      # Bremen's map sometimes sees ice where there is none (stripes of bad weather off Newfoundland): only the ice within 125 km of what AWI had before the hole or has after it stays. And it has no lakes: there AWI's numbers from before and after the hole are used (without them the nearest ice was taken, and Lake Superior was white in October)
        k = (max(q for q in L if q < d), min(q for q in L if q > d))
        if k not in around:
            a, b = (read(H, q) for q in k); firm = lambda q: cv2.morphologyEx(((q >= 15) & (q <= 100)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); ok = cv2.dilate(firm(a) | firm(b), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0      # firm: not the thin line of false ice along every coast
            around[k] = ok, np.where(a > 100, b, a), np.where(b > 100, a, b), day(k[0]), day(k[1])
        return around[k]
    all_ = [(day(L[0]) + D.timedelta(days=k)).strftime("%Y%m%d") for k in range((day(L[-1]) - day(L[0])).days)]; gap, lists = [], {}
    for d in (q for q in all_ if q not in L):
        p = W / H / f"{d}.tiff"
        try:
            if not p.exists() or p.with_suffix(".bremen").exists() and p.with_suffix(".bremen").read_text() != "4":
                y = d[:4]
                if y not in lists: lists[y] = {m[1]: m[0] for m in re.finditer(rf"asi-AMSR2-{H}3125-(\d{{8}})-v[\d.]+\.nc", fetch(f"{BREMEN}{H}3125/netcdf/{y}/").decode("utf8", "ignore"))}
                x = nc.Dataset("x", memory=fetch(f"{BREMEN}{H}3125/netcdf/{y}/{lists[y][d]}", tries=3)); z = np.ma.filled(x["z"][:].astype(np.float32), np.nan); Y = np.array(x["y"][:]); x.close(); z = z[::-1] if Y[1] > Y[0] else z
                if z.shape != read(H, L[0]).shape or np.isfinite(z).mean() < .1: raise ValueError("another shape, or empty")
                ok, a, b, ta, tb = where(d); m = (day(d) - ta) / (tb - ta); z = np.where(np.isfinite(z), np.where(ok, np.clip(np.round(z), 0, 100), 0), np.where((a > 100) | (b > 100), 255, np.round(a * (1. - m) + b * m))); tifffile.imwrite(p, z.astype(np.uint8), compression="zlib"); p.with_suffix(".bremen").write_text("4"); made.append(d)
            gap.append(d)
        except Exception as e: print("no map for", H, d, repr(e)[:120], flush=True)
    if gap: print(H, len(gap), "days borrowed from Bremen:", gap[0], "to", gap[-1], flush=True)
    return gap
def read(H, d): import tifffile; return tifffile.imread(W / H / f"{d}.tiff")
def forms(a):
    """the small forms in the ice: what is more open than its surroundings"""
    b = a.astype(np.float32); b[a > 100] = 100; o = np.clip(100 - b, 0, 35); w = (a <= 100).astype(np.float32); G = lambda z, s: cv2.GaussianBlur(z, (0, 0), s); return (G(o, .9) - G(o, 9) / np.maximum(G(w, 9), .05)) * w
def follow(p, q, land, step, half, far):
    """where the forms of p are found back in q: right and down, in cells, for every cell"""
    h, w = p.shape; gy, gx = np.mgrid[half + far:h - half - far:step, half + far:w - half - far:step]; n = 2 * far + 1; C = np.zeros(gy.shape + (n, n), np.float32); thin = land[::4, ::4]
    for i in range(gy.shape[0]):
        for j in range(gy.shape[1]):
            y, x = gy[i, j], gx[i, j]
            if thin[(y - half) // 4:(y + half) // 4, (x - half) // 4:(x + half) // 4].mean() > .6: continue
            t = p[y - half:y + half + 1, x - half:x + half + 1]
            if t.std() < 1: continue
            C[i, j] = cv2.matchTemplate(q[y - half - far:y + half + far + 1, x - half - far:x + half + far + 1], t, cv2.TM_CCOEFF_NORMED)
    C = nd.uniform_filter(C, (3, 3, 1, 1)); k = C.reshape(gy.shape + (-1,)); m = k.argmax(-1); top = k.max(-1); py, px = np.divmod(m, n); I, J = np.indices(m.shape); cy, cx = np.clip(py, 1, n - 2), np.clip(px, 1, n - 2)
    def sub(a, b, c): e = a - 2 * b + c; return np.clip(np.where(np.abs(e) > 1e-6, .5 * (a - c) / np.where(np.abs(e) > 1e-6, e, 1), 0), -.5, .5)
    v = py - far + sub(C[I, J, cy - 1, cx], C[I, J, cy, cx], C[I, J, cy + 1, cx]); u = px - far + sub(C[I, J, cy, cx - 1], C[I, J, cy, cx], C[I, J, cy, cx + 1]); ok = top > .12
    for _ in range(3): mu, mv = (nd.generic_filter(np.where(ok, z, np.nan), np.nanmedian, 5) for z in (u, v)); ok &= np.hypot(u - mu, v - mv) < 2
    g = ok * top; low = nd.gaussian_filter(g, 1.6); away = low < .02; yy, xx = np.indices((h, w)).astype(np.float32); mx, my = ((xx - gx[0, 0]) / step).astype(np.float32), ((yy - gy[0, 0]) / step).astype(np.float32); out = []
    for z in (u, v): s = nd.gaussian_filter(np.where(ok, z, 0) * g, 1.6) / np.maximum(low, 1e-3); s[away] = 0; out.append(cv2.remap(s.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    return out
def warp(z, u, v): h, w = z.shape; yy, xx = np.indices((h, w)).astype(np.float32); return cv2.remap(z, (xx - u).astype(np.float32), (yy - v).astype(np.float32), cv2.INTER_LINEAR)
def step(job):
    """the way from one day to the next: right and up, km, on the coarse grid; and how well it fits"""
    import warnings; warnings.filterwarnings("ignore"); H, d, e = job; f = W / H / f"{d}_{e}.npz"
    if f.exists(): q = np.load(f); return d, q["z"], q["fit"]
    a, b = read(H, d), read(H, e); land = a > 100; r = slice(300, 3000) if H == "n" else slice(0, a.shape[0]); P, Q, L = forms(a)[r], forms(b)[r], land[r]; u, v = follow(P, Q, L, 8, 22, 18); du, dv = follow(warp(P, u, v), Q, L, 6, 13, 4); u, v = u + du, v + dv
    m = (nd.distance_transform_edt(~L) > 40) & (a[r] > 85) & (a[r] <= 100) & (b[r] > 85) & (b[r] <= 100); c = lambda p, q: float(np.corrcoef(p[m], q[m])[0, 1]); fit = np.array([c(P, Q), c(warp(P, u, v), Q)]); z = np.zeros(a.shape, np.complex64); z[r] = (u - 1j * v) * 3.125; z = z[K // 2::K, K // 2::K]
    np.savez_compressed(f, z=z, fit=fit); return d, z, fit
class Wind:
    """GFS at ten metres from our own maps, on the coarse grid of the ice: right and up on the map, m/s"""
    def __init__(s, lo, la, H): g = np.radians(lo + 45) if H == "n" else np.radians(lo); s.e = np.exp(1j * g) if H == "n" else np.exp(-1j * g); s.H = H; s.n = np.exp(1j * (g + np.pi / 2)) if H == "n" else np.exp(1j * (np.pi / 2 - g)); s.y, s.x = np.clip(90 - la - .5, 0, 179), (lo % 360) - .5; s.d = {}; s.at = {}
    def get(s, t):
        k = t.strftime("%Y%m%d%H")
        if k not in s.d:
            f = W / "wind" / f"{k}.webp"
            if not f.exists() or k in s.at:
                b = None
                for u in ([s.at[k] + ".webp"] if k in s.at else [f"past/{k}.webp"]):
                    try: b = urllib.request.urlopen(urllib.request.Request(S + u, headers={"User-Agent": "ASIF Charts"}), timeout=60).read()
                    except Exception as e: print("no wind", k, repr(e)[:80])
                if b is None and not f.exists(): s.d[k] = None; return None
                if b: f.parent.mkdir(exist_ok=True); f.write_bytes(b)
            a = np.asarray(Image.open(f).convert("RGB")).astype(float) / 255 * 100 - 50; q = lambda z: nd.map_coordinates(z, [s.y, s.x], order=1, mode="grid-wrap"); s.d[k] = q(a[..., 1]) * s.e + q(a[..., 2]) * s.n
        return s.d[k]
    def way(s, a, b, t0, t1):
        """how far the wind alone brings the ice from t0 to t1 (km)"""
        out = np.zeros(s.x.shape, complex); t = t0
        while t < t1:
            e = min(t + D.timedelta(hours=3), t1); m = t + (e - t) / 2; h = m.replace(hour=m.hour // 6 * 6, minute=0, second=0); w = (m - h).total_seconds() / 21600; p, q = s.get(h), s.get(h + D.timedelta(hours=6)); p = q if p is None else p; q = p if q is None else q
            if p is None: return None
            out += (a * (p * (1 - w) + q * w) + b) * ((e - t).total_seconds() / 86400); t = e
        return out
def maker(H, at, Z, M, land, fine, redo):
    """the maps of the days, for the daily run (main) and for the years behind us (tools/icemove/history.py). at: day to moment, Z: day to its way, fine: the days that get a map at 3 km too, redo: the days that are made again"""
    sys.path.insert(0, "."); from ice import calm, full
    shape = land.shape; cy, cx = np.mgrid[K // 2:shape[0]:K, K // 2:shape[1]:K]
    jj, ii = np.indices(cy.shape).astype(float); from_ = lambda q, d: (lambda g: g(q.real) + 1j * g(q.imag))(lambda r: nd.map_coordinates(r, [jj + d.imag / 3.125 / K, ii - d.real / 3.125 / K], order=1, mode="nearest"))      # the field q at the place d kilometres back
    yy, xx = np.indices(shape).astype(np.float32); mx, my = ((xx - K // 2) / K).astype(np.float32), ((yy - K // 2) / K).astype(np.float32); big = lambda q: cv2.remap(q.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    go = lambda d: Z[d][0] if d in Z else np.zeros(cy.shape, complex); near = lambda d, k: (at[d] + D.timedelta(days=k)).strftime("%Y%m%d")
    def day(d):
        """the map of a day, with the help of the days around it. A map that has both its neighbours is made once"""
        if d not in redo and (M / f"{H}{d}.webp").exists() and (d not in fine or (M / f"{H}{d}h.webp").exists()): return d
        parts = [(d, np.zeros(cy.shape, complex), 0)]; b = np.zeros(cy.shape, complex); e = d
        for k in (1, 2):
            p = near(e, -1)
            if p not in Z: break
            q = go(p); b = b + from_(q, b + from_(q, b) / 2); parts.append((p, b, k)); e = p
        f = np.zeros(cy.shape, complex); e = d
        for k in (1, 2):
            if e not in Z: break
            f = f + from_(go(e), -f); e = near(e, 1); parts.append((e, -f, k))
        s = n9 = 0
        for e, b, k in parts: q = read(H, e); g = (q <= 100).astype(np.float32); u, v, wt = big(b.real) / 3.125, -big(b.imag) / 3.125, float(np.exp(-k * k)); s = s + wt * warp(np.where(q > 100, 0, q).astype(np.float32), u, v); n9 = n9 + wt * warp(g, u, v)
        own = read(H, d).astype(np.float32); own[own > 100] = np.nan; r = np.where(n9 > .05, s / np.maximum(n9, 1e-3), np.nan); mix = np.clip(n9 / .4, 0, 1); r = np.where(np.isnan(own), r, np.where(np.isnan(r), own, r * mix + own * (1 - mix))); r[land & (np.hypot(X0[H] + 3.125 * (xx + .5), Y0[H] - 3.125 * (yy + .5)) > 200)] = np.nan
        bad = np.isnan(r); X, Y = X0[H] + 3.125 * (xx + .5), Y0[H] - 3.125 * (yy + .5); r = full(r, bad); r = calm(r, bad & (np.hypot(X, Y) < 200)) if H == "n" else r; o = 100 - r; o = np.where(o < 25, o * (1.45 - .45 * o / 25), o); r = 100 - o; low = r < 15; r[low] *= np.clip((r[low] - 5) / 10, 0, 1)
        q = lambda name, z, k: Image.fromarray(np.clip(np.round(z * 2.5), 0, 250).astype(np.uint8)).convert("RGB").save(M / name, quality=k, method=6)
        q(f"{H}{d}.webp", r.reshape(shape[0] // 2, 2, shape[1] // 2, 2).mean((1, 3)), 82)
        if d in fine: q(f"{H}{d}h.webp", r, 82)
        return d
    return day, from_, near
def main(H, now):
    t0 = time.time(); L = files(H, now); gap = set(holes(H, L) if H == "n" else []); L = sorted({*L, *gap}); at = {d: D.datetime.strptime(d, "%Y%m%d") + D.timedelta(hours=18) for d in L}
    if len(L) < 12 or (now - at[L[-1]]).days > 6: raise SystemExit(f"{H}: only {len(L)} files, last {L[-1:]}")
    pairs = [(H, a, b) for a, b in zip(L, L[1:]) if (at[b] - at[a]).days == 1 and not {a, b} & gap]
    with ProcessPoolExecutor(4) as ex: Z = {d: (z.astype(complex), f) for d, z, f in ex.map(step, pairs)}
    for p in (W / H).glob("*_*.npz"):
        if p.stem.split("_")[0] not in L: p.unlink()
    fit = np.array([Z[d][1] for d in sorted(Z)]); print(H, len(L), "files", L[0], L[-1], "fit standing still %.2f, moved %.2f, last days %s" % (*fit.mean(0), fit[-4:].round(2).tolist()), f"{time.time() - t0:.0f} s", flush=True)
    if fit[-5:, 1].mean() < .55 or (fit[-5:, 1] - fit[-5:, 0]).mean() < .08: print(H, "the pattern can't be followed now: nothing written"); return None
    a = read(H, L[-1]); shape = a.shape; cy, cx = np.mgrid[K // 2:shape[0]:K, K // 2:shape[1]:K]; x, y = X0[H] + 3.125 * (cx + .5), Y0[H] - 3.125 * (cy + .5); wind = Wind(*earth(H, x, y), H); land = np.min([read(H, d) for d in L[-40::4]], 0) > 100; dist = nd.distance_transform_edt(~land)[cy, cx] * 3.125
    book = json.loads(urllib.request.urlopen(S + "weather.json", timeout=60).read()); wind.at = {q[0][:13].replace("-", "").replace("T", ""): q[1] for q in book["frames"]}
    # the share of the wind, per place, neighbours together
    use = []
    for d in sorted(Z)[-FIT:]:
        w = [wind.get(at[d] + D.timedelta(hours=6 * i)) for i in range(5)]
        if any(q is None for q in w): continue
        i = read(H, d)[cy, cx]; use.append((Z[d][0], (w[0] / 2 + w[1] + w[2] + w[3] + w[4] / 2) / 4, (i > 85) & (i <= 100) & (dist > 12)))
    if len(use) < 8: print(H, "too little wind for the fit"); return None
    z, w, m = (np.array(q) for q in zip(*use)); one = (z[m] * np.conj(w[m])).sum() / (np.abs(w[m]) ** 2).sum(); G = lambda q: nd.gaussian_filter(q.real, 5) + 1j * nd.gaussian_filter(q.imag, 5) if np.iscomplexobj(q) else nd.gaussian_filter(q.astype(float), 5)
    n, sw, sz, sww, szw = G(m.sum(0)) + 1e-6, G((m * w).sum(0)), G((m * z).sum(0)), G((m * np.abs(w) ** 2).sum(0)), G((m * z * np.conj(w)).sum(0)); hold = .15 * sww + 1; A = (szw - sz * np.conj(sw) / n + one * hold) / (sww - np.abs(sw) ** 2 / n + hold); B = (sz - A * sw) / n; B[n < .05] = 0
    print(H, "%.1f%% of the wind, turned %.0f degrees, explains %.2f, from %d days" % (abs(one) / .864, np.degrees(np.angle(one)), 1 - (np.abs(z - A * w - B)[m] ** 2).sum() / (np.abs(z)[m] ** 2).sum(), len(use)), flush=True)
    for d0, d1 in zip(L, L[1:]):      # where a day is borrowed there are no leads to follow: there the wind says how far the ice went (as good as the pattern beside the buoys, a little slower: 1.1)
        if {d0, d1} & gap and (at[d1] - at[d0]).days == 1:
            q = wind.way(A, B, at[d0], at[d1])
            if q is not None: Z[d0] = (q * 1.1, np.zeros(2))
    from ice import D as BOX; M = BOX / "m"; (M / "way").mkdir(parents=True, exist_ok=True); show = L[-SHOW:]; day, from_, near = maker(H, at, Z, M, land, L[-FINE:], [*L[-4:], *getattr(holes, "made", [])])
    with ThreadPoolExecutor(4) as ex: done = list(ex.map(day, show))
    # how far the ice went: every six hours
    c = 2 * LIM / NW; j, i = np.indices((NW, NW)); px, py = -LIM + c * (i + .5), CY[H] + LIM - c * (j + .5); gy, gx = ((Y0[H] - py) / 3.125 - .5 - K // 2) / K, ((px - X0[H]) / 3.125 - .5 - K // 2) / K; small = lambda q: (lambda g: g(q.real) + 1j * g(q.imag))(lambda r: nd.map_coordinates(r, [gy, gx], order=1, mode="nearest"))
    def pack(name, L9):
        rows = []
        for q in L9: q = small(q); r, u = (np.clip(np.round((v + 512) * 4), 0, 4095).astype(int) for v in (q.real, q.imag)); rows.append(np.stack([r >> 4, u >> 4, (r & 15) << 4 | u & 15], -1))
        Image.fromarray(np.vstack(rows).astype(np.uint8)).save(M / "way" / name, lossless=True, method=6)
    ways = []
    for d in show[:-1]:
        if d not in Z: continue
        if d not in L[-4:] and (M / "way" / f"{H}{d}.webp").exists(): ways.append(d); continue
        whole, F = Z[d][0], []; al = wind.way(A, B, at[d], at[d] + D.timedelta(days=1))
        for k in (1, 2, 3, 4): p = wind.way(A, B, at[d], at[d] + D.timedelta(hours=6 * k)); F.append(whole * k / 4 + (0 if al is None or p is None else (p - al * k / 4) * .9))
        pack(f"{H}{d}.webp", [from_(q, from_(q, q) / 2) for q in F]); ways.append(d)
    tot, F, last = np.zeros(cy.shape, complex), [], at[L[-1]]
    for k in range(AHEAD):
        p = wind.way(A, B, last + D.timedelta(hours=6 * k), last + D.timedelta(hours=6 * k + 6))
        if p is None: break
        q = p * 1.1; tot = q + from_(tot, q); F.append(tot)      # 1.1: the fit is a little slower than the buoys
    if len(F) < 12: print(H, "no wind for the days to come"); return None
    pack(f"{H}_ahead.webp", F)
    # the same as a speed a day, for the lines of the ice drift
    BD = BOX / "drift"; BD.mkdir(exist_ok=True); own = []; conc = np.where(land, 0, a)[cy, cx].astype(float); ice = np.clip(nd.map_coordinates(nd.gaussian_filter((conc > 30).astype(float), .7), [gy, gx], order=1, mode="constant") * 254 + 1, 1, 255)
    def speed(name, q): q = small(q); Image.fromarray(np.stack([np.clip(np.round((v + 90) / 180 * 254), 0, 254) for v in (q.real, q.imag)] + [ice], -1).astype(np.uint8)).save(BD / f"m{H}{name}.webp", lossless=True, method=6); own.append(name)
    for d in sorted(Z): speed(near(d, 1), (Z[d][0] + (Z[near(d, 1)][0] if near(d, 1) in Z else Z[d][0])) / 2)
    for k in range(1, 7):
        n0 = last + D.timedelta(days=k, hours=-18); p = wind.way(A, B, n0, n0 + D.timedelta(days=1))
        if p is not None and n0.strftime("%Y%m%d") not in own: speed(n0.strftime("%Y%m%d"), p * 1.1)
    for p in M.glob(f"{H}2*.webp"):
        if p.name[1:9] not in show or p.name.endswith("h.webp") and p.name[1:9] not in L[-FINE:]: p.unlink()
    for p in (M / "way").glob(f"{H}2*.webp"):
        if p.name[1:9] not in ways: p.unlink()
    for p in BD.glob(f"m{H}2*.webp"):
        if p.name[2:10] not in own: p.unlink()
    print(H, "maps", len(done), "steps ahead", len(F), round(sum(p.stat().st_size for p in M.rglob(H + "*")) / 1e6, 1), "MB", f"{time.time() - t0:.0f} s", flush=True)
    return {"days": show, "lent": sorted(gap & set(show)), "ways": ways, "fine": L[-FINE:], "hour": 18, "step": 6, "ahead": len(F), "frame": {"n": NW, "lim": LIM, "cy": CY[H]}, "grid": {"x0": X0[H], "y1": Y0[H], "w": shape[1] * 3.125, "h": shape[0] * 3.125}, "drift": sorted(own), "share": round(abs(one) / .864, 2), "turn": round(float(np.degrees(np.angle(one)))), "fit": fit.mean(0).round(2).tolist()}
if __name__ == "__main__":
    now = D.datetime.now(D.timezone.utc).replace(tzinfo=None); out = {}; from ice import D as BOX, state
    f = BOX / "ice.json"; old = (json.loads(f.read_text()) if f.exists() else {}).get("move") or {}
    for H in sys.argv[1:] or ["n", "s"]:
        try: r = main(H, now)
        except Exception as e: print("::warning::icemove", H, repr(e)[:300]); r = old.get(H) if old.get(H) and (now - D.datetime.strptime(old[H]["days"][-1], "%Y%m%d")).days < 5 else None
        if r: out[H] = r
    state(move=out)
