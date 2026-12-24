#!/usr/bin/env python3
"""One look for our own charts: python ../scripts/look.py ../scripts/<script>.py runs a script unchanged and, just before a picture is saved,
  - sets the letters in Inter, the letters of the site (the package fonts-inter; without it nothing changes)
  - writes dates as 22 Dec 2026 (not 22-Dec-2026), real minus signs, and CO₂, CH₄, N₂O, SF₆
Not for the season charts, the whole-year charts and the report cards: Freegrass finds those perfect as they are."""
import re, runpy, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
from matplotlib.figure import Figure
from matplotlib.text import Text
HAVE = any(f.name == "Inter" for f in fm.fontManager.ttflist)
CHEM = {"CO2": "CO₂", "CH4": "CH₄", "N2O": "N₂O", "SF6": "SF₆"}
def say(t):
    t = re.sub(r"\b(\d\d)-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)-(\d{4})\b", lambda m: f"{int(m[1])} {m[2]} {m[3]}", t)
    t = re.sub(r"\b0(\d) (?=(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b)", r"\1 ", t)
    t = re.sub(r"\b(CO2|CH4|N2O|SF6)\b", lambda m: CHEM[m[1]], t)
    return re.sub(r"(^|[\s(±,:])-(?=\d)", r"\1−", t)
def tidy(fig):
    if HAVE: matplotlib.rcParams["font.family"] = ["sans-serif"]; matplotlib.rcParams["font.sans-serif"] = ["Inter", "DejaVu Sans"]
    for x in fig.findobj(Text):
        t = x.get_text()
        if t and "$" not in t and (n := say(t)) != t: x.set_text(n)
real = Figure.savefig
def savefig(self, *a, **k):
    tidy(self); return real(self, *a, **k)
Figure.savefig = savefig
if __name__ == "__main__":
    print("[look]", "Inter" if HAVE else "no Inter here: the usual letters"); sys.argv = sys.argv[1:]; sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent)); runpy.run_path(sys.argv[0], run_name="__main__")
