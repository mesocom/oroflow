"""Export model runs + terrain + GOES crops for the 3-D wave viewer (waves3d.html).

usage: python export_3d.py OUTDIR CASE_TITLE RUN_SPEC [RUN_SPEC ...]
RUN_SPEC = label=glob   e.g.  "Day-ahead forecast (00Z run)=/d/model/20261016_00z_f*.npz"

Writes OUTDIR/manifest.json, terrain.bin.gz (uint16 m), terrain.png (shaded relief texture),
frames/<id>.bin.gz and goes/<stamp>.jpg.  Frame layout (little-endian bytes, no header):
cloud water uint8 [NZ][NY][NX] (0..255 = 0..QC_MAX g/kg), then vertical velocity int8 [len(W_LEVELS)][NY][NX]
(-127..127 = -W_MAX..W_MAX m/s).  Rows run south to north, columns west to east.
"""
import glob
import gzip
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import zoom, map_coordinates

DXV = 300.0                     # viewer grid (m)
Z0, Z1, DZV = 200.0, 4200.0, 100.0
QC_MAX = 0.3                    # g/kg at full density
W_LEVELS = [1000.0, 1500.0, 2000.0, 3000.0]
W_MAX = 3.0
TOWNS = [(35.046, -85.309, "Chattanooga"), (35.159, -84.877, "Cleveland"), (34.770, -84.970, "Dalton"),
         (35.074, -85.626, "Jasper"), (35.371, -85.390, "Dunlap"), (34.872, -85.509, "Trenton"),
         (34.705, -85.282, "LaFayette"), (35.122, -85.343, "Signal Mtn"), (35.012, -85.704, "South Pittsburg"),
         (34.916, -85.109, "Ringgold")]
PEAKS = [(35.0722, -85.3652, "Elder Mtn"), (35.009, -85.343, "Lookout Mtn"), (35.03, -85.45, "Raccoon Mtn")]


def put(path, arr):
    with gzip.open(path, "wb", compresslevel=6) as fh:
        fh.write(np.ascontiguousarray(arr).tobytes())


def shaded_relief(z, dx):
    gy, gx = np.gradient(z, dx)
    az, alt = math.radians(315), math.radians(45)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    hs = np.clip(hs, 0, 1)
    # hypsometric tint: river bottoms green-grey to ridge tops tan
    t = np.clip((z - 180) / 600, 0, 1)[..., None]
    low, mid, high = np.array([92, 112, 84]), np.array([120, 128, 92]), np.array([168, 156, 128])
    col = np.where(t < 0.5, low + (mid - low) * (t / 0.5), mid + (high - mid) * ((t - 0.5) / 0.5))
    col = col * (0.8 + 0.3 * hs[..., None])     # light: the viewer lights the mesh by the sun
    return np.clip(col, 0, 255).astype(np.uint8)


