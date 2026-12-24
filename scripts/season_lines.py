"""The two line charts of the season: "Daily gain and loss" (1) and the extent or area against decades and years (2). One drawing for all four season scripts
(freezing and melting, JAXA and NSIDC/OSI SAF), which hand over their table of days. Full lines, and every line has its year at its end (Freegrass, 24 December 2026).

    season_lines.draw(df, source, metric, freezing=True)

df: a row a day with date, year, val_daily (km², the line) and daily_change (km²); for the freezing season also season (the year of its March).
"""
import datetime

import matplotlib.dates as mdates
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

INK, SOFT, NOW, PAPER, LINE = "#0e2233", "#52667a", "#f0502d", "#f7fafc", "#d5e1ea"
DECADES = ["#b4d2e7", "#7fb2d6", "#468fc0", "#1b6a9f", "#0b3c62"]
LAST, YEARS = "#d99a00", ["#7a5bd0", "#c9578f", "#0f9d94", "#5b9e3a", "#9a6a3f"]      # last year gold, the lowest years each their own
SIDE, LOW, BACK = 60, 5, 15


def low_years(df, key, now):
    """The seasons with the lowest maximum (February to April), or the years with the lowest minimum, of the last fifteen."""
    out = {}
    for y in range(now - BACK, now):
        v = df[(df[key] == y) & df.date.dt.month.isin([2, 3, 4] if key == "season" else [8, 9, 10])].val_daily
        if len(v) > 60: out[y] = v.max() if key == "season" else v.min()
    return sorted(sorted(out, key=out.get)[:LOW])


def spread(ys, gap, lo, hi):
    """Places for the names at the ends of the lines: as close to the line as possible, never over each other."""
    order = sorted(range(len(ys)), key=lambda i: ys[i]); at = [min(max(ys[i], lo), hi) for i in order]
    for _ in range(400):
        moved = False
        for i in range(1, len(at)):
            d = gap - (at[i] - at[i - 1])
            if d > gap * 1e-3: at[i - 1] -= d / 2; at[i] += d / 2; moved = True
        if at and at[0] < lo: at = [a + (lo - at[0]) if k == 0 else a for k, a in enumerate(at)]
        if at and at[-1] > hi: at[-1] = hi
        if not moved: break
    out = [0.0] * len(ys)
    for k, i in enumerate(order): out[i] = at[k]
    return out


def frame(title, first, last, unit):
    fig, ax = plt.subplots(figsize=(12, 8)); ax.set_facecolor(PAPER); ax.set_xlim(first, last)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=14, color=INK); ax.set_ylabel(unit, fontsize=11, color=INK)
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15])); ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: f"{mdates.num2date(x).day} {mdates.num2date(x):%b}"))
    ax.grid(True, color=LINE, linewidth=.8); ax.set_axisbelow(True); ax.tick_params(colors=INK, length=0, labelsize=10.5)
    for s in ax.spines.values(): s.set_visible(False)
    return fig, ax


def names(ax, ends, last):
    """ends: (value, text, colour, bold). The names stand right of the chart, with a thin line to where the line ends."""
    lo, hi = ax.get_ylim(); h = hi - lo; x0 = mdates.date2num(last)
    for (v, t, c, b), y in zip(ends, spread([e[0] for e in ends], h * .031, lo + h * .012, hi - h * .012)):
        ax.plot([x0 + .3, x0 + 2.2], [v, y], color=c, linewidth=1.1, clip_on=False)
        ax.text(x0 + 2.8, y, t, color=c if c not in DECADES[:2] else "#5f93b8", fontsize=10.5, fontweight="bold" if b else "medium", va="center", clip_on=False)


def save(fig, name):
    fig.tight_layout(); fig.savefig(name, dpi=150, bbox_inches="tight", facecolor="white"); plt.close(fig); print(f"[season_lines] saved: {name}")


