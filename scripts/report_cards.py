"""The daily report, in plain English: a text for the forum and an image card, the same size as the charts.

Reads the *_Text_Report.txt files that Freegrass's season scripts write (in charts/ and charts/melt/): every number
that is also in the tables next to it comes from there, so they always agree. The season's daily values
(the CSV files of the same scripts) add the last seven days, which years were lower, how many days ahead or behind
the ice is, and how far the projection can be off; the regional files (regional.py) say in which seas the ice grew or shrank.
"Special on this day" is only there on days when something special happened: see events(). Fixed sentences, no AI at run time.
Writes "<name>_Report.txt" (with forum codes) and "<chart> 6.png". The season scripts' own text stays as it is.
Run from inside charts/.
"""
import datetime as dt
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, Rectangle

INK, BG, RED, BLUE, MUTED = "#13293d", "#eaf3f8", "#e10600", "#2b6cb0", "#5b7083"
W, H, DPI = 1778, 1181, 150  # same pixel size as the season charts
SITE = "https://asif-charts.github.io/"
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
    m = g(r"is (\d+)\w+ lowest (?:in|of) the (\d+) year")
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


SEAS = {"hudson_bay": "Hudson Bay", "gulf_of_st_lawrence": "the Gulf of St. Lawrence", "canadian_archipelago": "the Canadian Archipelago", "central_arctic": "the Central Arctic",
        "baffin_bay": "Baffin Bay", "sea_of_okhotsk": "the Sea of Okhotsk"}


def where(folder, r, metric):
    """In which seas the ice changed most in a week, and where most is missing against the 2010s."""
    own = "OSI" if r["title"].startswith("OSI") else "NSIDC"
    d = pd.read_csv(folder / ("regional_seas_osisaf.csv" if own == "OSI" else "regional_seas_nsidc_5day_average.csv"), parse_dates=["date"]).set_index("date").sort_index()
    d = d[[c for c in d if c.endswith(f"_{metric}_km2")]].rename(columns=lambda c: c[:-len(f"_{metric}_km2")]) / 1000
    d = d[~d.index.duplicated()].asfreq("D").interpolate(limit=4)
    # the seas can be a day or two behind the total: then the newest week there is, with its date (Freegrass, 28 December 2026: the seas were missing in the short report)
    d = d.dropna(how="all")[:r["date"]]
    if not len(d) or len(d.columns) != 14 or (r["date"] - d.index[-1]).days > 2 or d.index[-1] - pd.Timedelta(days=7) not in d.index:
        return None
    last = d.index[-1]; late = last != r["date"]
    name = lambda c: SEAS.get(c, "the " + c.replace("_", " ").title())
    now, week = d.loc[last], d.loc[last] - d.loc[last - pd.Timedelta(days=7)]
    grows = week.sum() >= 0
    with_ = week[week > 25].sort_values(ascending=False) if grows else week[week < -25].sort_values()
    other = week[week < -25].sort_values() if grows else week[week > 25].sort_values(ascending=False)
    if not len(with_):
        return None
    t = f"In the {'week to ' + day(last) if late else 'last week'} most ice was {'gained' if grows else 'lost'} in {listed([f'{name(c)} ({km(v)})' for c, v in with_.head(2).items()])}."
    t += f" It {'shrank' if grows else 'grew'} in {listed([f'{name(c)} ({km(v)})' for c, v in other.head(2).items()])}." if len(other) else ""
    md = last.strftime("%m-%d") if last.strftime("%m-%d") != "02-29" else "02-28"
    past = [d.loc[f"{y}-{md}"] for y in range(2010, 2020) if pd.Timestamp(f"{y}-{md}") in d.index]
    if len(past) == 10:
        gap = (now - sum(past) / 10).sort_values()
        if gap.iloc[0] < -60:
            t += f" Compared with the 2010s most is missing in {name(gap.index[0])}: {km(gap.iloc[0])}."
        elif gap.iloc[-1] > 60:
            t += f" Compared with the 2010s {name(gap.index[-1])} has the most extra ice: {km(gap.iloc[-1])}."
    return t + (" (JAXA gives no numbers per sea, so these are from NSIDC.)" if r["title"].startswith("JAXA") else "")


