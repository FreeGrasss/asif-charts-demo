#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
B=https://download.dmi.dk/pub/plus80N_temperatureindex
echo "=== 2026 head"; curl -sL -A "$UA" $B/meanT2026_running.txt | head -5
echo "=== 2026 tail"; curl -sL -A "$UA" $B/meanT2026_running.txt | tail -3
echo "=== 2019 head"; curl -sL -A "$UA" $B/meanT2019_running.txt | head -3
echo "=== tar list"; curl -sL -A "$UA" $B/plus80n_temperatureindex_1958_2019.tar -o /tmp/t.tar; tar tf /tmp/t.tar | head -5; tar xOf /tmp/t.tar $(tar tf /tmp/t.tar | grep -i 1990 | head -1) | head -3
echo "=== CR json"; curl -sL -A "$UA" https://climatereanalyzer.org/clim/t2_daily/json/era5_arctic_t2_day.json | python3 -c "
import json,sys; d=json.load(sys.stdin); print(type(d), len(d)); print([ (x.get('name'), len(x.get('data',[]))) for x in d[:3]]); print([ (x.get('name'), str(x.get('data'))[:120]) for x in d[-4:]])"
