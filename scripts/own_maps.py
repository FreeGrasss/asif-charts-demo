"""Maps that the site used to borrow from institutes, now made here from their open data (Freegrass, 26 December 2026: "we need to make as much possible ourselves").
  maps/Sharp ice Arctic.webp, maps/Sharp ice Antarctica.webp   ice concentration at 3.125 km, one point of the picture is one cell of the data: University of Bremen, AMSR2, ASI method (the smaller ones for the page: "... small.webp")
  temperature/World sea anomaly.webp                           the sea temperature of the whole Earth against normal: NOAA OISST v2.1 (from the numbers that asif-globe already keeps for the weather map)
Run from inside charts/. A map that is there already is not made again."""
import datetime as dt
import gzip
import io
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mc
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
from PIL import Image
from scipy import ndimage

import ice_maps

B, GLOBE, STATE = "https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/", "https://freegrasss.github.io/asif-globe/", Path("maps/own_maps.json")
INK, LOOK = "#13293d", 4      # LOOK: one higher when the look changes, then all maps are made again
ICE = mc.LinearSegmentedColormap.from_list("sharp", [(0, "#10304d"), (.15, "#17466c"), (.45, "#3f86b5"), (.75, "#83bbdc"), (.9, "#bcdcee"), (.97, "#e6f3fa"), (1, "#ffffff")])


def picture(rgb, title, note, credit, name, scale=None):
    """the picture itself keeps every point; a white strip above and below carries the title, the scale and the source"""
    h, w = rgb.shape[:2]; k = w / 1800; top, low = round(76 * k), round(120 * k); fig = plt.figure(figsize=(w / 100, (h + top + low) / 100), dpi=100, facecolor="white"); H = h + top + low
    ax = fig.add_axes([0, low / H, 1, h / H]); ax.imshow(rgb, interpolation="nearest", aspect="auto"); ax.axis("off")
    fig.text(.5, 1 - top / 2 / H, title, ha="center", va="center", fontsize=25 * k, fontweight="bold", color=INK); fig.text(.985, low * .22 / H, credit, ha="right", va="center", fontsize=13.5 * k, style="italic", color=INK); fig.text(.015, low * .22 / H, note, ha="left", va="center", fontsize=13.5 * k, color=INK)
    if scale:
        cmap, lo, hi, ticks, unit = scale; c = fig.add_axes([.32, low * .72 / H, .36, low * .14 / H]); c.imshow(np.linspace(0, 1, 512)[None], cmap=cmap, aspect="auto", extent=[lo, hi, 0, 1]); c.set_yticks([]); c.set_xticks(ticks); c.tick_params(labelsize=13.5 * k, length=0, pad=3 * k, colors=INK); [s.set_visible(False) for s in c.spines.values()]; fig.text(.69, low * .78 / H, unit, ha="left", va="center", fontsize=13.5 * k, color=INK)
    b = io.BytesIO(); fig.savefig(b, dpi=100, facecolor="white"); plt.close(fig); im = Image.open(b).convert("RGB"); im.save(f"{name}.webp", quality=88, method=6); s = im.resize((1100, round(im.height * 1100 / im.width)), Image.LANCZOS); s.save(f"{name} small.webp", quality=86, method=6)
    print(name, im.size, round(Path(f"{name}.webp").stat().st_size / 1e6, 2), "MB", round(Path(f"{name} small.webp").stat().st_size / 1e3), "kB")


def ground(hemi, x, y, white=True):
    """the land: NASA's Blue Marble with the light of NOAA's height map on it, on the same grid (tools/atlas/polar_land.py); in the north with the snow of today, or without (white: Freegrass, 26 December 2026: "if people could switch it on or off")"""
    read = lambda n: np.asarray(Image.open(Path(__file__).resolve().parent.parent / f"data/land-{hemi.lower()}{n}.webp").convert("RGB")); a = read("")
    if a.shape[:2] != x.shape: raise ValueError(f"the land has another size: {a.shape} {x.shape}")
    if hemi == "Arctic" and white: a = np.where(snow(x, y)[..., None], read("-snow"), a)
    return a


