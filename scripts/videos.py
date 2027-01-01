#!/usr/bin/env python3
"""Collects the latest videos from the YouTube channels in data/videos-config.json
and writes data/videos.json for the Videos page.

YouTube publishes a public feed of every channel's latest uploads, so new videos
appear on the site automatically after the next update. No YouTube account or key needed.
"""
import json
import pathlib
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily update)"}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "media": "http://search.yahoo.com/mrss/"}


def main():
    cfg = json.loads((ROOT / "data" / "videos-config.json").read_text())
    videos = []
    for ch in cfg.get("channels", []):
        cid = (ch.get("channel_id") or "").strip()
        if not cid:
            continue
        try:
            url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                root = ET.fromstring(r.read())
            for e in root.findall("a:entry", NS):
                videos.append({
                    "id": e.findtext("yt:videoId", namespaces=NS),
                    "title": e.findtext("a:title", namespaces=NS),
                    "date": (e.findtext("a:published", namespaces=NS) or "")[:10],
                    "channel": ch.get("name") or e.findtext("a:author/a:name", namespaces=NS),
                    "description": (e.findtext("media:group/media:description", namespaces=NS) or "")[:400],
                })
            print(f"[videos] {ch.get('name')}: ok")
        except Exception as ex:
            print(f"[videos] {ch.get('name')} failed: {ex}")
    old = []
    try:
        old = json.loads((ROOT / "data" / "videos.json").read_text()).get("videos", [])
    except Exception:
        pass
    videos = sorted({v["id"]: v for v in old + videos if v.get("id")}.values(), key=lambda v: v["date"], reverse=True)[:60]
    (ROOT / "data" / "videos.json").write_text(json.dumps({"videos": videos}, indent=1, ensure_ascii=False))
    print(f"[videos] {len(videos)} videos")


if __name__ == "__main__":
    main()