def events(s, r):
    """What makes this day special, at most two things, the rarest first. Most days have none. s: daily values in thousands of km²."""
    date, now, out, grows = r["date"], s.iloc[-1], [], not r["melting"]; metric = "area" if r["title"].upper().endswith("AREA") else "extent"
    y0, md = date.year, lambda x: (x.month, min(x.day, 28) if x.month == 2 else x.day)
    on = lambda ser, x: {q.year: v for q, v in ser[(ser.index.month == md(x)[0]) & (ser.index.day == md(x)[1])].dropna().items()}
    def place(ser, since, x=date):
        """Is today the highest or lowest of all years for the date? (1989: one value every two days before that)"""
        v = {y: q for y, q in on(ser, x).items() if y >= since}
        return ("high" if v[x.year] == max(v.values()) else "low" if v[x.year] == min(v.values()) else "") if x.year in v and len(v) > 20 else ""
    day1, week = s.diff(), s.diff(7)
    # a whole million passed today
    a, b = s.iloc[-2] / 1000, now / 1000
    if int(a) != int(b) and (b > a) == grows:
        level = int(max(a, b))
        first = {}
        for y in range(1979, y0 + 1):
            q = s[f"{y}-09-20":f"{y}-12-31"] if grows and date.month >= 9 else s[f"{y}-01-01":f"{y}-03-20"] if grows else s[f"{y}-03-10":f"{y}-09-30"]
            hit = q[q >= level * 1000] if grows else q[q < level * 1000]
            if len(q) and pd.notna(q.iloc[0]):           # already there at the start: earlier than all; never there: later than all
                first[y] = hit.index[0].dayofyear if len(hit) and hit.index[0] != q.index[0] else -999 if len(hit) else 999
        if first.get(y0) == date.dayofyear and len(first) > 15:
            order = sum(v >= first[y0] for v in first.values()) - 1 if grows else sum(v <= first[y0] for v in first.values()) - 1
            t = f"The ice {'passed' if grows else 'fell below'} {level} million km² on {day(date)}"
            avg = [first[y] for y in range(2010, 2020) if abs(first.get(y, 999)) != 999]
            if order == 0:
                t += f", {'later' if grows else 'earlier'} than in any other year"
            elif len(avg) >= 8:
                n = round(first[y0] - sum(avg) / len(avg))
                t += f", {abs(n)} day{'s' if abs(n) != 1 else ''} {'later' if n > 0 else 'earlier'} than in the 2010s" if n else ", the same day as in the 2010s on average"
            out.append((90 if order == 0 else 60, t + "."))
    # the lowest for the date: the first time, or many days in a row
    low = lambda x: place(s, 1979, x) == "low"
    if low(date):
        n = 1
        while n < 400 and low(date - pd.Timedelta(days=n)):
            n += 1
        if n == 1 and not any(low(date - pd.Timedelta(days=k)) for k in range(2, 8)):      # not when it goes up and down
            last = next((k for k in range(2, 400) if low(date - pd.Timedelta(days=k))), None)
            out.append((85, f"The {metric} is the lowest for the date " + (f"again, for the first time since {day(date - pd.Timedelta(days=last))}." if last else "for the first time in more than a year.")))
        elif n in (7, 14, 21, 30) or n % 25 == 0:
            out.append((70, f"It is the {n}{'st' if n % 10 == 1 and n % 100 != 11 else 'th'} day in a row with the lowest {metric} for the date."))
    elif low(date - pd.Timedelta(days=1)):
        n = 1
        while n < 400 and low(date - pd.Timedelta(days=n + 1)):
            n += 1
        if n >= 5:
            out.append((80, f"The {metric} is no longer the lowest for the date, after {n} days in a row."))
    # an exceptional week
    p = place(week, 1989)
    if p and not place(week, 1989, date - pd.Timedelta(days=1)) and abs(week.iloc[-1]) > 60:
        big = (p == "high") == (week.iloc[-1] > 0)
        out.append((75, f"No other year since 1989 {'gained' if week.iloc[-1] > 0 else 'lost'} so {'much' if big else 'little'} ice in this week of the year."))
    # the wrong way: a loss in the middle of winter, a growth in summer
    if abs(day1.iloc[-1]) > 30 and ((grows and date.month in (10, 11, 12, 1) and day1.iloc[-1] < 0) or (not grows and date.month in (5, 6, 7) and day1.iloc[-1] > 0)):
        out.append((65, f"The ice {'shrank' if grows else 'grew'} by {km(day1.iloc[-1])} in one day, in the middle of the {'freezing' if grows else 'melting'} season."))
    return " ".join(x for _, x in sorted(out, key=lambda q: -q[0])[:2])