def snow(x, y):
    """where snow lies on the land: the daily map of the US National Ice Center (IMS, 4 km, NSIDC G02156). x, y: kilometres on the grid of the ice map. When there is no answer: the last snow we have"""
    keep, R, E = Path("maps/snow.png"), "https://noaadata.apps.nsidc.org/NOAA/G02156/4km/", .0818191908
    try:
        for back in range(6):
            d = dt.date.today() - dt.timedelta(back)
            raw = ice_maps.fetch(f"{R}{d:%Y}/ims{d:%Y%j}_00UTC_4km_v1.3.asc.gz")                    # None: not there yet
            if raw: break
        t = gzip.decompress(raw).split(b"\n")
        g = np.array([np.frombuffer(r.strip(), np.uint8) for r in t if len(r.strip()) == 6144 and r.strip().isdigit()]) - 48
        if g.shape != (6144, 6144): raise ValueError(f"no snow map {g.shape}")
        T = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2); M = lambda p: np.cos(p) / np.sqrt(1 - (E * np.sin(p)) ** 2); p, q = np.radians(70), np.radians(60)      # from 70 degrees and 45 west to 60 degrees and 80 west
        r, l = np.hypot(x, y) * T(p) / M(p) * M(q) / T(q), np.arctan2(x, -y) + np.radians(35); v = g[np.floor(-r * np.cos(l) / 4 + 3072).astype(int).clip(0, 6143), np.floor(r * np.sin(l) / 4 + 3072).astype(int).clip(0, 6143)]
        near = ndimage.distance_transform_edt((v != 2) & (v != 4), return_distances=False, return_indices=True); s = v[tuple(near)] == 4; Image.fromarray(s).save(keep); print("snow of", d, round(s.mean(), 2)); return s
    except Exception as e:
        print("snow:", repr(e)[:200]); return np.asarray(Image.open(keep)).astype(bool)


def sharp(hemi, done):
    H = "n" if hemi == "Arctic" else "s"; y = dt.date.today().year; files = []
    for q in (y, y - 1):
        raw = ice_maps.fetch(f"{B}{H}3125/netcdf/{q}/"); files = sorted(set(re.findall(rf"asi-AMSR2-{H}3125-(\d{{8}})-v[\d.]+\.nc", (raw or b"").decode("utf8", "ignore"))))
        if files: break
    day = files[-1]
    if done.get(hemi) == day and Path(f"maps/Sharp ice {hemi}.webp").exists(): return print(hemi, day, "is there already")
    v = re.search(rf"asi-AMSR2-{H}3125-{day}-(v[\d.]+)\.nc", raw.decode("utf8", "ignore")).group(1)
    with netCDF4.Dataset("x", memory=ice_maps.fetch(f"{B}{H}3125/netcdf/{q}/asi-AMSR2-{H}3125-{day}-{v}.nc")) as d: z = np.ma.filled(d["z"][:].astype(np.float32), np.nan); X, Y = np.array(d["x"][:]) / 1000, np.array(d["y"][:]) / 1000
    box = (-3200, 2500, -3900, 2700) if H == "n" else (-3300, 3500, -3350, 3650); i, j = np.flatnonzero((Y > box[2]) & (Y < box[3])), np.flatnonzero((X > box[0]) & (X < box[1])); z = z[np.ix_(i, j)]; x, yy = np.meshgrid(X[j], Y[i])
    if Y[1] > Y[0]: z, x, yy = z[::-1], x[::-1], yy[::-1]
    hole = (np.hypot(x, yy) < 640) & ~np.isfinite(z) if H == "n" else np.zeros(z.shape, bool); rgb = (ICE(np.clip(np.nan_to_num(z) / 100, 0, 1))[..., :3] * 255).astype(np.uint8); land = ~np.isfinite(z) & ~hole & ~((H == "s") & (np.hypot(x, yy) > 4150)); edge = land & ndimage.binary_dilation(~land & ~hole); rgb[hole] = [214, 222, 229]      # north of 84 degrees there is no land: there the satellite did not look; the corners of the southern map are sea without a measurement
    t = dt.datetime.strptime(day, "%Y%m%d")
    for white in ((True, False) if H == "n" else (True,)):
        rgb[land] = ground(hemi, x, yy, white)[land]; rgb[edge] = (rgb[edge] * .45).astype(np.uint8)
        picture(rgb, f"The ice {'of the Arctic' if H == 'n' else 'around Antarctica'} | {t.day} {t:%b %Y}", "One point is 3 km. Below 15% it can also be clouds or waves" + (". Grey at the Pole: not seen" if H == "n" else ""), "Ice: University of Bremen, AMSR2 · Land: NASA, NOAA" + (" · Snow: IMS" if H == "n" and white else "") + " · Map: ASIF Charts", f"maps/Sharp ice {hemi}" + ("" if white else " no snow"), (ICE, 0, 100, [0, 25, 50, 75, 100], "% ice"))
    done[hemi] = day


