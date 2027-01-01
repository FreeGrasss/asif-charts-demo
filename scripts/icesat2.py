"""Sea ice thickness measured from space: NASA ICESat-2, monthly gridded (IS2SITMOGR4, via NSIDC).

Needs an Earthdata login (GitHub secrets EARTHDATA_USERNAME / EARTHDATA_PASSWORD).
Winter months only (October-April): the method doesn't work over melting ice.
Writes (run from inside charts/):
  volume/ICESat-2 thickness.png     map of the latest month
  volume/ICESat-2 mean thickness.png  average thickness for every winter month since 2018
  volume/icesat2_monthly.csv        the averages (cached; only new months are downloaded)
"""
import json
import os
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import navy
import xarray as xr

OUT = Path("volume")
CSV = OUT / "icesat2_monthly.csv"
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=IS2SITMOGR4&sort_key=-start_date&page_size=100"
INK, OCEAN, LAND, RED = "#13293d", "#1d3d5c", "#c9c2b4", "#e10600"
CREDIT = "Data: Petty et al., ICESat-2 L4 monthly gridded sea ice thickness (IS2SITMOGR4), NASA/NSIDC · Map: ASIF Charts"


def netrc():
    user, pw = os.environ.get("EARTHDATA_USERNAME"), os.environ.get("EARTHDATA_PASSWORD")
    if not user or not pw:
        raise RuntimeError("Earthdata login missing (GitHub secrets EARTHDATA_USERNAME / EARTHDATA_PASSWORD)")
    p = Path.home() / ".netrc"
    p.write_text(f"machine urs.earthdata.nasa.gov login {user} password {pw}\n")
    p.chmod(0o600)


def granules():
    with urllib.request.urlopen(CMR, timeout=60) as r:
        entries = json.load(r)["feed"]["entry"]
    out = []
    for e in entries:
        links = [l["href"] for l in e.get("links", []) if l["href"].startswith("https") and l["href"].endswith(".nc")]
        if links:
            out.append((e["time_start"][:7], links[0]))
    return sorted(out)


def download(url, dest):
    jar = Path(tempfile.gettempdir()) / "earthdata_cookies"
    subprocess.run(["curl", "-sf", "-n", "-L", "-b", str(jar), "-c", str(jar), "--max-time", "300", "-o", str(dest), url], check=True)


def read(path):
    ds = xr.open_dataset(path)
    name = next(v for v in ("ice_thickness", "ice_thickness_int", "sea_ice_thickness") if v in ds)
    h = ds[name].values.squeeze().astype(float)
    lat = ds["latitude"].values if "latitude" in ds else None
    ds.close()
    return h, lat


def nsidc_land(shape):
    """Land mask from the NSIDC 25 km polar stereographic grid, which ICESat-2 L4 uses too."""
    import io
    from PIL import Image
    day = pd.Timestamp.today() - pd.Timedelta(days=3)
    url = (f"https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/geotiff/{day:%Y}/{day:%m}_{day:%b}/"
           f"N_{day:%Y%m%d}_concentration_v4.0.tif")
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            a = np.array(Image.open(io.BytesIO(r.read())))
    except Exception as e:
        print(f"[icesat2] no land mask: {e}")
        return None
    for cand in (a, a.T, a[::-1], a[::-1].T):
        if cand.shape == shape:
            return cand >= 2530
    print(f"[icesat2] land mask shape {a.shape} doesn't match {shape}")
    return None


def main():
    OUT.mkdir(exist_ok=True)
    netrc()
    gr = granules()
    if not gr:
        raise RuntimeError("no ICESat-2 monthly granules found")
    table = pd.read_csv(CSV) if CSV.exists() else pd.DataFrame(columns=["month", "mean_thickness_m", "ice_cells"])
    tmp = Path(tempfile.gettempdir()) / "is2.nc"
    latest = gr[-1]
    for month, url in gr:
        if month in set(table["month"]) and month != latest[0]:
            continue
        try:
            download(url, tmp)
            h, lat = read(tmp)
        except Exception as e:
            print(f"[icesat2] {month}: {e}")
            continue
        ok = np.isfinite(h) & (h > 0)
        table = table[table["month"] != month]
        table.loc[len(table)] = [month, float(np.nanmean(np.where(ok, h, np.nan))), int(ok.sum())]
        if (month, url) == latest:
            latest_h, latest_lat = h, lat
    table = table.sort_values("month")
    table.to_csv(CSV, index=False)

    # map of the latest month
    h = latest_h
    fig, ax = plt.subplots(figsize=(8.6, 10.4))
    ax.set_facecolor(navy.SEA)
    land = nsidc_land(h.shape)
    if land is not None:
        ax.imshow(np.where(land, 1, np.nan), cmap=mcolors.ListedColormap([navy.LAND]), interpolation="nearest")
    im = ax.imshow(np.where(h > 0, h, np.nan), cmap=navy.CMAP, norm=navy.NORM, interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    m = pd.Timestamp(latest[0] + "-01")
    ax.set_title(f"Sea ice thickness measured by ICESat-2 | {m:%B %Y}", fontsize=12.5, fontweight="bold", color=INK, pad=10)
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, shrink=.7, ticks=navy.TICKS).set_label("Ice thickness (m)", color=INK)
    fig.text(0.98, 0.008, CREDIT, ha="right", fontsize=7, style="italic", color=INK)
    fig.text(0.02, 0.035, "Monthly average, measured by laser from space. September to April only: no data in the melt season.",
             ha="left", fontsize=8.5, color=INK)
    fig.savefig(OUT / "ICESat-2 thickness.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # mean thickness, every winter month
    t = table.copy()
    t["date"] = pd.to_datetime(t["month"] + "-01")
    t["cal"] = t["date"].dt.month
    t["season"] = np.where(t["cal"] >= 9, t["date"].dt.year, t["date"].dt.year - 1)
    order = [10, 11, 12, 1, 2, 3, 4]
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.set_facecolor("#eaf3f8"); ax.grid(True, ls="--", color="#9fb7c6", alpha=.6)
    seasons = sorted(t["season"].unique())
    colors = plt.get_cmap("Blues")(np.linspace(.35, .85, max(len(seasons) - 1, 1)))
    for k, s in enumerate(seasons):
        d = t[t["season"] == s].copy()
        d["pos"] = d["cal"].map({m: i for i, m in enumerate(order)})
        d = d.dropna(subset=["pos"]).sort_values("pos")
        cur = s == seasons[-1]
        ax.plot(d["pos"], d["mean_thickness_m"], marker="o", lw=3 if cur else 1.6,
                color=RED if cur else colors[min(k, len(colors) - 1)], label=f"{s}/{str(s + 1)[-2:]}")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([pd.Timestamp(2000, m, 1).strftime("%b") for m in order])
    ax.set_ylabel("Average thickness of the measured ice (m)", color=INK)
    ax.set_title(f"Average Arctic sea ice thickness from ICESat-2, every winter | to {m:%B %Y}",
                 fontsize=12.5, fontweight="bold", color=INK, pad=10)
    ax.legend(loc="upper left", fontsize=9, frameon=False, ncol=2)
    ax.annotate(CREDIT.replace(" · Map:", " · Chart:"), xy=(1, 0), xycoords="axes fraction", xytext=(0, -36),
                textcoords="offset points", ha="right", fontsize=7.5, style="italic", color=INK)
    fig.savefig(OUT / "ICESat-2 mean thickness.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[icesat2] latest {latest[0]}, {len(table)} months, mean {table['mean_thickness_m'].iloc[-1]:.2f} m")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[icesat2] failed, keeping the previous charts: {e}")