def main():
    out, title = sys.argv[1], sys.argv[2]
    specs = [s.split("=", 1) for s in sys.argv[3:]]
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    os.makedirs(os.path.join(out, "goes"), exist_ok=True)
    dem = np.load("/d/dem150.npz")
    lat0, lon0 = float(dem["lat0"]), float(dem["lon0"])
    xs, ys = dem["x"], dem["y"]
    nx = int(round((xs[-1] - xs[0]) / DXV)) + 1
    ny = int(round((ys[-1] - ys[0]) / DXV)) + 1
    # terrain at viewer resolution + texture at DEM resolution
    f = float(dem["dx"]) / DXV
    tz = zoom(dem["z"].astype(np.float32), (ny / dem["z"].shape[0], nx / dem["z"].shape[1]), order=1)
    put(os.path.join(out, "terrain.bin.gz"), np.clip(tz, 0, 65535).astype(np.uint16))
    Image.fromarray(shaded_relief(dem["z"].astype(np.float32), float(dem["dx"]))[::-1]).save(os.path.join(out, "terrain.png"))
    zv = np.arange(Z0, Z1 + 1, DZV)
    lat_v = zoom(dem["lat"], (ny / dem["lat"].shape[0], nx / dem["lat"].shape[1]), order=1)
    lon_v = zoom(dem["lon"], (ny / dem["lon"].shape[0], nx / dem["lon"].shape[1]), order=1)
    km = lambda la, lo: (round((lo - lon0) * 111.2 * math.cos(math.radians(lat0)), 2), round((la - lat0) * 111.2, 2))
    manifest = {"title": title, "grid": {"nx": nx, "ny": ny, "dx_km": DXV / 1000, "x0_km": xs[0] / 1000,
                                         "y0_km": ys[0] / 1000, "z0_km": Z0 / 1000, "dz_km": DZV / 1000,
                                         "nz": len(zv), "lat0": lat0, "lon0": lon0},
                "qc_max": QC_MAX, "w_levels_m": W_LEVELS, "w_max": W_MAX,
                "places": [{"name": n, "xy_km": km(la, lo), "kind": "town"} for la, lo, n in TOWNS] +
                          [{"name": n, "xy_km": km(la, lo), "kind": "peak"} for la, lo, n in PEAKS],
                "runs": [], "goes": []}
    for label, pattern in specs:
        run = {"label": label, "frames": []}
        for path in sorted(glob.glob(pattern)):
            m = np.load(path)
            mz = m["z"]
            qc = m["qc"].astype(np.float32)
            w = m["w"].astype(np.float32)
            # model grid (DX) -> viewer grid, and model levels -> viewer levels
            sy, sx = ny / qc.shape[1], nx / qc.shape[2]
            kz = np.interp(zv, mz, np.arange(len(mz)))
            ZZ, YY, XX = np.meshgrid(kz, np.arange(ny) / sy, np.arange(nx) / sx, indexing="ij")
            qv = map_coordinates(qc, [ZZ, YY, XX], order=1, mode="nearest")
            qv = np.clip(qv / QC_MAX * 255, 0, 255).astype(np.uint8)
            ws = []
            for zl in W_LEVELS:
                k = float(np.interp(zl, mz, np.arange(len(mz))))
                YY2, XX2 = np.meshgrid(np.arange(ny) / sy, np.arange(nx) / sx, indexing="ij")
                wl = map_coordinates(np.nan_to_num(w), [np.full_like(YY2, k), YY2, XX2], order=1)
                ws.append(np.clip(wl / W_MAX * 127, -127, 127).astype(np.int8))
            fid = os.path.basename(path)[:-4]
            buf = np.concatenate([qv.ravel(), np.stack(ws).view(np.uint8).ravel()])
            put(os.path.join(out, "frames", fid + ".bin.gz"), buf)
            run["frames"].append({"id": fid, "valid": str(m["valid"]) + "Z"})
            print(fid, str(m["valid"]), f"{os.path.getsize(os.path.join(out, 'frames', fid + '.bin.gz')) / 1e6:.2f} MB", flush=True)
        manifest["runs"].append(run)
    # GOES visible on the viewer grid, every 15 minutes
    from scipy.interpolate import griddata
    for gp in sorted(glob.glob("/d/goes/*.npz")):
        g = np.load(gp)
        st = str(g["stamp"])
        if int(st[9:11]) % 15 != 1:
            continue
        la, lo, r = g["lat"].ravel(), g["lon"].ravel(), np.sqrt(np.clip(g["refl"], 0, 1)).ravel()
        img = griddata((lo, la), r, (lon_v, lat_v), method="linear")
        img = (np.nan_to_num(img) * 255).astype(np.uint8)[::-1]
        Image.fromarray(img).save(os.path.join(out, "goes", st + ".jpg"), quality=85)
        import datetime as dt
        t = dt.datetime(int(st[:4]), 1, 1) + dt.timedelta(days=int(st[4:7]) - 1, hours=int(st[7:9]), minutes=int(st[9:11]))
        manifest["goes"].append({"stamp": st, "time": t.strftime("%Y-%m-%dT%H:%MZ")})
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
