"""Export a CM1 run for the oroflow 3D viewer.

usage: export3d.py RUNDIR CASE.json OUTDIR [--stride N] [--every N] [--start MIN] [--end MIN]

Writes OUTDIR/manifest.json, terrain.bin.gz (uint16 m MSL), terrain.png (relief), frames/NNNN.bin.gz
(uint8 volume of the case's volume field, then int8 w slices at w_levels_m) and trails.bin.gz
(particle streaklines: float16 x,y,z km per particle per frame, NaN when not alive).

CASE.json "view3d" block: volume ("qc" cloud or "spd" wind speed), vol_max, z_top_m (above MSL),
dz_m, w_levels_m, w_max, seeds {line: [[x,y],[x,y]], z_agl_m: [...], n: N, every_min: M, life_min: L},
places [{name, lat, lon, kind}].
"""
import glob
import gzip
import json
import math
import os
import sys

import netCDF4 as nc
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates


def put(path, arr):
    with gzip.open(path, "wb", compresslevel=6) as fh:
        fh.write(np.ascontiguousarray(arr).tobytes())


def relief(z, dx, lo, hi, palette='green'):
    gy, gx = np.gradient(z, dx)
    az, alt = math.radians(315), math.radians(45)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    hs = np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)
    t = np.clip((z - lo) / (hi - lo), 0, 1)[..., None]
    c0, c1, c2 = np.array([86, 108, 78]), np.array([122, 128, 90]), np.array([176, 162, 132])
    if palette == 'dry':      # California in October: golden grass low, oak and chaparral higher
        c0, c1, c2 = np.array([178, 158, 108]), np.array([132, 128, 88]), np.array([104, 104, 82])
    col = np.where(t < 0.5, c0 + (c1 - c0) * (t / 0.5), c1 + (c2 - c1) * ((t - 0.5) / 0.5))
    water = (z <= lo + 1.0)[..., None]
    col = np.where(water, np.array([58, 84, 112]), col)
    col = col * (0.5 + 0.65 * hs[..., None])
    return np.clip(col, 0, 255).astype(np.uint8)


def arg(name, default, cast=float):
    a = sys.argv
    return cast(a[a.index(name) + 1]) if name in a else default


