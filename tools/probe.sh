pip install -q xarray netCDF4 h5netcdf scipy pandas 2>&1 | tail -1
python3 ../tools/argo.py; python3 - <<'P'
import base64,json; json.dump({'j':json.load(open('robots/robots.json')),'b':base64.b64encode(open('robots/floats.bin','rb').read()).decode()},open('try.json','w'))
P
rm -rf robots
