pip install -q scipy openpyxl xarray netCDF4 2>&1 | tail -1
git clone -q --depth 1 https://github.com/asif-charts/asif-charts.github.io.git /tmp/m; cp ../tools/ocean_enso.py ../tools/highlights.py /tmp/m/scripts/; H=$PWD; cd /tmp/m; bash tools/site.sh get >/dev/null 2>&1; cd charts
python3 -c "
import sys; sys.path.insert(0,'../scripts'); import ocean_enso as o
s={}; o.north_atlantic(s); print(s)"
cp 'climate/North Atlantic SST.png' $H/na.png