BIG = (2020, 2016, 2012)        # 2012 and 2020: the two lowest minimums; 2016: a very low winter and a low summer


def decades(x):
    """", 21 days behind the 2000s, 30 behind the 1990s and 36 behind the 1980s", after the sentence about the 2010s"""
    L = x.get("older") or []; w = "ahead of" if x["shift"] > 0 else "behind"
    L = [f"{n}{' days' if k == 0 else ''} {w} the {ten}s" for k, (ten, n) in enumerate(L)]
    return "" if not L else ", and " + L[0] if len(L) == 1 else ", " + ", ".join(L[:-1]) + " and " + L[-1]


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
    # "On the same date": last year, the three big years, the lowest other year for this date, and the averages of the season script (Freegrass, 23 Dec 2026; 2007 is too long ago)
    years = [y for y in (date.year - 1, *BIG) if y in val]; also = min((v, y) for y, v in val.items() if y not in years)[1]
    old = dict(r["compare"])
    if all(abs((now - val[int(n)]) - k) <= 1.5 for n, k in old.items() if n.isdigit() and int(n) in val):
        x["compare"] = [(f"{y} (also low)" if y == also else str(y), now - val[y]) for y in sorted({*years, also}, reverse=True)] + [(n, k) for n, k in old.items() if not n.isdigit()]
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
    try:
        x["special"] = events(s, r)
    except Exception as e:
        print(f"[report_cards] special events left out: {e!r}")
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
    # and the decades before that (Freegrass, 1 January 2027: "It's the truth. Why not talk about it?"). Nine of the ten years are enough, because the winter of 1987 has a hole.
    # A decade that never had so little ice at that time of the year is left out
    if x.get("shift"):
        x["older"] = []
        for ten in (2000, 1990, 1980):
            for n in range(0, 121):
                dt = date + pd.Timedelta(days=n * (1 if x["shift"] > 0 else -1))
                v = [q for q in (at(y + dt.year - date.year, dt) for y in range(ten, ten + 10)) if q is not None and pd.notna(q)]
                if len(v) < 9:
                    break
                v = sum(v) / len(v)
                if (v <= now) if (lead[0] > now) else (v >= now):
                    if n > abs(x["shift"]):
                        x["older"].append((ten, n))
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
    # always say the lowest WHAT (Freegrass, 30 December 2026: "I know it's extent, and most will do, but not everyone"). The card leaves out the first sentence, so the second one has to say it too
    lead = f"The {'lowest' if r['rank'] == 1 else nth(r['rank']) + ' lowest'} sea ice {metric} of the {r['years']} years with a measurement on this date."
    if r["rank"] == 1 and "beaten" in x:
        lead += f" Until now the lowest sea ice {metric} for this date was that of {x['beaten'][0]}: {km(x['beaten'][1])} more than now."
    elif 1 < r["rank"] <= 5 and "lower" in x:
        lead += f" Only {listed([str(y) for y, _ in sorted(x['lower'])])} had a lower sea ice {metric} on this date" + (f", by {km(x['lower'][0][1])}." if r["rank"] == 2 else ".")
    if r["days_lowest"] and r["melting"]:
        lead += f" So far this year the {metric} was the lowest for the date on {r['days_lowest']} days."
    old = next((k for n, k in r["compare"] if n.startswith("1980s")), None)
    if old:
        lead += f" The {metric} now is {km(old)} {'less' if old < 0 else 'more'} than in the 1980s{near(old) if old < 0 else ''}."
    parts = [("Special on this day", x["special"])] if x.get("special") else []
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
    if x.get("where"):
        parts.append(("Where", x["where"]))
    verb, start, end = ("lost", "maximum in March", "summer") if r["melting"] else ("grown by", "minimum in September", "winter")
    t = f"Since the {start} the ice has {verb} {km(r['season'])}: " + (f"{km(r['season_diff'])} ({r['season_pct']:.0f}%) {r['season_word']} than usual by now." if r["season_pct"] >= 1 else "as much as usual by now.")
    if r["done"] < 100:
        t += f" That is {r['done']:.0f}% of what a whole {end} usually {'takes' if r['melting'] else 'adds'}."
    n = x.get("shift")
    if n and abs(n) >= 2:
        that = r["date"] + pd.Timedelta(days=n)
        t += f" In the 2010s the ice was on average this large on {day(that)}, so this season is {abs(n)} days {'ahead of' if n > 0 else 'behind'} those years{decades(x)}."
    parts.append(("This season", t))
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
    return "\n".join(out + ["", f"[url={SITE}charts.html#{tab}]The charts and tables on ASIF Charts[/url]", ""])


