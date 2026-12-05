"""stage one Sentinel-2 L2A scene (Earth Search open COGs) over a lon/lat box as a 3-band GeoTIFF (B11 SWIR, B08 NIR, B04 red; 10 m)
and say what the scene classification saw in the box: cloud, shadow, water, no data.  usage: stage.py <item id> <w,s,e,n> <out.tif>"""
import json, sys, urllib.request
import numpy as np, rasterio
from rasterio.warp import transform_bounds, reproject, Resampling
from rasterio.windows import from_bounds
iid, bbox, out = sys.argv[1], [float(x) for x in sys.argv[2].split(',')], sys.argv[3]
it = json.load(urllib.request.urlopen(urllib.request.Request(f"https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/{iid}", headers={"User-Agent": "curl/8"}), timeout=60))
A = it["assets"]
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES"):
    with rasterio.open(A["red"]["href"]) as r:
        b = transform_bounds("EPSG:4326", r.crs, *bbox); win = from_bounds(*b, r.transform).round_offsets().round_lengths()
        red = r.read(1, window=win); T = r.window_transform(win); crs = r.crs; H, W = red.shape
    def like(href, rs):
        with rasterio.open(href) as s:
            o = np.zeros((H, W), s.dtypes[0]); reproject(rasterio.band(s, 1), o, dst_transform=T, dst_crs=crs, resampling=rs); return o
    nir, sw, scl = like(A["nir"]["href"], Resampling.nearest), like(A["swir16"]["href"], Resampling.bilinear), like(A["scl"]["href"], Resampling.nearest)
with rasterio.open(out, "w", driver="GTiff", height=H, width=W, count=3, dtype="uint16", crs=crs, transform=T, compress="deflate", nodata=0) as d:
    d.write(sw.astype("uint16"), 1); d.write(nir.astype("uint16"), 2); d.write(red.astype("uint16"), 3)
n = scl.size; sh = lambda *v: round(float(np.isin(scl, v).sum()) / n, 3)
print(json.dumps({"item": iid, "date": it["properties"]["datetime"][:10], "px": [W, H], "cloud": sh(8, 9, 10), "shadow": sh(3), "water": sh(6), "nodata": sh(0), "clear_land": sh(4, 5, 7, 11)}))
np.save(out.replace(".tif", "_scl.npy"), scl)
