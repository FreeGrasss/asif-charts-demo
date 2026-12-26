cp ../tools/elnino.py ../scripts/elnino.py; python ../scripts/elnino.py 2>&1 | tail -20; for y in climate/elnino/*.webp; do cp $y ${y%.webp}.png; done; ls -la climate/elnino; echo done
