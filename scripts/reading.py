#!/usr/bin/env python3
"""Builds data/reading.json for the Reading page of ASIF Charts.

- Latest research and news come from RSS feeds (see FEEDS below).
- Picks come from data/picks.json; papers listed by DOI get their title,
  authors, journal and year filled in from Crossref.
"""
import base64
import datetime
import html
import json
import time
import pathlib
import re
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; mailto via GitHub asif-charts/asif-charts.github.io)"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
FEEDS = {
    "research": [
        ("The Cryosphere (EGU journal)", "https://tc.copernicus.org/xml/rss2_0.xml"),
    ],
    "news": [
        ("Google News", "https://news.google.com/rss/search?q=%22arctic+sea+ice%22+OR+%22antarctic+sea+ice%22+OR+%22greenland+ice%22+OR+%22glacier+melt%22+OR+%22glacier+retreat%22+OR+%22thawing+permafrost%22+OR+cryosphere+OR+%22ice+sheet%22+when:7d&hl=en-US&gl=US&ceid=US:en"),
        ("Bing News", "https://www.bing.com/news/search?q=%22arctic+sea+ice%22+OR+%22antarctic+sea+ice%22+OR+%22greenland+ice+sheet%22&format=rss"),
    ],
    "climate": [
        ("Google News", "https://news.google.com/rss/search?q=%22climate+change%22+OR+%22global+warming%22+OR+%22record+heat%22+OR+%22extreme+weather%22+OR+%22carbon+emissions%22+when:7d&hl=en-US&gl=US&ceid=US:en"),
    ],
    "nature": [
        ("Google News", "https://news.google.com/rss/search?q=%22biodiversity+loss%22+OR+%22coral+bleaching%22+OR+deforestation+OR+%22species+extinction%22+OR+%22wildlife+decline%22+OR+%22endangered+species%22+OR+%22ecosystem+collapse%22+when:7d&hl=en-US&gl=US&ceid=US:en"),
    ],
    "energy": [
        ("Google News", "https://news.google.com/rss/search?q=%22renewable+energy%22+OR+%22solar+power%22+OR+%22wind+power%22+OR+%22green+hydrogen%22+OR+%22battery+storage%22+OR+%22electric+vehicles%22+OR+%22heat+pump%22+when:7d&hl=en-US&gl=US&ceid=US:en"),
    ],
}
# A feed for a topic page (not a tab on the news page, not part of the top stories): shown on tara.html
FEEDS["tara"] = [
    ("Google News", "https://news.google.com/rss/search?q=%22Tara+Polar+Station%22+OR+%22Tara+Polaris%22+OR+%22station+polaire+Tara%22+when:90d&hl=en-US&gl=US&ceid=US:en"),
]
TOPIC_LABELS = {"news": "Ice & cryosphere", "climate": "Climate", "nature": "Nature", "energy": "Energy & green tech"}
MAX_ITEMS = {"research": 15, "news": 20, "climate": 20, "nature": 20, "energy": 20, "tara": 12}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
        return r.read()


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text).replace("\ufffd", "")).strip()


def read_feed(name, url):
    import time
    for attempt in range(3):
        try:
            raw = fetch(url)
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(20)
    root = ET.fromstring(raw)
    items = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        if "bing.com/news/apiclick" in link:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
            link = q.get("url", [link])[0]
        date = it.findtext("pubDate") or ""
        source = clean(it.findtext("source")) or name
        try:
            at = parsedate_to_datetime(date)
            at = at.replace(tzinfo=datetime.timezone.utc) if at.tzinfo is None else at.astimezone(datetime.timezone.utc)
            iso = at.date().isoformat()
            # Google News gives a round 07:00 or 08:00 GMT when it knows only the day: that is no time of publication
            clock = "" if (at.hour in (0, 7, 8) and at.minute == at.second == 0) else at.strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            iso = clock = ""
        if source != name and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        if title and link:
            items.append({"title": title, "url": link, "date": iso, "source": source, **({"time": clock} if clock else {})})
    print(f"[reading] {name}: {len(items)} items")
    return items


STOP = set("a an the of to in on for and or with from by at as is are was were be has have had its it this that new says after over into about than more most how why what will can could may amid".split())


