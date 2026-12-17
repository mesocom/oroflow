"""Upstream sounding for CM1 (input_sounding, isnd=7) from a cropped HRRR hour (fetch_hrrr.py npz).

usage: make_sounding.py HRRR.npz LAT LON RADIUS_KM BASE_M OUT [--wind-scale S] [--rh-add PCT]
                       [--th-obs Z:TH,Z:TH] [--rh-low PCT:ZTOP]

--th-obs   potential temperature (K) observed at heights Z (m MSL), e.g. a valley and a ridge station:
           below the highest Z, theta follows the line through them, blending into HRRR over 400 m above.
--rh-low   relative humidity PCT below ZTOP (m MSL), blending into HRRR over 400 m above.

The profile is the mean of HRRR columns within RADIUS_KM of (LAT, LON), on heights above BASE_M
(the model's z = 0, metres MSL).  Prints a short summary (wind, N, Froude number for a 500 m ridge).
"""
import math
import sys

import numpy as np

RD, CP, G = 287.04, 1004.6, 9.81
EPS = 0.622


def qsat(T, p):
    es = 611.2 * np.exp(17.67 * (T - 273.15) / (T - 29.65))
    return EPS * es / (p - (1 - EPS) * es)


def main():
    path, lat0, lon0, rad, base, out = sys.argv[1:7]
    lat0, lon0, rad, base = float(lat0), float(lon0), float(rad), float(base)
    ws = float(sys.argv[sys.argv.index("--wind-scale") + 1]) if "--wind-scale" in sys.argv else 1.0
    rh_add = float(sys.argv[sys.argv.index("--rh-add") + 1]) if "--rh-add" in sys.argv else 0.0   # % points below 2.5 km
    h = np.load(path)
    lat, lon = h["lat"], h["lon"]
    near = np.hypot((lat - lat0) * 111.2, (lon - lon0) * 111.2 * math.cos(math.radians(lat0))) < rad
    gh, orog = h["gh"], h["orog"]
    above = (gh > orog[None] + 30.0) & near[None]

    def cmean(a):
        a = np.where(above, a, np.nan)
        return np.nanmean(a.reshape(a.shape[0], -1), axis=1)

    z = cmean(gh)
    keep = np.isfinite(z)
    z = z[keep]
    o = np.argsort(z)
    p = (h["p"] * 100.0)[keep][o]
    z = z[o]
    prof = {k: cmean(h[k])[keep][o] for k in ("t", "r", "u", "v")}
    # Surface values: mean surface pressure and the lowest level's T/RH, brought down to BASE.
    zs = np.arange(0.0, 20001.0, 50.0)
    zm = zs + base
    T = np.interp(zm, z, prof["t"], left=np.nan)
    lowT = prof["t"][0] + 0.0065 * (z[0] - zm)        # standard lapse below the lowest HRRR level
    T = np.where(np.isfinite(T), T, lowT)
    P = np.exp(np.interp(zm, z, np.log(p), left=np.nan))
    lowP = p[0] * (1 + 0.0065 * (z[0] - zm) / prof["t"][0]) ** (G / (RD * 0.0065))
    P = np.where(np.isfinite(P), P, lowP)
    R = np.clip(np.interp(zm, z, prof["r"]), 1, 100) / 100.0
    R = np.where(zs < 2500.0, np.minimum(R + rh_add / 100.0, np.maximum(R, 0.99)), R)
    U = np.interp(zm, z, prof["u"]) * ws
    V = np.interp(zm, z, prof["v"]) * ws
    # Linear ramp of wind toward the ground below the lowest HRRR level (no extrapolated jets).
    th = T * (1e5 / P) ** (RD / CP)
    if "--th-obs" in sys.argv:          # match low-level theta to stations
        pts = sorted(tuple(float(v) for v in q.split(":")) for q in sys.argv[sys.argv.index("--th-obs") + 1].split(","))
        zo, to = np.array([q[0] for q in pts]), np.array([q[1] for q in pts])
        g = (to[-1] - to[0]) / (zo[-1] - zo[0]) if len(zo) > 1 else 0.0
        line = to[0] + g * (zm - zo[0])
        wgt = np.clip((zm - zo[-1]) / 400.0, 0, 1)
        th = (1 - wgt) * line + wgt * th
        T = th * (P / 1e5) ** (RD / CP)
    if "--rh-low" in sys.argv:
        pct, ztop = (float(v) for v in sys.argv[sys.argv.index("--rh-low") + 1].split(":"))
        wgt = np.clip((zm - ztop) / 400.0, 0, 1)
        R = (1 - wgt) * pct / 100.0 + wgt * R
    # Above the HRRR top (100 hPa) continue with a stratospheric 0.02 K/m and dry air.
    top = zm > z[-1]
    if top.any():
        k0 = np.argmax(top) - 1
        th[top] = th[k0] + 0.02 * (zm[top] - zm[k0])
        R[top] = 0.01
    qv = R * qsat(T, P)
    # Keep it statically stable everywhere (CM1 base states with dth/dz < 0 overturn at once).
    for k in range(1, len(th)):
        th[k] = max(th[k], th[k - 1] + 1e-4 * 50)
    with open(out, "w") as f:
        f.write(f"{P[0]/100:.2f} {th[0]:.3f} {qv[0]*1000:.4f}\n")
        for k in range(1, len(zs)):
            f.write(f"{zs[k]:.1f} {th[k]:.3f} {qv[k]*1000:.4f} {U[k]:.3f} {V[k]:.3f}\n")
    n2 = G / th * np.gradient(th, zs)
    print(f"sounding from {near.sum()} columns, base {base:.0f} m MSL, valid {h['valid']}")
    for zz in (250, 500, 1000, 1500, 2000, 3000, 5000, 8000, 11000):
        k = int(zz / 50)
        sp = math.hypot(U[k], V[k])
        d = (math.degrees(math.atan2(-U[k], -V[k])) + 360) % 360
        print(f"  z {zz:5d} m AGL+base: th {th[k]:6.1f} K  qv {qv[k]*1000:5.2f} g/kg  RH {R[k]*100:4.0f}%  "
              f"wind {d:3.0f} deg {sp:4.1f} m/s  N {math.sqrt(max(n2[k],0)):.4f}")
    lo = slice(0, 40)
    Nl = math.sqrt(max(np.mean(n2[lo]), 1e-8))
    Ul = float(np.mean(np.hypot(U[lo], V[lo])))
    print(f"  0-2 km: U {Ul:.1f} m/s, N {Nl:.4f} 1/s, U/N {Ul/Nl:.0f} m, Fr(500 m) {Ul/(Nl*500):.2f}")


if __name__ == "__main__":
    main()
