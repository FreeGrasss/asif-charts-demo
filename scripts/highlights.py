#!/usr/bin/env python3
"""Finds the most striking numbers on the site and writes data/highlights.json.

Runs last in the workflow, after all chart scripts, from the charts folder.
Every highlight gets a score (0-100) for how exceptional it is: new extremes score
highest, then near-extremes, big daily moves and large anomalies. The front page
shows the top ones; highlights.html shows them all.

To add a new kind of highlight: write a function that returns a list of
dicts made with hl(...), and add it to FINDERS at the bottom.
"""
import datetime
import io
import json
import pathlib
import urllib.request

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHARTS = ROOT / "charts"
UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
NSIDC_DAILY = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/data/N_seaice_extent_daily_v4.0.csv"


def hl(score, category, headline, detail, link, date, image=None):
    return {"score": int(score), "category": category, "headline": headline, "detail": detail,
            "link": link, "date": date, "image": image}


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def words_date(iso):
    """2026-12-20 -> 20 December 2026, 2026-10 -> October 2026; anything else stays as it is."""
    for given, shown in (("%Y-%m-%d", "%-d %B %Y"), ("%Y-%m", "%B %Y")):
        try:
            return datetime.datetime.strptime(str(iso), given).strftime(shown)
        except ValueError:
            continue
    return iso


def rank_words(rank, kind):
    # "since measurements began" rather than "on record": on a data site "record" reads as "a data record"
    return f"the {kind}" if rank == 1 else f"the {ordinal(rank)} {kind}"


SINCE = " since measurements began"


def load_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except Exception:
        return None


# ---------- Arctic extent (NSIDC daily) ----------
def arctic_extent():
    with urllib.request.urlopen(urllib.request.Request(NSIDC_DAILY, headers=UA), timeout=90) as r:
        df = pd.read_csv(io.BytesIO(r.read()), skiprows=[1], skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]
    df["date"] = pd.to_datetime(dict(year=df.Year, month=df.Month, day=df.Day))
    s = df.set_index("date")["Extent"].astype(float)
    s = s[~s.index.duplicated()].asfreq("D").interpolate(limit=2)
    last = s.index[-1]
    out = []
    same = s[(s.index.month == last.month) & (s.index.day == last.day) & (s.index.year >= 1979)]
    rank = int((same < s.iloc[-1]).sum()) + 1
    date = f"{last:%Y-%m-%d}"
    if rank <= 5:
        out.append(hl(100 - (rank - 1) * 12, "Sea ice",
                      f"Arctic sea ice extent: {rank_words(rank, 'lowest')} for {last:%-d %B}{SINCE}",
                      f"{s.iloc[-1]:.2f} million km² on {last:%-d %B %Y} (NSIDC), out of {len(same)} years of satellite data.",
                      "charts.html", date, "charts/NSIDC%20Extent%202.png"))
    # daily change compared with the same calendar day in other years
    ch = s.diff()
    same_ch = ch[(ch.index.month == last.month) & (ch.index.day == last.day) & (ch.index.year >= 1979)].dropna()
    today = ch.iloc[-1]
    grow = last.month >= 9 or last.month <= 2
    if grow:
        r = int((same_ch < today).sum()) + 1  # smallest gain = most striking in the freezing season
        if r <= 3:
            out.append(hl(85 - (r - 1) * 10, "Sea ice",
                          f"{'The smallest' if r == 1 else 'One of the smallest'} daily gain in Arctic sea ice for {last:%-d %B} since measurements began",
                          f"{round(today * 1000) * 1000:+,} km² in one day ({ordinal(r)} smallest of {len(same_ch)} years).",
                          "charts.html", date))
    else:
        r = int((same_ch < today).sum()) + 1  # most negative = biggest loss
        if r <= 3:
            out.append(hl(85 - (r - 1) * 10, "Sea ice",
                          f"{'The biggest' if r == 1 else 'One of the biggest'} one-day ice loss for {last:%-d %B} since measurements began",
                          f"{round(today * 1000) * 1000:+,} km² in one day ({ordinal(r)} largest loss of {len(same_ch)} years).",
                          "charts.html", date))
    # biggest single-day move in the last week, in absolute terms
    wk = ch.iloc[-7:]
    big = wk.abs().idxmax()
    if abs(ch[big]) >= 0.15:
        out.append(hl(60, "Sea ice", f"Big {'drop' if ch[big] < 0 else 'jump'} in Arctic sea ice on {big:%-d %B}",
                      f"The extent {'fell' if ch[big] < 0 else 'grew'} by {abs(round(ch[big] * 1000) * 1000):,} km² in a single day (NSIDC).", "charts.html", f"{big:%Y-%m-%d}", "charts/NSIDC%20Extent%201.png"))
    return out