# Words that half of the headlines here have: sharing them does not make it the same story
COMMON = set("climate change changes global warming arctic antarctic antarctica sea ice glacier environment environmental study research researcher scientist science scientific energy renewable green nature natural world year report record weather impact future planet people help show find warn nino nina data battery storage solar wind power heat pump project system energy grid european union 2025 2026 2027".split())


def words(title):
    title = unicodedata.normalize("NFKD", title.lower()).encode("ascii", "ignore").decode()
    out = {w for w in re.findall(r"[a-z0-9]+", title) if len(w) > 2 and w not in STOP}
    return {w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w for w in out}


def same_story(a, b):
    """Two headlines are about the same thing when they share at least two telling words, and enough of all their words."""
    telling = (a & b) - COMMON
    weigh = lambda ws: sum(.3 if w in COMMON else 1 for w in ws)
    return len(telling) >= 2 and weigh(a & b) / max(1, min(weigh(a), weigh(b))) >= .5


# Noise that matches the search words but isn't news about the subject
BLOCK_SOURCES = {"maxpreps", "fws.gov", "zillow", "tripadvisor", "eventbrite", "yelp", "etsy", "amazon.com", "ebay", "change.org", "britannica", "howl.link", "notrickszone", "wattsupwiththat", "climatedepot", "infomance", "newscord", "tradingview", "newsbreak", "biggo",
                 # posts on social networks are not news: on 31 December 2026 a joke from Facebook ("an invented Wyoming impoundment") stood among the top stories
                 "facebook", "instagram", "tiktok", "reddit", "linkedin", "youtube", "pinterest", "twitter", "threads", "bluesky", "quora", "substack", "medium.com"}
BLOCK_WORDS = {"basketball", "football", "soccer", "volleyball", "hockey", "baseball", "softball", "wrestling",
               "obituary", "obituaries", "real estate", "for sale", "coupon", "horoscope", "recipe", "national park lodge",
               "glacier national park hotel", "wolfpack", "varsity", "playoff"}


# readers' letters and the like: local newspaper chains print the same page in many editions, which made one
# rank as a "top story" (seen 21 Dec 2026)
BLOCK_STARTS = ("letters:", "letter:", "letters to the editor", "letter to the editor", "your letters", "readers' letters",
                "reader letters", "opinion roundup", "crossword", "quiz:", "puzzle")


# The search machines also send what only has the words somewhere in the text: on 26 December 2026 the top stories were crocodiles, a former prime minister and "It's a bag full of assurances".
# So the headline itself has to be about it, and politics stay out (a rule of the site)
ICE_TITLE = re.compile(r"\b(sea[- ]ice|arctic|antarctic\w*|glaci\w+|ice[- ](sheets?|shel(f|ves)|caps?|cores?|loss|melt\w*|ages?|cover|free|fields?)|icebergs?|melting ice|greenland\w*|svalbard|permafrost|cryosphere|snow(pack|melt|pack|s|fall| cover)?|"
                       r"polar (bears?|regions?|vortex|night|station|research\w*)|(north|south) pole|himalaya\w*|meltwater|sea[- ]levels?|narwhals?|walrus\w*|penguins?|thwaites|beaufort sea|barents sea)\b", re.I)
CLIMATE_TITLE = re.compile(r"\b(climate|warming|el ni[nñ]o|la ni[nñ]a|enso|heat ?waves?|(record|extreme) (heat|warmth|rain\w*|low|high)|hottest|warmest|emissions?|co2|carbon dioxide|methane|greenhouse gas\w*|ocean (heat|temperatures?)|coral\w*|wildfires?|droughts?|floods?|flooding|geoengineering)\b", re.I)
NATURE_TITLE = re.compile(r"\b(species|wildlife|biodivers\w*|ecosystems?|forests?|\w*deforest\w*|coral\w*|reefs?|extinct\w*|animals?|birds?|whales?|fish\w*|insects?|bees?|amazon|habitats?|nature)\b", re.I)
POLITICS = re.compile(r"\b(trump|biden|white house|president|prime minister|ministers?|parliament|senat\w+|congress|republicans?|democrats?|elections?|nato|military|navy|army|troops|tariffs?|annex\w*|sovereignty|pleads?|guilty|court|lawsuits?|police|stocks?|shares|nasdaq|drugs?|birthday|market cap|otc|investors?|motorsport|truckwash)\b", re.I)
THIN = re.compile(r"^(dear editor|op-?ed|commentary-|opinion:)|filepic|^[\w .']{3,24} extreme weather$", re.I)


