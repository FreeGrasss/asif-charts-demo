pip install -q netCDF4 numpy >/dev/null 2>&1
H(){ curl -s -m 60 "$1" | grep -o 'href="[^"]*"' | cut -d'"' -f2; }
B=https://data.seaice.uni-bremen.de
for u in $B/amsr2/asi_daygrid_swath/ $B/amsr2/asi_daygrid_swath/n3125/ $B/amsr2/asi_daygrid_swath/n3125/netcdf/ $B/amsr2/asi_daygrid_swath/s3125/ $B/amsr2/asi_daygrid_swath/s6250/ $B/amsr2/asi_daygrid_swath/s6250/netcdf/ $B/smos/ $B/smos/v3/ $B/smos/v3/north/ ; do echo "== $u"; H $u | tail -14 | tr '\n' ' '; echo; done
Y=2026
for u in $B/amsr2/asi_daygrid_swath/n3125/netcdf/2026/dec/ $B/amsr2/asi_daygrid_swath/n3125/netcdf/2026/ $B/amsr2/asi_daygrid_swath/n6250/netcdf/2026/ $B/amsr2/asi_daygrid_swath/n3125/2026/dec/ $B/amsr2/asi_daygrid_swath/n3125/2026/dec/Arctic3125/ $B/amsr2/asi_daygrid_swath/s3125/2026/dec/Antarctic3125/; do echo "== $u"; H $u | tail -6 | tr '\n' ' '; echo; done