# ---------- Regional seas ----------
def regional():
    status = load_json(CHARTS / "regional" / "regional_status.json") or []
    out = []
    for r in status:
        e = dict(r.get("extent") or {})
        try:
            e["date"] = datetime.datetime.strptime(f"{e['date']} {e['year']}", "%d %b %Y").strftime("%-d %B")      # 22 December, as in the other highlights
        except (KeyError, ValueError):
            pass
        if e.get("rank") and e["rank"] <= 2 and e["value"] > 0.005:
            out.append(hl(80 - (e["rank"] - 1) * 15, "Regional",
                          f"{r['name']}: {rank_words(e['rank'], 'lowest')} sea ice extent for {e['date']}{SINCE}",
                          f"{e['value']:.3f} million km² on {e['date']} {e['year']}, out of {e['years']} years (NSIDC regional data).",
                          f"regional.html#{r['id']}", f"{e['year']}", f"charts/regional/{r['id'].replace(' ', '%20')}%20Extent.png"))
    out.sort(key=lambda x: -x["score"])
    return out[:4]


# ---------- Arctic temperature (ERA5) ----------
def temperature():
    st = load_json(CHARTS / "ERA5_Arctic_status.json")
    if not st or st.get("anomaly") is None:
        return []
    a, r = st["anomaly"], st["rank_warm"]
    d = datetime.date.fromisoformat(st["date"])
    if r <= 3 or abs(a) >= 4:
        score = 90 if r == 1 else 75 if r <= 3 else 60
        warm = a > 0
        return [hl(score, "Temperature",
                   f"Arctic air {abs(a):.1f} °C {'warmer' if warm else 'colder'} than normal"
                   + (f": {rank_words(r, 'warmest')} for {d:%-d %B}{SINCE}" if r <= 3 else ""),
                   f"The average 2 m temperature over the whole Arctic (66.5-90°N) was {st['value']:.1f} °C on {d:%-d %B %Y}, "
                   f"{a:+.1f} °C compared with 1991-2020 (ERA5).", "temperature.html", st["date"], "charts/ERA5%20Arctic%201.png")]
    return []


# ---------- Greenland ----------
def greenland():
    st = load_json(CHARTS / "greenland" / "greenland_status.json")
    if not st or "acc_rank_high" not in st:
        return []
    r = st["acc_rank_high"]
    out = []
    if r == 1 or r == st.get("acc_seasons"):
        high = r == 1
        out.append(hl(65, "Greenland",
                      f"Greenland's surface mass balance is the {'highest' if high else 'lowest'} for this date in the Polar Portal data",
                      f"{st['acc']:.0f} Gt gained since 1 September (season {st['season']}), compared with {st['acc_seasons'] - 1} earlier seasons (DMI).",
                      "glaciers.html#greenland", st["date"], "charts/greenland/Greenland%20SMB%20accumulated.png"))
    return out