def main():
    run, casef, out = sys.argv[1:4]
    stride, every = arg("--stride", 2, int), arg("--every", 1, int)
    tmin, tmax = arg("--start", 0.0), arg("--end", 1e9)
    case = json.load(open(casef))
    v3 = case["view3d"]
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    ter = np.load(os.path.join(run, "terrain.npz"))
    base = float(case["base_m"])
    files = sorted(glob.glob(os.path.join(run, "cm1out_0*.nc")))
    d0 = nc.Dataset(files[0])
    xh = d0["xh"][:]
    nx0, ny0 = len(xh), len(d0["yh"][:])
    dxk = float(xh[1] - xh[0])
    ox = float(ter["cx"]) - nx0 * dxk / 2
    oy = float(ter["cy"]) - ny0 * dxk / 2
    zt = float(d0["ztop"][:])
    sig = np.asarray(d0["zh"][:])
    zs = np.asarray(ter["zs"]) / 1000.0                      # km above base, (ny0, nx0)
    ii = np.arange(0, nx0, stride)
    jj = np.arange(0, ny0, stride)
    nx, ny = len(ii), len(jj)
    dz = v3["dz_m"] / 1000.0
    zv = np.arange(0.0, (v3["z_top_m"] - base) / 1000.0 + 1e-6, dz)    # km above base
    nz = len(zv)
    zsc = zs[np.ix_(jj, ii)]
    sigma = (zv[:, None, None] - zsc[None]) * zt / (zt - zsc[None])
    K = np.interp(sigma, sig, np.arange(len(sig)))
    below = zv[:, None, None] < zsc[None]
    J = np.broadcast_to(jj[None, :, None].astype(float), K.shape)
    I = np.broadcast_to(ii[None, None, :].astype(float), K.shape)
    kmax = int(K.max()) + 2

    def regrid(a):
        a = np.asarray(a[0, :kmax], dtype=np.float32)
        r = map_coordinates(a, [K, J, I], order=1, mode="nearest")
        r[below] = 0.0
        return r

    def level(a, zm):
        k = np.interp((zm - base) / 1000.0, zv, np.arange(nz))
        k0 = int(k); f = k - k0
        return a[k0] * (1 - f) + a[min(k0 + 1, nz - 1)] * f

    # terrain + relief
    zter = (zs[np.ix_(jj, ii)] * 1000 + base).astype(np.float32)
    put(os.path.join(out, "terrain.bin.gz"), np.clip(zter, 0, 65535).astype(np.uint16))
    zfull = zs * 1000 + base
    Image.fromarray(relief(zfull, dxk * 1000, base, base + float(zs.max()) * 1000, v3.get('palette', 'green'))[::-1]).save(os.path.join(out, "terrain.png"))
    lat0, lon0 = float(ter["lat0"]), float(ter["lon0"])
    km = lambda la, lo: [round((lo - lon0) * 111.2 * math.cos(math.radians(lat0)), 2), round((la - lat0) * 111.2, 2)]
    x0 = ox + (ii[0] + 0.5) * dxk
    y0 = oy + (jj[0] + 0.5) * dxk
    m = {"title": case["title"], "start": case["start"], "tz": case.get("tz", "UTC"),
         "grid": {"nx": nx, "ny": ny, "dx_km": dxk * stride, "x0_km": round(x0, 3), "y0_km": round(y0, 3),
                  "z0_km": base / 1000.0, "dz_km": dz, "nz": nz, "lat0": lat0, "lon0": lon0},
         "volume": v3["volume"], "vol_max": v3["vol_max"], "w_levels_m": v3["w_levels_m"], "w_max": v3["w_max"],
         "places": [{"name": p["name"], "xy_km": km(p["lat"], p["lon"]), "kind": p.get("kind", "town")} for p in v3["places"]],
         "frames": [], "views": v3.get("views", []), "glow_from": v3.get("glow_from"),
         "start_min": v3.get("start_min"), "night": v3.get("night", False)}
    # trail seeds (local km) and state in grid-index space
    sd = v3.get("seeds")
    parts, born, hist = [], [], []
    if sd:
        (sx0, sy0), (sx1, sy1) = sd["line"]
        tt = np.linspace(0, 1, sd["n"])
        seed_xy = np.stack([sx0 + (sx1 - sx0) * tt, sy0 + (sy1 - sy0) * tt], 1)
    prev = None
    frames = [f for f in files[::every]]
    ti = 0
    for f in frames:
        d = nc.Dataset(f)
        mins = float(d["time"][0]) / 60.0
        if mins < tmin or mins > tmax:
            continue
        u, v, w = regrid(d["uinterp"]), regrid(d["vinterp"]), regrid(d["winterp"])
        if v3["volume"] == "qc":
            vol = regrid(d["qc"]) * 1000.0
        else:
            vol = np.hypot(u, v)
            gf = v3.get("glow_from")
            if gf:                                  # never drawn below the glow threshold: store zeros (compresses)
                vol = np.where(vol < 0.95 * gf, 0.0, vol)
        vb = np.clip(vol / v3["vol_max"] * 255, 0, 255).astype(np.uint8)
        ws = [np.clip(level(w, zl) / v3["w_max"] * 127, -127, 127).astype(np.int8) for zl in v3["w_levels_m"]]
        buf = np.concatenate([vb.ravel(), np.stack(ws).view(np.uint8).ravel()])
        fid = f"{ti:04d}"
        put(os.path.join(out, "frames", fid + ".bin.gz"), buf)
        m["frames"].append({"id": fid, "min": round(mins, 2)})
        # --- particle streaklines: advect existing particles from the previous frame, then seed ---
        if sd:
            if prev is not None and parts:
                P = np.array(parts)
                dtm = (mins - prev[3]) * 60.0
                nsub = max(1, int(dtm / 15))
                h = dtm / nsub
                for s_ in range(nsub):
                    a = (s_ + 0.5) / nsub
                    def vel(Pp):
                        c = [Pp[:, 2] / dz, (Pp[:, 1] - y0) / (dxk * stride), (Pp[:, 0] - x0) / (dxk * stride)]
                        res = []
                        for A, B in zip(prev[:3], (u, v, w)):
                            va = map_coordinates(A, c, order=1, mode="nearest")
                            vb_ = map_coordinates(B, c, order=1, mode="nearest")
                            res.append(va * (1 - a) + vb_ * a)
                        return np.stack(res, 1) / 1000.0
                    k1 = vel(P)
                    k2 = vel(P + 0.5 * h * k1)
                    P = P + h * k2
                    # keep above the ground
                    zg = map_coordinates(zsc, [(P[:, 1] - y0) / (dxk * stride), (P[:, 0] - x0) / (dxk * stride)], order=1, mode="nearest")
                    P[:, 2] = np.maximum(P[:, 2], zg + 0.02)
                parts = [list(p) for p in P]
            if (ti % max(1, int(sd["every_min"]))) == 0:
                for (sx, sy) in seed_xy:
                    zg = float(map_coordinates(zsc, [[(sy - y0) / (dxk * stride)], [(sx - x0) / (dxk * stride)]], order=1)[0])
                    for za in sd["z_agl_m"]:
                        parts.append([sx, sy, zg + za / 1000.0]); born.append(ti)
            prev = (u, v, w, mins)
            row = np.full((len(born), 3), np.nan, np.float32)
            row[:len(parts)] = np.array(parts, np.float32)
            hist.append(row)
        print(fid, f"min {mins:.0f}", f"{os.path.getsize(os.path.join(out, 'frames', fid + '.bin.gz')) / 1e6:.2f} MB", flush=True)
        ti += 1
    if sd:
        npart, nfr = len(born), len(hist)
        T = np.full((npart, nfr, 3), np.nan, np.float32)
        for t_, row in enumerate(hist):
            T[:len(row), t_] = row
        life = int(sd["life_min"] / every) if every else sd["life_min"]
        for p in range(npart):
            T[p, born[p] + life:] = np.nan
        # z to km MSL
        T[..., 2] += base / 1000.0
        put(os.path.join(out, "trails.bin.gz"), T.astype(np.float16))
        m["trails"] = {"n": npart, "frames": nfr, "born": born}
    json.dump(m, open(os.path.join(out, "manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
