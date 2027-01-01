"""Tells Bing and the other search engines that take part in IndexNow (indexnow.org; ChatGPT searches with Bing) which pages are new or changed. No account needed: the key stands in ef405acc497e7506d973faedb908c59d.txt on the site, in the open, that is how it works.
    python3 tools/tell.py all            every page of the sitemap (once; after a big change or a new address)
    python3 tools/tell.py <commit>       only the pages that changed since that commit; a new ?v= behind a script or style sheet does not count
Only for real changes, never every day: a search engine that hears us for nothing stops listening. Google takes no part in this; it reads sitemap.xml. Workflow: tell.yml. Freegrass, 1 January 2027: "do what you get to get us noticed"."""
import json, re, subprocess, sys, urllib.error, urllib.request
KEY = "ef405acc497e7506d973faedb908c59d"; U = re.findall(r"<loc>([^<]*)</loc>", open("sitemap.xml", encoding="utf-8").read()); HOME = U[0]; HOST = HOME.split("/")[2]
what = sys.argv[1] if len(sys.argv) > 1 else "all"
if what != "all":
    new = subprocess.run(["git", "diff", "--name-only", what, "HEAD", "--", "*.html"], capture_output=True, text=True, check=True).stdout.split()
    new = [f for f in new if subprocess.run(["git", "diff", "--quiet", r"-I\?v=", what, "HEAD", "--", f]).returncode]
    U = [u for u in U if (u[len(HOME):] or "index.html") in new]
if not U: print("nothing new to tell"); sys.exit()
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asif-charts.github.io"}), timeout=30)
assert get(f"{HOME}{KEY}.txt").read().decode().strip() == KEY, "the key is not on the site"
for u in U: assert get(u).status == 200, u
q = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{HOME}{KEY}.txt", "urlList": U}).encode(), {"Content-Type": "application/json; charset=utf-8"})
try: a = urllib.request.urlopen(q, timeout=60); print("told", len(U), "pages, answer", a.status, *U, sep="\n")
except urllib.error.HTTPError as x: print(f"::warning::IndexNow answered {x.code}: {x.read()[:300]}")
