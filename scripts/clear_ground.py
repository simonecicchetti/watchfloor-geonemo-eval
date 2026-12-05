"""on the ground one scene's SCL calls clear: how much does each run report as changed, and how far is that ground from cloud?
usage: clear_ground.py <scl.npy of the cloudy scene> <result.json of any run on the same grid> <outdir> [<outdir> ...]"""
import json, sys, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
def rs(a, H, W):   # index scaling onto the tool's grid: approximate at cloud edges
    i = (np.arange(H) * a.shape[0] / H).astype(int); j = (np.arange(W) * a.shape[1] / W).astype(int); return a[i][:, j]
m = lambda d: np.array(Image.open(d + "/change-mask.png").convert("L")) > 0
H, W = m(sys.argv[3]).shape; px = json.load(open(sys.argv[2]))["data"]["grid"]["pixel_area_m2"] / 1e6
cloud = np.isin(rs(np.load(sys.argv[1]), H, W), (3, 8, 9, 10)); clear = ~cloud
dist = distance_transform_edt(clear) * (px ** .5) * 1000
print("clear km2:", round(float(clear.sum() * px), 1))
for d in sys.argv[3:]:
    M = m(d); rings = []
    for lo, hi in ((0, 100), (100, 300), (300, 600), (600, 1e9)):
        z = clear & (dist > lo) & (dist <= hi)
        if z.sum(): rings.append(f"{lo}-{int(min(hi, 9999))} m from cloud: {round(float(M[z].mean()), 2)}")
    print(d, "| changed km2 on that ground:", round(float((M & clear).sum() * px), 1), "|", "; ".join(rings))
