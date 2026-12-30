#!/usr/bin/env python3
"""The Arctic forecast as a story (Freegrass, 30 December 2026: "turn the arctic weather forecast into a daily story, with a button; watch the forecast", "a short forecast, and a long one").
  python arctic.py            reads the maps in site/ (weather, sea, ice/m) and writes site/arctic.json: the sentences of the short and the long story, each with its map, its hours, its place and its source
  python arctic.py show       prints them too
Every number is worked out here from the same maps that the globe shows. The sentences are fixed, no AI at run time. The page (forecast() in test/story.js) only turns the units: {T:-12} a temperature, {km:40} a length, {v:90} a speed in km/h, {cm:5} snow, {m:} nothing else.
Rules: say what has been and what is expected; the leads after the last map are the last ones that were measured, carried on, and the story says so; a sentence is only told when its number is worth it (the limits stand beside every part)."""
import datetime as dt, json, math, sys, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
B = Path("site"); H = dt.timedelta(hours=1); now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
R = math.radians
UT = lambda s: dt.datetime.strptime(s[:13], "%Y-%m-%dT%H")
# where things are: name after "near"/"over", with the word that belongs to it
PLACES = [("near the North Pole", 90, 0), ("north of Svalbard", 83.3, 20), ("north of Greenland", 85.3, -40), ("north of Franz Josef Land", 84.5, 58), ("north of the Laptev Sea", 81.5, 128), ("north of the East Siberian Sea", 79.5, 168), ("north of the Beaufort Sea", 79.5, -142), ("in Fram Strait", 79.3, -2), ("near Svalbard", 78, 17),
          ("over the Greenland Sea", 74.5, -8), ("over the Norwegian Sea", 68, 3), ("over the Barents Sea", 73.7, 38), ("near Novaya Zemlya", 74, 56), ("near Franz Josef Land", 80.7, 55), ("over the Kara Sea", 76.3, 74), ("near Severnaya Zemlya", 79.3, 97), ("over the Laptev Sea", 76, 125), ("near the New Siberian Islands", 75, 143),
          ("over the East Siberian Sea", 73, 162), ("near Wrangel Island", 71.2, -179.5), ("over the Chukchi Sea", 70, -168), ("near the Bering Strait", 66, -169), ("over the Bering Sea", 59, -178), ("over the Beaufort Sea", 72.5, -140), ("near Banks Island", 73, -122), ("in the Canadian Archipelago", 75, -100), ("near Ellesmere Island", 80.5, -78),
          ("in the Lincoln Sea", 83.3, -56), ("over Baffin Bay", 73, -67), ("over Davis Strait", 66, -57), ("over the Labrador Sea", 58, -52), ("over Hudson Bay", 59, -86), ("in Foxe Basin", 67, -78), ("in Denmark Strait", 67, -26), ("near Iceland", 64.5, -18), ("near the southern tip of Greenland", 60, -43), ("on the south-east coast of Greenland", 65, -38),
          ("on the north-east coast of Greenland", 78, -20), ("over the Greenland ice sheet", 73, -40), ("in the west of Greenland", 68, -50), ("on the coast of northern Norway", 69.8, 20), ("over the Gulf of Alaska", 56, -146), ("in the interior of Alaska", 65, -152), ("in Yukon", 64, -137), ("over the Sea of Okhotsk", 55, 150), ("in the north-west of Canada", 65, -118),
          ("over Scandinavia", 65, 17), ("on the Kola Peninsula", 67.5, 35), ("in the north of Russia", 65, 48), ("in the west of Siberia", 65, 74), ("in the middle of Siberia", 66, 98), ("on the Taimyr Peninsula", 74, 100), ("in Yakutia", 66, 130), ("in the east of Siberia", 67, 153), ("in Chukotka", 67, 175)]
