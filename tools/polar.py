"""The good map under our ice maps (Freegrass, 26 December 2026: "Can we use the same good maps with land and snow?"): real land with the light on the mountains, the snow of the day, sea and lakes.
One grid for all of them: polar stereographic, true at 70 N, 45 W down, 6.25 km a cell, the whole width of NSIDC's map. Used by ice_maps.py and ice_age.py.
  data/land-arctic-wide.webp, -snow.webp    NASA Blue Marble and NOAA ETOPO (tools/atlas/polar_wide_fetch.py and polar_land.py)
  the coast, the lakes and the snow         the daily map of the US National Ice Center (IMS, 4 km, NSIDC G02156), of the day of the ice
  data/land-antarctica.webp, -mask.png      the same for the south (class South)
A map is painted in steps: Canvas(day), ice(...), done(...)."""
import datetime as dt
import gzip
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mc
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy import ndimage

X0, Y1, D, W, H = -3850., 5850., 6.25, 1216, 1688
WIDE = (-3850, 3750, -4700, 5850)             # the whole map: left, right, bottom, top in km
INNER = (-3150, 2950, -3450, 3150)            # the Arctic Ocean and the seas around it
INK, SEA, PALE = "#13293d", np.array([16, 48, 77]), np.array([232, 240, 245])
E = .0818191908
X, Y = np.meshgrid(X0 + (np.arange(W) + .5) * D, Y1 - (np.arange(H) + .5) * D)
DATA = Path(__file__).resolve().parent.parent / "data"
_IMS = {}


def _t(p):
    return np.tan(np.pi / 4 - p / 2) / ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2)


def _m(p):
    return np.cos(p) / np.sqrt(1 - (E * np.sin(p)) ** 2)


def km(lat, lon):
    """from degrees to the kilometres of this map"""
    p, q = np.radians(70), np.radians(np.asarray(lat, float)); r = 6378.137 * _m(p) * _t(q) / _t(p); a = np.radians(np.asarray(lon, float) + 45); return r * np.sin(a), -r * np.cos(a)


def degrees():
    """latitude and longitude of every cell"""
    p0 = np.radians(70); t = np.hypot(X, Y) * _t(p0) / (6378.137 * _m(p0)); p = np.pi / 2 - 2 * np.arctan(t)
    for _ in range(6): s = E * np.sin(p); p = np.pi / 2 - 2 * np.arctan(t * ((1 - s) / (1 + s)) ** (E / 2))
    return np.degrees(p), (np.degrees(np.arctan2(X, -Y)) - 45 + 540) % 360 - 180


def ims(day):
    """1 sea or lake, 2 land, 3 ice, 4 snow on land, on this grid; of that day, or up to five days before it. The newest one is kept for a day without an answer"""
    import ice_maps
    keep = Path("maps/ims-wide.png")
    if day in _IMS: return _IMS[day]
    try:
        raw = None
        for back in range(6):
            d = day - dt.timedelta(back); raw = ice_maps.fetch(f"https://noaadata.apps.nsidc.org/NOAA/G02156/4km/{d:%Y}/ims{d:%Y%j}_00UTC_4km_v1.3.asc.gz")
            if raw: break
        g = np.array([np.frombuffer(r.strip(), np.uint8) for r in gzip.decompress(raw).split(b"\n") if len(r.strip()) == 6144 and r.strip().isdigit()]) - 48
        if g.shape != (6144, 6144): raise ValueError(f"no snow map {g.shape}")
        p, q = np.radians(70), np.radians(60); r, l = np.hypot(X, Y) * _t(p) / _m(p) * _m(q) / _t(q), np.arctan2(X, -Y) + np.radians(35)      # from 70 degrees and 45 west to 60 degrees and 80 west
        v = g[np.floor(-r * np.cos(l) / 4 + 3072).astype(int).clip(0, 6143), np.floor(r * np.sin(l) / 4 + 3072).astype(int).clip(0, 6143)]
        keep.parent.mkdir(exist_ok=True); Image.fromarray(v).save(keep); print("[polar] land and snow of", d)
    except Exception as e:
        print("[polar] the kept land and snow:", repr(e)[:200]); v = np.asarray(Image.open(keep))
    _IMS[day] = v; return v


