"""The Arctic seen from space, for maps.html.

Writes (run from inside charts/):
  maps/Arctic infrared.jpg   yesterday's infrared picture of the whole Arctic (NASA MODIS on the Aqua satellite)

In the polar night there is no daylight to photograph, but the satellite still measures the heat coming off
the surface (brightness temperature at 11 micrometres). NASA Worldview Snapshots puts a whole day of passes
together; NASA images are public domain.
"""
import datetime as dt
import io
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

OUT = Path("maps")
INK = "#13293d"
UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
URL = ("https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={day}"
       "&BBOX=-2600000,-2600000,2600000,2600000&CRS=EPSG:3413&LAYERS={layers}&FORMAT=image/jpeg&WIDTH=1300&HEIGHT=1300")
LAYERS = "MODIS_Aqua_Brightness_Temp_Band31_Night,Coastlines"


def snapshot(day):
    with urllib.request.urlopen(urllib.request.Request(URL.format(day=day, layers=LAYERS), headers=UA), timeout=180) as r:
        im = Image.open(io.BytesIO(r.read())).convert("RGB")
    a = np.asarray(im).astype(float)
    filled = (a.sum(axis=2) > 60).mean()          # share of the picture that is not black (no data)
    return im, filled


def main():
    OUT.mkdir(exist_ok=True)
    today = dt.datetime.now(dt.timezone.utc).date()
    for back in (1, 2, 3):
        day = today - dt.timedelta(days=back)
        try:
            im, filled = snapshot(day)
        except Exception as e:
            print(f"[worldview] {day}: {e}")
            continue
        if filled < 0.6:
            print(f"[worldview] {day}: only {filled:.0%} of the picture has data yet")
            continue
        fig = plt.figure(figsize=(8.8, 9.7))
        ax = fig.add_axes([0.01, 0.07, 0.98, 0.87])
        ax.imshow(im)
        ax.axis("off")
        fig.text(0.5, 0.965, f"The Arctic in infrared, from space | {day:%d %b %Y}", ha="center", fontsize=12, fontweight="bold", color=INK)
        fig.text(0.012, 0.05, "The heat coming off the surface, measured at night. Lighter is warmer, darker is colder: open water and thin ice are light,\n"
                 "cracks in the pack ice (leads) show as thin light lines, the Greenland ice sheet is dark. Clouds hide the surface.",
                 fontsize=8, color=INK, va="top")
        fig.text(0.988, 0.012, "Image: NASA Worldview Snapshots, MODIS on Aqua (brightness temperature, band 31, night) · ASIF Charts",
                 ha="right", fontsize=8, style="italic", color=INK)
        fig.savefig(OUT / "Arctic infrared.jpg", dpi=150, facecolor="white", pil_kwargs={"quality": 88})
        plt.close(fig)
        print(f"[worldview] Arctic infrared: {day}, {filled:.0%} of the picture filled")
        return
    print("[worldview] no usable picture for the last three days, keeping the previous one")


if __name__ == "__main__":
    main()
