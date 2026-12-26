#!/usr/bin/env bash
# The website and its history (25 December 2026).
#   main   what people write: pages, scripts, texts, lists. Its history is kept.
#   site   the whole website: main (without .github) plus everything the scripts make (GEN below). Always one single commit that is replaced, so old charts never pile up.
#          GitHub Pages shows this branch.
#   backup, backup-month   a copy of site, made every week and every month (backup.yml).
#
#   bash tools/site.sh get               puts the generated files of the website in the working folder (git ignores them there)
#   bash tools/site.sh changed           lists the generated files that are different since "get"
#   bash tools/site.sh put "message"     saves what changed since "get", on top of the newest main and the newest site
#   bash tools/site.sh publish           after a change in main: the website again, with the same charts
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.quotePath GIT_CONFIG_VALUE_0=false
SITE=${SITE_BRANCH:-site}; MAIN=${MAIN_BRANCH:-main}
GEN=(charts data/reading.json data/highlights.json data/news_previews.json data/sources.json data/forum.json data/forum-threads.json data/forum-views.json data/threads.json data/research.json data/webcams.json data/shared.json data/arrivals.json data/videos.json)
START=refs/site/start
index() { GIT_INDEX_FILE="$TMP/index" git "$@"; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fetch() { git fetch -q --depth 1 origin "+refs/heads/$1:refs/site/$1"; }
# only the generated files of a commit, as "mode type sha<tab>path"
made() { git ls-tree -r "$1" -- "${GEN[@]}"; }
mine() {      # the tree of the generated files as they are in the working folder now
  rm -f "$TMP/index"; index read-tree "$START"; local have=(); for g in "${GEN[@]}"; do [ -e "$g" ] && have+=("$g"); done
  index add -f -A -- "${have[@]}" ':(exclude)charts/hycom/days' ':(exclude,glob)charts/maps/cache/_*.nc' ':(exclude,glob)**/__pycache__/**'; index write-tree; }
differences() { git diff-tree -r --no-renames "$START^{tree}" "$1" -- "${GEN[@]}"; }

case "${1:-}" in
  get)
    fetch "$SITE"; git update-ref "$START" "refs/site/$SITE"; git archive "$START" "${GEN[@]}" | tar -x; echo "[site] the charts of $(git show "$START:charts/updated.txt")";;
  changed)
    differences "$(mine)" | awk -F'\t' '$1 !~ / D$/ {print $2}';;
  put|publish)
    : > "$TMP/changes"
    if [ "$1" = put ]; then differences "$(mine)" > "$TMP/changes"; [ -s "$TMP/changes" ] || { echo "[site] nothing new"; exit 0; }; fi
    other=$(git status --porcelain | head -5); [ "$1" = put ] && [ -n "$other" ] && echo "::warning::changed, but not a generated file, so not saved (add it to GEN in tools/site.sh?): $other"
    for n in 1 2 3 4 5 6 7 8; do
      fetch "$MAIN"; fetch "$SITE"; old=$(git rev-parse "refs/site/$SITE"); rm -f "$TMP/index"; index read-tree "refs/site/$MAIN"
      index rm -r -q -f --cached --ignore-unmatch -- .github "${GEN[@]}"      # .github: GitHub does not let a workflow change workflow files, and the website does not need them
      made "$old" | index update-index --index-info
      # ":oldmode newmode oldsha newsha status<tab>path" becomes "newmode newsha 0<tab>path"; mode 0 takes a file away
      awk -F'\t' '{split($1, a, " "); print a[2] " " a[4] " 0\t" $2}' "$TMP/changes" | index update-index --index-info
      tree=$(index write-tree); [ "$tree" = "$(git rev-parse "$old^{tree}")" ] && { echo "[site] the website is up to date"; exit 0; }
      count=$(git ls-tree -r "$tree" | wc -l); before=$(git ls-tree -r "$old" | wc -l); [ "$count" -lt $((before * 9 / 10)) ] && { echo "::error::only $count files, there were $before: not saved"; exit 1; }
      new=$(git -c user.name=asif-charts-bot -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit-tree "$tree" -m "${2:-The website} (main $(git rev-parse --short "refs/site/$MAIN"))")
      if git push -q --force-with-lease="refs/heads/$SITE:$old" origin "$new:refs/heads/$SITE"; then echo "[site] saved: $(wc -l < "$TMP/changes") generated files, $count in all"; exit 0; fi
      sleep $((n * 4 + RANDOM % 5))
    done; echo "::error::the website could not be saved"; exit 1;;
  *) sed -n 2,14p "$0"; exit 1;;
esac
