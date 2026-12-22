"""The daily report, in plain English: a text for the forum and an image card, the same size as the charts.

Reads the *_Text_Report.txt files that Freegrass's season scripts write (in charts/ and charts/melt/): every number
that is also in the tables next to it comes from there, so they always agree. The season's daily values
(the CSV files of the same scripts) add the last seven days, which years were lower, how many days ahead or behind
the ice is, and how far the projection can be off. Fixed sentences, no AI at run time.
Writes "<name>_Report.txt" (with forum codes) and "<chart> 6.png". The season scripts' own text stays as it is.
Run from inside charts/.
"""
import re
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

INK, BG, RED, BLUE, MUTED = "#13293d", "#eaf3f8", "#e10600", "#2b6cb0", "#5b7083"
W, H, DPI = 1778, 1181, 150  # same pixel size as the season charts
SITE = "https://freegrasss.github.io/asif-charts-demo/"
REPORTS = {  # text report name -> chart file name, CSV file, tab on the page
    "NSIDC_Extent": ("NSIDC Extent", "NSIDC_Extent", "nsidc-extent"), "NSIDC_Area": ("NSIDC Area", "NSIDC_Area", "nsidc-area"),
    "OSI SAF_Extent": ("OSI SAF Extent", "OSI_SAF_Extent", "osisaf-extent"), "OSI SAF_Area": ("OSI SAF Area", "OSI_SAF_Area", "osisaf-area"),
    "JAXA_Extent": ("JAXA Extent", "JAXA_Extent", "jaxa-extent"),
}
CMP = re.compile(r"^(?:Extent|Area) is\s+([\d,]+)\s*k\s+(LESS|MORE) than (?:the )?(.+?)[.,]?$", re.I)
SIZES = {"Germany": .357, "Spain": .506, "France": .551, "Turkey": .784, "Egypt": 1.00, "South Africa": 1.22, "Peru": 1.285, "Mongolia": 1.564,
         "Iran": 1.648, "Alaska": 1.718, "Libya": 1.76, "Sudan": 1.861, "Mexico": 1.964, "Saudi Arabia": 2.15, "Greenland": 2.166,
         "Algeria": 2.382, "Kazakhstan": 2.725, "Argentina": 2.78, "India": 3.287}  # million km²
