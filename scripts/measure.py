"""what share of the pixels analyze_change.py called «changed» lies under cloud or cloud shadow, by the scenes' own SCL band.
usage: measure.py <result.json> <outdir> <before_scl.npy> <after_scl.npy>"""
import json, sys, numpy as np
from PIL import Image
def rs(a, H, W):
    i = (np.arange(H) * a.shape[0] / H).astype(int); j = (np.arange(W) * a.shape[1] / W).astype(int); return a[i][:, j]
j = json.load(open(sys.argv[1])); D = j["data"]; m = np.array(Image.open(sys.argv[2] + "/change-mask.png").convert("L")) > 0; H, W = m.shape
s0, s1 = rs(np.load(sys.argv[3]), H, W), rs(np.load(sys.argv[4]), H, W)
cloudy = np.isin(s0, (3, 8, 9, 10)) | np.isin(s1, (3, 8, 9, 10)); clear = ~cloudy; px = D["grid"]["pixel_area_m2"] / 1e6
print(json.dumps({"status": j["status"], "changed_km2": round(D["measurement"]["changed_area_km2"], 1), "observable_fraction": round(D["quality"]["observable_fraction"], 3),
  "box_km2": round(m.size * px), "cloud_or_shadow_in_either_scene": round(float(cloudy.mean()), 3),
  "changed_under_cloud_or_shadow": round(float((m & cloudy).sum() / max(1, m.sum())), 3),
  "changed_km2_both_clear": round(float((m & clear).sum() * px), 1), "clear_km2": round(float(clear.sum() * px)),
  "limitations": D["limitations"], "warnings": j["warnings"]}))
