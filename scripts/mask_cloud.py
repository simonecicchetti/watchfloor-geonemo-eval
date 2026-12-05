"""write the cloud and cloud-shadow pixels of a staged scene (SCL classes 3, 8, 9, 10) as nodata.
usage: mask_cloud.py <scene.tif> <scene_scl.npy> <out.tif>"""
import sys, numpy as np, rasterio
src, scl, out = sys.argv[1:4]
scl = np.load(scl)
with rasterio.open(src) as s: a = s.read(); p = s.profile
a[:, np.isin(scl, (3, 8, 9, 10))] = 0      # the staged file's nodata is 0
with rasterio.open(out, "w", **p) as o: o.write(a)
print(out, "masked share", round(float(np.isin(scl, (3, 8, 9, 10)).mean()), 3))