# pieces of the sea for the ice: name, middle, box (south, north, west, east; east may go past 180)
SEAS = {"the Beaufort Sea": (73, -140, 70, 77, -155, -125), "the Chukchi Sea": (71, -170, 68, 75, -180, -157), "the East Siberian Sea": (73.5, 163, 70.5, 77, 148, 180), "the Laptev Sea": (76, 126, 73, 80, 108, 143), "the Kara Sea": (76, 74, 71.5, 80, 60, 98), "the north of the Barents Sea": (79.5, 42, 76.5, 82, 25, 62),
        "the ocean north of Svalbard": (83, 20, 81, 85.5, 0, 45), "the ocean north of Greenland": (85, -38, 83.8, 87.5, -65, -10), "Fram Strait": (79.3, -6, 77.5, 81.5, -15, 3), "the ice east of Greenland": (74, -17, 70.5, 77.5, -23, -9), "Baffin Bay": (73, -66, 68, 77, -75, -57), "the middle of the Arctic Ocean": (88, 180, 85.5, 90, -180, 180), "the ocean north of Alaska": (79, -150, 77, 83, -172, -130)}
# what the ice can go towards
GOALS = [("Greenland", 80, -40), ("Svalbard", 78.5, 17), ("Franz Josef Land", 80.7, 55), ("Novaya Zemlya", 74.5, 58), ("Siberia", 73, 100), ("Siberia", 72, 130), ("Siberia", 70.5, 155), ("the Bering Strait", 66, -169), ("Alaska", 70.5, -152), ("Canada", 74, -124), ("Canada", 79, -98), ("Baffin Island", 70, -68), ("the North Pole", 90, 0), ("the Labrador Sea", 58, -55), ("the Atlantic", 66, -10)]
# coasts where the ice can be pushed away from the land: name, a place in the ice before it, the way out to sea (degrees from north, clockwise)
COASTS = [("the north-east of Greenland", 80.3, -12, 90), ("the Laptev coast", 74.5, 124, 0), ("the New Siberian Islands", 77, 142, 0), ("the coast of Alaska", 71.3, -155, 340), ("the coast of Alaska at Point Hope", 68.8, -167.5, 270), ("Banks Island", 73, -127, 270), ("Franz Josef Land", 82.2, 55, 0), ("Novaya Zemlya, on the Kara side", 75.3, 65, 110), ("Severnaya Zemlya", 79.5, 108, 90), ("the north of Svalbard", 81.2, 18, 0), ("the coast of the East Siberian Sea", 71.2, 160, 0), ("Wrangel Island", 72.2, -179, 0)]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def far(a, b):
    """kilometres between two places (latitude, longitude)"""
    p, q = R(a[0]), R(b[0]); return 6371 * math.acos(max(-1, min(1, math.sin(p) * math.sin(q) + math.cos(p) * math.cos(q) * math.cos(R(a[1] - b[1])))))
def way(a, b):
    """the direction from a to b, degrees from north"""
    p, q, d = R(a[0]), R(b[0]), R(b[1] - a[1]); return math.degrees(math.atan2(math.sin(d) * math.cos(q), math.cos(p) * math.sin(q) - math.sin(p) * math.cos(q) * math.cos(d))) % 360
turn = lambda a, b: abs((a - b + 180) % 360 - 180)
place = lambda la, lo: min(PLACES, key=lambda n: far((la, lo), n[1:]))[0]
def goal(a, deg):
    q = sorted((turn(way(a, g[1:]), deg), g[0]) for g in GOALS if far(a, g[1:]) > 250); return q[0][1] if q[0][0] < 35 else None
def when(t):
    """a time as people say it, in UTC"""
    h = t.hour; part = "night" if h < 5 else "morning" if h < 11 else "afternoon" if h < 17 else "evening"; d = t - 6 * H if h < 5 else t; return f"{DAYS[d.weekday()]} {part}"
day = lambda t: DAYS[t.weekday()]
join = lambda L: L[0] if len(L) == 1 else ", ".join(L[:-1]) + " and " + L[-1]