def draw(df, source, metric, freezing=True):
    key = "season" if freezing else "year"; df = df.sort_values("date"); today = df.date.iloc[-1]; now = int(df[key].iloc[-1])
    say = (lambda y: f"{y - 1}-{str(y)[-2:]}") if freezing else str
    # every day on one calendar with a 29 February: a freezing season runs from July 2023 to June 2024 on it
    base = pd.date_range("2023-07-01", "2024-06-30") if freezing else pd.date_range("2024-01-01", "2024-12-31")
    d = df.date.dt; year = np.where((d.month >= 7) & freezing, 2023, 2024)
    df = df.assign(on=pd.to_datetime(dict(year=year, month=d.month, day=d.day)))
    here = df.on.iloc[-1]; first, last = here - datetime.timedelta(days=SIDE), here + datetime.timedelta(days=SIDE)
    table = lambda col, by: df.pivot_table(index="on", columns=by, values=col).reindex(base)
    level, change = table("val_daily", key) / 1e6, table("daily_change", key) / 1e3
    # until 1987 there was a map every second day, and three years in four have no 29 February: small holes are filled in, so that an average does not jump
    fill = lambda t: t.interpolate(limit=2, limit_area="inside")
    calendar = fill(table("val_daily", "year") / 1e6); lines = fill(level); view = slice(first, last)
    low = low_years(df, key, now); keys = [y for y in low if y != now - 1] + [now - 1]
    colour = {y: LAST if y == now - 1 else YEARS[i % len(YEARS)] for i, y in enumerate(keys)}
    suffix = " (5-Day Trailing Average)" if source == "NSIDC" and metric == "Area" else ""; stamp = f"As at {today.day} {today:%b %Y}"

    # 1: the days of this year as bars, everything else as the mean of seven days
    past = [y for y in range(now - 10, now) if y in change]; pool = pd.concat([change[past].shift(k) for k in range(-3, 4)], axis=1)
    week = change.rolling(7, center=True, min_periods=5).mean(); mean, a, b = pool.mean(axis=1), pool.quantile(.1, axis=1), pool.quantile(.9, axis=1)
    fig, ax = frame(f"{source} - Arctic Sea Ice {metric}{suffix}: Daily Gain (+) & Loss (-) | {stamp}", first, last, "Thousand km² a day")
    ax.fill_between(base, a, b, color="#dfeaf2", linewidth=0, zorder=1, label="Four days in five, last 10 years")
    ax.bar(base, change[now], width=.78, color=NOW, alpha=.42, linewidth=0, zorder=2, label=f"Every day of {say(now)}")
    for y in keys: ax.plot(base, week[y], color=colour[y], linewidth=1.5, alpha=.9, zorder=3)
    ax.plot(base, mean, color=DECADES[3], linewidth=3, zorder=4); ax.plot(base, week[now], color="white", linewidth=5.4, zorder=5); ax.plot(base, week[now], color=NOW, linewidth=3.2, zorder=6)
    ax.axhline(0, color=INK, linewidth=1.1, zorder=3)
    seen = pd.concat([a[view], b[view], change[now][view], week.loc[view, keys].stack()]).dropna(); pad = (seen.max() - seen.min()) * .05
    ax.set_ylim(min(seen.min() - pad, -pad), max(seen.max() + pad, pad)); ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, p: "0" if abs(v) < 1e-9 else f"{v:+,.0f}".replace("-", "−")))
    end = lambda s: s[view].dropna().iloc[-1]
    names(ax, [(end(week[y]), say(y), colour[y], False) for y in keys if week[y][view].notna().any()] + [(end(mean), "10-year average", DECADES[3], True)], last)
    ax.plot([], [], color=NOW, linewidth=3.2, label=f"{say(now)}, mean of 7 days")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.06), ncol=3, fontsize=10, frameon=False, labelcolor=INK)
    ax.text(.5, -.135, "All lines are the mean of 7 days. The years are the last one and those with the lowest " + ("maximum" if freezing else "minimum") + " of the last fifteen", transform=ax.transAxes, ha="center", fontsize=9.5, color=SOFT)
    save(fig, f"{source} {metric} 1.png")

    # 2: the line itself
    fig, ax = frame(f"{source} Arctic Sea Ice {metric}{suffix} | {stamp}", first, last, "Million km²"); ends = []
    before = [y for y in lines if y < now]; lo = lines[before].min(axis=1).rolling(7, center=True, min_periods=1).min(); hi = lines[before].max(axis=1).rolling(7, center=True, min_periods=1).max()
    ax.fill_between(base, lo, hi, color="#dfeaf2", linewidth=0, zorder=1, label="Lowest to highest of all earlier " + ("seasons" if freezing else "years"))
    for k, c in zip(range(1980, 2030, 10), DECADES):
        ys = [y for y in calendar if k <= y < k + 10 and y < today.year]
        if len(ys) < 3: continue
        m = calendar[ys].mean(axis=1); ax.plot(base, m, color=c, linewidth=2.8, zorder=2)
        if m[view].notna().any(): ends.append((end(m), f"{k}s average" if len(ys) == 10 else f"{ys[0]}-{str(ys[-1])[-2:]} average", c, False))
    for y in keys:
        if lines[y][view].notna().any(): ax.plot(base, lines[y], color=colour[y], linewidth=1.7, zorder=3); ends.append((end(lines[y]), say(y), colour[y], True))
    cur = lines[now][:here].dropna(); ax.plot(cur.index, cur, color="white", linewidth=6, zorder=5); ax.plot(cur.index, cur, color=NOW, linewidth=3.6, zorder=6)
    ax.plot(cur.index[-1], cur.iloc[-1], "o", color=NOW, markersize=8, markeredgecolor="white", markeredgewidth=1.4, zorder=7, clip_on=False)
    lo, hi = lo[view].min(), hi[view].max(); pad = (hi - lo) * .04; ax.set_ylim(min(lo, cur[view].min()) - pad, max(hi, cur[view].max()) + pad)
    down = not freezing and len(cur) > 15 and cur.iloc[-15] - cur.iloc[-1] > (hi - lo) * .1       # the ice goes down: the room is on the left below the line
    ax.annotate(f"{say(now)}: {cur.iloc[-1]:.2f}", (cur.index[-1], cur.iloc[-1]), xytext=(-12, -16) if down else (14, -22), ha="right" if down else "left", va="center", textcoords="offset points", color=NOW, fontsize=13, fontweight="bold", zorder=8,
                path_effects=[pe.withStroke(linewidth=3.5, foreground="white")])
    names(ax, ends, last); ax.legend(loc="upper center", bbox_to_anchor=(.5, -.06), fontsize=10, frameon=False, labelcolor=INK)
    save(fig, f"{source} {metric} 2.png")
