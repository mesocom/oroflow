"""Sentinel-2 true-colour ground texture for a CM1 domain (Element 84 Earth Search, public COGs).

usage: python fetch_s2.py TERRAIN.npz DATE OUT.png [--px M] [--bbox S,N,W,E]
TERRAIN.npz is a run's terrain.npz (regular lat/lon grid); --bbox overrides its box (edges, degrees).  DATE is YYYY-MM-DD: every L2A tile of that day
that touches the domain is warped onto the domain's lat/lon box at --px metres (default 25) and mosaicked.
Runs in the lw-geo image (lw-local + rasterio).  Copernicus Sentinel data, free and open licence.
"""
import sys

import numpy as np
import requests
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

API = "https://earth-search.aws.element84.com/v1/search"


def main():
    ter, day, out = sys.argv[1:4]
    px = float(sys.argv[sys.argv.index("--px") + 1]) if "--px" in sys.argv else 25.0
    t = np.load(ter)
    la, lo = t["lat"], t["lon"]
    dla, dlo = la[1, 0] - la[0, 0], lo[0, 1] - lo[0, 0]
    S, N = float(la[0, 0] - dla / 2), float(la[-1, 0] + dla / 2)
    W, E = float(lo[0, 0] - dlo / 2), float(lo[0, -1] + dlo / 2)
    if "--bbox" in sys.argv:
        S, N, W, E = (float(v) for v in sys.argv[sys.argv.index("--bbox") + 1].split(","))
    H = int(round((N - S) * 111200 / px))
    Wd = int(round((E - W) * 111200 * np.cos(np.radians((S + N) / 2)) / px))
    q = {"collections": ["sentinel-2-c1-l2a"], "bbox": [W, S, E, N],
         "datetime": f"{day}T00:00:00Z/{day}T23:59:59Z", "limit": 50}
    feats = requests.post(API, json=q, timeout=60).json()["features"]
    print(f"{len(feats)} tiles on {day}; target {Wd} x {H} px at {px:.0f} m")
    dst = np.zeros((3, H, Wd), np.uint8)
    tr = from_bounds(W, S, E, N, Wd, H)
    for f in sorted(feats, key=lambda f: f["properties"].get("eo:cloud_cover", 0), reverse=True):
        href = f["assets"]["visual"]["href"]
        with rasterio.open(href) as src:
            # read a decimated copy (overview) near the target resolution, then warp
            dec = max(1, int(px / 10 / 1.5))
            data = src.read(out_shape=(3, src.height // dec, src.width // dec), resampling=Resampling.average)
            stx = src.transform * src.transform.scale(src.width / data.shape[2], src.height / data.shape[1])
            tmp = np.zeros_like(dst)
            reproject(data, tmp, src_transform=stx, src_crs=src.crs, dst_transform=tr, dst_crs="EPSG:4326",
                      resampling=Resampling.bilinear, src_nodata=0, dst_nodata=0)
        m = tmp.sum(0) > 0
        dst[:, m] = tmp[:, m]
        print(f["id"], f"{m.mean() * 100:.0f}% of the box", flush=True)
    hole = (dst.sum(0) == 0).mean()
    Image.fromarray(np.moveaxis(dst, 0, -1)).save(out)
    print(f"wrote {out}, {hole * 100:.2f}% empty")


if __name__ == "__main__":
    main()
