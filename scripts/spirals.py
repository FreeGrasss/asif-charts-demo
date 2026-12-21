"""Climate spirals, for history.html: every month of every year drawn around a clock face, so the trend becomes
a spiral. The idea is Ed Hawkins' (University of Reading, 2016).

Writes (run from inside charts/), for each of temperature, sea ice and CO2:
  spirals/<name>.png   the finished spiral
  spirals/<name>.mp4   the animation for the player on the site
  spirals/<name>.gif   the animation for the forum
  spirals/spirals_status.json

The data only changes once a month, so a spiral is only drawn again when a new month has arrived.
Needs ffmpeg (installed by the workflow). Reads NSIDC_Extent.csv, which the season scripts save.
"""
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import history

OUT = Path("spirals")
INK, BG, GRID, RED, ORANGE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#d98c1f"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CO2 = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv"


def temperature():
    df = history.hadcrut_monthly()
    base = df[(df.year >= 1850) & (df.year <= 1900)].t.mean()
    s = pd.Series((df.t - base).values, index=pd.to_datetime(df.month + "-01"))
    return dict(name="Temperature spiral", series=s, rmin=-1.0, rmax=2.15, rings=[0, 1.0], marks=[(1.5, "1.5 °C"), (2.0, "2.0 °C")],
                ring_label=lambda v: f"{v:+.0f} °C" if v else "0", cmap="turbo", fps=12, value=lambda v: f"{v:+.2f} °C",
                title="Global temperature, month by month since 1850",
                note="Distance from the centre: warmer or colder than 1850-1900. Every lap is one year.",
                credit="Data: HadCRUT5, Met Office Hadley Centre · Spiral after Ed Hawkins · Chart: ASIF Charts")


def sea_ice():
    df = pd.read_csv("NSIDC_Extent.csv", parse_dates=["date"]).dropna()
    daily = pd.Series(df.iloc[:, 1].values / 1e6, index=df["date"])
    daily = daily[daily > 0]
    n = daily.resample("MS").count()
    s = daily.resample("MS").mean()[n >= 10]
    s = s[s.index >= "1979-01-01"]
    if daily.index[-1].day < daily.index[-1].days_in_month - 2:      # the running month is not complete yet
        s = s[s.index < daily.index[-1].replace(day=1)]
    return dict(name="Sea ice spiral", series=s, rmin=0, rmax=17, rings=[5, 10, 15], marks=[], ring_label=lambda v: f"{v:.0f}",
                cmap="turbo", fps=5, value=lambda v: f"{v:.2f} million km²",
                title="Arctic sea ice extent, month by month since 1979",
                note="Distance from the centre: the ice extent in million km². Every lap is one year: wide in March, narrow in September.",
                credit="Data: NSIDC Sea Ice Index v4 · Spiral after Ed Hawkins · Chart: ASIF Charts")


def co2():
    df = pd.read_csv(io.StringIO(history.fetch(CO2)), comment="#")
    df = df[df["average"] > 0]
    s = pd.Series(df["average"].values, index=pd.to_datetime(dict(year=df["year"], month=df["month"], day=1)))
    return dict(name="CO2 spiral", series=s, rmin=290, rmax=440, rings=[320, 360, 400], marks=[], ring_label=lambda v: f"{v:.0f}",
                cmap="turbo", fps=6, value=lambda v: f"{v:.1f} ppm",
                title="CO2 in the air, month by month since 1958",
                note="Distance from the centre: CO2 in parts per million. The small wobble in every lap is the northern forests breathing.",
                credit="Data: NOAA Global Monitoring Laboratory, Mauna Loa · Spiral after Ed Hawkins · Chart: ASIF Charts")


