#!/usr/bin/env python3
"""The age of the ice as a film, for maps.html (Freegrass, 24 December 2026). Reads all of NSIDC's weekly maps since 1984 (see ice_age.py), so it is run by hand:
in the test lane, every January, from the charts folder. Makes
  iceage/Ice age film.mp4      every second week since 1984, for the player on the page (and .jpg, the first March, as the still picture)
  iceage/March.gif             the same week in March of every year: the end of winter, for the forum
  iceage/September.gif         the same for the end of summer
Colours and classes are those of ice_age.py. Needs ffmpeg and Pillow."""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
from PIL import Image, ImageDraw, ImageFont
import matplotlib.colors as mc
from matplotlib import font_manager
import icesat2, ice_age as A

W, H, SIDE, HALF, OUT = 1120, 720, 720, 225, Path("iceage")
rgb = lambda c: tuple(int(v * 255) for v in mc.to_rgb(c))
LUT = np.zeros((256, 3), np.uint8); LUT[:] = rgb("#1d3d5c"); LUT[20], LUT[21] = rgb("#c9c2b4"), rgb("#b5ad9d")
for v, c in enumerate(A.COLOURS, 1):
    LUT[v] = rgb(c)
LUT[5:20] = rgb(A.COLOURS[4]); INK, PAPER = (19, 41, 61), (247, 250, 252)
def letter(size, bold=False):
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")), size)
F = {k: letter(*k) for k in ((60, True), (24, True), (19, False), (19, True), (15, False))}
NAMES = ["Up to 1 year", "1 to 2 years", "2 to 3 years", "3 to 4 years", "Older than 4 years"]


def frame(a, day, first, title, top):
    """map on the left; on the right the date and how much ice there is of every age, with a line for the first year"""
    im = Image.new("RGB", (W, H), PAPER); n = a.shape[0] // 2; q = a[n - HALF:n + HALF, n - HALF:n + HALF]
    im.paste(Image.fromarray(LUT[q]).resize((SIDE, SIDE), Image.NEAREST), (0, 0)); d = ImageDraw.Draw(im); x = SIDE + 30
    d.text((x, 34), title, font=F[24, True], fill=INK); d.text((x, 66), f"{day.year}", font=F[60, True], fill=(225, 6, 0)); d.text((x + 192, 104), f"{day.day} {day:%b}", font=F[24, True], fill=INK)
    area = lambda b: [((b == v).sum() if v < 5 else ((b >= 5) & (b < 20)).sum()) * A.CELL for v in range(1, 6)]; now = area(a)
    for i, v in enumerate(now[::-1]):
        k = 4 - i; y = 178 + i * 84; d.text((x, y), NAMES[k], font=F[19, True], fill=INK); d.text((W - 30, y), f"{v:.2f}", font=F[19, True], fill=INK, anchor="ra"); full = W - 30 - x
        d.rectangle((x, y + 30, W - 30, y + 54), fill=(226, 236, 243)); d.rectangle((x, y + 30, x + max(1, full * min(1, v / top)), y + 54), fill=rgb(A.COLOURS[k])); z = x + full * min(1, first[k] / top); d.line((z, y + 25, z, y + 59), fill=INK, width=3)
    d.text((x, 604), "Million km². The line: the same time in 1984.", font=F[15, False], fill=INK)
    for j, t in enumerate(("Data: NSIDC EASE-Grid Sea Ice Age v4", "and quicklook (Tschudi et al.) · ASIF Charts")):
        d.text((x, 652 + 20 * j), t, font=F[15, False], fill=(90, 110, 128))
    return im


def main():
    OUT.mkdir(exist_ok=True); icesat2.netrc(); links = A.files(); print("[film]", len(links), "years", flush=True); pipe = None; early = {}; pick = {"March": [], "September": []}; n = 0
    if len(links) < 40:
        raise SystemExit("[film] not all the years are there")
    def rows(y):
        for k in range(3):
            f = Path(tempfile.gettempdir()) / "age.nc"; A.get(links[y], f)
            try:
                ds = xr.open_dataset(f); a = ds["age_of_sea_ice"].values.astype(np.uint8); t = [pd.Timestamp(str(q)[:10]) for q in ds["time"].values]; up = ds["latitude"].values; up = up[0, up.shape[1] // 2] > up[-1, up.shape[1] // 2]; ds.close(); return [(d, m if up else m[::-1]) for d, m in zip(t, a) if ((m >= 1) & (m < 20)).sum() > 1000]
            except Exception as e:
                print(f"[film] {y}: {e!r}"[:200], flush=True)
        return []
    vid = lambda name, fps, crf=27: subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT / name)], stdin=subprocess.PIPE)
    pipe = vid("Every week.mp4", 30, 29); im = None
    for y in sorted(links):
        weeks = rows(y); print("[film]", y, len(weeks), flush=True)
        for d, m in weeks:
            w = min(51, (d.dayofyear - 1) // 7)
            if y == min(links): early[w] = [((m == v).sum() if v < 5 else ((m >= 5) & (m < 20)).sum()) * A.CELL for v in range(1, 6)]
            im = frame(m, d, early.get(w) or early[min(early, key=lambda q: abs(q - w))], "How old is the ice?", 9); pipe.stdin.write(im.tobytes()); n += 1
        for name, mark in (("March", 74), ("September", 260)):
            c = [(abs(d.dayofyear - mark), d, m) for d, m in weeks if abs(d.dayofyear - mark) <= 7]
            if c: pick[name].append(min(c, key=lambda q: q[0])[1:])
    for _ in range(45): pipe.stdin.write(im.tobytes())
    pipe.stdin.close(); pipe.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / "Every week.mp4"), "-vf", "select='not(mod(n\\,2))',setpts=N/15/TB,scale=896:576:flags=area", "-r", "15", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT / "Ice age film.mp4")], check=True); (OUT / "Every week.mp4").unlink()          # 24 MB becomes 7
    for name, title in (("March", "End of winter"), ("September", "End of summer")):
        first = [((pick[name][0][1] == v).sum() if v < 5 else ((pick[name][0][1] >= 5) & (pick[name][0][1] < 20)).sum()) * A.CELL for v in range(1, 6)]
        ims = [frame(m, d, first, title, 9 if name == "March" else 3.5) for d, m in pick[name]]
        if name == "March": ims[0].save(OUT / "Ice age film.jpg", quality=88)
        g = [i.resize((840, 540), Image.LANCZOS).quantize(96, dither=Image.Dither.NONE) for i in ims]; g[0].save(OUT / f"{name}.gif", save_all=True, append_images=g[1:], duration=[260] * (len(g) - 1) + [3000], loop=0, optimize=False)
    (OUT / "film.json").write_text(json.dumps({"weeks": n, "last": str(d.date()), "march": pick["March"][-1][0].year, "september": pick["September"][-1][0].year})); print("[film]", n, "weeks to", d.date(), {f.name: round(f.stat().st_size / 1e6, 1) for f in OUT.glob("*.*") if f.suffix in (".mp4", ".gif", ".jpg")})


if __name__ == "__main__":
    main()
