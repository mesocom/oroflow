"""Linear 3-D mountain-wave model driven by an HRRR column, over real terrain, with wave clouds.

The flow is the horizontally uniform background profile U(z), V(z), N^2(z) of the HRRR hour (a column
average over the box), perturbed by terrain.  For every horizontal wavenumber (k, l) the vertical
velocity obeys the Taylor-Goldstein equation (Boussinesq, non-hydrostatic)

    w'' + [ N^2 K^2 / W^2  -  W'' / W  -  K^2 ] w = 0,      W = U k + V l - i eps,  K^2 = k^2 + l^2

with w(0) = i W h(k,l) at the ground and a radiation / decay condition at the top (Smith 1980; the
small Rayleigh friction eps sets the sign of m and keeps trapped modes and critical levels finite).
It is integrated top-down through thin constant-coefficient layers, normalised at every step, so
evanescent and trapped solutions stay accurate.  Saturated layers use the moist Brunt-Vaisala
frequency (Durran & Klemp 1982), which is what lets a cloud-topped boundary layer under an
inversion act as a wave duct.

Clouds: a parcel now at height z came from z - eta (eta = w / i W, the vertical displacement).  It
carries the water of its origin level; it holds cloud water beta * (z - z_lcl(origin)) above its
lifting condensation level (z_lcl below the origin, by qc/beta, if the origin was already cloudy).

usage: python lw_model.py DEM.npz HRRR.npz OUT.npz [--eps 4e-4]
"""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy.ndimage import gaussian_filter, zoom

G, RD, CP, LV, EPS_W = 9.80665, 287.05, 1004.0, 2.5e6, 0.622
BASE = 200.0           # m MSL: the model's flat lower boundary (about the Tennessee River)
DZ = 50.0
ZTOP = 14_000.0
DX = 200.0             # model grid
PAD = 100_000.0        # padding around the terrain, with a smooth ramp to BASE (trapped waves must
                       # die out before the periodic FFT domain wraps them round to the upstream side)
KMAX_LAMBDA = 1200.0    # shortest wavelength kept (m)
OUT_TOP = 5_000.0      # output levels 0..OUT_TOP above BASE
UPSTREAM_OF = (35.03, -85.375)
UPSTREAM_R_KM = 15.0


def qsat(T, p):
    es = 611.2 * np.exp(17.67 * (T - 273.15) / (T - 29.65))
    return EPS_W * es / (p - (1 - EPS_W) * es)


def background(h, zr, moist=True):
    """Column-average profile of the HRRR hour on heights zr above BASE (m)."""
    p = h["p"] * 100.0
    gh, orog = h["gh"], h["orog"]
    # Upstream column: 45 km upwind of Lookout Valley along the mean wind of the lowest ~1.5 km
    # (pressure levels within 150 hPa of the surface), averaged over a 15 km radius.
    lat, lon = h["lat"], h["lon"]
    low = (h["p"][:, None, None] > (h["sp"][None] / 100.0 - 150.0)) & (gh > orog[None])
    ub = float(np.nanmean(np.where(low, h["u"], np.nan)))
    vb = float(np.nanmean(np.where(low, h["v"], np.nan)))
    sp = math.hypot(ub, vb) or 1.0
    clat = UPSTREAM_OF[0] - 45.0 * vb / sp / 111.2
    clon = UPSTREAM_OF[1] - 45.0 * ub / sp / (111.2 * math.cos(math.radians(clat)))
    dist = np.hypot((lat - clat) * 111.2, (lon - clon) * 111.2 * math.cos(math.radians(clat)))
    near = dist < UPSTREAM_R_KM
    above = (gh > orog[None] + 30.0) & near[None]
    def cmean(a):
        a = np.where(above, a, np.nan)
        return np.nanmean(a.reshape(a.shape[0], -1), axis=1)
    z = cmean(gh)
    keep = np.isfinite(z)
    z = z[keep]
    prof = {k: cmean(h[k])[keep] for k in ("t", "r", "u", "v", "clwmr")}
    pk = p[keep]
    o = np.argsort(z)
    zm = zr + BASE
    out = {k: np.interp(zm, z[o], prof[k][o]) for k in prof}
    out["p"] = np.exp(np.interp(zm, z[o], np.log(pk[o])))
    T, P = out["t"], out["p"]
    qs = qsat(T, P)
    out["qv"] = np.clip(out["r"], 1, 100) / 100.0 * qs
    out["qc"] = np.clip(out["clwmr"], 0, None)
    theta = T * (1e5 / P) ** (RD / CP)
    dthdz = np.gradient(theta, zr)
    n2_dry = G / theta * dthdz
    # Moist N^2 (Durran & Klemp 1982, eq. 36) where the layer is saturated.
    gm = G * (1 + LV * qs / (RD * T)) / (CP + LV ** 2 * qs * EPS_W / (RD * T ** 2))
    qw = qs + out["qc"]
    n2_moist = G * (np.gradient(T, zr) + gm) / T * (1 + LV * qs / (RD * T)) - G / (1 + qw) * np.gradient(qw, zr)
    sat = (out["qv"] + out["qc"]) >= 0.98 * qs
    sat = gaussian_filter(sat.astype(float), 2) > 0.5
    n2 = np.where(sat & moist, n2_moist, n2_dry)
    sm = lambda a, s=3: gaussian_filter(a, s, mode="nearest")
    out["n2"] = np.clip(sm(n2), 2e-6, None)
    out["n2_dry"] = sm(n2_dry)
    out["sat"] = sat
    out["U"], out["V"] = sm(out["u"], 4), sm(out["v"], 4)
    out["gamma_m"] = gm
    # beta: cloud water gained per metre of saturated ascent (kg/kg/m) = -dqs/dz along the moist adiabat.
    out["beta"] = np.clip(qs * (LV * gm / (461.5 * T ** 2) - G / (RD * T)), 1e-7, None)
    # Lift needed to saturate the mean air (total water vs saturation), negative where it holds cloud.
    qt = out["qv"] + out["qc"]
    rate_dry = np.clip(qs * (LV * G / (CP * 461.5 * T ** 2) - G / (RD * T)), 1e-7, None)
    deficit = qs - qt
    out["dz_sat"] = np.where(deficit > 0, deficit / rate_dry, deficit / out["beta"])
    out["upstream"] = (clat, clon)
    return out