class Air:
    """NOAA's maps of the weather, as they lie on the globe: one degree, row 0 at 89.5 north, column 0 at 0.5 east"""
    def __init__(s):
        j = json.loads((B / "weather.json").read_text()); s.j, s.r = j, j["r"]; s.t = [UT(q[0]) for q in j["frames"]]; s.run = UT(j["run"]); rows = 45; s.la = 89.5 - np.arange(rows); s.lo = np.arange(360) + .5
        im = lambda n: np.asarray(Image.open(B / n).convert("RGB"))[:rows].astype(np.float32); F = [q[1] for q in j["frames"]]
        un = lambda a, k: s.r[k][0] + (a / 255) ** s.r[k][2] * (s.r[k][1] - s.r[k][0])
        m = [im(n + ".webp") for n in F]; s.T = np.stack([un(a[..., 0], "t") for a in m]); s.u = np.stack([un(a[..., 1], "u") for a in m]); s.v = np.stack([un(a[..., 2], "u") for a in m]); s.w = np.hypot(s.u, s.v) * 3.6
        s.p = np.stack([(lambda a: 850 + (a[..., 0] * 256 + a[..., 1]) / 256)(im(n + "p.webp")) for n in F]); s.rain = np.stack([un(im(n + "r.webp")[..., 0], "r") for n in F])      # mm an hour
        s.A = np.cos(np.radians(s.la))[:, None] * np.ones(360); s.LA, s.LO = np.meshgrid(s.la, s.lo, indexing="ij"); s.lows = [[(s.t[c[0]], c[2], (c[1] + 540) % 360 - 180, c[3]) for c in q["at"]] for q in j["hl"] if q["k"] == "L"]
    def near(s, la, lo, km):
        return 6371 * np.arccos(np.clip(np.sin(np.radians(la)) * np.sin(np.radians(s.LA)) + np.cos(np.radians(la)) * np.cos(np.radians(s.LA)) * np.cos(np.radians(s.LO - lo)), -1, 1)) < km
    def i(s, t): return int(np.argmin([abs((q - t).total_seconds()) for q in s.t]))


class Ice:
    """the ice of icemove.py: the last map, how far it went (stacks of steps) and where it will go"""
    def __init__(s):
        s.j = json.loads((B / "ice/ice.json").read_text())["move"]["n"]; f = s.j["frame"]; s.n, s.lim, s.cy = f["n"], f["lim"], f["cy"]; c = 2 * s.lim / s.n; a = np.arange(s.n); x, y = -s.lim + c * (a + .5), s.cy + s.lim - c * (a + .5); X, Y = np.meshgrid(x, y)
        from icemove import earth; s.LO, s.LA = earth("n", X, Y); s.X, s.Y = X, Y; s.last = dt.datetime.strptime(s.j["days"][-1], "%Y%m%d") + s.j["hour"] * H
        q = np.asarray(Image.open(B / f"ice/drift/mn{s.j['days'][-1]}.webp").convert("RGB")); s.ice = (q[..., 2] - 1.) / 254 > .6
        s.ahead = s.stack("n_ahead"); s.past = [(d, s.stack("n" + d)) for d in s.j["ways"][-2:]]
        # the way "north" on the flat map, in every place
        up = -(X + 1j * Y) / np.maximum(np.hypot(X, Y), 1); s.north = up
    def stack(s, name):
        a = np.asarray(Image.open(B / f"ice/m/way/{name}.webp").convert("RGB")).astype(int); k = a.shape[0] // s.n; r, u = (a[..., 0] << 4 | a[..., 2] >> 4) / 4 - 512, (a[..., 1] << 4 | a[..., 2] & 15) / 4 - 512; return (r + 1j * u).reshape(k, s.n, s.n)
    def go(s, F, mask):
        """the mean way in a mask: kilometres and degrees from north"""
        z = (F / s.north)[mask & s.ice]; z = z[np.isfinite(z)]
        if len(z) < 6: return None
        # direction and length: the mean of the vectors, turned back to north in the middle of the piece
        m = z.mean(); return abs(m), -math.degrees(math.atan2(m.imag, m.real)) % 360
    def box(s, b):
        la0, la1, w, e = b; lo = (s.LO - w) % 360; return (s.LA > la0) & (s.LA < la1) & (lo <= e - w)
    def spot(s, la, lo, km):
        return 6371 * np.arccos(np.clip(np.sin(np.radians(la)) * np.sin(np.radians(s.LA)) + np.cos(np.radians(la)) * np.cos(np.radians(s.LA)) * np.cos(np.radians(s.LO - lo)), -1, 1)) < km


