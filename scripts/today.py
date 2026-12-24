"""The ice today according to every institute, for the front page (Freegrass, 24 December 2026): charts/today.json. Run from inside charts/, after
report_cards.py and more_ice.py. Per source the newest day of the extent, what changed in a day and a week, the place for the date and the distance to its
own average of the 2010s; that distance day by day since four months ago (mean of five days), because that can be compared and the extents themselves can't;
and a few fixed sentences. Nothing is downloaded here."""
import datetime as dt
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

SOURCES = [("JAXA", "JAXA_Extent.csv", "charts.html#jaxa-extent", "Japan"), ("NSIDC", "NSIDC_Extent.csv", "charts.html#nsidc-extent", "United States"), ("OSI SAF", "OSI_SAF_Extent.csv", "charts.html#osisaf-extent", "Europe"),
           ("Bremen", "more/bremen_extent.csv", "charts.html#bremen", "University of Bremen, Germany"), ("MASIE", "more/masie.csv", "charts.html#masie", "US National Ice Center, drawn by people")]
WORD = ["no", "one", "two", "three", "four", "five", "six"]
nth = lambda n: "lowest" if n == 1 else {2: "second", 3: "third", 4: "fourth", 5: "fifth"}.get(n, f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}") + " lowest"
listed = lambda x: x[0] if len(x) == 1 else ", ".join(x[:-1]) + " and " + x[-1]


def one(name, file, link, who):
    d = pd.read_csv(file); s = pd.Series(d.iloc[:, 1].values / 1e6, index=pd.to_datetime(d.iloc[:, 0])).sort_index(); s = s[(s > 0) & ~s.index.duplicated()]
    last = s.index[-1]; full = s.resample("D").mean().interpolate(limit=3, limit_area="inside")          # the first years have a day out of two
    def on(y, day=last):
        try: v = full.get(pd.Timestamp(y, day.month, day.day))
        except ValueError: v = full.get(pd.Timestamp(y, 2, 28))
        return None if v is None or np.isnan(v) else float(v)
    now = float(s.iloc[-1]); years = {y: on(y) for y in range(full.index[0].year, last.year)}; years = {y: v for y, v in years.items() if v}; tens = {}
    def normal(day):
        k = (day.month, day.day)
        if k not in tens: tens[k] = np.mean([v for v in (on(y, day) for y in range(2010, 2020)) if v])
        return tens[k]
    five = full.rolling(5, min_periods=3).mean(); fives = {}
    def usual(day):
        k = (day.month, day.day)
        if k not in fives: fives[k] = np.nanmean([five.get(pd.Timestamp(y, day.month, min(day.day, 28) if day.month == 2 else day.day), np.nan) for y in range(2010, 2020)])
        return fives[k]
    days = pd.date_range(last - pd.Timedelta(days=120), last); back = lambda n: full.get(last - pd.Timedelta(days=n)); step = lambda n: None if back(n) is None or np.isnan(back(n)) else round((now - float(back(n))) * 1000)
    low = min(years, key=years.get)
    return {"name": name, "who": who, "link": link, "date": f"{last:%Y-%m-%d}", "value": round(now, 2), "day": step(1), "week": step(7), "place": 1 + sum(v < now for v in years.values()), "years": len(years) + 1, "since": min(years),
            "tens": round((now - normal(last)) * 1000), "low": [low, round(years[low], 2)], "same": {str(y): round(years[y], 2) for y in (last.year - 1, 2020, 2016, 2012) if y in years},
            "line": [f"{days[0]:%Y-%m-%d}", [None if np.isnan(five.get(q, np.nan)) else round((five[q] - usual(q)) * 1000) for q in days]]}


def words(all_):
    n = len(all_); at = [r["place"] for r in all_]; low = [r["name"] for r in all_ if r["place"] == 1]; t = [r["tens"] for r in all_]; km = lambda k: f"{abs(k) / 1000:.2f}"
    if len(low) == n: a = f"All {WORD[n]} institutes have the lowest extent for the date."
    elif low: a = f"{listed(low)} {'have' if len(low) > 1 else 'has'} the lowest extent for the date, {listed([r['name'] + ' the ' + nth(r['place']) for r in all_ if r['place'] > 1])}."
    elif max(at) <= 10: a = f"The extent is the {nth(min(at))} to {nth(max(at))} for the date, depending on the institute." if min(at) != max(at) else f"All {WORD[n]} institutes have the {nth(at[0])} extent for the date."
    else: a = "The extent is not among the ten lowest for the date at every institute."
    if max(t) < 0: b = f"All {WORD[n]} are below their own average of the 2010s, by {km(max(t))} to {km(min(t))} million km²."
    elif min(t) > 0: b = f"All {WORD[n]} are above their own average of the 2010s, by {km(min(t))} to {km(max(t))} million km²."
    else: b = f"{WORD[sum(v < 0 for v in t)].capitalize()} of the {WORD[n]} are below their own average of the 2010s."
    return a, b


def main():
    rows = []
    for q in SOURCES:
        try: rows.append(one(*q))
        except Exception as e: print(f"[today] {q[0]} left out: {e!r}")
    new = max(r["date"] for r in rows); rows = [r for r in rows if (pd.Timestamp(new) - pd.Timestamp(r["date"])).days <= 5]          # a source that stands still is no news of today
    folder = Path("melt") if 3 <= dt.date.today().month <= 9 and Path("melt/Daily_Summary.txt").exists() else Path("."); say = []
    try:
        for p in (folder / "Daily_Summary.txt").read_text(encoding="utf-8").split("\n\n"):
            if not re.search(r"\[b\]|\[url", p): say.append(p.strip())
    except OSError: pass
    a, b = words(rows); Path("today.json").write_text(json.dumps({"sources": rows, "lead": a, "more": b, "say": say, "report": str(folder / "Daily_Summary.txt")}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); print("[today]", a, b)
    for r in rows: print("[today]", {k: v for k, v in r.items() if k not in ("line", "link", "who")})


if __name__ == "__main__":
    main()