def terrain(dem):
    z = dem["z"].astype(np.float64)
    f = DX / float(dem["dx"])
    zc = zoom(gaussian_filter(z, 0.5 * f), 1 / f, order=1)
    ny, nx = zc.shape
    npad = int(PAD / DX)
    Ny, Nx = ny + 2 * npad, nx + 2 * npad
    Ny, Nx = [int(math.ceil(n / 128) * 128) for n in (Ny, Nx)]
    hgt = np.full((Ny, Nx), 0.0)
    oy, ox = (Ny - ny) // 2, (Nx - nx) // 2
    h0 = np.clip(zc - BASE, 0, None)
    hgt[oy:oy + ny, ox:ox + nx] = h0
    # Fill the padding by nearest-edge extension, then ramp to 0 with distance from the terrain.
    yy, xx = np.mgrid[0:Ny, 0:Nx]
    cy = np.clip(yy, oy, oy + ny - 1)
    cx = np.clip(xx, ox, ox + nx - 1)
    ext = hgt[cy, cx]
    dist = np.hypot(np.clip(oy - yy, 0, None) + np.clip(yy - (oy + ny - 1), 0, None),
                    np.clip(ox - xx, 0, None) + np.clip(xx - (ox + nx - 1), 0, None)) * DX
    ramp = np.where(dist <= 0, 1.0, 0.5 * (1 + np.cos(np.pi * np.clip(dist / 40_000.0, 0, 1))))
    ext = gaussian_filter(ext, 10) * (dist > 0) + ext * (dist <= 0)
    hgt = ext * ramp
    return hgt, (oy, ox, ny, nx), zc


def solve(hgt, bg, zr, eps, win, curv=True):
    Ny, Nx = hgt.shape
    k = 2 * np.pi * np.fft.rfftfreq(Nx, DX)
    l = 2 * np.pi * np.fft.fftfreq(Ny, DX)
    KX, LY = np.meshgrid(k, l)
    K2 = KX ** 2 + LY ** 2
    kmax = 2 * np.pi / KMAX_LAMBDA
    sel = (K2 > 0) & (K2 < kmax ** 2)
    kk, ll, K2s = KX[sel], LY[sel], K2[sel]
    hh = np.fft.rfft2(hgt)[sel]
    U, V, n2 = bg["U"], bg["V"], bg["n2"]
    Upp = np.gradient(np.gradient(U, zr), zr)
    Vpp = np.gradient(np.gradient(V, zr), zr)
    nz = len(zr)
    iout = np.where(zr <= OUT_TOP)[0]
    # top boundary
    def coef(j):
        W = U[j] * kk + V[j] * ll - 1j * eps
        Wpp = Upp[j] * kk + Vpp[j] * ll
        return n2[j] * K2s / W ** 2 - (Wpp / W if curv else 0) - K2s
    m2 = coef(nz - 1)
    m = np.sqrt(m2.astype(np.complex128))
    m = np.where(m.imag < 0, -m, m)
    a = np.ones_like(m)            # w
    b = 1j * m                     # w'
    logc = np.zeros(len(m))
    store = np.zeros((len(iout), len(m)), np.complex64)
    storelog = np.zeros((len(iout), len(m)))
    pos = {j: n for n, j in enumerate(iout)}
    if nz - 1 in pos:
        store[pos[nz - 1]], storelog[pos[nz - 1]] = a, logc
    for j in range(nz - 2, -1, -1):
        mm = np.sqrt(0.5 * (coef(j) + coef(j + 1)).astype(np.complex128))
        c, s = np.cos(mm * DZ), np.sin(mm * DZ)
        sinc = np.where(np.abs(mm) > 1e-12, s / np.where(np.abs(mm) > 1e-12, mm, 1), DZ)
        a, b = a * c - b * sinc, a * mm * s + b * c
        nrm = np.maximum(np.abs(a), np.abs(b) / np.sqrt(K2s))
        a, b = a / nrm, b / nrm
        logc += np.log(nrm)
        if j in pos:
            store[pos[j]], storelog[pos[j]] = a, logc
    w0 = 1j * (U[0] * kk + V[0] * ll - 1j * eps) * hh
    a0, l0 = store[pos[0]], storelog[pos[0]]
    what = w0[None] * store / a0[None] * np.exp(storelog - l0[None])
    W_lev = (U[iout][:, None] * kk[None] + V[iout][:, None] * ll[None] - 1j * eps)
    eta_hat = what / (1j * W_lev)
    oy, ox, ny, nx = win
    wf = np.zeros((len(iout), ny, nx), np.float32)
    ef = np.zeros((len(iout), ny, nx), np.float32)
    buf = np.zeros(KX.shape, np.complex128)
    for n in range(len(iout)):
        buf[:] = 0
        buf[sel] = what[n]
        wf[n] = np.fft.irfft2(buf, s=(Ny, Nx))[oy:oy + ny, ox:ox + nx]
        buf[:] = 0
        buf[sel] = eta_hat[n]
        ef[n] = np.fft.irfft2(buf, s=(Ny, Nx))[oy:oy + ny, ox:ox + nx]
    return wf, ef, zr[iout]


