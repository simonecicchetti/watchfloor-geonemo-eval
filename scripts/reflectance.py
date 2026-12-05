"""raw reflectance on the pixels one scene's SCL calls clear, against two other dates of the same box.
usage: reflectance.py <scl.npy of the cloudy scene> <reference.tif> <cloudy.tif> <clear.tif>"""
import sys, numpy as np, rasterio
scl = np.load(sys.argv[1]); clear = ~np.isin(scl, (0, 3, 8, 9, 10))
R = []
for f in sys.argv[2:5]:
    with rasterio.open(f) as s: R.append(s.read().astype("float32"))
for i, b in enumerate(("B11", "B08", "B04")):
    a, c, e = (r[i][clear] for r in R); ok = (a > 0) & (c > 0) & (e > 0)
    print(b, "median abs relative difference from the reference — cloudy scene:", round(float(np.median(np.abs(c[ok] - a[ok]) / a[ok])), 2),
          "| clear scene:", round(float(np.median(np.abs(e[ok] - a[ok]) / a[ok])), 2),
          "| 98th percentile — reference", int(np.percentile(a[ok], 98)), "cloudy", int(np.percentile(c[ok], 98)), "clear", int(np.percentile(e[ok], 98)))
