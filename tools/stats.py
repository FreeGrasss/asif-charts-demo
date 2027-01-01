"""The picture with the visitors for the forum, when Freegrass says STATS (26 December 2026). Fill in the numbers from GoatCounter (they are read by hand from his own account, no key is kept) and run: python3 tools/stats.py numbers.json out.png (keys: until, sub, days, pages_title, pages)"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = json.load(open(sys.argv[1])); INK, BLUE, HOT, MUTED = "#0e2233", "#2f7fb5", "#f0502d", "#5b7083"
plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]; fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1, 1.25]}); fig.patch.set_facecolor("white")
fig.text(.03, .94, f"Visits to ASIF Charts | {D['until']}", fontsize=17, fontweight="bold", color=INK, va="center"); fig.text(.03, .885, D["sub"], fontsize=11, color=MUTED, va="center")
n = [d[1] for d in D["days"]]; bars = a.bar(range(len(n)), n, color=[BLUE] * (len(n) - 1) + [HOT], width=.62); a.set_xticks(range(len(n)), [d[0] for d in D["days"]], fontsize=11, color=INK); a.set_title("Visits per day", loc="left", fontsize=13, fontweight="bold", color=INK)
for r, v in zip(bars, n): a.text(r.get_x() + r.get_width() / 2, v, f" {v}", ha="center", va="bottom", fontsize=13, fontweight="bold", color=INK)
P = D["pages"][::-1]; b.barh([p[0] for p in P], [p[1] for p in P], color=BLUE, height=.66); b.set_title(D["pages_title"], loc="left", fontsize=13, fontweight="bold", color=INK); b.tick_params(axis="y", labelsize=11, colors=INK, length=0)
for i, p in enumerate(P): b.text(p[1], i, f" {p[1]}", va="center", fontsize=11, fontweight="bold", color=INK)
for x in (a, b): [s.set_visible(False) for s in x.spines.values()]
a.set_yticks([]); b.set_xticks([]); a.set_ylim(0, max(n) * 1.14); b.set_xlim(0, P[-1][1] * 1.12)
fig.text(.97, .025, "Counted by GoatCounter, without cookies · asif-charts.github.io", ha="right", fontsize=9, style="italic", color=MUTED); fig.subplots_adjust(left=.03, right=.97, top=.78, bottom=.13, wspace=.42); fig.savefig(sys.argv[2], dpi=130)