def about(it, kind):
    t = it.get("title", "")
    if THIN.search(t) or len(t.split()) < 4 or POLITICS.search(t): return False
    return bool({"news": ICE_TITLE, "climate": CLIMATE_TITLE, "nature": NATURE_TITLE}.get(kind, re.compile("")).search(t) or ICE_TITLE.search(t))


def weight(x):
    """how much a story belongs at the top of this site: the ice first, then the climate, and a story that many outlets tell counts more"""
    t = x.get("title", ""); return (4 if ICE_TITLE.search(t) else 0) + (2 if CLIMATE_TITLE.search(t) else 0) + 1.5 * (min(x.get("outlets", 1), 6) - 1)


def is_noise(it):
    src = it.get("source", "").lower()
    title = it.get("title", "").lower().strip()
    return (any(b in src for b in BLOCK_SOURCES) or any(w in title for w in BLOCK_WORDS)
            or title.startswith(BLOCK_STARTS) or "letters to the editor" in title or len(title) > 260)      # a whole post as a title: not a newspaper


def cluster(items):
    """Group articles about the same story; a story's size is the number of different outlets covering it."""
    groups = []
    for it in items:
        w = words(it["title"])
        for g in groups:
            # like at least half of the headlines already in the group, so a chain of small likenesses does not grow into one story
            if sum(same_story(w, x) for x in g["words"]) * 2 >= len(g["words"]):
                g["items"].append(it); g["words"].append(w)
                break
        else:
            groups.append({"words": [w], "items": [it]})
    # two groups about the same thing become one
    done = []
    for g in sorted(groups, key=lambda g: -len(g["items"])):
        for h in done:
            if sum(same_story(x, y) for x in g["words"] for y in h["words"]) >= .4 * len(g["words"]) * len(h["words"]):
                h["items"] += g["items"]; h["words"] += g["words"]
                break
        else:
            done.append(g)
    groups = done
    stories = []
    for g in groups:
        g["items"].sort(key=lambda x: x["date"], reverse=True)
        lead = dict(g["items"][0])
        lead["outlets"] = len({x["source"] for x in g["items"]})
        others, seen = [], {lead["source"]}
        for x in g["items"][1:]:                            # every other outlet once, with its own headline
            if x["source"] not in seen:
                seen.add(x["source"]); others.append({"source": x["source"], "url": x["url"], "title": x["title"]})
        lead["also"] = others[:30]
        stories.append(lead)
    return stories


def crossref(doi):
    data = json.loads(fetch("https://api.crossref.org/works/" + urllib.parse.quote(doi)))["message"]
    authors = data.get("author", [])
    names = [(a.get("given", "") + " " + a["family"]).strip() if a.get("family") == "Community" else a.get("family", a.get("name", "")) for a in authors[:2]]
    by = names[0] + (" and " + names[1] if len(authors) == 2 else " et al." if len(authors) > 2 else "")
    year = (data.get("issued", {}).get("date-parts") or [[None]])[0][0]
    return {
        "title": clean((data.get("title") or [""])[0]),
        "source": f"{by}, {(data.get('container-title') or [''])[0]} ({year})",
        "url": "https://doi.org/" + doi,
    }


FORUM = "https://forum.arctic-sea-ice.net/index.php?action=.xml;type=rss2;sa=recent;limit=100"
FORUM_BOARDS = {"all": "", "arctic_sea_ice": ";board=3"}


ICE_BOARDS = ("Arctic sea ice", "Arctic background", "Greenland and Arctic Circle", "Antarctica", "Glaciers", "Permafrost", "Science", "Cryosphere", "Consequences")
# In the other boards (energy, policy, gardening, everything else) only threads whose title has one of these words
ALSO = re.compile(r"\b(climate|arctic|antarctic|ice|snow|glaciers?|sea level|oceans?|carbon|co2|methane|emissions?|geoengineering|"
                  r"wind|solar|hydrogen|nuclear|fusion|fission|geothermal|batter(y|ies)|electric|grid|energy|coal|oil and gas|cop ?\d\d|"
                  r"heat pumps?|district heating|ecosystems?|wildlife|warming|reforestation|mangroves?|biochar|electricity|cryosat|copernicus|sentinel|buoys?|volcano(es)?|eruptions?)\b", re.I)
