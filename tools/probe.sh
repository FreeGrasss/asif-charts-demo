#!/bin/bash
for b in 2026O39 2026T155; do
  echo "=== $b"; curl -sL --max-time 60 -A "Mozilla/5.0" https://data.meereisportal.de/data/buoys/processed/${b}_data.zip -o /tmp/$b.zip; ls -la /tmp/$b.zip
  mkdir -p /tmp/$b && unzip -o -q /tmp/$b.zip -d /tmp/$b; find /tmp/$b -type f -exec ls -la {} \;
  for f in $(find /tmp/$b -type f -name '*.csv' -o -type f -name '*.dat' -o -type f -name '*.txt' | head -6); do echo "--- $f"; head -3 "$f" | cut -c1-600; echo "..."; tail -1 "$f" | cut -c1-300; wc -l < "$f"; done
done
