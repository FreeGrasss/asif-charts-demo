"""Makes the new chart pictures (PNG) about three times lighter without a visible difference: at most 256 colours a picture, of which
the 80 most used ones stay exactly as they are. Runs just before the charts are saved, and only touches pictures that changed.
A picture that would lose too much (photos, fine shades) is left alone. Run from anywhere in the repository.
"""
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

KEEP = 80


def slim(path):
    im = Image.open(path)
    if im.mode == "RGBA" and im.getextrema()[3][0] == 255:
        im = im.convert("RGB")
    if im.mode != "RGB":
        return 0
    a = np.asarray(im); flat = a.reshape(-1, 3).astype(np.uint32); code = flat[:, 0] << 16 | flat[:, 1] << 8 | flat[:, 2]
    colours, back, count = np.unique(code, return_inverse=True, return_counts=True); rgb = np.stack([colours >> 16, colours >> 8 & 255, colours & 255], 1).astype(np.int32)
    if len(colours) > 256:
        top = np.argsort(-count, kind="stable")[:KEEP]; rest = np.ones(len(colours), bool); rest[top] = False
        # the other colours share what is left: a small picture with each of them, more often when it is used more
        times = np.minimum(np.ceil(np.sqrt(count[rest])).astype(int), 60); pix = np.repeat(rgb[rest], times, 0).astype(np.uint8)
        q = Image.fromarray(pix[None]).quantize(256 - KEEP, method=Image.Quantize.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE)
        pal = np.concatenate([rgb[top], np.array(q.getpalette()[:3 * (256 - KEEP)], np.int32).reshape(-1, 3)])
        near = np.concatenate([((c[:, None] - pal[None]) ** 2).sum(2).argmin(1) for c in np.array_split(rgb, max(1, len(rgb) // 20000))])
    else:
        pal, near = rgb, np.arange(len(rgb))
    off = np.abs(rgb - pal[near]).max(1)
    if (count[off > 24].sum() / len(code)) > .004:
        return 0
    out = Image.fromarray(near[back].reshape(a.shape[:2]).astype(np.uint8), "P"); out.putpalette(pal.astype(np.uint8).tobytes())
    b = io.BytesIO(); out.save(b, "PNG", optimize=True, dpi=im.info.get("dpi", (150, 150))); old = path.stat().st_size
    if b.tell() < old * .9:
        path.write_bytes(b.getvalue()); return old - b.tell()
    return 0


if __name__ == "__main__":
    root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip())
    if sys.argv[1:] == ["all"]:
        files = sorted(root.glob("charts/**/*.png"))
    else:
        s = subprocess.run(["git", "status", "--porcelain", "-z", "-uall", "--", "charts"], cwd=root, capture_output=True, text=True).stdout.split("\0")
        files = sorted(root / x[3:] for x in s if x.endswith(".png") and x[:2].strip() != "D")
    won = n = 0
    for f in files:
        try:
            w = slim(f); won += w; n += w > 0
        except Exception as e:
            print(f"[slim] {f.name}: left as it is: {e!r}")
    print(f"[slim] {n} of {len(files)} pictures made lighter, {won / 1e6:.1f} MB less")