# ---------- Ocean, snow and AO ----------
def other():
    st = load_json(CHARTS / "other" / "status.json") or {}
    out = []
    s = st.get("sst_world") or {}
    if isinstance(s, dict) and s.get("rank_warm") and s["rank_warm"] <= 2:
        out.append(hl(85 if s["rank_warm"] == 1 else 70, "Ocean",
                      f"World ocean surface: {rank_words(s['rank_warm'], 'warmest')} for this date{SINCE}",
                      f"{s['value']:.2f} °C (60°S-60°N) on {words_date(s['date'])}, {s['anomaly']:+.2f} °C compared with 1991-2020 (NOAA OISST).",
                      "world.html", s["date"], "charts/other/SST%20World.png"))
    sn = st.get("snow") or {}
    if isinstance(sn, dict) and sn.get("month_rank_low") and (sn["month_rank_low"] <= 5 or sn["month_rank_low"] > sn["month_years"] - 3):
        low = sn["month_rank_low"] <= 5
        rr = sn["month_rank_low"] if low else sn["month_years"] - sn["month_rank_low"] + 1
        out.append(hl(70 - (rr - 1) * 5, "Snow",
                      f"Northern Hemisphere snow cover: {rank_words(rr, 'lowest' if low else 'highest')} for {sn['snow_month']}{SINCE}",
                      f"{sn['month_value']:.1f} million km², against an average of {sn['month_avg']:.1f} (Rutgers Global Snow Lab).",
                      "temperature.html#snow", sn["snow_month"], "charts/other/Snow%20cover%202.png"))
    ao = st.get("ao") or {}
    if isinstance(ao, dict) and ao.get("value") is not None and abs(ao["value"]) >= 3:
        out.append(hl(55, "Weather", f"Strongly {'positive' if ao['value'] > 0 else 'negative'} Arctic Oscillation",
                      f"The AO index reached {ao['value']:+.1f} on {words_date(ao['date'])} (NOAA CPC).", "weather.html#ao", ao["date"]))
    return out


# ---------- Antarctic and global sea ice ----------
def south_and_global():
    out = []
    a = load_json(CHARTS / "antarctic" / "antarctic_status.json") or {}
    if a.get("rank_low") and a["rank_low"] <= 3:
        out.append(hl(88 if a["rank_low"] == 1 else 68, "Sea ice",
                      f"Antarctic sea ice extent: {rank_words(a['rank_low'], 'lowest')} for this date{SINCE}",
                      f"{a['value']:.2f} million km² on {words_date(a['date'])}, {abs(a.get('anomaly', 0)):.2f} million km² {'less' if a.get('anomaly', 0) < 0 else 'more'} than the average of 1991-2020 (NSIDC).",
                      "antarctica.html", a["date"], "charts/antarctic/Antarctic%20extent.png"))
    g = load_json(CHARTS / "global" / "global_status.json") or {}
    if g.get("rank_low") and g["rank_low"] <= 3:
        out.append(hl(92 if g["rank_low"] == 1 else 70, "Sea ice",
                      f"Global sea ice extent: {rank_words(g['rank_low'], 'lowest')} for this date{SINCE}",
                      f"Arctic and Antarctic together: {g['value']:.2f} million km² on {words_date(g['date'])}, out of {g['years']} years (NSIDC)."
                      + (f" That is {abs(g['anomaly']):.2f} million km² {'less' if g['anomaly'] < 0 else 'more'} than the average of 1991-2020." if g.get("anomaly") is not None else ""),
                      "antarctica.html#global", g["date"], "charts/global/Global%20extent.png"))
    return out


# ---------- El Niño and the North Atlantic ----------
def ocean_enso():
    st = load_json(CHARTS / "climate" / "ocean_enso_status.json") or {}
    out = []
    e, ev, na = st.get("enso") or {}, st.get("enso_event") or {}, st.get("north_atlantic") or {}
    v = e.get("roni", e.get("oni"))                             # the relative index is NOAA's official one since February 2026
    if v is not None and abs(v) >= 1.5:
        water, rel = ev.get("same_months_oni") or {}, ev.get("same_months") or {}
        first = water.get("place") == 1 and v > 0
        out.append(hl(90 if first else 75, "Ocean",
                      f"{e['phase'][0].upper() + e['phase'][1:]}" + (": the middle of the Pacific was never this warm at this time of year" if first else ""),
                      f"{e['nino34']:+.1f} °C above normal in the week of {words_date(e['nino34_week'])}. Mean of three months around {words_date(e['oni_season'])}: {e['oni']:+.2f} °C, "
                      f"place {water.get('place', '?')} of {water.get('years', '?')} years. Against the rest of the tropics (NOAA's official relative index): {v:+.2f} °C, place {rel.get('place', '?')} (NOAA CPC).",
                      "enso.html", e["nino34_week"], "charts/climate/ENSO%20events.png"))
    if na.get("rank_warm") == 1 and (datetime.date.today() - datetime.date.fromisoformat(na["date"])).days <= 7:      # a source that stands still is no news of today
        out.append(hl(80, "Ocean", f"North Atlantic: the warmest sea surface for this date{SINCE}",
                      f"{na['sst']:.2f} °C on {words_date(na['date'])}, {na['anomaly']:+.2f} °C compared with 1991-2020, out of {na['years']} years (NOAA OISST).",
                      "world.html", na["date"], "charts/climate/North%20Atlantic%20SST.png"))
    return out