def summary(done):
    """A few lines about all sources together, to post on the forum. JAXA is the first line, so it is easy to take out (a member
    posts that one every day): nothing below it speaks about JAXA unless only JAXA has something special."""
    rows = [(k, *done[k]) for k in ("JAXA_Extent", "NSIDC_Extent", "OSI SAF_Extent", "NSIDC_Area", "OSI SAF_Area") if k in done]      # all extents together, then the areas (Freegrass, 28 December 2026)
    if not rows:
        return ""
    newest = max(r["date"] for _, r, _ in rows)
    # yesterday's number is no news of today: one short line instead (Freegrass, 26 December 2026: "Just say what I say, No data NSIDC")
    house = lambda k: k.split("_")[0]; new = [q for q in rows if q[1]["date"] == newest]; there, gone = {house(q[0]) for q in new}, set()
    out = [f"[b]Arctic sea ice, {day(newest, True)}[/b]", ""]; late = []      # who has no new day stands under the numbers, not between them (Freegrass, 29 December 2026: "NSIDC is squashed in there")
    for k, r, x in rows:
        if r["date"] != newest:
            what = k.replace("_", " ").replace("Extent", "extent").replace("Area", "area") if house(k) in there else house(k)      # only the area is late, or the whole institute
            if what not in gone:
                late.append(f"No data {what}"); gone.add(what)
            continue
        rank = "lowest" if r["rank"] == 1 else nth(r["rank"]) + " lowest"
        note = ", 5-day average" if r["trailing"] else ""
        out.append(f"{k.replace('_', ' ').replace('Extent', 'extent').replace('Area', 'area')}: [b]{r['value'] / 1000:.2f} million km²[/b] ({'+' if r['day'] >= 0 else '-'}{abs(r['day']):,.0f},000 in a day{note}), {rank} for the date")
    out += late
    rows = new
    others = [q for q in rows if not q[0].startswith("JAXA")] or rows
    first = others[0]
    special = next(((k, x["special"]) for k, r, x in others + rows if x.get("special")), None)
    if special:
        out += ["", f"Special on this day: {special[1]} ({special[0].replace('_', ' ').lower().replace('nsidc', 'NSIDC').replace('jaxa', 'JAXA').replace('osi saf', 'OSI SAF')})"]
    if first[2].get("where"):
        out += ["", first[2]["where"]]
    n = first[2].get("shift")
    if n and abs(n) >= 2:
        out += ["", f"The {'melting' if first[1]['melting'] else 'freezing'} season is {abs(n)} days {'ahead of' if n > 0 else 'behind'} the average of the 2010s{decades(x=first[2])}."]
    # the ice of the last two weeks with the wind, on the globe (Freegrass, 31 December 2026: "A link that says something like: watch the ice move")
    return "\n".join(out + ["", f"[url={SITE}earth.html#ice/-45,90,1.7/w2/air]Watch the ice move[/url]", f"[url={SITE}charts.html#season]All charts, tables and the full report[/url]", ""])


