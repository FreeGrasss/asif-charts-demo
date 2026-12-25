#!/usr/bin/env python3
"""New papers about sea ice and the rest of the cryosphere, for research.html. Run from the charts folder.

Asks Crossref (the open registry of scientific papers) for what was registered lately with words like "arctic sea ice" in the title,
keeps papers from the journals in JOURNALS and discussion papers (preprints) of the European Geosciences Union, sorts them by topic and
writes data/research.json. The summary is kept only when the paper has a Creative Commons licence; of the others only title, authors and link.
A paper stays in the list for KEEP days. To add a journal: one line in JOURNALS, spelled as Crossref spells it.
"""
import datetime as dt
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "research.json"
API = "https://api.crossref.org/works?"
AGENT = "ASIF-Charts/1.0 (https://freegrasss.github.io/asif-charts-demo/)"
LOOK, KEEP = 45, 120
ASK = ["arctic sea ice", "antarctic sea ice", "sea ice thickness", "marginal ice zone", "greenland ice sheet", "antarctic ice sheet", "ice shelf", "glacier",
       "permafrost", "snow cover", "arctic ocean", "arctic amplification warming", "atlantic meridional overturning circulation", "polar vortex"]
JOURNALS = """The Cryosphere|Geophysical Research Letters|Journal of Geophysical Research: Oceans|Journal of Geophysical Research: Atmospheres|Journal of Geophysical Research: Earth Surface
Journal of Glaciology|Annals of Glaciology|Nature|Science|Science Advances|Nature Geoscience|Nature Climate Change|Nature Communications|Communications Earth & Environment|npj Climate and Atmospheric Science
Nature Reviews Earth & Environment|Proceedings of the National Academy of Sciences|Scientific Reports|Earth System Science Data|Scientific Data|Earth's Future|AGU Advances|Reviews of Geophysics|Eos
Journal of Climate|Journal of Physical Oceanography|Bulletin of the American Meteorological Society|Weather and Climate Dynamics|Earth System Dynamics|Climate of the Past|Climate Dynamics
Environmental Research Letters|Environmental Research: Climate|Atmospheric Chemistry and Physics|Biogeosciences|Ocean Science|Geoscientific Model Development|Hydrology and Earth System Sciences
Journal of Advances in Modeling Earth Systems|Global Biogeochemical Cycles|Remote Sensing of Environment|Remote Sensing|IEEE Transactions on Geoscience and Remote Sensing|Earth and Planetary Science Letters
Quaternary Science Reviews|Paleoceanography and Paleoclimatology|Permafrost and Periglacial Processes|Cold Regions Science and Technology|Polar Research|Polar Science|Antarctic Science|Arctic, Antarctic, and Alpine Research
Elem Sci Anth|Frontiers in Marine Science|Frontiers in Earth Science|Frontiers in Climate|Progress in Oceanography|Advances in Atmospheric Sciences|International Journal of Climatology|Global and Planetary Change
Quarterly Journal of the Royal Meteorological Society|Weather|Global Change Biology|PLOS Climate|Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences|Natural Hazards and Earth System Sciences"""
JOURNALS = {j.strip().lower() for j in re.split(r"[|\n]", JOURNALS)}
ICE = re.compile(r"sea[- ]ice|ice (sheet|shel|floe|cap|core|edge|zone|cover|loss|stream|tongue|age|drift|thickness|melange)|pack ice|fast ice|iceberg|arctic|antarctic|greenland|southern ocean|glaci|permafrost|cryosph|snow|overturning|\bAMOC\b|polar vortex|"
                 r"polar (region|climate|ocean|night|amplif|warming|low)|thwaites|svalbard|fram strait|barents|beaufort|laptev|kara sea|chukchi", re.I)
NOT = re.compile(r"microb|bacteri|genom|metagen|\bgene\b|genetic|sp\. nov|enzym|proteom|virus|fungal|fungi|\bmars\b|martian|lunar|europa|icy moon|black hole|correction to|corrigendum|erratum|author correction|publisher correction|retract|"
                 r"issue information|editorial|^supplementary material|^comment on|^reply to|zooplankton|seabird|penguin|lichen|moss\b|geopolit|sovereign|peace|military", re.I)
TOPICS = [
    ("arctic", "Arctic sea ice", lambda t: SEA.search(t) and not SOUTH.search(t) or re.search(r"(arctic|beaufort|fram strait|barents|kara sea|laptev|chukchi).*\b(ice|melt pond)", t, re.I) and not SOUTH.search(t) and not LAND.search(t)),
    ("antarctic", "Antarctic sea ice", lambda t: SEA.search(t) and SOUTH.search(t)),
    ("greenland", "Greenland", lambda t: re.search(r"greenland|jakobshavn|petermann|\bNEEM\b|\bEGRIP\b", t, re.I)),
    ("sheet", "Antarctica", lambda t: re.search(r"antarctic|thwaites|pine island|ross ice|ice shel", t, re.I) and not SEA.search(t) and not re.search(r"greenland", t, re.I) or re.search(r"antarctic.*greenland|greenland.*antarctic", t, re.I)),
    ("glaciers", "Glaciers & snow", lambda t: re.search(r"glaci|snow|avalanche", t, re.I) and not re.search(r"greenland|antarctic|thwaites|sea[- ]ice|last glacial|interglacial", t, re.I)),
    ("permafrost", "Permafrost", lambda t: re.search(r"permafrost|thermokarst|active layer", t, re.I)),
    ("climate", "Arctic climate & ocean", lambda t: re.search(r"arctic (?!sea[- ]ice)|atlantic.*overturning|overturning.*atlantic|\bAMOC\b|polar vortex|polar amplif", t, re.I) and not re.search(r"antarctic|permafrost", t, re.I) and not SEA.search(t)),
]
SEA = re.compile(r"sea[- ]ice|pack ice|ice floe|marginal ice zone|melt pond|landfast|fast ice|multiyear ice|multi-year ice", re.I)
SOUTH = re.compile(r"antarctic|southern ocean|weddell|ross sea|amundsen sea|bellingshausen|mcmurdo", re.I)
LAND = re.compile(r"ice sheet|ice shel|glaci|permafrost", re.I)