# ---------- Climate ----------
def climate():
    st = load_json(CHARTS / "climate" / "climate_status.json") or {}
    out = []
    g = st.get("global_temp") or {}
    if g.get("rank_warm") and g["rank_warm"] <= 2 and g.get("anomaly") is not None:
        out.append(hl(80 if g["rank_warm"] == 1 else 65, "Climate",
                      f"Global air temperature: {rank_words(g['rank_warm'], 'warmest')} for this date{SINCE}",
                      f"{g['value']:.2f} °C on {words_date(g['date'])}, {g['anomaly']:+.2f} °C compared with 1991-2020 (ERA5).",
                      "world.html", g["date"], "charts/climate/Global%20temp.png"))
    c = st.get("co2") or {}
    if c.get("daily"):
        out.append(hl(45, "Climate", f"CO₂ at Mauna Loa: {c['daily']:.1f} ppm",
                      f"Measured on {words_date(c['date'])}. In {c['growth_year']} CO₂ rose {c['growth']:.2f} ppm"
                      + (f", {rank_words(c['growth_rank'], 'largest')} yearly rise{SINCE}." if c['growth_rank'] <= 5 else "."),
                      "climate.html", c["date"], "charts/climate/CO2%201.png"))
    return out


# ---------- Tara ----------
def tara():
    st = load_json(CHARTS / "tara" / "tara_status.json") or []
    if not st:
        return []
    b = max(st, key=lambda x: x["lat"])
    km = (90 - b["lat"]) * 111
    return [hl(35, "Tara", f"Tara Polar Station is {km:.0f} km from the North Pole",
               f"Buoy {b['buoy']} at {b['lat']:.2f}°N, {b['lon']:.2f}°E, last report {b['time']} UTC.", "tara.html", b["time"][:10],
               "charts/tara/Tara%20drift.png")]


# ---------- News ----------
NEWS_MUST = ("ice", "arctic", "antarctic", "greenland", "glacier", "permafrost", "climate", "warming", "heat",
             "drought", "flood", "wildfire", "emission", "carbon", "sea level", "storm", "record", "temperature", "el niño", "la niña")
NEWS_NEVER = ("basketball", "football", "soccer", "hockey", "baseball", "volleyball", "varsity", "playoff", "wolfpack",
              "game", "season opener", "tickets", "obituary", "real estate", "recipe", "watching")


def news():
    """Only big stories about ice or climate: covered by at least 3 outlets, and clearly on topic."""
    d = load_json(ROOT / "data" / "reading.json") or {}
    top = [st for st in (d.get("top") or []) if st.get("topic") in ("news", "climate")]
    out = []
    for st in top:
        t = st["title"].lower()
        if any(w in t for w in NEWS_NEVER) or not any(w in t for w in NEWS_MUST):
            continue
        if len(out) >= 2:
            break
        i = len(out)
        if st.get("outlets", 1) >= 3:
            out.append(hl(70 - i * 10, "News", st["title"], f"Covered by {st['outlets']} news outlets, including {st['source']}.",
                          st["url"], st.get("date", "")))
    return out


def sources():
    st = load_json(ROOT / "data" / "sources.json") or {}
    return [hl(75, "Sources", f"{s['name']} is updating again",
               f"After a pause, new data has been coming in since {words_date(s['resumed'])}. Its images are back on the site.", "links.html", s["resumed"])
            for s in st.values() if s.get("resumed")]


FINDERS = [sources, climate, ocean_enso, south_and_global, arctic_extent, regional, temperature, greenland, other, tara, news]


def main():
    found = []
    for f in FINDERS:
        try:
            got = f()
            found += got
            print(f"[highlights] {f.__name__}: {len(got)}")
        except Exception as e:
            print(f"[highlights] {f.__name__} failed: {e}")
    found.sort(key=lambda x: -x["score"])
    out = {"updated": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "items": found}
    (ROOT / "data" / "highlights.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for h in found[:6]:
        print(f"  {h['score']:3d} {h['headline']}")


if __name__ == "__main__":
    main()