def clouds(eta, bg, zo, zr):
    """Cloud water (g/kg) of parcels displaced by eta, from origin-level properties."""
    qc = np.zeros_like(eta)
    for n, z in enumerate(zo):
        z0 = z - eta[n]
        dz_sat = np.interp(z0, zr, bg["dz_sat"])
        beta = np.interp(z, zr, bg["beta"])
        qc[n] = 1e3 * beta * np.clip(eta[n] - dz_sat, 0, None)
    return qc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dem")
    ap.add_argument("hrrr")
    ap.add_argument("out")
    ap.add_argument("--eps", type=float, default=2e-4)
    ap.add_argument("--no-curv", action="store_true")
    ap.add_argument("--dry", action="store_true", help="dry N^2 everywhere")
    ap.add_argument("--wind-scale", type=float, default=1.0, help="sensitivity test only")
    a = ap.parse_args()
    dem, h = np.load(a.dem), np.load(a.hrrr)
    zr = np.arange(0.0, ZTOP + 1, DZ)
    bg = background(h, zr, moist=not a.dry)
    bg["U"], bg["V"] = bg["U"] * a.wind_scale, bg["V"] * a.wind_scale
    hgt, (oy, ox, ny, nx), zc = terrain(dem)
    w, eta, zo = solve(hgt, bg, zr, a.eps, (oy, ox, ny, nx), curv=not a.no_curv)
    # The profile is the column over the upstream circle, so its air has already been displaced by the
    # terrain there (the plateau lifts it ~350 m).  Clouds follow the displacement relative to that column.
    la = zoom(dem["lat"], (ny / dem["lat"].shape[0], nx / dem["lat"].shape[1]), order=1)
    lo = zoom(dem["lon"], (ny / dem["lon"].shape[0], nx / dem["lon"].shape[1]), order=1)
    clat, clon = bg["upstream"]
    near = np.hypot((la - clat) * 111.2, (lo - clon) * 111.2 * math.cos(math.radians(clat))) < UPSTREAM_R_KM
    eta_up = np.array([np.nanmean(np.where(zo[n] > zc[near] - BASE + 30, eta[n][near], np.nan)) if near.any() else 0.0
                       for n in range(len(zo))])
    eta_up = np.nan_to_num(eta_up)
    qc = clouds(eta - eta_up[:, None, None], bg, zo, zr)
    ground = zc[None] - BASE
    qc[zo[:, None, None] < ground] = 0
    w[zo[:, None, None] < ground] = np.nan
    np.savez_compressed(a.out, w=w.astype(np.float16), qc=qc.astype(np.float16), z=zo + BASE, terrain=zc.astype(np.float32),
                        dx=DX, valid=h["valid"], eps=a.eps,
                        zr=zr + BASE, **{"prof_" + k: bg[k] for k in ("U", "V", "n2", "n2_dry", "qc", "dz_sat", "t", "r")})
    up = np.nanmax(np.abs(w[(zo > 800) & (zo < 2000)]))
    print("upstream column", np.round(bg["upstream"], 3), "eta_up at 0.5/1/1.5 km MSL",
          [round(float(np.interp(z, zo + BASE, eta_up))) for z in (500, 1000, 1500)])
    print(f"{h['valid']} grid {nx}x{ny} levels {len(zo)}  max|w| 1-2 km {up:.2f} m/s  max qc {np.nanmax(qc):.2f} g/kg")


if __name__ == "__main__":
    main()