def lines(fig, text, size, width):
    """The text in lines that fit in so many pixels: measured, not counted in letters."""
    pen, prop, out = fig.canvas.get_renderer(), FontProperties(size=size, family=plt.rcParams["font.family"]), []
    text = re.sub(r"(?<=\d) (?=million|km²|days?\b)|(?<=million) (?=km²)", "\u00a0", text)
    for word in text.split(" "):
        if out and pen.get_text_width_height_descent(out[-1] + " " + word, prop, False)[0] <= width:
            out[-1] += " " + word
        else:
            out.append(word)
    return out


def paragraph(fig, text, x, y, width, size, color=INK, weight="normal"):
    lh = size * 1.5 * DPI / 72
    for row in lines(fig, text, size, width):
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
    txt = f"{'Lowest' if r['rank'] == 1 else nth(r['rank']).capitalize() + ' lowest'} {'area' if r['title'].upper().endswith('AREA') else 'extent'} of {r['years']} years for the date"
    fig.text((W - 50) / W, 1 - 120 / H, f" {txt} ", fontsize=13, color="white", va="top", ha="right", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.4", facecolor=RED if r["rank"] <= 3 else "#3f5e78", edgecolor="none"))
    # left: the text, as large as fits
    size, body = 12.5, [lead.split(". ", 1)[1]] if ". " in lead else []
    while True:
        lh = size * 1.5 * DPI / 72
        need = sum(len(lines(fig, t, size, 930)) * lh for t in body + [t for _, t in parts]) + len(parts) * (size + 1.5) * 1.6 * DPI / 72 + (len(parts) + len(body) - 1) * 20
        if need < H - top - 95 or size <= 8.5:
            break
        size -= .25
    gap = min(38, 20 + (H - top - 95 - need) / max(1, len(parts)))
    y = top + 38
    for t in body:
        y = paragraph(fig, t, 50, y, 930, size) + gap
    for h, t in parts:
        fig.text(50 / W, 1 - y / H, h, fontsize=size + 1.5, color=RED if h == "Special on this day" else INK, fontweight="bold", va="top")
        y = paragraph(fig, t, 50, y + (size + 1.5) * 1.6 * DPI / 72, 930, size) + gap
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
    # the same card as shapes instead of pixels, for the image viewer: its letters stay sharp however far you zoom in (Freegrass)
    with plt.rc_context({"svg.hashsalt": "asif", "svg.fonttype": "path"}):
        fig.savefig(str(out).removesuffix(".png") + ".svg", facecolor="white", metadata={"Date": None})
    plt.close(fig)


def main():
    now = dt.date.today()
    for folder in [Path("."), Path("melt")] if 2 <= now.month <= 9 or now.day == 1 else [Path(".")]:      # the melting season charts rest in winter
        done = {}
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
                try:
                    x["where"] = where(Path("regional"), r, "area" if key.endswith("Area") else "extent")
                except Exception as e:
                    print(f"[report_cards] {key}: seas left out: {e!r}")
                r["compare"] = x.get("compare") or r["compare"]
                done[key] = (r, x)
                name, metric, lead, parts = write(r, x)
                card(r, name, lead, parts, folder / f"{chart} 6.png")
                (folder / f"{key}_Report.txt").write_text(forum(r, name, lead, parts, tab), encoding="utf-8")
                print(f"[report_cards] {folder / (chart + ' 6.png')}; extra: {', '.join(k for k in x if x[k])}")
            except Exception as e:
                print(f"[report_cards] {src} failed, keeping the previous card: {e!r}")
        try:
            text = summary(done)
            if text:
                (folder / "Daily_Summary.txt").write_text(text, encoding="utf-8")
        except Exception as e:
            print(f"[report_cards] summary failed, keeping the previous one: {e!r}")


if __name__ == "__main__":
    main()