def draw(sp, status):
    s = sp["series"].dropna()
    through = f"{s.index[-1]:%Y-%m}"
    name = sp["name"]
    done = status.get(name, {})
    if done.get("through") == through and all((OUT / f"{name}.{e}").exists() for e in ("png", "mp4", "gif")):
        print(f"[spirals] {name}: nothing new since {through}")
        return
    years = sorted(set(s.index.year))
    theta = (s.index.month - 1) / 12 * 2 * np.pi + (s.index.year - years[0]) * 2 * np.pi
    r = s.values
    cmap = plt.get_cmap(sp["cmap"])

    fig = plt.figure(figsize=(7, 7.7), dpi=100)
    ax = fig.add_axes([0.08, 0.125, 0.84, 0.745], projection="polar")
    ax.set_facecolor(BG)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_ylim(sp["rmin"], sp["rmax"])
    ax.set_xticks(np.arange(12) / 12 * 2 * np.pi)
    ax.set_xticklabels(MONTHS, color=INK, fontsize=11)
    ax.set_yticks(sp["rings"])
    ax.set_yticklabels([sp["ring_label"](v) for v in sp["rings"]], color=INK, fontsize=8)
    ax.set_rlabel_position(7.5)
    ax.grid(True, ls="--", color=GRID, alpha=.7)
    ax.spines["polar"].set_color(GRID)
    circle = np.linspace(0, 2 * np.pi, 200)
    for level, text in sp["marks"]:
        ax.plot(circle, np.full(200, level), color=ORANGE, lw=1.2, ls="--")
        ax.text(np.pi, level, text, color="#a35f00", fontsize=9, fontweight="bold", ha="center", va="center", zorder=20,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5, alpha=.85))
    fig.text(0.5, 0.955, sp["title"], ha="center", fontsize=13, fontweight="bold", color=INK)
    head = fig.text(0.5, 0.915, "", ha="center", fontsize=11, color=INK)
    year_text = fig.text(0.5, 0.497, "", ha="center", va="center", fontsize=20, fontweight="bold", color=INK, alpha=.85)
    fig.text(0.5, 0.05, sp["note"], ha="center", fontsize=8.5, color=INK, wrap=True)
    fig.text(0.985, 0.015, sp["credit"], ha="right", fontsize=7.5, style="italic", color=INK)
    tmp = Path(tempfile.mkdtemp())
    frames = 0
    for k, y in enumerate(years):
        sel = np.where(s.index.year == y)[0]
        if sel[-1] + 1 < len(s):
            sel = np.append(sel, sel[-1] + 1)            # join December to the next January
        colour = cmap(k / max(1, len(years) - 1))
        last = y == years[-1]
        ax.plot(theta[sel], r[sel], color=RED if last else colour, lw=2.6 if last else 1.3, alpha=1 if last else .9, zorder=5 if last else 2)
        head.set_text(f"{y}" if not last else f"{s.index[-1]:%B %Y}: {sp['value'](r[-1])}")
        if sp["rmin"] >= 0:                 # room for the year in the middle
            year_text.set_text(str(y))
        fig.savefig(tmp / f"{frames:04d}.png", facecolor="white")
        frames += 1
    for _ in range(int(sp["fps"] * 3)):                  # hold the finished spiral for three seconds
        shutil.copy(tmp / f"{frames - 1:04d}.png", tmp / f"{frames:04d}.png")
        frames += 1
    fig.savefig(OUT / f"{name}.png", dpi=150, facecolor="white")
    plt.close(fig)

    rate = str(sp["fps"])
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", rate, "-i", str(tmp / "%04d.png"), "-movflags", "+faststart",
                        "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "20",
                        str(OUT / f"{name}.mp4")], check=True)
        slim = "fps=%g,scale=480" % (sp["fps"] / 2) if frames > 150 else "scale=560"     # keep a long GIF light enough for the forum
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", rate, "-i", str(tmp / "%04d.png"),
                        "-vf", slim + ":-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:reserve_transparent=0[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=none",
                        "-gifflags", "-offsetting-transdiff", "-loop", "0", str(OUT / f"{name}.gif")], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    status[name] = {"through": through, "latest": round(float(r[-1]), 2), "frames": frames, "fps": sp["fps"],
                    "from": int(years[0]), "mb_gif": round((OUT / f"{name}.gif").stat().st_size / 1e6, 1)}
    print(f"[spirals] {name}: {status[name]}")


def main():
    OUT.mkdir(exist_ok=True)
    f = OUT / "spirals_status.json"
    status = json.loads(f.read_text()) if f.exists() else {}
    for make in (temperature, sea_ice, co2):
        try:
            draw(make(), status)
        except Exception as e:
            print(f"[spirals] {make.__name__} failed, keeping the previous spiral: {e}")
    f.write_text(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
