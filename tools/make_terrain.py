"""CM1 terrain (perts.dat for itern=4) from a local-grid DEM (fetch_dem.py npz).

usage: make_terrain.py DEM.npz NX NY DX CX_KM CY_KM BASE_M OUTDIR [--smooth CELLS] [--edge KM]

The CM1 grid is NX x NY cells of DX metres centred CX_KM, CY_KM from the DEM's centre.  Terrain is
DEM minus BASE_M (model z = 0), clipped at 0, smoothed with a Gaussian of SMOOTH cells, then blended
over EDGE km toward a 6 km-smoothed copy with zero normal gradient in the outer 6 cells, so the open
boundaries see gentle terrain.  Writes OUTDIR/perts.dat (float32, i fastest) and OUTDIR/terrain.npz.
"""
import math
import os
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter


def main():
    a = sys.argv
    dem, nx, ny, dx, cx, cy, base, outdir = a[1], int(a[2]), int(a[3]), float(a[4]), float(a[5]), float(a[6]), float(a[7]), a[8]
    smooth = float(a[a.index("--smooth") + 1]) if "--smooth" in a else 1.0
    edge = float(a[a.index("--edge") + 1]) if "--edge" in a else 8.0
    d = np.load(dem)
    f = RegularGridInterpolator((d["y"], d["x"]), d["z"], bounds_error=True)
    x = cx * 1000 + (np.arange(nx) + 0.5 - nx / 2) * dx
    y = cy * 1000 + (np.arange(ny) + 0.5 - ny / 2) * dx
    X, Y = np.meshgrid(x, y)
    z = f(np.stack([Y, X], -1)) - base
    z = np.clip(z, 0, None)
    z = gaussian_filter(z, smooth, mode="nearest")
    zs = gaussian_filter(z, 6000 / dx, mode="nearest")
    ii = np.minimum(np.arange(nx), nx - 1 - np.arange(nx))
    jj = np.minimum(np.arange(ny), ny - 1 - np.arange(ny))
    dist = np.minimum(ii[None, :], jj[:, None]) * dx / 1000.0
    w = np.clip((dist - 6 * dx / 1000) / edge, 0, 1)
    w = 0.5 - 0.5 * np.cos(np.pi * w)
    z = w * z + (1 - w) * zs
    # zero normal gradient in the outer 6 cells
    k = 6
    z[:, :k] = z[:, [k]]
    z[:, -k:] = z[:, [-k - 1]]
    z[:k, :] = z[[k], :]
    z[-k:, :] = z[[-k - 1], :]
    z = z.astype(np.float32)
    os.makedirs(outdir, exist_ok=True)
    z.tofile(os.path.join(outdir, "perts.dat"))
    R = 6371000.0
    lat0, lon0 = float(d["lat0"]), float(d["lon0"])
    lat = lat0 + np.degrees(Y / R)
    lon = lon0 + np.degrees(X / (R * math.cos(math.radians(lat0))))
    np.savez_compressed(os.path.join(outdir, "terrain.npz"), zs=z, x=x, y=y, lat=lat.astype(np.float32),
                        lon=lon.astype(np.float32), base=base, dx=dx, lat0=lat0, lon0=lon0, cx=cx, cy=cy)
    gy, gx = np.gradient(z, dx)
    sl = np.hypot(gx, gy)
    print(f"terrain {nx}x{ny} at {dx:.0f} m: {z.min():.0f}..{z.max():.0f} m above base {base:.0f}; "
          f"max slope {sl.max():.2f}, 99.9% {np.percentile(sl, 99.9):.2f}")


if __name__ == "__main__":
    main()