def extent():
    """the number of the day, with its place in the row (the same file as the page "Lows & highs")"""
    try:
        f = B / "records.json"; j = json.loads(f.read_text() if f.exists() else urllib.request.urlopen(urllib.request.Request("https://asif-charts.github.io/charts/records/records.json", headers={"User-Agent": "ASIF Charts"}), timeout=60).read())
        L = [q for r in j["regions"] if r["key"] == "arctic" for q in r["series"] if q["key"].endswith("extent")]; L.sort(key=lambda q: q["last_date"], reverse=True); q = next((x for x in L if x["key"].startswith("JAXA") and x["last_date"] == L[0]["last_date"]), L[0]); d = dt.date.fromisoformat(q["last_date"])
        if (now.date() - d).days > 3: return None
        r, n = q["last_rank"], q["years"] + 1; nth = lambda v: str(v) + ("th" if 10 < v % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(v % 10, "th")); return f"On {d.day} {d:%B} there was {q['last_value']:.2f} million km² of ice, {'the least' if r == 1 else f'the {nth(r)} lowest' if r <= n / 2 else f'number {r} from below, of {n} years,'} for that date since {q['first_year']}.", q["key"].replace(" extent", "")
    except Exception as e: print("::warning::no extent", repr(e)[:150]); return None