class Canvas:
    """the map of one day: sea, lakes, land with snow (snow=False: the land without it)"""
    def __init__(self, day, snow=True):
        v = ims(day); self.land = (v == 2) | (v == 4); n, k = ndimage.label(~self.land); big = np.bincount(n.ravel()); big[0] = 0; self.lake = ~self.land & (n != n[int(Y1 / D), int(-X0 / D)]); far = (big[n] * D * D > 2e6); self.lake &= ~far      # the Pole lies in the sea; what hangs together with it, or is very large, is sea
        read = lambda s: np.asarray(Image.open(DATA / f"land-arctic-wide{s}.webp").convert("RGB")); g = read("")
        if snow: near = ndimage.distance_transform_edt(~self.land, return_distances=False, return_indices=True); g = np.where((v[tuple(near)] == 4)[..., None], read("-snow"), g)
        self.bare = read("") if snow else None          # the same land without its snow, for the button on the page
        self.rgb = np.empty((H, W, 3), np.uint8); self.rgb[:] = SEA; self.rgb[self.land] = g[self.land]; tiny = self.lake & (big[n] * D * D < 700); self.rgb[tiny] = g[tiny]; self.rgb[self.lake & ~tiny & (v == 3)] = PALE * .93 if snow else SEA
        self.sea = ~self.land & ~self.lake; self.coast = self.land & ndimage.binary_dilation(self.sea)

    X, Y, X0, Y1, box = X, Y, X0, Y1, WIDE

    def take(self, a, x0, y1, d, known, order=1, reach=60):
        """numbers of another map of the same projection (x0, y1: its upper left corner, d: its cells, in km) on this grid; where it has land, the nearest sea counts, up to `reach` km away"""
        far, near = ndimage.distance_transform_edt(~known, return_indices=True); b = np.nan_to_num(a.astype(np.float32))[tuple(near)]; i, j = (y1 - self.Y) / d - .5, (self.X - x0) / d - .5; out = ndimage.map_coordinates(b, [i, j], order=order, mode="nearest"); away = ndimage.map_coordinates(far.astype(np.float32) * d, [i, j], order=1, mode="nearest"); out[(away > reach) | (i < -.5) | (j < -.5) | (i > a.shape[0] - .5) | (j > a.shape[1] - .5)] = np.nan; return out

    def paint(self, where, colour):
        """colour: one colour, or a picture of them"""
        w = where & self.sea; c = np.asarray(colour); self.rgb[w] = c if c.ndim == 1 else c[w]

    def cut(self, box):
        a, b, c, d = box; return slice(round((self.Y1 - d) / D), round((self.Y1 - c) / D)), slice(round((a - self.X0) / D), round((b - self.X0) / D))

    def picture(self, bare=False):
        p = self.rgb.copy()
        if bare: p[self.land] = self.bare[self.land]
        p[self.coast] = (p[self.coast] * .55).astype(np.uint8); return p

    def done(self, name, title, credit, note="", box=None, scale=None, legend=None, more=None, bare=False):
        """twice, with the snow and without it ("... no snow", for the button on maps.html; Freegrass, 26 December 2026: "should work on all maps together"). name.png for old links and the forum, and for the page name.webp (large) and name small.webp. scale: (cmap, from, to, ticks, words); legend: [(colour, words)]; more(ax): dots and arrows, in km"""
        box = box or self.box
        if self.bare is not None and not bare: self.done(f"{name} no snow", title, credit.replace(" · Snow: IMS", ""), note, box, scale, legend, more, True)
        im = self.picture(bare)[self.cut(box)]; im = np.asarray(Image.fromarray(im).resize((1500, round(1500 * im.shape[0] / im.shape[1])), Image.LANCZOS)); h, w = im.shape[:2]; top, low = 66, 128 if not legend or len(legend) < 4 else 150; hh = h + top + low; fig = plt.figure(figsize=(w / 100, hh / 100), dpi=100, facecolor="white"); T = lambda x, y, s, **k: fig.text(x, y / hh, s, color=INK, va="center", **k)
        ax = fig.add_axes([0, low / hh, 1, h / hh]); ax.imshow(im, extent=box, interpolation="nearest", aspect="auto"); ax.set_xlim(box[0], box[1]); ax.set_ylim(box[2], box[3]); ax.axis("off")
        if more: more(ax)
        T(.5, hh - top / 2, title, ha="center", fontsize=20, fontweight="bold"); T(.985, 16, credit, ha="right", fontsize=11, style="italic"); T(.015, 42, note, ha="left", fontsize=12)
        if scale: cmap, lo, hi, ticks, unit = scale; c = fig.add_axes([.27, (low - 32) / hh, .32, 14 / hh]); c.imshow(np.linspace(0, 1, 512)[None], cmap=cmap, aspect="auto", extent=[lo, hi, 0, 1]); c.set_yticks([]); c.set_xticks(ticks); c.tick_params(labelsize=11.5, length=0, pad=3, colors=INK); [s.set_visible(False) for s in c.spines.values()]; T(.605, low - 25, unit, ha="left", fontsize=12)
        if legend: fig.legend([plt.Rectangle((0, 0), 1, 1, fc=c, ec="#8fa3b3", lw=.8) for c, _ in legend], [t for _, t in legend], loc="center", bbox_to_anchor=(.5, (low - 34) / hh), ncol=5 if len(legend) > 4 else len(legend), fontsize=12, frameon=False, labelcolor=INK, handlelength=1.6, columnspacing=1.8)
        b = io.BytesIO(); fig.savefig(b, dpi=100, facecolor="white"); plt.close(fig); im = Image.open(b).convert("RGB"); im.save(f"{name}.webp", quality=88, method=6); s = im.resize((1000, round(im.height * 1000 / im.width)), Image.LANCZOS); s.save(f"{name} small.webp", quality=86, method=6); (None if bare else s.quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(f"{name}.png", optimize=True))


