B=https://freegrasss.github.io/asif-past/past
curl -s -o /dev/null -w "%{http_code} %{size_download}\n" "$B/2026122915.webp?v=2026-12-31T18"
curl -s "$B/weather.json" | python3 -c "
import json,sys; d=json.load(sys.stdin); F=[f[1] for f in d['frames']]; print(len(F),F[0],F[-1],F[-3:]); open('/tmp/F','w').write('\n'.join(F))"
for f in $(cat /tmp/F); do echo "$B/$f.webp"; done > /tmp/U; xargs -P 12 -n 1 curl -s -o /dev/null -w "%{http_code}\n" < /tmp/U | sort | uniq -c