def plain(text):
    text = re.sub(r"<jats:title>.*?</jats:title>", " ", text or "", flags=re.S)
    text = html.unescape(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</(jats:)?p>", " ", text))))
    return re.sub(r"\s+([,.;:)])", r"\1", re.sub(r"\s+", " ", text)).strip()


def ask(words, kind, since):
    q = {"query.title": words, "filter": f"from-created-date:{since},type:{kind}", "rows": 200, "select": "DOI,title,container-title,created,author,abstract,license,publisher"}
    if kind == "posted-content":
        q["filter"] += ",prefix:10.5194"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(q), headers={"User-Agent": AGENT}), timeout=90) as r:
                return json.load(r)["message"]["items"]
        except Exception as e:
            print(f"[research] {words}: {e}")
            time.sleep(5 * (i + 1))
    return []


def topics_of(title):
    return [] if NOT.search(title) else [k for k, _, test in TOPICS if test(title)]


def short(text, most=1500):
    """At most this long, ending after a whole sentence."""
    if len(text) <= most:
        return text
    ends = [m.end() for m in re.finditer(r"[a-z0-9)%][.!?](?=\s)", text[:most])]
    return text[:ends[-1]] if ends and ends[-1] > 300 else text[:most].rsplit(" ", 1)[0] + "…"


def paper(w, preprint):
    title = plain((w.get("title") or [""])[0])
    journal = "EGUsphere" if preprint else plain((w.get("container-title") or [""])[0])
    if len(title) < 15 or not ICE.search(title) or NOT.search(title) or (not preprint and journal.lower() not in JOURNALS):
        return None
    topics = topics_of(title)
    if not topics:
        return None
    cc = next((l["URL"] for l in w.get("license", []) if "creativecommons.org" in l["URL"]), "")
    names = [" ".join(x for x in (a.get("given", ""), a.get("family", "")) if x) or a.get("name", "") for a in w.get("author", [])]
    d = {"doi": w["DOI"], "title": title, "journal": journal, "date": w["created"]["date-time"][:10], "authors": [n for n in names if n][:12], "more": max(0, len(names) - 12), "topics": topics}
    if preprint:
        d["preprint"] = True
    if cc:
        d["licence"] = cc.replace("http://", "https://")
        text = plain(w.get("abstract"))
        text = re.sub(r"^(Abstract|Summary)[.:]?\s*", "", text)
        if len(text) > 120:
            d["summary"] = short(text)
    return d


def main():
    try:
        old = {p["doi"]: p for p in json.loads(OUT.read_text())["papers"]}
    except Exception:
        old = {}
    today, new, asked = dt.date.today(), {}, 0
    since = (today - dt.timedelta(days=LOOK if old else KEEP)).isoformat()
    for words in ASK:
        for kind in ("journal-article", "posted-content"):
            got = ask(words, kind, since)
            asked += bool(got)
            for w in got:
                p = paper(w, kind == "posted-content")
                if p:
                    new[p["doi"]] = p
            time.sleep(1)
    if asked < len(ASK) / 2:
        print("[research] Crossref hardly answered, the list stays as it was")
        return
    papers = {**{k: {**p, "topics": topics_of(p["title"])} for k, p in old.items()}, **new}      # the topics again, so a changed rule counts for old papers too
    papers = {k: p for k, p in papers.items() if p["topics"]}
    edge = (today - dt.timedelta(days=KEEP)).isoformat()
    # a discussion paper goes when the finished paper is there
    done = {re.sub(r"\W+", "", p["title"].lower()) for p in papers.values() if not p.get("preprint")}
    keep = [p for p in papers.values() if p["date"] >= edge and not (p.get("preprint") and re.sub(r"\W+", "", p["title"].lower()) in done)]
    keep.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    OUT.write_text(json.dumps({"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "topics": {k: n for k, n, _ in TOPICS}, "papers": keep}, indent=1, ensure_ascii=False))
    print(f"[research] {len(keep)} papers ({len(set(new) - set(old))} new), {sum('summary' in p for p in keep)} with a summary, {sum(bool(p.get('preprint')) for p in keep)} preprints; " + ", ".join(f"{n} {sum(k in p['topics'] for p in keep)}" for k, n, _ in TOPICS))


if __name__ == "__main__":
    main()
