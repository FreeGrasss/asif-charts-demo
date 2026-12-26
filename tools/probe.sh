cp ../tools/elnino_deep.py ../scripts/; python ../scripts/elnino_deep.py 2>&1 | tail -30; for y in climate/elnino/deep-*.webp; do cp $y ${y%.webp}.png; done; ls -la climate/elnino
