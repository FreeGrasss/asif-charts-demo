"""The named currents as fixed lines on the map of the Arctic. currents.json says roughly where each one runs (a few points, latitude and longitude); this script
lets the line follow the strongest water of the model between those points (data/currents/mean_<depth>.webp, the average of 2026), so an arrow lies where the water
really goes. "ice" lines (the drift of the ice) stay as they were drawn. python3 tools/atlas/trace.py writes them into data/atlas.json and prints how well each one fits:
"with" is the part of the way in which the model's water goes in the direction of the arrow."""
import heapq, json
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; S, KM, HALF = 1600, 5, 3956.6
R = np.tan(np.radians(90 - 55.5) / 2)
def put(la, lo): r, a = np.tan(np.radians(90 - la) / 2) / R, np.radians(lo + 45); return (1 + r * np.sin(a)) * 500, (1 + r * np.cos(a)) * 500      # the same as xy() in atlas.py
cell = lambda m: ((m / 500 - 1) * HALF + S * KM / 2) / KM
back = lambda q: ((q * KM - S * KM / 2) / HALF + 1) * 500
def water(d, kept={}):
    if d not in kept:
        p = np.asarray(Image.open(ROOT / f"data/currents/mean_{d}.webp").convert("RGB")).astype(float); land = p[..., 0] == 0; q = (p[..., :2] - 128) / 127; q = np.sign(q) * q * q
        kept[d] = np.where(land, np.nan, q[..., 0]), np.where(land, np.nan, -q[..., 1])      # to the right, and down
    return kept[d]
AROUND = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if (a, b) != (0, 0) and np.gcd(a, b) == 1]
def way(U, V, A, B, room=70):
    x0, x1 = max(1, min(A[0], B[0]) - room), min(S - 2, max(A[0], B[0]) + room); y0, y1 = max(1, min(A[1], B[1]) - room), min(S - 2, max(A[1], B[1]) + room)
    best = {A: 0.}; came = {}; q = [(0., A)]; L = np.hypot(B[0] - A[0], B[1] - A[1]) or 1
    while q:
        c, n = heapq.heappop(q)
        if n == B: break
        if c > best[n]: continue
        for a, b in AROUND:
            m = (n[0] + a, n[1] + b)
            if not (x0 <= m[0] <= x1 and y0 <= m[1] <= y1) or np.isnan(U[m[1], m[0]]) or np.isnan(U[n[1] + b // 2 if b % 2 == 0 else n[1], n[0] + a // 2 if a % 2 == 0 else n[0]]): continue
            l = np.hypot(a, b); v = ((U[n[1], n[0]] + U[m[1], m[0]]) * a + (V[n[1], n[0]] + V[m[1], m[0]]) * b) / 2 / l
            off = abs((m[0] - A[0]) * (B[1] - A[1]) - (m[1] - A[1]) * (B[0] - A[0])) / L                                   # how far from the straight line
            t = c + l / (.02 + max(0, v)) * (1 + 6 * max(0, -v) / .05) * (1 + (off / 45) ** 2)
            if t < best.get(m, 1e18): best[m] = t; came[m] = n; heapq.heappush(q, (t, m))
    else: return None
    o = [B]
    while o[-1] != A: o.append(came[o[-1]])
    return o[::-1]
def snap(U, V, p, d, r=7):
    x, y = [int(round(float(v))) for v in p]; best, at = -1e9, None
    for b in range(-r, r + 1):
        for a in range(-r, r + 1):
            X, Y = x + a, y + b
            if 1 < X < S - 2 and 1 < Y < S - 2 and not np.isnan(U[Y, X]):
                s = U[Y, X] * d[0] + V[Y, X] * d[1] - .004 * np.hypot(a, b)
                if s > best: best, at = s, (X, Y)
    return at
def soft(P, w=9.):
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, d[-1], max(8, int(d[-1] / 1.5))); Q = np.stack([np.interp(s, d, P[:, i]) for i in (0, 1)], 1); n = int(3 * w); k = np.exp(-.5 * (np.arange(-n, n + 1) / w) ** 2); k /= k.sum()
    pad = np.vstack([2 * Q[0] - Q[n:0:-1], Q, 2 * Q[-1] - Q[-2:-n - 2:-1]]) if len(Q) > n + 1 else Q
    return np.stack([np.convolve(pad[:, i], k, "valid") for i in (0, 1)], 1) if len(Q) > n + 1 else Q
def currents():
    out = []
    for k in json.loads((HERE / "currents.json").read_text()):
        d = {"warm": 15, "cold": 15, "deep": 300}.get(k["kind"], 15) if "trace" not in k else k["trace"]; lines, fits = [], []
        for l in k["lines"]:
            P = [tuple(cell(v) for v in put(*p)) for p in l]; Q = None
            if k["kind"] != "ice":
                U, V = water(d); T = []
                for i, p in enumerate(P):
                    a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; q = np.array(b) - a; T.append(snap(U, V, p, q / np.hypot(*q)))
                T = [t for t in T if t]; W = T[:1]
                for a, b in zip(T, T[1:]):
                    g = way(U, V, a, b)
                    if g is None: print("   no way:", k["name"], a, b); W = None; break
                    W += g[1:]
                if W: Q = soft(W)
            if Q is None:                                                       # as it was drawn: a smooth line through the points
                E = np.array(P); E = np.vstack([2 * E[0] - E[1], E, 2 * E[-1] - E[-2]]); Q = np.array([.5 * (2 * b + (e - a) * t + (2 * a - 5 * b + 4 * e - f) * t ** 2 + (-a + 3 * b - 3 * e + f) * t ** 3) for a, b, e, f in zip(E, E[1:], E[2:], E[3:]) for t in np.linspace(0, 1, 12, endpoint=False)] + [E[-2]])
            else:
                Z = soft(W, 4.); g = np.gradient(Z, axis=0); g /= np.hypot(*g.T)[:, None]; X, Y = Z.round().astype(int).T; s = U[Y, X] * g[:, 0] + V[Y, X] * g[:, 1]; fits.append((float(np.nanmean(s > 0)), float(np.nanmedian(s))))
            step = max(1, round(3 / np.hypot(*(Q[1] - Q[0])))); Q = np.vstack([Q[:-1:step], Q[-1:]]); lines.append([[round(float(back(v)), 1) for v in p] for p in Q])
        q = {"kind": k["kind"], "name": k["name"], "text": k["text"], "rank": k.get("rank", 2), "lines": lines}
        if "depth" in k: q["depth"] = k["depth"]
        if fits and min(f[0] for f in fits) < .72: q["part"] = 1                      # the model shows only a part of it: a broken line on the map
        if fits and "part" not in q: q["cm"] = round(100 * float(np.mean([f[1] for f in fits])))
        print(f"{k['name'][:36]:37s} {k['kind']:5s} " + "  ".join(f"with {100 * a:3.0f}%  {100 * b:5.1f} cm/s" for a, b in fits)); out.append(q)
    return out
if __name__ == "__main__":
    p = ROOT / "data/atlas.json"; d = json.loads(p.read_text()); d["currents"] = currents(); p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"))); print(len(d["currents"]), "currents,", p.stat().st_size // 1000, "KB")
