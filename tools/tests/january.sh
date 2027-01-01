#!/bin/bash
# The site on the first days of a year (january.py says how). From the root of the repository: bash tools/tests/january.sh 2026-01-04
D=$1; R=$PWD; export JANUARY=$D; mkdir -p /tmp/bin; (echo "#!$(which python)"; tail -n +2 $R/tools/tests/january.py) > /tmp/bin/curl; chmod +x /tmp/bin/curl; export PATH=/tmp/bin:$PATH
cd charts; J="python $R/tools/tests/january.py $D"; $J --files
S=$R/scripts; go() { echo "=== $*"; timeout 900 $J "$@" > /tmp/out.txt 2>&1; c=$?; grep -i "error\|warning\|traceback\|failed\|❌" /tmp/out.txt | head -8; [ $c = 0 ] || { echo "!!! code $c"; tail -12 /tmp/out.txt; }; }
go $S/sharp.py $S/freezing_nsidc_osisaf.py; go $S/sharp.py $S/freezing_jaxa.py
stable() { for f in *_20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].csv *_20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].txt; do [ -e "$f" ] && mv -f "$f" "${f%_*}.${f##*.}"; done; true; }; stable
go $S/sharp.py $S/yearly.py
for s in more_ice antarctic global_ice records temperature regional sunlight temperature_more ocean_enso; do go $S/look.py $S/$s.py; done
go $S/masks.py; go $S/look.py $S/report_cards.py; go $S/today.py; for s in milestones differences; do go $S/look.py $S/$s.py; done; go $S/downloads.py; go $S/check.py; go $S/highlights.py; stable
mkdir -p melt && cd melt && go $S/sharp.py $S/melting_nsidc_osisaf.py && go $S/sharp.py $S/melting_jaxa.py; stable
