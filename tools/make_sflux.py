"""Surface heat and moisture flux maps for CM1 (sflux.dat, read by the oroflow patch to sfcphys.F).

    python make_sflux.py RUNDIR START_UTC MINUTES [--every 5] [--tau T:F,T:F,...] [--bowen 0.25]
                         [--albedo 0.15] [--lw 40] [--ground 0.1] [--png OUT.png]

RUNDIR holds terrain.npz (make_terrain.py).  START_UTC like 2026-11-05T12:30 is model time 0.
For each map time: sun position (NOAA), clear-sky direct + diffuse sunlight, direct beam on each cell
from its slope and aspect, cast shadows from the terrain along the sun direction, then
  available = (1 - albedo) * sunlight * ... - LW (net longwave loss, W/m2) - ground fraction * sunlight,
split by the Bowen ratio into sensible H and latent LE.  --tau gives the cloud transmission of the
direct beam against minutes after START (linear between points), e.g. fog burning off.
Fluxes are written kinematic: theta flux H/(rho cp) in K m/s, vapour flux LE/(rho Lv) in kg/kg m/s.
"""
import math
import os
import sys
from datetime import datetime, timedelta

import numpy as np
from scipy.ndimage import map_coordinates

RHO, CP, LV = 1.17, 1004.6, 2.45e6


def arg(name, default, cast=float):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def sun(lat, lon, t):
    """Elevation and azimuth (deg, azimuth clockwise from north) for a UTC datetime (NOAA formulas)."""
    jd = (t - datetime(2000, 1, 1, 12)).total_seconds() / 86400 + 2451545.0
    jc = (jd - 2451545) / 36525
    L0 = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360
    M = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)
    e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)
    C = (math.sin(math.radians(M)) * (1.914602 - jc * (0.004817 + 0.000014 * jc))
         + math.sin(math.radians(2 * M)) * (0.019993 - 0.000101 * jc) + math.sin(math.radians(3 * M)) * 0.000289)
    lam = L0 + C - 0.00569 - 0.00478 * math.sin(math.radians(125.04 - 1934.136 * jc))
    eps = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60
    eps += 0.00256 * math.cos(math.radians(125.04 - 1934.136 * jc))
    dec = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    y = math.tan(math.radians(eps / 2)) ** 2
    eqt = 4 * math.degrees(y * math.sin(2 * math.radians(L0)) - 2 * e * math.sin(math.radians(M))
                           + 4 * e * y * math.sin(math.radians(M)) * math.cos(2 * math.radians(L0))
                           - 0.5 * y * y * math.sin(4 * math.radians(L0)) - 1.25 * e * e * math.sin(2 * math.radians(M)))
    tst = (t.hour * 60 + t.minute + t.second / 60 + eqt + 4 * lon) % 1440
    ha = tst / 4 - 180
    zen = math.degrees(math.acos(math.sin(math.radians(lat)) * math.sin(math.radians(dec))
                                 + math.cos(math.radians(lat)) * math.cos(math.radians(dec)) * math.cos(math.radians(ha))))
    az = (math.degrees(math.atan2(math.sin(math.radians(ha)),
                                  math.cos(math.radians(ha)) * math.sin(math.radians(lat))
                                  - math.tan(math.radians(dec)) * math.cos(math.radians(lat)))) + 180) % 360
    return 90 - zen, az


