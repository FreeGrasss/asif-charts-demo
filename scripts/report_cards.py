"""Turn the daily text reports into an image card, the same size as the charts.

Reads the *_Text_Report.txt files that Freegrass's season scripts write (in charts/
and charts/melt/) and saves "<name> 6.png" next to the charts, so the report sits
in the grid and in the image viewer like the other five. The text file itself is
untouched: "Copy for the forum" still copies it with the forum codes.
Run from inside charts/.
"""
import re
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

INK, BG, RED, BLUE, MUTED = "#13293d", "#eaf3f8", "#e10600", "#2b6cb0", "#5b7083"
W, H, DPI = 1778, 1181, 150  # same pixel size as the season charts
REPORTS = {  # text report name -> chart file name
    "NSIDC_Extent": "NSIDC Extent", "NSIDC_Area": "NSIDC Area",
    "OSI SAF_Extent": "OSI SAF Extent", "OSI SAF_Area": "OSI SAF Area",
    "JAXA_Extent": "JAXA Extent",
}
CMP = re.compile(r"^(?:Extent|Area) is\s+([\d,]+)\s*k\s+(LESS|MORE) than (?:the )?(.+?)\.?$", re.I)


def clean(t):
    return re.sub(r"\[/?[a-z]+(=[^\]]*)?\]", "", t).replace("km2", "km²").replace("KM2", "km²").strip()


def parse(text):
    lines = [clean(l) for l in text.splitlines()]
    lines = [l for l in lines if l and not set(l) <= set("=-")]
    title, headline, date = lines[0], lines[1], ""
    if " as at " in headline:
        headline, date = headline.split(" as at ", 1)
    if "km²" not in headline:  # "Area (5-Day Trailing Average)" stands above the number: put the number on top
        number = next((l for l in lines[2:4] if re.match(r"\W*[\d,]{7,}\s*km²", l)), None)
        if number:
            lines.remove(number)
            note = headline.strip(" ()")
            headline, _, date = number.lstrip("* ").partition(" as at ")
            title = f"{title} ({note[0].lower() + note[1:]})"
    facts, compare, projection = [], [], []
    target = facts
    for l in lines[2:]:
        body = l.lstrip("* ").strip()
        m = CMP.match(body)
        if m:
            k = int(m.group(1).replace(",", "")) * (-1 if m.group(2).upper() == "LESS" else 1)
            compare.append((m.group(3).replace("'s", "s").replace("Average", "average"), k))
        elif body.lower().startswith("projection"):
            target = projection
        else:
            target.append(body)
    return title, headline.strip(), date.strip(), facts, compare, projection


def wrap_block(fig, items, x, y, width_chars, size, bullet=True, color=INK, gap=0.55):
    """Write wrapped paragraphs from y (pixels from the top) down; return the new y."""
    lh = size * 1.55 * DPI / 72
    for item in items:
        rows = textwrap.wrap(item, width_chars) or [""]
        for i, row in enumerate(rows):
            if bullet and i == 0:
                fig.text(x / W, 1 - y / H, "•", fontsize=size, color=RED, va="top")
            fig.text((x + (18 if bullet else 0)) / W, 1 - y / H, row, fontsize=size, color=color, va="top")
            y += lh
        y += lh * gap
    return y


