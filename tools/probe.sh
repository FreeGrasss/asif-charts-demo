curl -s -m 100 -o FO.zip https://download.geonames.org/export/dump/FO.zip; unzip -oq FO.zip
awk -F'\t' 'BEGIN{OFS="|"} $8~/^(ISL|ISLS|MT|PK|FJD|SD|STRT|CHN|BAY|LK|FLLS|CAPE|CLF|RK|RKS|PPLC|PPLA|PPLA2|PPL|CAVE|PT|HDLD|TNL)$/ {print $2,$5,$6,$8,$15}' FO.txt | sort -t'|' -k4,4