def main():
    run, start, minutes = sys.argv[1], datetime.fromisoformat(sys.argv[2]), float(sys.argv[3])
    every = arg("--every", 5.0)
    bowen, albedo, lw, gfrac = arg("--bowen", 0.25), arg("--albedo", 0.15), arg("--lw", 40.0), arg("--ground", 0.1)
    taus = [tuple(float(v) for v in q.split(":")) for q in arg("--tau", "0:0.75", str).split(",")]
    tt, tv = np.array([q[0] for q in taus]), np.array([q[1] for q in taus])
    ter = np.load(os.path.join(run, "terrain.npz"))
    zs = ter["zs"].astype(float); dx = float(ter["dx"])
    ny, nx = zs.shape
    lat0, lon0 = float(ter["lat"].mean()), float(ter["lon"].mean())
    gy, gx = np.gradient(zs, dx)                       # rows = y (south -> north), cols = x (west -> east)
    nrm = np.stack([-gx, -gy, np.ones_like(zs)]); nrm /= np.linalg.norm(nrm, axis=0)
    cos_slope = nrm[2]
    times = np.arange(0, minutes + 0.01, every)
    maps_th, maps_qv, info = [], [], []
    J, I = np.mgrid[0:ny, 0:nx].astype(float)
    for m in times:
        t = start + timedelta(minutes=float(m))
        el, az = sun(lat0, lon0, t)
        tau = float(np.interp(m, tt, tv))
        if el <= 0.5:
            sw = np.zeros_like(zs); lit = np.zeros_like(zs); dni = 0.0
        else:
            se, ce = math.sin(math.radians(el)), math.cos(math.radians(el))
            s = np.array([math.sin(math.radians(az)) * ce, math.cos(math.radians(az)) * ce, se])
            am = 1 / (se + 0.50572 * (el + 6.07995) ** -1.6364)          # Kasten-Young air mass
            dni = 1361 * 0.72 ** am                                        # clear-sky direct normal
            dhi = 1361 * se * (0.27 - 0.29 * 0.72 ** am)                    # clear-sky diffuse (rough)
            cosi = np.clip(nrm[0] * s[0] + nrm[1] * s[1] + nrm[2] * s[2], 0, None)
            # cast shadows: march toward the sun; shadowed if terrain rises above the ray
            lit = np.ones_like(zs)
            step = dx / 2
            for k in range(1, int(8000 / step)):
                d = k * step
                hi = map_coordinates(zs, [J + s[1] / ce * d / dx, I + s[0] / ce * d / dx], order=1, mode="nearest")
                lit[hi > zs + d * math.tan(math.radians(el))] = 0.0
            # cloud: direct beam scaled by tau, the blocked part partly scattered into diffuse
            direct = tau * dni * cosi * lit
            diffuse = (dhi + 0.3 * (1 - tau) * dni * se) * (1 + cos_slope) / 2
            sw = direct + diffuse
        avail = (1 - albedo) * sw - lw * (0.3 + 0.7 * tau) - gfrac * sw
        avail = np.maximum(avail, -15.0)
        H = avail * bowen / (1 + bowen)
        LE = np.where(avail > 0, avail / (1 + bowen), 0.0)
        maps_th.append((H / (RHO * CP)).astype(np.float32))
        maps_qv.append((LE / (RHO * LV)).astype(np.float32))
        info.append((m, t, el, az, tau, dni, float(H.mean()), float(LE.mean()), float(H.max()), float(lit.mean())))
    # write: record 1 header, then theta / qv maps; CM1 arrays are (i=x, j=y), Fortran order
    with open(os.path.join(run, "sflux.dat"), "wb") as f:
        hdr = np.zeros((ny, nx), np.float32); hdr.flat[0:3] = [len(times), 0.0, every * 60.0]
        f.write(hdr.tobytes())
        for a, b in zip(maps_th, maps_qv):
            f.write(a.tobytes()); f.write(b.tobytes())
    print(f"sflux.dat: {len(times)} maps every {every:g} min, {nx}x{ny}")
    print(" min  UTC    el    az   tau  DNI   H mean  LE mean  H max  sunlit")
    for m, t, el, az, tau, dni, hm, lm, hx, lf in info[::max(1, len(info) // 13)]:
        print(f"{m:4.0f}  {t:%H:%M} {el:5.1f} {az:5.0f}  {tau:4.2f} {dni:4.0f}  {hm:6.0f}  {lm:7.0f}  {hx:5.0f}  {lf*100:4.0f}%")
    png = arg("--png", None, str)
    if png:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        pick = [int(round(x)) for x in np.linspace(0, len(times) - 1, 4)]
        fig, axs = plt.subplots(1, 4, figsize=(20, 4.8))
        for ax, k in zip(axs, pick):
            Hk = maps_th[k] * RHO * CP + maps_qv[k] * RHO * LV
            im = ax.imshow(Hk, origin="lower", cmap="inferno", vmin=0, vmax=450,
                           extent=[ter["x"][0] / 1000, ter["x"][-1] / 1000, ter["y"][0] / 1000, ter["y"][-1] / 1000])
            ax.contour(ter["x"] / 1000, ter["y"] / 1000, zs, levels=[50, 150, 250, 350], colors="c", linewidths=.4)
            ax.set_title(f"{info[k][1]:%H:%M} UTC  sun {info[k][2]:.0f} deg up, az {info[k][3]:.0f}")
        fig.colorbar(im, ax=axs, label="H + LE (W/m2)", shrink=.8)
        fig.savefig(png, dpi=70, bbox_inches="tight")


if __name__ == "__main__":
    main()
