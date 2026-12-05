import json, sys, urllib.request
def search(bbox, start, end, maxcloud=100, limit=60):
    body = {"collections": ["sentinel-2-l2a"], "bbox": bbox, "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "limit": limit,
            "query": {"eo:cloud_cover": {"lte": maxcloud}}}
    r = urllib.request.Request("https://earth-search.aws.element84.com/v1/search", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "User-Agent": "curl/8"})
    return json.load(urllib.request.urlopen(r, timeout=60))["features"]
if __name__ == "__main__":
    bbox = [float(x) for x in sys.argv[1].split(",")]
    for f in sorted(search(bbox, sys.argv[2], sys.argv[3]), key=lambda f: f["properties"]["datetime"]):
        p = f["properties"]; print(p["datetime"][:10], f["id"], "cloud", round(p["eo:cloud_cover"]), "tile", p.get("grid:code"))