WORDS = ["", "", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"]


def num(s):
    return float(s.replace(",", ""))


def km(k):
    """Thousands of km² in words."""
    k = abs(k)
    return f"{k / 1000:.2f} million km²" if k >= 1000 else f"{k:,.0f},000 km²" if round(k) else "less than 1,000 km²"


def nth(n):
    return WORDS[n] if 1 < n < len(WORDS) else f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def day(d, year=False):
    return f"{d.day} {d:%B}" + (f" {d.year}" if year else "")


def listed(x):
    return x[0] if len(x) == 1 else ", ".join(x[:-1]) + " and " + x[-1]


def near(k):
    """A country of about this size (within 4%), or nothing."""
    name, size = min(SIZES.items(), key=lambda c: abs(c[1] * 1000 - abs(k)))
    return f", about the size of {name}" if abs(size * 1000 - abs(k)) < .04 * abs(k) else ""


def parse(text):
    """The numbers in the text of the season scripts."""
    text = re.sub(r"\[/?[a-z]+(=[^\]]*)?\]", "", text)
    g = lambda p: re.search(p, text, re.I)
    head = g(r"([\d,]+) KM2 as at (\S+)")
    r = {"title": re.sub("[=\\s]+$", "", next(l for l in text.splitlines() if l.strip(" =")).strip()), "value": num(head[1]) / 1000,
         "date": pd.to_datetime(head[2], format="%d-%b-%Y"), "trailing": bool(g(r"5-Day Trailing"))}
    m = g(r"(gain|loss) on this day ([\d.,]+?)\s*k, which is ([\d,]+) k (more|less) than the average (gain|loss)[^\n]*? of ([\d,]+)\s*k")
    r["day"] = num(m[2]) * (1 if m[1].lower() == "gain" else -1)
    r["day_avg"] = num(m[6]) * (1 if m[5].lower() == "gain" else -1)
    m = g(r"(gain|loss) from (?:the )?(minimum|maximum) on this date is ([\d,]+) k, which is ([\d,]+) k, ([\d.]+)% (more|less)")
    r["melting"], r["season"], r["season_diff"], r["season_pct"], r["season_word"] = m[2] == "maximum", num(m[3]), num(m[4]), float(m[5]), m[6]
    m = g(r"is (\d+)\w+ lowest in the (\d+) year")
    r["rank"], r["years"] = int(m[1]), int(m[2])
    m = g(r"lowest for (\d+) days so far")
    r["days_lowest"] = int(m[1]) if m else 0
    r["compare"] = []
    for l in text.splitlines():
        m = CMP.match(l.lstrip("* ").strip())
        if m:
            r["compare"].append((m[3].replace("'s", "s").replace("Average", "average").replace("-", " to ", 1), num(m[1]) * (-1 if m[2].upper() == "LESS" else 1)))
    m = g(r"On average ([\d.]+)% of .*? done, and (-?\d+) days")
    r["done"], r["days_to"] = float(m[1]), int(m[2])
    m = g(r"would produce a (?:maximum|minimum) in \w+ (\d{4}) of ([\d.]+) million km2, ([\d.]+) million km2 (below|above) .*?of ([\d.]+) million km2(?: \(\d{4}-(\d\d)\))?.*? (\d+)\w+ lowest")
    r["end_year"], r["proj"], r["proj_diff"], r["proj_word"], r["low"], r["proj_rank"] = int(m[1]), float(m[2]), float(m[3]), m[4], float(m[5]), int(m[7])
    m2 = g(r"\(\d{4}-(\d\d)\)") if not r["melting"] else g(r"September (\d{4}) record")
    r["low_year"] = (int(m2[1]) + (2000 if len(m2[1]) == 2 and int(m2[1]) < 70 else 1900 if len(m2[1]) == 2 else 0)) if m2 else None
    return r


def extras(csv, r):
    """What the text does not say, from the daily values. Left out when it does not agree with the text."""
    d = pd.read_csv(csv, parse_dates=["date"]).dropna()
    s = d.set_index("date").iloc[:, 0].sort_index() / 1000
    s = s[~s.index.duplicated()].asfreq("D").interpolate(limit=4)
    s = s[:r["date"]]
    x, now, date = {}, s.iloc[-1], r["date"]
    if abs(now - r["value"]) > 1:
        return x
    at = lambda y, dt: s.get(pd.Timestamp(year=y, month=dt.month, day=min(dt.day, 28) if dt.month == 2 else dt.day))
    val = {y: at(y, date) for y in range(1978, date.year)}
    val = {y: v for y, v in val.items() if v is not None and pd.notna(v)}
    lower = sorted((v, y) for y, v in val.items() if v < now)
    if len(lower) + 1 == r["rank"]:
        x["lower"] = [(y, now - v) for v, y in lower]
        if not lower:
            v, y = min((v, y) for y, v in val.items())
            x["beaten"] = (y, v - now)
    before = date - pd.Timedelta(days=7)
    past = [at(y, date) - s.get(before.replace(year=before.year - date.year + y, day=min(before.day, 28) if before.month == 2 else before.day)) for y in range(date.year - 10, date.year) if y in val]
    past = [p for p in past if pd.notna(p)]
    if len(past) >= 8:
        x["week"], x["week_avg"] = now - s[before], sum(past) / len(past)
    # when the ice was usually this large in the 2010s: the same curve, looked up earlier or later
    lead = {}
    for n in range(-75, 76):
        dt = date + pd.Timedelta(days=n)
        v = [at(y + dt.year - date.year, dt) for y in range(2010, 2020)]
        v = [q for q in v if q is not None and pd.notna(q)]
        if len(v) == 10:
            lead[n] = sum(v) / 10
    grows = not r["melting"]
    if 0 in lead:
        want = -1 if (lead[0] > now) == grows else 1           # behind: look back in time, ahead: look forward
        for n in range(0, 76):
            v = lead.get(n * want)
            if v is None:
                break
            if (lead[0] > now and v <= now) or (lead[0] <= now and v >= now):
                x["shift"] = n * want
                break
    # what each of the last ten years still added (or lost) from this date to its maximum (minimum)
    ends = []
    for y in range(date.year - 10, date.year):
        start = at(y, date)
        e = y + 1 if (grows and date.month >= 7) else y
        w = s[f"{e}-02-01":f"{e}-04-30"] if grows else s[f"{e}-08-01":f"{e}-10-31"]
        if start is not None and pd.notna(start) and len(w) > 80:
            ends.append(now + (w.max() if grows else w.min()) - start)
    if len(ends) >= 9 and abs(sum(ends) / len(ends) / 1000 - r["proj"]) < .06:
        x["range"] = (min(ends) / 1000, max(ends) / 1000)
    return x


def write(r, x):
    """The sentences: a headline and four short parts."""
    metric = "area" if r["title"].upper().endswith("AREA") else "extent"
    grew = lambda v: "grew by" if v >= 0 else "shrank by"
    lead = f"The {'lowest' if r['rank'] == 1 else nth(r['rank']) + ' lowest'} for the date in {r['years']} years of satellite measurements."
    if r["rank"] == 1 and "beaten" in x:
        lead += f" The lowest until now was {x['beaten'][0]}, with {km(x['beaten'][1])} more."
    elif 1 < r["rank"] <= 5 and "lower" in x:
        lead += f" Only {listed([str(y) for y, _ in sorted(x['lower'])])} had less ice" + (f", by {km(x['lower'][0][1])}." if r["rank"] == 2 else ".")
    if r["days_lowest"] and r["melting"]:
        lead += f" So far this year the ice was the lowest for the date on {r['days_lowest']} days."
    parts = []
    t = f"The ice {grew(r['day'])} {km(r['day'])} on the last day. "
    t += f"The average for this date is {'a growth' if r['day_avg'] >= 0 else 'a loss'} of {km(r['day_avg'])} (last ten years)."
    if "week" in x:
        w, a = x["week"], x["week_avg"]
        q = f" In a week it {grew(w)} {km(w)}, "
        if (w >= 0) == (a >= 0) and abs(a) > 60:
            p = (abs(w) / abs(a) - 1) * 100
            q += "as usual." if abs(p) < 7 else f"{abs(p):.0f}% {'more' if p > 0 else 'less'} than usual." if p < 100 else f"{abs(w) / abs(a):.1f} times as much as usual."
        else:
            q += f"where {'a growth' if a >= 0 else 'a loss'} of {km(a)} is usual."
        t += q
    parts.append(("The last day and week", t))
    verb, start, end = ("lost", "maximum in March", "summer") if r["melting"] else ("grown by", "minimum in September", "winter")
    t = f"Since the {start} the ice has {verb} {km(r['season'])}: " + (f"{km(r['season_diff'])} ({r['season_pct']:.0f}%) {r['season_word']} than usual by now." if r["season_pct"] >= 1 else "as much as usual by now.")
    if r["done"] < 100:
        t += f" That is {r['done']:.0f}% of what a whole {end} usually {'takes' if r['melting'] else 'adds'}."
    n = x.get("shift")
    if n and abs(n) >= 2:
        that = r["date"] + pd.Timedelta(days=n)
        t += f" In the 2010s the ice was on average this large on {day(that)}, so this season is {abs(n)} days {'ahead of' if n > 0 else 'behind'} those years."
    parts.append(("This season", t))
    old = next((k for n, k in r["compare"] if n.startswith("1980s")), None)
    if old:
        parts.append(("Compared with the past", f"There is {km(old)} {'less' if old < 0 else 'more'} ice than there was in the 1980s on this date{near(old) if old < 0 else ''}."))
    if r["days_to"] > 0:
        what, mon = ("minimum", "September") if r["melting"] else ("maximum", "March")
        when = r["date"] + pd.Timedelta(days=r["days_to"])
        t = f"The {what} usually comes around {day(when)}, in {r['days_to']} days. If the ice {'melts' if r['melting'] else 'grows'} as it did on average in the last ten years, it will end at {r['proj']:.2f} million km²"
        if r["proj_rank"] == 1:
            t += f": the lowest {what} ever measured, {km(r['proj_diff'] * 1000)} below the one of {r['low_year']}." if r["low_year"] else f": the lowest {what} ever measured."
        else:
            t += f": the {nth(r['proj_rank'])} lowest {what} ever measured" + (f", {km(r['proj_diff'] * 1000)} above the one of {r['low_year']}." if r["low_year"] and r["proj_word"] == "above" else ".")
        if "range" in x:
            t += f" With the {'melt' if r['melting'] else 'growth'} of each of those years it ends between {x['range'][0]:.2f} and {x['range'][1]:.2f}."
        parts.append(("What comes next", t))
    name = r["title"].replace("ARCTIC SEA ICE", "Arctic sea ice").replace("EXTENT", "extent").replace("AREA", "area")
    return name, metric, lead, parts


def forum(r, name, lead, parts, tab):
    out = [f"[b]{name}: {r['value'] * 1000:,.0f} km²[/b]", day(r["date"], True) + (" (5-Day Trailing Average)" if r["trailing"] else ""), "", f"[b]{lead}[/b]", ""]
    for h, t in parts:
        out += [f"[b]{h}[/b]", t, ""]
    out.append("[b]On the same date[/b]")
    out += [f"{n}: {km(k)} {'less' if k < 0 else 'more'} now" for n, k in r["compare"]]
    return "\n".join(out + ["", f"[url={SITE}#{tab}]The charts and tables on ASIF Charts[/url]", ""])


def paragraph(fig, text, x, y, chars, size, color=INK, weight="normal"):
    lh = size * 1.5 * DPI / 72
    for row in textwrap.wrap(text, chars):
        fig.text(x / W, 1 - y / H, row, fontsize=size, color=color, va="top", fontweight=weight)
        y += lh
    return y


def card(r, name, lead, parts, out):
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    fig.patch.set_facecolor("white")
    top = 275 if r["trailing"] else 210
    fig.add_artist(Rectangle((0, 1 - top / H), 1, top / H, transform=fig.transFigure, color=INK))
    fig.text(50 / W, 1 - 45 / H, "DAILY REPORT · " + r["title"].upper(), fontsize=11, color="#9fc6dd", va="top", fontweight="bold")
    fig.text(50 / W, 1 - 85 / H, f"{r['value'] * 1000:,.0f} km²", fontsize=30, color="white", va="top", fontweight="bold")
    if r["trailing"]:  # in large letters on purpose (Freegrass)
        fig.text(50 / W, 1 - 175 / H, "(5-Day Trailing Average)", fontsize=26, color="white", va="top", fontweight="bold")
    fig.text((W - 50) / W, 1 - 58 / H, day(r["date"], True), fontsize=15, color="#cfe3ef", va="top", ha="right")
    txt = f"{'Lowest' if r['rank'] == 1 else nth(r['rank']).capitalize() + ' lowest'} for the date in {r['years']} years"
    fig.text((W - 50) / W, 1 - 120 / H, f" {txt} ", fontsize=13, color="white", va="top", ha="right", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.4", facecolor=RED if r["rank"] <= 3 else "#3f5e78", edgecolor="none"))
    # left: the text, as large as fits
    size, body = 12.5, [lead.split(". ", 1)[1]] if ". " in lead else []
    while True:
        chars, lh = int(63 * 12.5 / size), size * 1.5 * DPI / 72
        need = sum(len(textwrap.wrap(t, chars)) * lh for t in body + [t for _, t in parts]) + len(parts) * (size + 1.5) * 1.6 * DPI / 72 + (len(parts) + len(body) - 1) * 20
        if need < H - top - 95 or size <= 8.5:
            break
        size -= .25
    gap = min(38, 20 + (H - top - 95 - need) / max(1, len(parts)))
    y = top + 38
    for t in body:
        y = paragraph(fig, t, 50, y, chars, size) + gap
    for h, t in parts:
        fig.text(50 / W, 1 - y / H, h, fontsize=size + 1.5, color=RED if h == "What comes next" else INK, fontweight="bold", va="top")
        y = paragraph(fig, t, 50, y + (size + 1.5) * 1.6 * DPI / 72, chars, size) + gap
    # right: comparison bars
    x0, x1, y0 = 1090, W - 50, top + 35
    fig.add_artist(FancyBboxPatch(((x0 - 30) / W, 75 / H), (x1 - x0 + 55) / W, (H - 75 - y0) / H, boxstyle="round,pad=0,rounding_size=0.015",
                                  transform=fig.transFigure, color=BG, lw=0))
    fig.text(x0 / W, 1 - (y0 + 22) / H, "On the same date", fontsize=14, color=INK, fontweight="bold", va="top")
    fig.text(x0 / W, 1 - (y0 + 62) / H, "Red: less ice now than then. Blue: more. In km²", fontsize=9.5, color=MUTED, va="top")
    big = max((abs(k) for _, k in r["compare"]), default=1) or 1
    row = min(84, (H - 75 - y0 - 125) / max(1, len(r["compare"])))
    bar_x, bar_w = x0 + 255, x1 - x0 - 255
    for i, (label, k) in enumerate(r["compare"]):
        yy, w, c = y0 + 120 + (i + .5) * row, bar_w * abs(k) / big, RED if k < 0 else BLUE
        fig.text(x0 / W, 1 - yy / H, label, fontsize=11 if len(label) < 17 else 9.5, color=INK, va="center")
        fig.add_artist(Rectangle((bar_x / W, 1 - (yy + 15) / H), max(w, 2) / W, 30 / H, transform=fig.transFigure, color=c, alpha=.85, lw=0))
        inside = w > bar_w - 190
        fig.text((bar_x + w + (-10 if inside else 10)) / W, 1 - yy / H, (f"{k:+,.0f},000" if round(k) else "0").replace("-", "−"), fontsize=11, va="center",
                 ha="right" if inside else "left", color="white" if inside else c, fontweight="bold")
    src = {"NSIDC": "NSIDC Sea Ice Index", "JAXA": "JAXA / NIPR ViSHOP", "OSI": "EUMETSAT OSI SAF"}.get(r["title"].split()[0], "")
    fig.text((W - 50) / W, 28 / H, f"Data: {src} · ASIF Charts", fontsize=9, style="italic", color=MUTED, ha="right")
    fig.savefig(out, dpi=DPI, facecolor="white")
    plt.close(fig)


def main():
    for folder in [Path("."), Path("melt")]:
        for key, (chart, csv, tab) in REPORTS.items():
            src = folder / f"{key}_Text_Report.txt"
            if not src.exists():
                continue
            try:
                r = parse(src.read_text(encoding="utf-8", errors="replace"))
                try:
                    x = extras(folder / f"{csv}.csv", r)
                except Exception as e:
                    print(f"[report_cards] {key}: daily values not used: {e}")
                    x = {}
                name, metric, lead, parts = write(r, x)
                card(r, name, lead, parts, folder / f"{chart} 6.png")
                (folder / f"{key}_Report.txt").write_text(forum(r, name, lead, parts, tab), encoding="utf-8")
                print(f"[report_cards] {folder / (chart + ' 6.png')}; extra: {', '.join(x)}")
            except Exception as e:
                print(f"[report_cards] {src} failed, keeping the previous card: {e!r}")


if __name__ == "__main__":
    main()
