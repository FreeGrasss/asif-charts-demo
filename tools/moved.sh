#!/usr/bin/env bash
# The site lives at https://asif-charts.github.io since 25 December 2026 (repository asif-charts/asif-charts.github.io). This keeps the old address alive for the links on the forum:
# every page sends people on to the same page there, with everything behind the # and the ?, and the charts are copied once a day, so that a chart in an old post stays fresh.
# Run by .github/workflows/moved.yml. The result is the branch "site", always one commit.
set -euo pipefail
NEW=https://asif-charts.github.io; T=$(mktemp -d)
git clone -q --depth 1 -b site https://github.com/asif-charts/asif-charts.github.io.git "$T/w"
cd "$T/w"; rm -rf .git .github .gitignore
[ -f index.html ] && [ "$(ls *.html | wc -l)" -gt 25 ] && [ -d charts ] || { echo "::error::the new site does not look complete, nothing changed"; exit 1; }
page() { local to=$1; [ "$to" = index.html ] && to=""; cat <<H
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ASIF Charts has moved</title>
<link rel="canonical" href="$NEW/$to"><script>location.replace("$NEW/$to" + location.search + location.hash)</script><meta http-equiv="refresh" content="1; url=$NEW/$to">
<style>body{font:18px/1.6 system-ui,sans-serif;max-width:34rem;margin:18vh auto;padding:0 1.2rem;color:#13293d}</style></head>
<body><p>This page has moved to <a href="$NEW/$to">asif-charts.github.io/$to</a>.</p></body></html>
H
}
for f in *.html; do page "$f" > "$T/p"; mv "$T/p" "$f"; done
page "" > 404.html; touch .nojekyll
git init -q -b site; git add -A; git -c user.name=asif-charts-bot -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -qm "Moved to $NEW (charts of $(cat charts/updated.txt))"
echo "$(git ls-files | wc -l) files, $(du -sh --exclude=.git . | cut -f1)"
if [ "${1:-}" = push ]; then git push -q -f "$2" site:site; echo "saved"; fi
echo "$T/w" > /tmp/moved_dir