# Never, whatever the board
NOT_ICE = re.compile(r"\b(ai|robots?|artificial intelligence|gemini|data cent(er|re)s?|covid\S*|pathogens?|population|human extinction|"
                     r"catastrophe chat|risk report|water wars|livable|refugees?|trump|biden|musk|tesla|spacex|crypto\S*|capitalism|war|gop|foul language|caf[eé]|humor)\b", re.I)


def on_topic(p):
    """Is this forum post or shared article about the ice, the climate or nature? The one place where that is decided."""
    board, topic = p.get("board") or "", p.get("topic") or ""
    return board not in ("The forum", "The politics") and not NOT_ICE.search(topic) and (any(b in board for b in ICE_BOARDS) or bool(ALSO.search(topic)))
LINK_SKIP = ("forum.arctic-sea-ice.net", "arctic-sea-ice.net/forum", "imgur.com", "postimg", "ibb.co", "tinypic",
             "facebook.com", "instagram.com", "tiktok.com", "x.com/", "twitter.com", "bsky.app", "threads.net",
             "youtube.com", "youtu.be", "nullschool.net", "worldview.earthdata", "google.com/maps", "drive.google",
             "dropbox.com", "sites.google.com",
             # our own site and data portals: useful links, but not news articles
             "freegrasss.github.io", "asif-charts", "ads.nipr.ac.jp", "ospo.noaa.gov", "nsidc.org/data", "noaadata.apps.nsidc.org",
             "osisaf", "meereisportal.de", "climatereanalyzer.org", "polarportal.dk", "seaice.uni-bremen.de", "psc.apl.uw.edu",
             "cpc.ncep.noaa.gov", "seaice.de", "github.com", "wikipedia.org", "archive.org", "doi.org/10.5194/egusphere",
             # tools and viewers, not news
             "slider.cira.colostate.edu", "rammb", "cira.colostate.edu", "windy.com", "ventusky.com", "zoom.earth",
             "earthdata.nasa.gov", "eosdis", "polarview", "sentinel-hub", "browser.dataspace.copernicus", "apps.sentinel",
             "tropicaltidbits.com", "weather.us", "meteociel", "wetterzentrale", "pivotalweather", "weathernerds",
             "ncep.noaa.gov", "psl.noaa.gov", "ocean.dmi.dk", "nsidc.org/sea-ice-today/sea-ice-tools", "arctic-roos",
             "lance.modaps", "firms.modaps", "google.com/maps", "satellite-loop", "webcam",
             # station and data pages a member linked to on 21 Dec 2026: data sources, not news
             "mastheadata.com", "ogimet.com", "ncei.noaa.gov/access", "ncei.noaa.gov/data", "ncei.noaa.gov/pub", "metoffice.gov.uk/hadobs",
             "bigquery", "kaggle.com")
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".mp4", ".pdf")


def article_links(raw_html):
    links = []
    for u in re.findall(r'href="(https?://[^"]+)"', raw_html or ""):
        u = html.unescape(u).split("#")[0]
        low = u.lower()
        if any(x in low for x in LINK_SKIP) or low.split("?")[0].endswith(IMG_EXT):
            continue
        if u not in links:
            links.append(u)
    return links


