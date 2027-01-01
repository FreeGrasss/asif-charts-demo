"""The ice of the Barents Sea in March, the month with the most ice, for atlantification.html: the mean of every March since 1979 (NSIDC, from the file
that regional.py makes). Run from charts/, after regional.py. Writes regional/barents_march.json."""
import json
import pathlib

import pandas as pd

src = pathlib.Path("regional/regional_seas_nsidc_5day_average.csv")
try:
    s = pd.read_csv(src, index_col=0, parse_dates=True)["barents_sea_extent_km2"].dropna()
    m = s[s.index.month == 3]
    g = m.groupby(m.index.year)
    years = [[int(y), round(v / 1e6, 3)] for y, v in g.mean().items() if g.size()[y] >= 14 and (y < s.index[-1].year or s.index[-1].month > 3)]
    pathlib.Path("regional/barents_march.json").write_text(json.dumps({"unit": "million km2", "source": "NSIDC, 5-day average", "years": years}))
    print(f"[barents] {len(years)} Marches, {years[0]} to {years[-1]}")
except Exception as e:  # keep the file that is there
    print(f"[barents] failed: {e}")
