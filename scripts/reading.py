#!/usr/bin/env python3
"""Builds data/reading.json for the Reading page of ASIF Charts.

- Latest research and news come from RSS feeds (see FEEDS below).
- Picks come from data/picks.json; papers listed by DOI get their title,
  authors, journal and year filled in from Crossref.
"""
import html
import json
import pathlib
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; mailto via GitHub FreeGrasss/asif-charts-demo)"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
FEEDS = {
    "research": [
        ("The Cryosphere (EGU journal)", "https://tc.copernicus.org/xml/rss2_0.xml"),
    ],
    "news": [
        ("Google News", "https://news.google.com/rss/search?q=%22arctic+sea+ice%22+OR+%22antarctic+sea+ice%22+OR+greenland+ice+sheet&hl=en-US&gl=US&ceid=US:en"),
        ("Bing News", "https://www.bing.com/news/search?q=%22arctic+sea+ice%22+OR+%22antarctic+sea+ice%22+OR+%22greenland+ice+sheet%22&format=rss"),
    ],
}
MAX_ITEMS = {"research": 15, "news": 20}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
        return r.read()


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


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
            iso = parsedate_to_datetime(date).date().isoformat()
        except Exception:
            iso = ""
        if source != name and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        if title and link:
            items.append({"title": title, "url": link, "date": iso, "source": source})
    print(f"[reading] {name}: {len(items)} items")
    return items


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


FORUM = "https://forum.arctic-sea-ice.net/index.php?action=.xml;type=rss2;sa=recent;limit=40"
FORUM_BOARDS = {"all": "", "arctic_sea_ice": ";board=3"}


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
            out[key] = read_forum(extra)
            print(f"[forum] {key}: {len(out[key])} posts")
        except Exception as e:
            print(f"[forum] {key} failed: {e}")
            out[key] = []
    (ROOT / "data" / "forum.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))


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
        out[kind] = unique[: MAX_ITEMS[kind]] or old.get(kind, [])
        if not unique:
            print(f"[reading] {kind}: nothing new, keeping the previous list")

    picks = json.loads((ROOT / "data" / "picks.json").read_text())
    for sec in picks["sections"]:
        for it in sec["items"]:
            if it.get("doi"):
                try:
                    it.update(crossref(it["doi"]))
                except Exception as e:
                    print(f"[reading] DOI {it['doi']} failed: {e}")
    out["picks"] = picks["sections"]

    (ROOT / "data" / "reading.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("[reading] data/reading.json written")


if __name__ == "__main__":
    main()
