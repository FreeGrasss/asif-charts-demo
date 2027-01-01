curl -s -o /tmp/s -w "%{http_code} %{content_type}\n" https://asif-charts.github.io/sitemap.xml; grep -c "<loc>" /tmp/s; curl -s https://asif-charts.github.io/robots.txt | tail -2
for u in $(grep -o 'https://asif[^<]*' /tmp/s); do echo "$(curl -s -o /dev/null -w '%{http_code}' $u) $u"; done | grep -v "^200" || echo "every page opens"
