#!/usr/bin/env python3
"""Upload Freegrass's animations to the asif-gifs repository, replacing yesterday's.

Run it on the PC after making the GIFs (double-click, or from a scheduled task).
- Takes every .gif in GIF_FOLDER (set below).
- Makes a small still image of each (the first frame) for the forum and the site.
- Replaces everything in the asif-gifs repository with ONE fresh commit, so old GIFs
  don't pile up in the history: the repository only ever holds today's files.

One-time setup (no passwords in chats, please):
1. Make a token: github.com > Settings > Developer settings > Fine-grained tokens >
   Generate new token (https://github.com/settings/personal-access-tokens/new).
   Repository access: only FreeGrasss/asif-gifs.
   Permissions: Contents = Read and write. Copy the token.
2. Paste it into a file called  token.txt  next to this script. Nothing else in it.
3. pip install requests pillow
"""
import base64
import datetime as dt
import io
import json
import sys
from pathlib import Path

import requests
from PIL import Image

GIF_FOLDER = Path(__file__).parent             # the WeatherGIFs folder: the GIF generator saves its GIFs here
MAX_AGE_HOURS = 30                              # only upload GIFs made in the last 30 hours (older ones stay on your PC)
REPO = "FreeGrasss/asif-gifs"
BRANCH = "main"
MAX_MB = 95                                     # GitHub refuses files over 100 MB
API = "https://api.github.com"


def main():
    token_file = Path(__file__).parent / "token.txt"
    if not token_file.exists():
        print("No token.txt next to this script. See the setup notes at the top of the file.")
        input("Press Enter to close...")
        sys.exit(1)
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token_file.read_text().strip()}",
                      "Accept": "application/vnd.github+json"})

    newest = dt.datetime.now().timestamp() - MAX_AGE_HOURS * 3600
    gifs = sorted(g for g in GIF_FOLDER.glob("*.gif") if g.stat().st_mtime >= newest)
    if not gifs:
        sys.exit(f"No GIFs from the last {MAX_AGE_HOURS} hours in {GIF_FOLDER}")
    tree, index = [], []

    def blob(data):
        r = s.post(f"{API}/repos/{REPO}/git/blobs",
                   json={"content": base64.b64encode(data).decode(), "encoding": "base64"}, timeout=600)
        r.raise_for_status()
        return r.json()["sha"]

    for g in gifs:
        mb = g.stat().st_size / 1e6
        if mb > MAX_MB:
            print(f"SKIPPED {g.name}: {mb:.0f} MB is over GitHub's limit")
            continue
        print(f"Uploading {g.name} ({mb:.1f} MB)...")
        tree.append({"path": g.name, "mode": "100644", "type": "blob", "sha": blob(g.read_bytes())})
        im = Image.open(g)
        frames = getattr(im, "n_frames", 1)
        still = io.BytesIO()
        first = im.convert("RGB")
        first.thumbnail((1280, 1280))
        first.save(still, "JPEG", quality=85)
        still_name = g.stem + ".jpg"
        tree.append({"path": still_name, "mode": "100644", "type": "blob", "sha": blob(still.getvalue())})
        index.append({"file": g.name, "still": still_name, "title": g.stem.replace("_", " "),
                      "mb": round(mb, 1), "frames": frames, "width": im.width, "height": im.height,
                      "updated": dt.datetime.fromtimestamp(g.stat().st_mtime).isoformat(timespec="minutes")})

    index_json = json.dumps({"updated": dt.datetime.now().isoformat(timespec="minutes"), "items": index}, indent=1)
    tree.append({"path": "index.json", "mode": "100644", "type": "blob", "sha": blob(index_json.encode())})
    readme = ("# ASIF animations\n\nFull-quality Arctic weather animations by Freegrass, shown on "
              "[ASIF Charts](https://freegrasss.github.io/asif-charts-demo/).\nReplaced every day; "
              "the archive is on YouTube. This repository keeps no history on purpose.\n")
    tree.append({"path": "README.md", "mode": "100644", "type": "blob", "sha": blob(readme.encode())})

    r = s.post(f"{API}/repos/{REPO}/git/trees", json={"tree": tree}, timeout=120); r.raise_for_status()
    # A commit without a parent: the old files and their history are dropped.
    r = s.post(f"{API}/repos/{REPO}/git/commits",
               json={"message": f"Animations of {dt.date.today()}", "tree": r.json()["sha"], "parents": []}, timeout=120)
    r.raise_for_status()
    r = s.patch(f"{API}/repos/{REPO}/git/refs/heads/{BRANCH}", json={"sha": r.json()["sha"], "force": True}, timeout=120)
    r.raise_for_status()
    print(f"Done: {len(index)} animations online. They appear on the site within a few minutes.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Something went wrong: {e}")
    input("Press Enter to close...")
