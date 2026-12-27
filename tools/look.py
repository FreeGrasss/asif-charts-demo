#!/usr/bin/env python3
"""One look for our own charts: python ../scripts/look.py ../scripts/<script>.py runs a script unchanged and, just before a picture is saved,
  - sets the letters in Inter, the letters of the site (the package fonts-inter; without it nothing changes)
  - changes the colours after the list in colours.py
  - writes dates as 22 Dec 2026 (not 22-Dec-2026), real minus signs, km², and CO₂, CH₄, N₂O, SF₆
The season charts and the whole-year charts get it through sharp.py, the report cards directly (since 24 December 2026, with the OK of Freegrass)."""
import re, runpy, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
from matplotlib.figure import Figure
from matplotlib.table import Table
from matplotlib.text import Text
sys.path.insert(0, str(Path(__file__).resolve().parent))
import colours
HAVE = any(f.name == "Inter" for f in fm.fontManager.ttflist)
CHEM = {"CO2": "CO₂", "CH4": "CH₄", "N2O": "N₂O", "SF6": "SF₆"}
def say(t):
    t = re.sub(r"\b(\d\d)-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)-(\d{4})\b", lambda m: f"{int(m[1])} {m[2]} {m[3]}", t)
    t = re.sub(r"\b0(\d) (?=(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b)", r"\1 ", t)
    t = re.sub(r"\b(\d\d)-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b(?!-)", lambda m: f"{int(m[1])} {m[2]}", t)
    t = re.sub(r"\b[kK][mM]2\b", "km²", t); t = re.sub(r"^([+-]) (?=\d)", r"\1", t)
    t = re.sub(r"\b(CO2|CH4|N2O|SF6)\b", lambda m: CHEM[m[1]], t)
    return re.sub(r"(^|[\s(±,:])-(?=\d)", r"\1−", t)
def tidy(fig):
    if HAVE: matplotlib.rcParams["font.family"] = ["sans-serif"]; matplotlib.rcParams["font.sans-serif"] = ["Inter", "DejaVu Sans"]
    cells = [c.get_text() for t in fig.findobj(Table) for c in t.get_celld().values()]      # findobj does not see the words in a table
    for x in [*fig.findobj(Text), *cells]:
        t = x.get_text()
        if t and "$" not in t and (n := say(t)) != t: x.set_text(n)
real = Figure.savefig
def savefig(self, *a, **k):
    tidy(self); colours.repaint(self); return real(self, *a, **k)
Figure.savefig = savefig
if __name__ == "__main__":
    print("[look]", "Inter" if HAVE else "no Inter here: the usual letters"); sys.argv = sys.argv[1:]; sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent)); runpy.run_path(sys.argv[0], run_name="__main__")
