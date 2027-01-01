#!/usr/bin/env python3
"""
A list of every thread on the Arctic Sea Ice Forum, for forum.html: title, board, replies, views, who started it, last post.

Reads only the public pages of the boards, which the forum's robots.txt allows (board pages yes, anything with 'action' no),
with a pause of two seconds between pages. The first time all pages of all boards, afterwards only the newest pages of each board,
until a page brings nothing new; once a week everything again, so views and moved threads stay right.
No posts are copied: to look inside posts the forum's owner has to agree first.
Writes data/forum-threads.json: {updated, full, boards: {id: name}, threads: [[id, title, board, replies, views, started by, last post, first seen]]}
and data/forum-views.json: the views and replies of the active threads on the last days, to find what is read most this week.
"""
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
OUT, DAYS = DATA / "forum-threads.json", DATA / "forum-views.json"
BASE = "https://forum.arctic-sea-ice.net/index.php"
UA = {"User-Agent": "ASIF-Charts (companion site of the forum; github.com/asif-charts/asif-charts.github.io)"}
PAUSE, KEEP = 2, 9
ZONE = dt.timezone.utc


def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            err = e
            time.sleep(10 * (i + 1))
    raise RuntimeError(f"{url}: {err}")


def when(text, now):
    """'Today at 02:47:42 PM', 'Yesterday at ...' or 'December 20, 2026, 08:12:10 PM'."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()
    m = re.match(r"(Today|Yesterday) at (.+)", text)
    if m:
        day = now.date() - dt.timedelta(days=m[1] == "Yesterday")
        return f"{day} {dt.datetime.strptime(m[2], '%I:%M:%S %p'):%H:%M}"
    for f in ("%B %d, %Y, %I:%M:%S %p", "%b %d, %Y, %I:%M:%S %p", "%B %d, %Y, %I:%M %p"):
        try:
            return f"{dt.datetime.strptime(text, f):%Y-%m-%d %H:%M}"
        except ValueError:
            pass
    return ""


def plain(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


def boards_of(page):
    out = {}
    for i, name in re.findall(r'href="[^"]*/board,(\d+)\.0\.html[^"]*"[^>]*>(.*?)</a>', page, re.S):
        if plain(name) and not plain(name).isdigit():
            out.setdefault(int(i), plain(name))
    return out


def threads_of(page, board, now):
    out = []
    for part in re.split(r'<div class="windowbg', page)[1:]:
        t = re.search(r'id="msg_\d+"><a href="[^"]*/topic,(\d+)\.0\.html[^"]*">(.*?)</a>', part, re.S)
        n = re.search(r"Replies:\s*([\d,]+)<br\s*/?>\s*Views:\s*([\d,]+)", part)
        if not t or not n:
            continue
        by = re.search(r"Started by\s*(.*?)\s*</p>", part, re.S)
        last = re.search(r'class="lastpost">\s*<p>\s*<a[^>]*>(.*?)</a>', part, re.S)
        out.append([int(t[1]), plain(t[2]), board, int(n[1].replace(",", "")), int(n[2].replace(",", "")), plain(by[1]) if by else "", when(last[1], now) if last else ""])
    return out


def main():
    now = dt.datetime.now(ZONE)
    try:
        old = json.loads(OUT.read_text())
    except Exception:
        old = {"threads": [], "full": "", "boards": {}}
    seen = {t[0]: t for t in old["threads"]}
    full = "--full" in sys.argv or not old["full"] or (now.date() - dt.date.fromisoformat(old["full"])).days >= 7
    todo = boards_of(get(BASE))
    if len(todo) < 5:
        print("[forum index] the list of boards was not found, nothing changed")
        return
    names, pages, fresh = {}, 0, {}
    queue = list(todo.items())
    while queue:
        b, name = queue.pop(0)
        if b in names:
            continue
        names[b] = name
        start = 0
        while True:
            time.sleep(PAUSE)
            page = get(f"{BASE}/board,{b}.{start}.html")
            pages += 1
            if start == 0:
                queue += [q for q in boards_of(page).items() if q[0] not in names and f'id="board_{q[0]}"' in page]      # boards inside a board
            got = threads_of(page, b, now)
            new = [t for t in got if t[0] not in fresh and (t[0] not in seen or seen[t[0]][3] != t[3] or seen[t[0]][6] != t[6])]
            for t in got:
                fresh[t[0]] = t
            ends = [int(x) for x in re.findall(rf"/board,{b}\.(\d+)\.html", page)]
            start += 20
            if not got or start > max(ends + [0]) or (not full and not new) or pages > 700:
                break
    day = f"{now:%Y-%m-%d}"
    all_ = {} if full and pages <= 700 else dict(seen)
    for i, t in fresh.items():
        all_[i] = t
    rows = sorted(all_.values(), key=lambda t: t[6], reverse=True)
    OUT.write_text(json.dumps({"updated": f"{now:%Y-%m-%d %H:%M} UTC", "full": day if full else old["full"], "boards": {**old.get("boards", {}), **{str(k): v for k, v in names.items()}}, "threads": [t[:7] for t in rows]},
                              ensure_ascii=False, separators=(",", ":")).replace('],[', '],\n['))
    # views day by day of what moves, to see what is read most
    try:
        days = json.loads(DAYS.read_text())
    except Exception:
        days = {}
    days.setdefault(day, {i: [t[3], t[4]] for i, t in ((str(i), t) for i, t in fresh.items()) if t[6][:10] >= f"{now - dt.timedelta(days=30):%Y-%m-%d}"})
    days = {k: v for k, v in days.items() if k >= f"{now - dt.timedelta(days=KEEP):%Y-%m-%d}"}
    DAYS.write_text(json.dumps(days, separators=(",", ":")))
    print(f"[forum index] {'everything' if full else 'the newest pages'}: {pages} pages, {len(names)} boards, {len(rows)} threads; no date for {sum(not t[6] for t in rows)}")
    print("[forum index] most read:", [(t[1], t[4]) for t in sorted(rows, key=lambda t: -t[4])[:5]])


if __name__ == "__main__":
    main()