class South(Canvas):
    """the same for Antarctica (Freegrass, 27 December 2026: "make it better"): NSIDC's southern map, 0 degrees up, cut as the sharp map of own_maps.py. No snow: the land is ice already"""
    X0, Y1 = -3300., 3650.; box = (-3300, 3500, -3350, 3650); X, Y = np.meshgrid(-3300 + (np.arange(1088) + .5) * D, 3650 - (np.arange(1120) + .5) * D)

    def __init__(self, day=None):
        g = np.asarray(Image.open(DATA / "land-antarctica.webp").convert("RGB").resize((1088, 1120), Image.LANCZOS)); self.land = np.asarray(Image.open(DATA / "land-antarctica-mask.png").convert("L")) > 127
        self.rgb = np.empty((1120, 1088, 3), np.uint8); self.rgb[:] = SEA; self.rgb[self.land] = g[self.land]; self.bare = None; self.sea = ~self.land; self.lake = np.zeros_like(self.land); self.coast = self.land & ndimage.binary_dilation(self.sea)


# more ice (blue, away from the dark blue of the sea) and less ice (red)
CHANGE = mc.LinearSegmentedColormap.from_list("change", [(0, "#8f0a1c"), (.22, "#dc3c32"), (.42, "#f7b7a0"), (.5, "#eef3f6"), (.58, "#a9d8f5"), (.78, "#2f97ea"), (1, "#0b55c8")])
FULL = mc.LinearSegmentedColormap.from_list("sharp", [(0, "#10304d"), (.15, "#17466c"), (.45, "#3f86b5"), (.75, "#83bbdc"), (.9, "#bcdcee"), (.97, "#e6f3fa"), (1, "#ffffff")])      # the same as the map at 3 km
rgb = lambda cmap, v: (cmap(np.clip(np.nan_to_num(v), 0, 1))[..., :3] * 255).astype(np.uint8)
