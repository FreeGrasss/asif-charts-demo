python3 ../tools/hdr2.py
(python3 -c "import netCDF4, scipy" || pip install -q netCDF4 scipy)
python3 ../tools/floor_fetch.py
python3 ../tools/aral_try.py
ls -la *.tar.json