def card(src, out):
    title, headline, date, facts, compare, projection = parse(src.read_text(encoding="utf-8", errors="replace"))
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor("white")
    # header band
    fig.add_artist(Rectangle((0, 1 - 210 / H), 1, 210 / H, transform=fig.transFigure, color=INK))
    fig.text(50 / W, 1 - 45 / H, "DAILY REPORT · " + title.upper(), fontsize=11, color="#9fc6dd", va="top", fontweight="bold")
    fig.text(50 / W, 1 - 85 / H, headline, fontsize=30, color="white", va="top", fontweight="bold")
    if date:
        fig.text((W - 50) / W, 1 - 62 / H, f"as at {date}", fontsize=15, color="#cfe3ef", va="top", ha="right")
    rank = next((re.search(r"is\s+(\d+\w+)\s+(lowest|highest)", f) for f in facts if re.search(r"is\s+\d+\w+\s+(lowest|highest)", f)), None)
    if rank:
        yrs = next((re.search(r"(\d+) year satellite", f).group(1) for f in facts if re.search(r"(\d+) year satellite", f)), None)
        span = f" in {yrs} years" if yrs else " since measurements began"
        txt = (("Lowest" if rank.group(2) == "lowest" else "Highest") + f" for this date{span}") if rank.group(1) == "1st" \
            else f"{rank.group(1)} {rank.group(2)} for this date{span}"
        fig.text((W - 50) / W, 1 - 120 / H, f" {txt} ", fontsize=13, color="white", va="top", ha="right", fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.4", facecolor=RED if rank.group(1) in ("1st", "2nd", "3rd") else "#3f5e78", edgecolor="none"))

    # left: what happened today, and the projection
    size = 12.5
    while True:  # shrink the text a little if a long report would not fit
        test = sum(len(textwrap.wrap(t, int(62 * 12.5 / size))) + 0.55 for t in facts + projection) + 2
        if test * size * 1.55 * DPI / 72 < H - 360 or size < 9.5:
            break
        size -= 0.5
    chars = int(62 * 12.5 / size)
    y = 255
    fig.text(50 / W, 1 - y / H, "Today", fontsize=15, color=INK, fontweight="bold", va="top")
    y = wrap_block(fig, facts, 50, y + 45, chars, size)
    if projection:
        y += 10
        fig.text(50 / W, 1 - y / H, "Projection", fontsize=15, color=INK, fontweight="bold", va="top")
        wrap_block(fig, projection, 50, y + 45, chars, size)

    # right: comparison bars
    x0, x1 = 1060, W - 50
    panel = FancyBboxPatch(((x0 - 30) / W, 95 / H), (x1 - x0 + 55) / W, (H - 95 - 245) / H,
                           boxstyle="round,pad=0,rounding_size=0.015", transform=fig.transFigure, color=BG, lw=0)
    fig.add_artist(panel)
    fig.text(x0 / W, 1 - 255 / H, "Compared with", fontsize=15, color=INK, fontweight="bold", va="top")
    if compare:
        big = max(abs(k) for _, k in compare) or 1
        row = min(62, (H - 95 - 320) / len(compare))
        bar_x, bar_w = x0 + 330, x1 - x0 - 330
        for i, (label, k) in enumerate(compare):
            yy = 320 + i * row
            fig.text(x0 / W, 1 - yy / H, label, fontsize=11.5, color=INK, va="center")
            w = bar_w * abs(k) / big
            c = RED if k < 0 else BLUE
            fig.add_artist(Rectangle((bar_x / W, 1 - (yy + 11) / H), w / W, 22 / H, transform=fig.transFigure, color=c, alpha=.85, lw=0))
            fig.text((bar_x + w + 8) / W if w < bar_w - 110 else (bar_x + w - 8) / W, 1 - yy / H,
                     f"{k:+,} k".replace("-", "−"), fontsize=11, va="center",
                     ha="left" if w < bar_w - 110 else "right",
                     color=c if w < bar_w - 110 else "white", fontweight="bold")
        fig.text(x0 / W, 1 - (H - 125) / H, "Red: less ice than then. Blue: more.", fontsize=9.5, color=MUTED, va="top")
    fig.text((W - 50) / W, 30 / H, "ASIF Charts", fontsize=9,
             style="italic", color=MUTED, ha="right")
    fig.savefig(out, dpi=DPI, facecolor="white")
    plt.close(fig)


def main():
    for folder in [Path("."), Path("melt")]:
        for name, chart in REPORTS.items():
            src = folder / f"{name}_Text_Report.txt"
            if not src.exists():
                continue
            try:
                card(src, folder / f"{chart} 6.png")
                print(f"[report_cards] {folder / (chart + ' 6.png')}")
            except Exception as e:
                print(f"[report_cards] {src} failed, keeping the previous card: {e}")


if __name__ == "__main__":
    main()
