#!/usr/bin/env python3
"""Rewrites the site menu on every page. Edit MENU below, then run:
    python3 tools/update_nav.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

# (label, page) for a plain link, or (label, [(label, page), ...]) for a drop-down group
MENU = [
    ("This season", "index.html"),
    ("Highlights", "highlights.html"),
    ("Weather", "weather.html"),
    ("The globe", "globe.html"),
    ("Charts", [
        ("Sea ice", None),                                  # None: a small heading in the menu
        ("Daily extent &amp; area", "charts.html"),
        ("Regional seas", "regional.html"),
        ("Global sea ice", "global.html"),
        ("Lows &amp; highs", "records.html"),
        ("Volume &amp; thickness", "volume.html"),
        ("Ice maps", "maps.html"),
        ("HYCOM", "hycom.html"),
        ("Drifting buoys", "buoys.html"),
        ("Temperature &amp; snow", None),
        ("Arctic temperature", "temperature.html"),
        ("Snow &amp; Greenland", "snow.html"),
        ("Climate", None),
        ("World temperature", "world.html"),
        ("Greenhouse gases", "climate.html"),
        ("Climate history", "history.html"),
    ]),
    ("Topics", [
        ("Map of the Arctic", "map.html"),
        ("Antarctica", "antarctica.html"),
        ("Glaciers &amp; ice sheets", "glaciers.html"),
        ("El Niño &amp; La Niña", "enso.html"),
        ("Drought, fire &amp; floods", "drought.html"),
        ("Tara Polar Station", "tara.html"),
        ("Webcams", "webcams.html"),
    ]),
    ("News &amp; research", "news.html"),
    ("About", [
        ("Recent changes", "changes.html"),
        ("Checks &amp; corrections", "check.html"),
        ("Why the numbers differ", "differences.html"),
        ("Glossary", "glossary.html"),
        ("Help out &amp; requests", "contribute.html"),
        ("Download the data", "data.html"),
        ("Links &amp; sources", "links.html"),
        ("Forum search", "forum.html"),
    ]),
]


def href(page):
    return "./" if page == "index.html" else page


def nav_for(current):
    parts = []
    for label, target in MENU:
        if isinstance(target, str):
            active = ' class="active"' if target == current else ""
            parts.append(f'<a href="{href(target)}"{active}>{label}</a>')
        else:
            inside = any(p == current for _, p in target)
            link = lambda l, p: f'<span class="nav-head">{l}</span>' if p is None else f'<a href="{href(p)}"{" class=\"active\"" if p == current else ""}>{l}</a>'
            heads = [i for i, (_, p) in enumerate(target) if p is None]
            if len(heads) > 1:                              # with headings: two columns, the first group beside the others
                items = "".join(f'<div class="nav-col">{"".join(link(*q) for q in part)}</div>' for part in (target[:heads[1]], target[heads[1]:]))
            else:
                items = "".join(link(*q) for q in target)
            parts.append(f'<details class="nav-group{" active" if inside else ""}"><summary>{label}</summary><div class="nav-menu{" two" if len(heads) > 1 else ""}">{items}</div></details>')
    return '<div><nav class="site-nav" aria-label="Site menu">' + "".join(parts) + "</nav></div>"


def pages():
    for label, target in MENU:
        if isinstance(target, str):
            yield target
        else:
            yield from (p for _, p in target if p)


def main():
    for page in pages():
        f = ROOT / page
        if not f.exists():
            print(f"skip {page} (not found)")
            continue
        html = f.read_text()
        new, n = re.subn(r'<div><nav class="site-nav".*?</nav></div>', nav_for(page), html, flags=re.S)
        f.write_text(new)
        print(f"{page}: {'updated' if n else 'no menu found'}")


if __name__ == "__main__":
    main()
