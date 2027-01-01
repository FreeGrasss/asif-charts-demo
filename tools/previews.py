#!/usr/bin/env python3
"""The picture and the words that Twitter, Facebook, WhatsApp and others show with a link to the site (Freegrass, 28 December 2026: "Why do I only get a link on twitter instead of a preview?").
    python3 tools/previews.py
1. assets/cards/<name>.jpg, 1200 x 630: a picture with a title. 2. The lines between the two marks in the head of every page (title and description are those of the page itself).
3. story/<key>.html: a short link for every story in data/stories.json, https://asif-charts.github.io/story/methane, with its own picture; people go straight on to the story. Services like Twitter read no scripts, so one page can't have a picture per story.
Run it after a new page or a new story. Needs Pillow and the letters Inter (fonts-inter)."""
import html, json, pathlib, re
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parent.parent; SITE = "https://asif-charts.github.io/"; W, H = 1200, 630; (R / "assets/cards").mkdir(exist_ok=True); (R / "story").mkdir(exist_ok=True)
F = lambda s, w="Bold": ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{w}.otf", s)
CARDS = {"home": ("assets/stories/arctic.webp", "The Arctic, day by day", "Sea ice, weather and climate, straight from the measurements"), "globe": ("assets/earthrise-card.webp", "Our tiny blue dot", "The ice, the sea, the weather and the climate on one globe that tells you stories"),
         "weather": ("assets/hits/weather.webp", "Weather map", "The wind of the whole Earth, now and for the days to come"), "hycom": ("assets/hits/hycom.webp", "How thick is the ice?", "HYCOM, the ice and ocean model of the US Navy, with its forecast"),
         "map": ("assets/hits/map.webp", "Map of the Arctic", "More than 1,000 names, the real currents, and a story behind each"), "antarctica": ("assets/hits/antarctica.webp", "Antarctica", "The ice around the coldest place on Earth"), "stories": ("assets/stories/bering.webp", "Stories", "What is happening to the Earth, told with real measurements")}
PAGE = {"earth": "globe", "weather": "weather", "hycom": "hycom", "map": "map", "antarctica": "antarctica", "stories": "stories", "enso": "elnino", "atlantification": "barents"}      # all other pages: home


def wrap(d, text, font, width):
    out = [""]
    for w in text.split():
        t = (out[-1] + " " + w).strip()
        if d.textlength(t, font=font) <= width or not out[-1]: out[-1] = t
        else: out.append(w)
    return out


def card(name, pic, title, say, play=False):
    m = Image.open(R / pic).convert("RGB"); k = max(W / m.width, H / m.height); m = m.resize((round(m.width * k), round(m.height * k)), Image.LANCZOS); x, y = (m.width - W) // 2, (m.height - H) // 3; m = m.crop((x, y, x + W, y + H))
    g = Image.new("L", (1, H)); [g.putpixel((0, i), round(235 * min(1, max(0, (i - H * .38) / (H * .42))) ** 1.1)) for i in range(H)]; m.paste(Image.new("RGB", (W, H), "#07131f"), (0, 0), g.resize((W, H))); d = ImageDraw.Draw(m, "RGBA")
    big, small = F(66), F(30, "Medium"); T, S = wrap(d, title, big, W - 120), wrap(d, say, small, W - 120)[:2]; y = H - 48 - len(S) * 40 - len(T) * 74
    for t in T: d.text((60, y), t, font=big, fill="white"); y += 74
    y += 8
    for t in S: d.text((60, y), t, font=small, fill="#c4d6e2"); y += 40
    s = "asif-charts.github.io"; n = d.textlength(s, font=F(24)); d.rounded_rectangle((W - n - 84, 32, W - 36, 78), 23, fill=(7, 19, 31, 200)); d.text((W - n - 60, 41), s, font=F(24), fill="white")
    if play: c = (W // 2, 205); d.ellipse((c[0] - 58, c[1] - 58, c[0] + 58, c[1] + 58), fill=(255, 122, 61, 240)); d.polygon([(c[0] - 18, c[1] - 28), (c[0] - 18, c[1] + 28), (c[0] + 32, c[1])], fill="white")
    m.save(R / f"assets/cards/{name}.jpg", quality=84, optimize=True)


def lines(url, title, say, pic):
    q = lambda s: html.escape(html.unescape(s), quote=True)
    return "\n".join([f'<meta property="og:site_name" content="ASIF Charts">', '<meta property="og:type" content="website">', f'<meta property="og:url" content="{SITE}{url}">', f'<meta property="og:title" content="{q(title)}">', f'<meta property="og:description" content="{q(say)}">', f'<meta property="og:image" content="{SITE}assets/cards/{pic}.jpg?v=5">', '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">', f'<meta property="og:image:alt" content="{q(title)}">',
                      '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{q(title)}">', f'<meta name="twitter:description" content="{q(say)}">', f'<meta name="twitter:image" content="{SITE}assets/cards/{pic}.jpg?v=5">'])


for n, v in CARDS.items(): card(n, *v)
L = json.loads((R / "data/stories.json").read_text())["stories"]
L.append({"key": "tour", "title": "Let the globe show you around", "say": "Two and a half minutes: everything you can do with our tiny blue dot", "href": "earth.html?story=tour", "pic": "assets/earthrise-card.webp"})      # the tour is no story, but it has a short link
for s in L:
    card(s["key"], s.get("pic", f"assets/stories/{s['key']}.webp"), s["title"], s["say"], True); to = "../" + s["href"]
    (R / f"story/{s['key']}.html").write_text(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(s['title'])} | ASIF Charts</title>
<meta name="description" content="{html.escape(s['say'], quote=True)}">
{lines('story/' + s['key'], s['title'], s['say'], s['key'])}
<link rel="icon" href="../favicon.ico" sizes="any">
<script>location.replace({json.dumps(to)});</script>
</head>
<body style="background:#07131f;color:#fff;font-family:system-ui,sans-serif;text-align:center;padding:4rem 1rem"><p><a style="color:#ff9b6b" href="{to}">{html.escape(s['title'])}</a></p></body>
</html>
""", encoding="utf-8")
A, Z = "<!-- preview: tools/previews.py -->", "<!-- /preview -->"; n = 0
for p in sorted(R.glob("*.html")):
    t = p.read_text(encoding="utf-8"); a, b = re.search(r"<title>(.*?)</title>", t, re.S), re.search(r'<meta name="description" content="(.*?)">', t, re.S); t = re.sub(re.escape(A) + r".*?" + re.escape(Z) + r"\n?", "", t, flags=re.S)
    if not a or not b: print("left out (no title or description):", p.name); continue
    say = html.unescape(b[1]); say = say if len(say) < 200 else say[:197].rsplit(" ", 1)[0] + "…"
    t = t.replace(b[0], f"{b[0]}\n{A}\n{lines('' if p.stem == 'index' else p.name, html.unescape(a[1]).replace(' | ASIF Charts', ''), say, PAGE.get(p.stem, 'home'))}\n{Z}", 1); p.write_text(t, encoding="utf-8"); n += 1
print(n, "pages,", len(L), "stories")
