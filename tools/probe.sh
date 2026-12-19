#!/bin/bash
curl -sL --max-time 40 -A "Mozilla/5.0" https://www.ospo.noaa.gov/products/atmosphere/ascat/ascat_nccf/ice.html -o /tmp/a.html
grep -n -iE 'NHe|_image|\.png|\.gif|\.jpg|src =|\.src|getElementById|function|var |let |const ' /tmp/a.html | grep -v 'ospo-logo\|DOC.png' | head -40
grep -oiE '<script[^>]*src="[^"]+"' /tmp/a.html
