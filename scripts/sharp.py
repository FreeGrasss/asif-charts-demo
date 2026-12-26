"""Runs a chart script and saves every chart twice: the PNG as always, and the same chart as shapes (SVG) beside it, for the image
viewer: its letters and lines stay sharp however far you zoom in. The script itself is not changed.

    python ../scripts/sharp.py ../scripts/freezing_jaxa.py        (run from inside charts/)
"""
import re
import runpy
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look  # noqa: E402,F401  the letters, dates and signs of the site; from here on every savefig does that first

save = Figure.savefig
SHORT = re.compile(r"scale\([^)]*\)|-?\d+\.\d{3,}")


def both(self, fname, *args, **kw):
    out = save(self, fname, *args, **kw)
    if str(fname).endswith(".png"):
        try:
            svg = Path(str(fname).removesuffix(".png") + ".svg")
            with plt.rc_context({"svg.hashsalt": "asif", "svg.fonttype": "path"}):
                save(self, svg, **{k: v for k, v in kw.items() if k in ("bbox_inches", "pad_inches", "facecolor")}, metadata={"Date": None})
            # two decimals are plenty for a place (a hundredth of a point): half the size. Not for a scale: that is the size of the letters
            svg.write_text(SHORT.sub(lambda m: m[0] if m[0][0] == "s" else f"{float(m[0]):.2f}".rstrip("0").rstrip("."), svg.read_text(encoding="utf-8")), encoding="utf-8")
        except Exception as e:
            print(f"[sharp] {fname}: no sharp version: {e!r}")
    return out


if __name__ == "__main__":
    Figure.savefig = both
    sys.argv = sys.argv[1:]
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent))
    runpy.run_path(sys.argv[0], run_name="__main__")