def published(page, final):
    """The day an article says it was published: the newest of the dates in its own page, or "" when it says nothing. A search machine can offer an old article with the date of today
    (Freegrass, 26 December 2026, about a story of ESA from 2021: "We should call it olds now")."""
    found = re.findall(r'<meta[^>]+(?:property|name|itemprop)=["\'](?:article:published_time|og:published_time|datePublished|date|pubdate|publish-date|parsely-pub-date|dc\.date(?:\.issued)?|sailthru\.date|publication_date)["\'][^>]*content=["\']([^"\']+)', page, re.I)[:2]
    found += re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:article:published_time|date|pubdate|parsely-pub-date)["\']', page, re.I)[:2] + re.findall(r'"datePublished"\s*:\s*"([^"]+)"', page)[:1]
    if "esa.int/" in final:                                      # ESA gives no date, and puts old stories on its pages in other languages; its pictures have the month in their address
        found += [f"{y}-{m}-01" for y, m in re.findall(r"esa_multimedia/images/(\d{4})/(\d\d)/", page)[:1]]
    days = []
    for t in found:
        t = t.strip(); m = re.match(r"(20\d\d|19\d\d)-(\d\d)-(\d\d)", t) or re.search(r"\b(\d\d)/(\d\d)/(20\d\d)\b", t)
        try:
            g = m.groups() if m else None; days.append(datetime.date(*map(int, g if len(g[0]) == 4 else (g[2], g[0], g[1]))) if g else parsedate_to_datetime(t).date())
        except Exception: pass
    return max(days).isoformat() if days else ""


def is_old(it):
    """An article that is more than a month older than the day the search machine gives it."""
    return bool(it.get("published") and it.get("date") and (pd_date(it["date"]) - pd_date(it["published"])).days > 30)


def preview(url):
    """Title, summary and preview image an article provides for link sharing (Open Graph tags)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ASIF-Charts link preview)",
                                               "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=20) as r:
        final = r.geturl()
        page = r.read(400_000).decode("utf-8", "replace")
    def meta(*names):
        for n in names:
            m = re.search(r'<meta[^>]+(?:property|name)=["\']' + re.escape(n) + r'["\'][^>]*content=["\']([^"\']+)', page, re.I) or \
                re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']' + re.escape(n) + r'["\']', page, re.I)
            if m:
                return html.unescape(m.group(1)).strip()
        return ""
    title = meta("og:title", "twitter:title") or html.unescape((re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I) or [None, ""])[1]).strip()
    image = meta("og:image", "twitter:image")
    if image and image.startswith("/"):
        image = urllib.parse.urljoin(final, image)
    site = meta("og:site_name") or urllib.parse.urlparse(final).netloc.replace("www.", "")
    og_type = meta("og:type").lower()
    title = clean(title)[:200]
    return {"final": final, "title": title, "summary": clean(meta("og:description", "description", "twitter:description"))[:300],
            "image": image if image.startswith("http") else "", "site": site, "published": published(page, final),
            # a real article: it has its own title, and calls itself an article or has a preview image
            "article": bool(title) and title.lower() != site.lower() and (og_type in ("article", "news", "newsarticle") or bool(image))}


def read_forum(extra):
    root = ET.fromstring(fetch(FORUM + extra))
    posts = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        title = title[4:] if title.startswith("Re: ") else title
        text = clean(it.findtext("description"))
        try:
            iso = parsedate_to_datetime(it.findtext("pubDate") or "").isoformat()
        except Exception:
            iso = ""
        posts.append({
            "links": article_links(it.findtext("description")),
            "board": clean(it.findtext("category")),
            "topic": title,
            "url": (it.findtext("link") or "").strip(),
            "author": clean(it.findtext("{http://purl.org/dc/elements/1.1/}creator") or it.findtext("author")),
            "date": iso,
            "excerpt": (text[:220] + "…") if len(text) > 220 else text,
        })
    return posts


def forum():
    out = {}
    for key, extra in FORUM_BOARDS.items():
        try:
            out[key] = [{**p, "fits": on_topic(p)} for p in read_forum(extra)]
            print(f"[forum] {key}: {len(out[key])} posts")
        except Exception as e:
            print(f"[forum] {key} failed: {e}")
            out[key] = []
    (ROOT / "data" / "forum.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    try:
        remember_threads(out)
    except Exception as e:
        print(f"[forum] thread list failed: {e}")
    shared_news(out)


def shared_news(feeds):
    """Articles that forum members linked to in their posts, with a link preview. Builds up over time."""
    path = ROOT / "data" / "shared.json"
    try:
        store = {x["url"]: x for x in json.loads(path.read_text())}
    except Exception:
        store = {}
    # links that were kept before a site was put on the skip list go out again
    store = {u: x for u, x in store.items() if not any(skip in u.lower() for skip in LINK_SKIP)}
    # AI, politics and money are not this site's subject
    store = {u: x for u, x in store.items() if on_topic(x)}
    seen_posts = {}
    for p in feeds.get("all", []) + feeds.get("arctic_sea_ice", []):
        for u in p.get("links", []):
            if u not in seen_posts and on_topic(p):
                seen_posts[u] = p
    fetched = 0
    for url, p in seen_posts.items():
        if url in store and not (store[url].get("article") is False and store[url].get("title") == store[url].get("site")):
            continue
        if fetched >= 30:
            break
        fetched += 1
        item = {"url": url, "post": p["url"], "topic": p["topic"], "board": p.get("board", ""), "date": p["date"]}
        try:
            item.update(preview(url))
        except Exception as e:
            # the site refuses a preview: the headline the member quoted above the link, when there is one
            said = re.sub(r"^Quote( from:.*? (AM|PM))?\s*", "", p.get("excerpt", "").split("http")[0]).strip()
            said = said if 20 <= len(said) <= 160 else ""
            item.update({"title": said, "summary": "", "image": "", "article": bool(said),
                         "site": urllib.parse.urlparse(url).netloc.replace("www.", "")})
            print(f"[shared] no preview for {url[:70]}: {str(e)[:60]}")
        if not item["title"]:
            item["title"] = item["site"]
        if any(x in (item.get("final") or "").lower() for x in LINK_SKIP):
            print(f"[shared] skipped tool/data link {url[:60]} -> {item.get('final', '')[:60]}")
            continue
        store[url] = item
    for u in list(store):
        if any(x in (u + " " + (store[u].get("final") or "")).lower() for x in LINK_SKIP) or "SLIDER" in (store[u].get("title") or ""):
            del store[u]
    items = sorted(store.values(), key=lambda x: x.get("date", ""), reverse=True)[:120]
    path.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    print(f"[shared] {len(items)} shared articles, {fetched} new previews")


def pd_date(s):
    import datetime as _dt
    return _dt.date.fromisoformat(s[:10])


def gnews_target(url):
    """Google News RSS links wrap the article; older-style ids carry the article URL inside."""
    m = re.search(r"news\.google\.com/rss/articles/([^?/]+)", url)
    if not m:
        return url
    gid = m.group(1)
    try:
        raw = base64.urlsafe_b64decode(gid + "===")
        u = re.search(rb"https?://[\x21-\x7e]+", raw)
        if u:
            return u.group(0).decode("ascii", "ignore")
    except Exception:
        pass
    # Newer ids are opaque: ask Google News for the article address, the way its own page does.
    try:
        req = urllib.request.Request(f"https://news.google.com/rss/articles/{gid}", headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
        sig = re.search(r'data-n-a-sg="([^"]+)"', page).group(1)
        ts = re.search(r'data-n-a-ts="([^"]+)"', page).group(1)
        inner = ["garturlreq", [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None, None, 0, 1],
                                "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0], gid, int(ts), sig]
        body = urllib.parse.urlencode({"f.req": json.dumps([[["Fbv4je", json.dumps(inner), None, "generic"]]])}).encode()
        req = urllib.request.Request("https://news.google.com/_/DotsSplashUi/data/batchexecute", data=body,
                                     headers={"User-Agent": "Mozilla/5.0",
                                              "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
        text = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
        arr = json.loads(text.split("\n\n")[1])
        return json.loads(arr[0][2])[1]
    except Exception as e:
        print(f"[reading] could not resolve a Google News link: {str(e)[:60]}")
        return None


def enrich_news(out, budget=60):
    """Give news items the real article address and the publisher's own short summary,
    for the 'Post on the forum' button. Cached in data/news_previews.json."""
    path = ROOT / "data" / "news_previews.json"
    try:
        cache = json.loads(path.read_text())
    except Exception:
        cache = {}
    stats = {"cached": 0, "fetched": 0, "unresolved": 0}
    for k in list(TOPIC_LABELS) + ["tara", "top"]:
        for it in out.get(k, []):
            c = cache.get(it["url"]); c = None if c and c.get("final") and "published" not in c and budget > 0 else c      # saved before the date of the article itself was read
            if c is None and budget > 0:
                budget -= 1
                target = gnews_target(it["url"]) or it["url"]
                time.sleep(1)
                c = {"date": it.get("date", "")}
                try:
                    pv = preview(target)
                    if "news.google.com" in pv["final"]:
                        stats["unresolved"] += 1
                    else:
                        c.update(final=pv["final"], summary=pv["summary"], image=pv.get("image", ""), published=pv["published"])
                    stats["fetched"] += 1
                except Exception as e:
                    print(f"[reading] no preview for {it['title'][:50]}: {str(e)[:60]}")
                cache[it["url"]] = c
            elif c is not None:
                stats["cached"] += 1
                if "image" not in c and c.get("final") and budget > 0:      # previews saved before pictures were kept
                    budget -= 1
                    time.sleep(1)
                    try:
                        c["image"] = preview(c["final"]).get("image", "")
                    except Exception:
                        c["image"] = ""
            if c:
                if c.get("final"):
                    it["final"] = c["final"]
                if c.get("summary"):
                    it["summary"] = c["summary"]
                if c.get("published"):
                    it["published"] = c["published"]
                if c.get("image"):
                    it["image"] = c["image"]
    cutoff = (pd_date(max([v.get("date", "") for v in cache.values()] or [""]) or "2000-01-01") if cache else None)
    if cutoff is not None:
        cache = {u: v for u, v in cache.items() if not v.get("date") or (cutoff - pd_date(v["date"])).days <= 14}
    path.write_text(json.dumps(cache, indent=1, ensure_ascii=False))
    print(f"[reading] news previews: {stats}")


def remember_threads(feeds):
    """Forum threads seen in the feed, with their board, for the 'Post on the forum' thread picker."""
    path = ROOT / "data" / "threads.json"
    try:
        threads = json.loads(path.read_text())
    except Exception:
        threads = {}
    for p in feeds.get("all", []) + feeds.get("arctic_sea_ice", []):
        m = re.search(r"topic,(\d+)", p.get("url", ""))
        if not m:
            continue
        t = threads.setdefault(m.group(1), {"name": p["topic"], "board": p.get("board", ""), "posts": 0, "last": ""})
        t["name"], t["board"] = p["topic"], p.get("board", "") or t["board"]
        if p.get("date", "") > t["last"]:
            t["posts"] += 1
            t["last"] = p.get("date", "")
    path.write_text(json.dumps(threads, indent=1, ensure_ascii=False))


def main():
    forum()
    old = {}
    try:
        old = json.loads((ROOT / "data" / "reading.json").read_text())
    except Exception:
        pass
    out = {}
    for kind, feeds in FEEDS.items():
        items = []
        for name, url in feeds:
            try:
                items += read_feed(name, url)
            except Exception as e:
                print(f"[reading] {name} failed: {e}")
        seen, unique = set(), []
        for it in sorted(items, key=lambda x: x["date"], reverse=True):
            key = it["title"].lower()
            if key not in seen:
                seen.add(key)
                unique.append(it)
        if kind != "research":
            unique = cluster([u for u in unique if not is_noise(u) and (kind == "tara" or about(u, kind))])
            for st in unique:
                st["topic"] = kind
            unique.sort(key=lambda x: (x.get("time") or x["date"], x["outlets"]), reverse=True)
        out[kind] = unique[: MAX_ITEMS[kind]] or old.get(kind, [])
        if not unique:
            print(f"[reading] {kind}: nothing new, keeping the previous list")
        time.sleep(4)  # be gentle with the news sites

    picks = json.loads((ROOT / "data" / "picks.json").read_text())
    for sec in picks["sections"]:
        for it in sec["items"]:
            if it.get("doi"):
                try:
                    it.update(crossref(it["doi"]))
                except Exception as e:
                    print(f"[reading] DOI {it['doi']} failed: {e}")
    out["picks"] = picks["sections"]
    try:
        enrich_news(out)                                  # first the date that every article gives itself
        for k in TOPIC_LABELS:
            for x in out.get(k, []):
                if is_old(x): print(f"[reading] old: {x['published']} {x['title'][:70]} ({x['source']})")
            out[k] = [x for x in out.get(k, []) if not is_old(x)]
    except Exception as e:
        print(f"[reading] news previews failed: {e}")
    # Top stories: the ice first, then the climate, and what many outlets write about (weight()).
    recent = []
    newest = max((x["date"] for k in TOPIC_LABELS for x in out.get(k, []) if x.get("date")), default="")
    for k in ("news", "climate", "nature"):
        for x in out.get(k, []):
            if x.get("date") and newest and (pd_date(newest) - pd_date(x["date"])).days <= 5:
                recent.append(x)
    top, per = [], {}
    for x in sorted((x for x in recent if weight(x) >= 3.5), key=lambda x: (weight(x), x["date"]), reverse=True):
        if per.get(x["source"], 0) < 2: per[x["source"]] = per.get(x["source"], 0) + 1; top.append(x)      # no paper more than twice
    out["top"] = top[:12] or old.get("top", [])
    out["topics"] = TOPIC_LABELS
    try:
        enrich_news(out)
    except Exception as e:
        print(f"[reading] news previews failed: {e}")

    (ROOT / "data" / "reading.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("[reading] data/reading.json written")


if __name__ == "__main__":
    main()
