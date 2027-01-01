#!/usr/bin/env python3
"""Rewrites the site menu on every page. Edit MENU below, then run:
    python3 tools/update_nav.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

# (label, page) for a plain link, or (label, [(label, page), ...]) for a drop-down group
MENU = [
    ("Home", "index.html"),
    ("Our tiny blue dot", "earth.html"),                    # a button of its own, once (Freegrass, 30 December 2026, 22:03: "blue dot as only link in the top of the menu? 3 times is too much")
    ("Sea ice", [
        ("Numbers", None),                                  # None: a small heading in the menu
        ("Daily extent &amp; area", "charts.html"),
        ("Regional seas", "regional.html"),
        ("Lows &amp; highs", "records.html"),
        ("Antarctica &amp; global", "antarctica.html"),
        ("Maps &amp; thickness", None),
        ("Ice maps", "maps.html"),
        ("Radar close-up", "radar.html"),
        ("HYCOM", "hycom.html"),
        ("Under the sea", "under.html"),
        ("Atlantification", "atlantification.html"),
        ("Volume &amp; thickness", "volume.html"),
        ("Drifting buoys", "buoys.html"),
    ]),
    ("Weather", [
        ("Weather map &amp; forecast", "weather.html"),
        ("Arctic temperature &amp; snow", "temperature.html"),
        ("Webcams", "webcams.html"),
    ]),
    ("Climate", [
        ("World temperature", "world.html"),
        ("Greenhouse gases", "climate.html"),
        ("El Niño &amp; La Niña", "enso.html"),
        ("Climate history", "history.html"),
        ("Glaciers &amp; ice sheets", "glaciers.html"),
        ("Rivers &amp; fire", "drought.html"),
    ]),
    ("News<span class=\"nv-w\"> &amp; research</span>", "news.html"),      # on a phone only "News", so the menu stays two rows
    ("More", [
        ("To explore", None),
        ("Map of the Arctic", "map.html"),                  # always first here (Freegrass, 30 December 2026: "I think it's gonna become our best people drawer")
        ("Stories", "stories.html"),                        # Freegrass, 30 December 2026: "Maybe add it to More?"
        ("Highlights", "highlights.html"),
        ("Tara Polar Station", "tara.html"),
        ("Glossary", "glossary.html"),
        ("Forum search", "forum.html"),
        ("About this site", None),
        ("Recent changes", "changes.html"),
        ("Checks &amp; corrections", "check.html"),
        ("Why the numbers differ", "differences.html"),
        ("Help out &amp; requests", "contribute.html"),
        ("Download the data", "data.html"),
        ("Links &amp; sources", "links.html"),
    ]),
]

# pages that get the menu but are not in it
HIDDEN = []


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
    yield from HIDDEN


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
