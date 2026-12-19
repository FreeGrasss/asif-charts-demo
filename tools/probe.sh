#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
F="https://forum.arctic-sea-ice.net/index.php"
for q in "action=.xml;type=rss2;sa=recent;limit=30" "action=.xml;type=rss2;sa=news" "action=.xml;type=rss2;sa=recent;board=3;limit=10"; do
  echo "=== $q"; curl -sL --max-time 30 -A "$UA" "$F?$q" -o /tmp/r; head -c 300 /tmp/r; echo; grep -oE "<title>[^<]*</title>" /tmp/r | head -12; grep -oE "<link>[^<]*</link>" /tmp/r | head -4
done
echo "=== melting search"; curl -sL --max-time 30 -A "$UA" "$F?action=.xml;type=rss2;sa=recent;limit=255" | grep -oiE "<title>[^<]*(melting|freezing) season[^<]*</title>|<link>[^<]*</link>" | grep -iB0 -A1 "season" | head -10
