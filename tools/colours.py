"""The colours of all charts, in one list. look.py calls repaint(fig) just before a picture is saved. The scripts keep the colours they were written with (those of
Freegrass stay as he made them); here stands which colour becomes which. Blue is the ice and the past: light is long ago, dark is recent. Only this year is warm.
Asked for by Freegrass on 24 December 2026, chosen from a picture with both sets beside each other. The charts that are drawn in the page have the same colours in
their own scripts (timechart.js, icetoday.js, rows.js and others)."""
import matplotlib.colors as mc
from matplotlib.collections import Collection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.table import Table
from matplotlib.text import Text

INK, NOW, PAPER, LINE = "#0e2233", "#f0502d", "#f7fafc", "#d5e1ea"
MAP = {
    "#eaf3f8": PAPER, "#eaf4f8": PAPER, "#eaf3f7": PAPER, "#9fb7c6": LINE, "#8fb8c4": LINE, "#13293d": INK, "#333333": INK, "#e10600": NOW, "#ff0000": NOW, "#e01010": NOW,
    "#c7e3ef": "#dfeaf2",                                                                    # the shadow: all earlier years
    "#bee3ea": "#b4d2e7", "#8fc7d6": "#7fb2d6", "#5fa8bc": "#468fc0", "#2e7d8c": "#1b6a9f", "#1b4b57": "#0b3c62", "#1b6b85": "#1b6a9f",      # decades, season charts
    "#3f5e78": "#1b6a9f",
    "#6b5b95": "#7a5bd0", "#9c4f6e": "#c9578f", "#4a7a96": "#0f9d94", "#3e7c5a": "#5b9e3a", "#8c6e4a": "#d99a00",      # single years, season charts
    "#a7d8e8": "#12344f", "#b8e3e6": "#fde9e2", "#c94c4c": "#c7401d", "#d9534f": "#c7401d", "#3c9a5f": "#2d7f62", "#2f7ca3": "#1b6a9f", "#2b6cb0": "#1b6a9f", "#d98c1f": "#d99a00", "#7a5c99": "#7a5bd0"}
def new(c):
    try:
        r = mc.to_rgba(c); h = mc.to_hex(r); return (*mc.to_rgb(MAP[h]), r[3]) if h in MAP else None
    except (ValueError, TypeError): return None
def repaint(fig):
    if getattr(fig, "_repainted", False): return
    fig._repainted = True
    # the dark bars: a word on them becomes white
    bars = [p.get_window_extent() for p in fig.patches + fig.artists if isinstance(p, Patch) and mc.to_hex(p.get_facecolor()) == "#a7d8e8"]
    if bars:
        for x in fig.texts:
            if x.get_bbox_patch() is None and any(b.contains(*x.get_transform().transform(x.get_position())) for b in bars): x.set_color("white")
    for t in fig.findobj(Table):
        for c in t.get_celld().values():
            head = mc.to_hex(c.get_facecolor()) == "#a7d8e8"
            for g, s in ((c.get_facecolor, c.set_facecolor), (c.get_edgecolor, c.set_edgecolor)):
                if (n := new(g())): s(n)
            c.get_text().set_color("white" if head else new(c.get_text().get_color()) or c.get_text().get_color())
    cells = {id(c) for t in fig.findobj(Table) for c in t.get_celld().values()}
    for o in fig.findobj():
        if id(o) in cells: continue
        if isinstance(o, Line2D):
            for g, s in ((o.get_color, o.set_color), (o.get_markerfacecolor, o.set_markerfacecolor), (o.get_markeredgecolor, o.set_markeredgecolor)):
                if (n := new(g())): s(n)
        elif isinstance(o, Text):
            if (n := new(o.get_color())): o.set_color(n)
            b = o.get_bbox_patch()
            if b is not None:
                for g, w in ((b.get_facecolor, b.set_facecolor), (b.get_edgecolor, b.set_edgecolor)):
                    if (n := new(g())): w(n)
        elif isinstance(o, Patch):
            for g, s in ((o.get_facecolor, o.set_facecolor), (o.get_edgecolor, o.set_edgecolor)):
                if (n := new(g())): s(n)
        elif isinstance(o, Collection):
            for g, s in ((o.get_facecolor, o.set_facecolor), (o.get_edgecolor, o.set_edgecolor)):
                v = g(); w = [new(x) for x in v] if len(v) <= 400 else []
                if any(w): s([a or tuple(b) for a, b in zip(w, v)])
    for ax in fig.axes:
        if not ax.images: ax.set_axisbelow(True)                                             # the grid lies behind the bars
        for l in [*ax.get_xgridlines(), *ax.get_ygridlines()]: l.set_linestyle("-"); l.set_linewidth(.8)