def sea(done):
    j = json.loads(ice_maps.fetch(GLOBE + "anom/anom.json")); f = j["frames"][-1]; lo, hi = j["r"]["anom"][:2]
    if done.get("sea") == f[1] and Path("temperature/World sea anomaly.webp").exists(): return print("sea", f[1], "is there already")
    a = np.asarray(Image.open(io.BytesIO(ice_maps.fetch(f"{GLOBE}anom/{f[1]}a.webp"))).convert("L")).astype(np.float32) / 255 * (hi - lo) + lo; land = np.asarray(Image.open(io.BytesIO(ice_maps.fetch(GLOBE + "sea/land.webp"))).convert("L")) > 127
    # Equal Earth (Savric, Patterson and Jenny, 2018): every sea has its true size; the Pacific in the middle
    A1, A2, A3, A4, M = 1.340264, -.081106, .000893, .003796, np.sqrt(3) / 2; Yf = lambda t: t * (A1 + A2 * t ** 2 + t ** 6 * (A3 + A4 * t ** 2)); D = lambda t: A1 + 3 * A2 * t ** 2 + t ** 6 * (7 * A3 + 9 * A4 * t ** 2); top = np.arcsin(M); W = 1800; XM, YM = np.pi / (M * D(0)), Yf(top); Hh = round(W * YM / XM)
    x, y = np.meshgrid((np.arange(W) + .5) / W * 2 * XM - XM, YM - (np.arange(Hh) + .5) / Hh * 2 * YM); t = np.linspace(-top, top, 4000); th = np.interp(y, Yf(t), t); lat = np.degrees(np.arcsin(np.clip(np.sin(th) / M, -1, 1))); lon = np.degrees(x * M * D(th) / np.cos(th)); out = np.abs(lon) > 180; lon = (lon - 160) % 360
    def at(q): h, w = q.shape; return q[np.clip(((90 - lat) / 180 * h).astype(int), 0, h - 1), (lon / 360 * w).astype(int) % w]
    P = [[-6, "#1b0b4a"], [-4, "#1f3f9e"], [-2.5, "#2f7fc6"], [-1.2, "#7dbde0"], [-.4, "#d3e6ee"], [0, "#f4f3ee"], [.4, "#fae3c0"], [1.2, "#f6b26b"], [2.5, "#e4603a"], [4, "#a81529"], [6, "#4a0418"]]; cm = mc.LinearSegmentedColormap.from_list("sea", [((v + 6) / 12, c) for v, c in P])      # the colours of the weather map
    rgb = (cm((at(a) + 6) / 12)[..., :3] * 255).astype(np.uint8); rgb[at(land.astype(np.uint8)) > 0] = [58, 72, 84]; rgb[out] = 255; d = dt.datetime.fromisoformat(f[0][:10]); Path("temperature").mkdir(exist_ok=True)
    picture(rgb, f"Sea temperature against normal | {d.day} {d:%b %Y}", "Normal: 1971 to 2000. The mean of the days around the date", "Data: NOAA OISST v2.1 · Map: ASIF Charts", "temperature/World sea anomaly", (cm, -6, 6, [-6, -4, -2, 0, 2, 4, 6], "°C")); done["sea"] = f[1]


if __name__ == "__main__":
    Path("maps").mkdir(exist_ok=True); done = json.loads(STATE.read_text()) if STATE.exists() else {}
    if done.get("look") != LOOK: done = {"look": LOOK}
    for f, a in ((sharp, ("Arctic", done)), (sharp, ("Antarctica", done)), (sea, (done,))):
        try: f(*a)
        except Exception as e: print("left out", a[0] if len(a) > 1 else "sea", repr(e)[:300])
    STATE.write_text(json.dumps(done))