def tell():
    air, ice = Air(), Ice(); t0, tz = now - 48 * H, min(air.t[-1], now + 120 * H); GFS = f"NOAA GFS, run of {air.run.day} {air.run:%B}, {air.run:%H} UTC"; AWI = "Ice: AWI (AMSR2)"; OURS = f"{AWI} · Motion: our own measurement"; EST = f"{AWI} · Forecast of the ice: ours, from the wind of NOAA GFS"
    out, facts = [], {}
    def say(ch, x, k, a, b, cam, src, short=None, on=None, fly=3, long=None):
        """one sentence. short: True (also in the short story) or the words for the short one"""
        s = {"c": ch, "x": x, "k": k, "h": [a.strftime("%Y-%m-%dT%H:%MZ"), b.strftime("%Y-%m-%dT%H:%MZ")], "cam": [round(q, 1) for q in cam], "src": src, "fly": fly}
        if on: s["on"] = on
        if long: s["long"] = long
        if short: s["short"] = short if isinstance(short, str) else 1
        out.append(s)
    HL = {"hl": 1}; TOP = [-45, 90, 1.35]; back, ahead_, seas, cold, end = "The last two days", "The storms", "The ice moves", "Cold and mild", "In five days"
    lon = lambda v: (v + 540) % 360 - 180
    # ------------------------------------------------ the last two days
    say(back, "This is the Arctic. First we look two days back, and then five days ahead.", "ice", t0, now, TOP, f"{AWI} · Wind: {GFS}", "The Arctic: two days back, and five days ahead.", HL, 2.5)
    e = extent()
    if e: say(back, e[0], "ice", now - 6 * H, now, [-45, 88, 1.7], e[1], True)
    past = [(c, q) for q in air.lows for c in q if t0 <= c[0] <= now and c[1] > 62 and far((c[1], c[2]), (90, 0)) < 3000]
    old = min(past, key=lambda z: z[0][3], default=None); used = []
    storm = lambda c: float(air.w[max(0, air.i(c[0]) - 1):air.i(c[0]) + 2][:, air.near(c[1], c[2], 900)].max())
    force = lambda v: "a hurricane" if v > 117 else "a heavy storm" if v > 88 else "a storm" if v > 74 else "a gale" if v > 61 else "strong wind"
    if old and old[0][3] < 990:
        c, q = old; used.append(q); v = storm(c); last = [z for z in q if z[0] <= now][-1]; p0 = place(c[1], c[2]); p1 = place(last[1], last[2]); live = (now - last[0]) < 7 * H
        x = f"There was {'a deep low' if c[3] < 970 else 'a low'} of {c[3]} hPa {p0} on {when(c[0])}, with wind up to {{v:{round(v / 5) * 5}}}."
        say(back, x, "wind", max(t0, c[0] - 18 * H), min(now, c[0] + 18 * H), [lon(c[2]), min(c[1], 84), 2.6], GFS, None, HL)
        if live and p1 != p0: say(back, f"By now it is {p1}, and it {'has filled up to' if last[3] > c[3] + 3 else 'stands at'} {last[3]} hPa.", "press", c[0], now, [lon(last[2]), min(last[1], 84), 2.2], GFS, None, HL)
    # how the ice moved: the piece of sea where it went furthest
    F = sum(z[1][-1] for z in ice.past); days2 = f"{len(ice.past)} days" if len(ice.past) > 1 else "one day"; went = {n: ice.go(F, ice.box(b[2:])) for n, b in SEAS.items()}; went = {n: g for n, g in went.items() if g}; t1 = ice.last - 24 * len(ice.past) * H; facts["went"] = {n: [round(q) for q in g] for n, g in went.items()}
    big = max(went, key=lambda n: went[n][0]); g = went[big]; m = SEAS[big]; to = goal(m[:2], g[1])
    if g[0] > 12: say(back, f"The wind pushes the ice along. It went furthest in {big}: {{km:{round(g[0])}}} in {days2}{f', towards {to}' if to else ''}.".replace("in the north of", "in the north of"), "ice", t1, ice.last, [m[1], m[0], 4.2], OURS, None, None, 4, 9)
    say(back, "The blue lines in the ice are leads, where it has opened. A satellite measures them every day, through clouds and in the dark. Come closer, and you see them travel with the ice.", "ice", t1, ice.last, [m[1], m[0], 9], OURS, None, None, 4, 11)
    # ------------------------------------------------ the storms to come
    nxt = []
    for q in air.lows:
        z = [c for c in q if now < c[0] <= tz and c[1] > 60 and far((c[1], c[2]), (90, 0)) < 3100]
        if z: c = min(z, key=lambda c: c[3]); nxt.append((c, q))
    nxt = sorted([n for n in nxt if n[0][3] < 985], key=lambda n: n[0][3])[:3]; best = nxt[0] if nxt else None; nxt.sort(key=lambda n: n[0][0]); told = []
    for n, (c, q) in enumerate(nxt):
        v = storm(c); first = next(z for z in q if z[0] > now - 6 * H); p0, p1 = place(first[1], first[2]), place(c[1], c[2]); d = far(first[1:3], c[1:3]); here = air.near(c[1], c[2], 900); told.append(p1); again = any(q is u for u in used)
        head = ("That same low goes on" if again else "The next one comes" if n else "Now the days ahead. A low comes") if d > 400 and p0 != p1 else None
        x = f"{head} from {p0.split(' ', 1)[1] if p0.startswith(('over the', 'near the', 'near ', 'over ')) else p0}. On {when(c[0])} it is expected {p1}, with {c[3]} hPa and wind up to {{v:{round(v / 5) * 5}}}." if head and p0.startswith(("over", "near")) else f"{'Now the days ahead. ' if not n else ''}On {when(c[0])} a low of {c[3]} hPa is expected {p1}, with wind up to {{v:{round(v / 5) * 5}}}."
        if v > 88: x += f" That is {force(v)}."
        say(ahead_, x, "wind", max(now, c[0] - 30 * H), min(tz, c[0] + 6 * H), [lon(c[2]), min(c[1], 82), 2.1], GFS, f"On {when(c[0])} a low of {c[3]} hPa is expected {p1}, with wind up to {{v:{round(v / 5) * 5}}}." if c is best[0] else None, HL, 3.5, 9)
        # what it does to the ice: the way of the ice within 900 km, from a day before to a day after
        i, j = (max(0, min(len(ice.ahead) - 1, int(((c[0] + s * 24 * H) - ice.last).total_seconds() / 21600) - 1)) for s in (-1, 1)); mask = ice.spot(c[1], c[2], 900) & ice.ice; z = np.abs(ice.ahead[j] - ice.ahead[i]) if j > i else None
        if z is not None and mask.sum() > 40 and np.percentile(z[mask], 90) > 25:
            top = np.where(mask, z, 0); y9, x9 = np.unravel_index(top.argmax(), top.shape); la, lo = float(ice.LA[y9, x9]), float(ice.LO[y9, x9]); gg = ice.go(ice.ahead[j] - ice.ahead[i], ice.spot(la, lo, 220)); to = gg and goal((la, lo), gg[1]); hrs = (j - i) * 6
            if gg: say(ahead_, f"The ice feels it. {place(la, lo)[0].upper() + place(la, lo)[1:]} the wind pushes it about {{km:{round(gg[0] / 5) * 5}}} in {'two days' if 40 < hrs < 56 else f'{hrs} hours'}{f', towards {to}' if to else ''}.", "ice", max(now, c[0] - 24 * H), min(tz, c[0] + 24 * H), [lon(lo), la, 5], EST, None, None, 4, 10)
    if not nxt:
        k = air.i(now); f = air.w[k:][:, :30]; q = np.unravel_index(f.argmax(), f.shape); c = (air.t[k + q[0]], float(air.la[q[1]]), lon(float(air.lo[q[2]]))); say(ahead_, f"No deep storm is expected in the Arctic in the next five days. The strongest wind, {{v:{round(float(f.max()) / 5) * 5}}}, comes {place(c[1], c[2])} on {when(c[0])}.", "wind", now, c[0] + 6 * H, [c[2], min(c[1], 82), 2], GFS, True, HL, 3.5, 9)
    # ------------------------------------------------ where the ice goes
    j = min(len(ice.ahead) - 1, int((tz - ice.last).total_seconds() / 21600) - 1); i = max(0, int((now - ice.last).total_seconds() / 21600) - 1); D = ice.ahead[j] - ice.ahead[i]; nd = round((j - i) / 4); fut = {n: ice.go(D, ice.box(b[2:])) for n, b in SEAS.items()}; fut = {n: g for n, g in fut.items() if g}; facts["will go"] = {n: [round(q) for q in g] for n, g in fut.items()}
    five = {4: "four", 5: "five", 6: "six", 3: "three"}.get(nd, str(nd))
    say(seas, "From here on nobody has measured the ice yet. We let the wind of the forecast push it. So the leads you see are the last measured ones, carried on. New ones will open, and we can't know where.", "ice", now, now + 48 * H, [0, 86, 2.2], EST, "After today nobody has measured the ice yet. The wind of the forecast pushes it, with the last measured leads in it.", None, 4, 12)
    big = max((n for n in fut if n != "Fram Strait"), key=lambda n: fut[n][0]); g = fut[big]; m = SEAS[big]; to = goal(m[:2], g[1])
    if g[0] > 20: say(seas, f"In {big} it goes furthest: about {{km:{round(g[0] / 5) * 5}}} in {five} days{f', towards {to}' if to else ''}.", "ice", now, tz, [m[1], m[0], 4], EST, True, None, 4, 10)
    if "Fram Strait" in fut:
        g = fut["Fram Strait"]; s = -g[0] * math.cos(R(g[1])); a = abs(s)
        say(seas, f"Fram Strait is the door to the Atlantic. {f'In {five} days the ice goes about {{km:{round(a / 5) * 5}}} south there. What passes will melt' if s > 12 else f'The wind holds the door almost shut: in {five} days the ice hardly goes south there' if s > -12 else f'Now the wind blows the other way, and pushes the ice about {{km:{round(a / 5) * 5}}} back north'}.", "ice", now, tz, [-6, 79.3, 7.5], EST, None, None, 4, 11)
    off = []
    for n, la, lo, deg in COASTS:
        gg = ice.go(D, ice.spot(la, lo, 160))
        if gg: off.append((gg[0] * math.cos(R(gg[1] - deg)), n, la, lo))
    off.sort(reverse=True); facts["from the coast"] = [[round(o[0]), o[1]] for o in off]
    if off and off[0][0] > 25:
        o = off[0]; say(seas, f"Near {o[1]} the wind pushes the ice away from the land, about {{km:{round(o[0] / 5) * 5}}}. Behind it open water can come. In this cold it freezes over again within days: that is how a lot of new ice is made.", "ice", now, tz, [lon(o[3]), o[2], 7.5], EST, None, None, 4, 12)
    # ------------------------------------------------ cold and mild
    k0 = air.i(now); k5 = air.i(tz); N80 = air.la > 80; mean = lambda k: float((air.T[k][N80] * air.A[N80]).sum() / air.A[N80].sum()); m24 = lambda k: float(np.mean([mean(q) for q in range(max(0, k - 4), min(len(air.t), k + 5))])); a80, b80 = m24(k0), m24(k5 - 4); facts["north of 80"] = [round(a80, 1), round(b80, 1)]
    d = b80 - a80; say(cold, f"North of 80 degrees it is {{T:{a80:.0f}}} now, on average. In five days {'it is about the same' if abs(d) < 1.5 else f'that becomes {{T:{b80:.0f}}}, ' + ('milder' if d > 0 else 'colder')}.", "temp", now, tz, [-45, 90, 1.5], GFS, True, None, 4, 9)
    sea = air.LA > 78; land = np.zeros_like(sea); f = air.T[k0:k5 + 1]; box = lambda la0, la1, w, e: (air.LA > la0) & (air.LA < la1) & ((air.LO - w) % 360 <= e - w)
    GL = box(60, 83.6, -72, -18); f1 = np.where(GL | (air.LA < 58), 99, f); q = np.unravel_index(f1.argmin(), f1.shape); la, lo = float(air.la[q[1]]), lon(float(air.lo[q[2]])); say(cold, f"The coldest place outside Greenland is {place(la, lo)}: {{T:{f1.min():.0f}}} on {when(air.t[k0 + q[0]])}.", "temp", max(now, air.t[k0 + q[0]] - 24 * H), air.t[k0 + q[0]], [lo, min(la, 80), 2.4], GFS, None, None, 3.5)
    pole = (air.LA > 81.5) & ~box(80, 83.7, -95, -20); f2 = np.where(pole, f, -99); q = np.unravel_index(f2.argmax(), f2.shape); warm = float(f2.max()); la, lo = float(air.la[q[1]]), lon(float(air.lo[q[2]])); facts["mildest over the ice"] = [round(warm, 1), la, lo]
    if warm > -8 and now.month not in (6, 7, 8): say(cold, f"Mild air comes in over the ice {place(la, lo)}. It reaches {{T:{warm:.0f}}} there on {when(air.t[k0 + q[0]])}{', in the middle of the polar night' if now.month in (11, 12, 1) else ''}.", "temp", max(now, air.t[k0 + q[0]] - 36 * H), min(tz, air.t[k0 + q[0]] + 6 * H), [lo, min(la, 84), 2.3], GFS, None, HL, 3.5, 9)
    # ------------------------------------------------ the sea gives its warmth away
    try:
        sj = json.loads((B / "sea/sea.json").read_text()); fr = [(UT(q[0]), q[1]) for q in sj["currents"]]; r = sj["r"]["sst"]; rd = lambda n: (lambda a: r[0] + a / 255 * (r[1] - r[0]))(np.asarray(Image.open(B / f"sea/{n}c.webp").convert("RGB"))[..., 2].astype(np.float32))
        near = min(fr, key=lambda q: abs((q[0] - now).total_seconds())); W = rd(near[1]); s = W.shape[0] // 180; W = W[:45 * s].reshape(45, s, 360, s).mean((1, 3)); open_ = (W > .5) & (air.LA > 62)      # where it is land the water of the nearest coast is filled in: the ice map says what is sea
        lm = np.asarray(Image.open(B / "sea/land.webp").convert("L")) if (B / "sea/land.webp").exists() else None; lm = None if lm is None else np.asarray(Image.fromarray(lm).resize((360, 180), Image.BOX))[:45]
        SEA = np.zeros_like(open_)
        for b in ((68, 80, 12, 55), (70, 80, -12, 12), (62, 72, -5, 12), (62, 67, -62, -53), (62, 66, -38, -26)): SEA |= box(*b)
        if lm is not None: SEA &= (lm < 40) if lm[5:20, 0:10].mean() < 128 else (lm > 215)
        gap = np.where(open_ & SEA, W - f, -99); q = np.unravel_index(gap.argmax(), gap.shape); la, lo = float(air.la[q[1]]), lon(float(air.lo[q[2]])); big = float(gap.max()); T9, W9, V9 = float(f[q]), float(W[q[1], q[2]]), float(air.w[k0 + q[0]][q[1], q[2]]); facts["sea and air"] = [round(big, 1), round(T9, 1), round(W9, 1), round(V9), la, lo]
        if big > 14: say("The sea gives its warmth away", f"Here cold air comes off the ice and blows over open water. {place(la, lo)[0].upper() + place(la, lo)[1:]} the air is {{T:{T9:.0f}}} and the water {{T:{W9:.0f}}} on {when(air.t[k0 + q[0]])}. The sea warms the air, and gets colder itself.", "temp", max(now, air.t[k0 + q[0]] - 24 * H), min(tz, air.t[k0 + q[0]] + 6 * H), [lo, la, 3.4], f"Air: {GFS} · Water: NOAA RTOFS", None, None, 4, 12)
        z0, z1 = near, max((q for q in fr if q[0] <= tz), key=lambda q: q[0]); d9 = rd(z1[1])[:45 * s].reshape(45, s, 360, s).mean((1, 3)) - W; pieces = {"the Barents Sea": (69.5, 79, 18, 52, 40, 74), "the Greenland Sea": (71, 79, -14, 10, 0, 74.5), "the Norwegian Sea": (63, 70, -5, 10, 2, 67), "the Kara Sea": (71, 80, 58, 90, 72, 75), "the Bering Sea": (56, 65, -180, -163, -174, 60), "the Chukchi Sea": (67, 72, -180, -160, -170, 69.5)}; dd = {}
        for n, b in pieces.items():
            m9 = box(*b[:4]) & (W > -1.2) & ((lm < 40) if lm is not None and lm[5:20, 0:10].mean() < 128 else (lm > 215) if lm is not None else True)
            if m9.sum() > 15: dd[n] = float((d9 * air.A)[m9].sum() / air.A[m9].sum())
        facts["water"] = {n: round(v, 2) for n, v in dd.items()}
        if dd:
            n = min(dd, key=dd.get); v = dd[n]; nd9 = (z1[0] - z0[0]).days
            if v < -.12: say("The sea gives its warmth away", f"So the water cools down. In {n} it loses about {{dT:{abs(v):.1f}}} at the surface in {({3: 'three', 4: 'four', 5: 'five', 6: 'six'}).get(nd9, nd9)} days. When it reaches {{T1:-1.8}}, new ice begins.", "sst", z0[0], z1[0], [pieces[n][4], pieces[n][5], 3], "NOAA RTOFS, an ocean model", None, None, 3.5, 10)
    except Exception as e: print("::warning::arctic.py, the sea:", repr(e)[:200])
    # ------------------------------------------------ snow
    fall = air.rain[k0:k5 + 1].mean(0) * (air.t[k5] - air.t[k0]).total_seconds() / 3600; fz = air.T[k0:k5 + 1].mean(0) < -1; m9 = (air.LA > 65) & fz; q = np.unravel_index(np.where(m9, fall, 0).argmax(), fall.shape); mm = float(fall[q]); la, lo = float(air.la[q[0]]), lon(float(air.lo[q[1]])); facts["snow"] = [round(mm), la, lo]
    if mm > 20: say("Snow", f"The most snow is expected {place(la, lo)}: in five days as much as {{mm:{round(mm / 5) * 5}}} of water, all of it frozen.", "acc", now, tz, [lo, min(la, 80), 2.6], GFS, None, None, 3.5, 9)
    # ------------------------------------------------ the end
    say(end, f"So this is how the Arctic may look on {day(tz)}. The first two days of a forecast are good, the last ones much less. The ocean always has the last word.", "ice", tz - 24 * H, tz, TOP, f"{EST} · Wind: {GFS}", f"This is how it may look on {day(tz)}. The first days of a forecast are good, the last ones much less.", HL, 4, 9)
    return {"made": now.strftime("%Y-%m-%dT%H:%MZ"), "run": air.run.strftime("%Y-%m-%dT%H:%MZ"), "ice": ice.last.strftime("%Y-%m-%dT%H:%MZ"), "lines": out, "facts": facts}


if __name__ == "__main__":
    j = tell(); (B / "arctic.json").write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
    print("arctic.json:", len(j["lines"]), "sentences,", sum(1 for q in j["lines"] if q.get("short")), "in the short story")
    if "show" in sys.argv:
        for q in j["lines"]: print(f"[{q['c']}] {q['k']} {q['h'][0][5:13]}..{q['h'][1][5:13]} {q['cam']}\n   {q['x']}" + (f"\n   SHORT: {q['short']}" if isinstance(q.get("short"), str) else "   (short)" if q.get("short") else ""))
        for k, v in j["facts"].items(): print(k, v)
