"""One-off: list every image on the old ASIG Google Site, download copies to look at,
and test whether the original sources still answer. Output goes to asig/ (try branch only)."""
import html, json, re, urllib.request
from pathlib import Path
OUT = Path("asig"); OUT.mkdir(exist_ok=True)
PAGES = ["home", "concentration-maps", "forecasts", "forecasts2", "longterm", "regional", "webcams"]
UA = {"User-Agent": "Mozilla/5.0 (ASIF Charts inventory)"}
def get(u, n=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
            return r.status, r.headers.get("Content-Type", ""), r.headers.get("Last-Modified", ""), r.read(n)
    except urllib.error.HTTPError as e:
        return e.code, "", "", b""
    except Exception as e:
        return str(e)[:60], "", "", b""
items = []
for p in PAGES:
    st, _, _, body = get(f"https://sites.google.com/view/asigraphs/{p}")
    h = body.decode("utf-8", "ignore")
    # walk the page in order: headings, links and images
    for m in re.finditer(r'<h[1-4][^>]*>(.*?)</h[1-4]>|<img[^>]+>|<a [^>]*href="([^"]+)"', h, re.S):
        if m.group(0).startswith("<h"):
            items.append({"page": p, "heading": re.sub("<[^>]+>", "", html.unescape(m.group(1))).strip()[:80]})
        elif m.group(0).startswith("<img"):
            tag = m.group(0)
            src = re.search(r'src="([^"]+)"', tag); alt = re.search(r'alt="([^"]*)"', tag)
            if src and "googleusercontent" in src.group(1) or (src and "sitesv-images" in src.group(1)):
                items.append({"page": p, "img": html.unescape(src.group(1)), "alt": html.unescape(alt.group(1)) if alt else ""})
        else:
            href = html.unescape(m.group(2))
            q = re.search(r"[?&]q=([^&]+)", href)
            if q: href = urllib.request.unquote(q.group(1))
            if href.startswith("http") and "google.com" not in href:
                items.append({"page": p, "link": href})
n = 0
for it in items:
    if "img" in it:
        n += 1
        import time
        for u in (it["img"], it["img"].split("=w")[0] + "=w900", it["img"].split("=")[0]):
            st, ct, lm, data = get(u)
            if data:
                break
            time.sleep(2)
        it["status"] = st
        time.sleep(0.5)
        it["file"] = f"{n:03d}_{it['page']}.png"
        (OUT / it["file"]).write_bytes(data)
        if it["alt"].startswith("http"):
            s2, ct2, lm2, _ = get(it["alt"], 2000)
            it["alt_status"] = f"{s2} {ct2} {lm2}"
links = sorted({it["link"] for it in items if "link" in it})
import os
if not os.environ.get("SKIP_LINKS"):
    for l in links:
        st, ct, lm, _ = get(l, 2000)
        print("LINK", st, lm, l)
(OUT / "inventory.json").write_text(json.dumps(items, indent=1))
for it in items:
    if "heading" in it: print("##", it["page"], "|", it["heading"])
    elif "img" in it: print("IMG", it["file"], it.get("status"), "| alt:", it["alt"][:120], "|", it.get("alt_status", ""))
