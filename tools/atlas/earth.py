"""The Earth under the ice on the globe (Freegrass, 26 December 2026). By hand, once: python3 tools/atlas/earth.py <folder> <out folder>
Reads earth_photo.png (NASA Blue Marble Next Generation, from GIBS) and earth_height.png (NOAA ETOPO 2022: red * 256 + green - 12000 = metres), whole world, 5400 x 2700, made in the test lane with earth_fetch.py. Both public domain.
Writes earth.webp (4096 x 2048, Greenwich in the first column as in the maps of asif-globe; land with light on the mountains, the sea coloured by its depth) and earth-land.webp (1 = land, for the coast; lakes and the Caspian are water)."""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, median_filter
src, out = sys.argv[1:3]; W, H = 4096, 2048
c = np.asarray(Image.open(f"{src}/earth_photo.png").convert("RGB").resize((W, H), Image.BOX)).astype(np.float32) / 255
q = np.asarray(Image.open(f"{src}/earth_height.png")).astype(np.float32); z = q[..., 0] * 256 + q[..., 1] - 12000; z = np.asarray(Image.fromarray(z).resize((W, H), Image.BOX))
c, z = np.roll(c, W // 2, 1), np.roll(z, W // 2, 1); lat = 90 - (np.arange(H) + .5) / H * 180
dark = (c[..., 2] > c[..., 0] * 1.35) & (c.mean(-1) < .2); white = c.min(-1) > .5
land = ((z > 0) | (c[..., 0] >= c[..., 2] * .95) & (z > -60)) & ~dark | white & ((lat[:, None] < -60) | (z > 0)); land = median_filter(land.astype(np.uint8), 3).astype(bool)
Z = np.where(land, z, 0); Z = Z[tuple(distance_transform_edt(~land, return_distances=False, return_indices=True))]; km = np.maximum(np.cos(np.radians(lat)), .08)[:, None]
def light(a, s, k): g = gaussian_filter(a, s, mode="wrap"); y, x = np.gradient(g, 9780.); x = x / km; nx, ny = -x * k, -y * k; return (-.55 * nx - .55 * ny + .63) / np.sqrt(nx * nx + ny * ny + 1) / .63
rock = np.clip(.55 * light(Z, .6, 22) + .45 * light(Z, 2, 40), .5, 1.5)[..., None]; cap = np.clip(.4 * light(Z, .7, 30) + .6 * light(Z, 2.5, 80), .55, 1.2)[..., None]
C = c[tuple(distance_transform_edt(~land, return_distances=False, return_indices=True))]; ice = np.clip((C.min(-1) - .42) / .2, 0, 1); ice = gaussian_filter(ice, .7)[..., None]
g = np.clip(C, 0, 1) ** .62; grey = g.mean(-1, keepdims=True); L = (grey + (g - grey) * .78) * np.array([1.04, 1.0, .93]) * rock * 1.0; L = L * (1 - ice) + np.array([.82, .86, .895]) * (.42 + .58 * cap) * ice
depth = np.clip(-np.where(land, 0, z), 0, 6500); a = np.array([[0, .150, .330, .455], [200, .098, .258, .385], [1500, .066, .190, .305], [3500, .046, .143, .245], [6500, .030, .100, .185]]); S = np.stack([np.interp(depth, a[:, 0], a[:, k]) for k in (1, 2, 3)], -1)
S *= np.clip(.7 * light(np.minimum(z, 0), 1, 9) + .3 * light(np.minimum(z, 0), 3, 16), .72, 1.35)[..., None]
E = np.where(land[..., None], L, S); Image.fromarray((np.clip(E, 0, 1) * 255).astype(np.uint8)).save(f"{out}/earth.webp", quality=84, method=6)
Image.fromarray(np.where(land, 255, 0).astype(np.uint8)).save(f"{out}/earth-land.webp", lossless=True, method=6); print("land", round(float((land * km).sum() / (km * W).sum()), 3), "(should be about 0.29 to 0.30, with Antarctica's ice shelves)")
