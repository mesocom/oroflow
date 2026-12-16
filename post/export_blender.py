"""CM1 output -> cloud-water volumes on a regular grid for the Blender renderer (post/blender_render.py).

usage: python export_blender.py RUNDIR CASE.json OUTDIR [--dz M] [--ztop M] [--every N]
Writes OUTDIR/meta.json and OUTDIR/qc_NNNN.npz (qc in g/kg, float16, shape nz x ny x nx, native 250 m
horizontally, --dz metres vertically from the base height to --ztop m MSL).  Runs in the lw-local image.
"""
import glob
import json
import os
import sys

import netCDF4 as nc
import numpy as np
from scipy.ndimage import map_coordinates


def arg(name, default, cast=float):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    run, casef, out = sys.argv[1:4]
    dzm, ztop, every = arg("--dz", 50.0), arg("--ztop", 4000.0), arg("--every", 1, int)
    case = json.load(open(casef))
    os.makedirs(out, exist_ok=True)
    ter = np.load(os.path.join(run, "terrain.npz"))
    base = float(case["base_m"])
    files = sorted(glob.glob(os.path.join(run, "cm1out_0*.nc")))[::every]
    d0 = nc.Dataset(files[0])
    xh = np.asarray(d0["xh"][:])
    nx, ny = len(xh), len(d0["yh"][:])
    dxk = float(xh[1] - xh[0])
    zt = float(d0["ztop"][:])
    sig = np.asarray(d0["zh"][:])
    zs = np.asarray(ter["zs"]) / 1000.0
    zv = np.arange(0.0, (ztop - base) / 1000.0 + 1e-6, dzm / 1000.0)
    sigma = (zv[:, None, None] - zs[None]) * zt / (zt - zs[None])
    K = np.interp(sigma, sig, np.arange(len(sig)))
    below = zv[:, None, None] < zs[None]
    J = np.broadcast_to(np.arange(ny)[None, :, None].astype(float), K.shape)
    I = np.broadcast_to(np.arange(nx)[None, None, :].astype(float), K.shape)
    kmax = int(K.max()) + 2
    meta = {"title": case["title"], "start": case["start"], "tz": case.get("tz", "UTC"),
            "lat0": float(ter["lat0"]), "lon0": float(ter["lon0"]),
            "x0_km": float(ter["cx"]) - nx * dxk / 2, "y0_km": float(ter["cy"]) - ny * dxk / 2,
            "dx_km": dxk, "nx": nx, "ny": ny, "z0_km": base / 1000.0, "dz_km": dzm / 1000.0, "nz": len(zv),
            "frames": []}
    for n, f in enumerate(files):
        d = nc.Dataset(f)
        mins = float(d["time"][0]) / 60.0
        a = np.asarray(d["qc"][0, :kmax], dtype=np.float32) * 1000.0
        r = map_coordinates(a, [K, J, I], order=1, mode="nearest")
        r[below] = 0.0
        r[r < 1e-3] = 0.0
        name = f"qc_{n:04d}.npz"
        np.savez_compressed(os.path.join(out, name), qc=r.astype(np.float16))
        meta["frames"].append({"file": name, "min": round(mins, 2)})
        print(name, f"min {mins:.0f}", f"max {r.max():.2f} g/kg", flush=True)
        json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
