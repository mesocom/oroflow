"""Terrain for the lee-wave model: AWS Terrain Tiles (terrarium), resampled to a local metric grid.

usage: python fetch_dem.py OUT.npz [zoom] [dx_m]
Grid: centred on Lookout Valley, x east / y north in metres (local tangent plane), so the FFT model
works in metres directly.  Also stores lat/lon of every cell for drawing.
"""
import io
import math
import os
import sys

import numpy as np
import requests
from PIL import Image
from scipy.ndimage import map_coordinates

Z = int(sys.argv[2]) if len(sys.argv) > 2 else 11
DX = float(sys.argv[3]) if len(sys.argv) > 3 else 150.0
# Centre and half-widths from the environment (default: the Chattanooga lee-wave box)
LAT0, LON0 = float(os.environ.get('LAT0', 35.03)), float(os.environ.get('LON0', -85.375))
HALF_X, HALF_Y = float(os.environ.get('HALF_X', 75_000)), float(os.environ.get('HALF_Y', 60_000))
R = 6_371_000.0

x = np.arange(-HALF_X, HALF_X + 1, DX)
y = np.arange(-HALF_Y, HALF_Y + 1, DX)
X, Y = np.meshgrid(x, y)
LAT = LAT0 + np.degrees(Y / R)
LON = LON0 + np.degrees(X / (R * math.cos(math.radians(LAT0))))


def tile_xy(lat, lon):
    n = 2 ** Z
    tx = (lon + 180) / 360 * n
    ty = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n
    return tx, ty


tx, ty = tile_xy(LAT, LON)
x0, x1 = int(tx.min()), int(tx.max())
y0, y1 = int(ty.min()), int(ty.max())
mos = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
s = requests.Session()
for j, ty_ in enumerate(range(y0, y1 + 1)):
    for i, tx_ in enumerate(range(x0, x1 + 1)):
        r = s.get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{tx_}/{ty_}.png", timeout=30)
        r.raise_for_status()
        a = np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB")).astype(np.float32)
        mos[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
z = map_coordinates(mos, [(ty - y0) * 256 - 0.5, (tx - x0) * 256 - 0.5], order=1, mode="nearest")
z = np.clip(z, 0, 3000).astype(np.float32)
np.savez_compressed(sys.argv[1], z=z, x=x, y=y, lat=LAT.astype(np.float32), lon=LON.astype(np.float32),
                    lat0=LAT0, lon0=LON0, dx=DX, source=f"AWS Terrain Tiles terrarium z{Z}")
print(z.shape, float(z.min()), float(z.max()), f"tiles {(x1-x0+1)*(y1-y0+1)}")
