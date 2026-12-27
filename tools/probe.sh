A="ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"; U=https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.csv
curl -s https://gml.noaa.gov/robots.txt | head -20; date
python3 -c "import ssl;print(ssl.OPENSSL_VERSION)"
for i in 1 2 3 4 5 6; do
 echo "curl $(curl -s -m 60 -o /dev/null -w '%{http_code} %{size_download} %{remote_ip}' $U) | with our name $(curl -s -m 60 -A "$A" -o /dev/null -w '%{http_code} %{size_download} %{remote_ip}' $U)"
 python3 - <<P
import urllib.request as r
try: print("python",len(r.urlopen(r.Request("$U",headers={"User-Agent":"$A"}),timeout=60).read()))
except Exception as e: print("python",e)
P
 sleep 5; done
