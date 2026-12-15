"""Animated vertical cross-section through a CM1 run (PNG frames; encode with ffmpeg).

usage: section.py RUNDIR CASE.json OUTDIR [--every N] [--start MIN]

CASE.json holds: title, base_m, section {from: [x,y], to: [x,y]} in local km (DEM-centred, as
terrain.npz), ztop_km, style ("wave" or "downslope"), tz, start (ISO UTC of model t=0) and labels
[{name, at_km}] along the section.
"""
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import map_coordinates

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
BG, FG, MUTED = "#0b1726", "#e6edf5", "#8aa0b8"
WCM = LinearSegmentedColormap.from_list("wdark", ["#9fd0ff", "#2b6cd6", "#1a2f4d", "#16263b", "#4a1f1f", "#d6452b", "#ffc07a"])


def main():
    run, casef, out = sys.argv[1:4]
    every = int(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 1
    start = float(sys.argv[sys.argv.index("--start") + 1]) if "--start" in sys.argv else 0.0
    case = json.load(open(casef))
    os.makedirs(out, exist_ok=True)
    t = np.load(os.path.join(run, "terrain.npz"))
    files = sorted(glob.glob(os.path.join(run, "cm1out_0*.nc")))[::every]
    d0 = nc.Dataset(files[0])
    xh, yh = d0["xh"][:], d0["yh"][:]                     # km from SW corner
    nx, ny = len(xh), len(yh)
    dxk = float(xh[1] - xh[0])
    ox = float(t["cx"]) - nx * dxk / 2                    # local km of the SW corner
    oy = float(t["cy"]) - ny * dxk / 2
    zt = float(d0["ztop"][:]) if "ztop" in d0.variables else 15.05
    sig = d0["zh"][:]                                     # nominal (sigma) heights, km
    zs = d0["zs"][0] / 1000.0 if d0["zs"].ndim == 3 else d0["zs"][:] / 1000.0
    (x0, y0), (x1, y1) = case["section"]["from"], case["section"]["to"]
    L = float(np.hypot(x1 - x0, y1 - y0))
    s = np.linspace(0, L, int(L / (dxk * 0.5)) + 1)
    ex, ey = (x1 - x0) / L, (y1 - y0) / L
    px = (x0 + s * ex - ox) / dxk - 0.5                   # fractional i index
    py = (y0 + s * ey - oy) / dxk - 0.5
    zsec = map_coordinates(np.asarray(zs), [py, px], order=1)
    Z = zsec[None, :] + sig[:, None] * (zt - zsec[None, :]) / zt    # km, terrain-following
    S = np.broadcast_to(s, Z.shape)
    base = case["base_m"] / 1000.0
    tz = ZoneInfo(case.get("tz", "UTC"))
    t0 = datetime.fromisoformat(case["start"]).replace(tzinfo=timezone.utc)
    ztop = case["ztop_km"]
    nk = int(np.searchsorted(sig, ztop + 0.5)) + 1

    def sec(v):
        a = np.asarray(v[0, :nk])
        return np.stack([map_coordinates(a[k], [py, px], order=1) for k in range(nk)])

    for n, f in enumerate(files):
        d = nc.Dataset(f)
        mins = float(d["time"][0]) / 60.0
        if mins < start:
            continue
        png = os.path.join(out, f"{n:04d}.png")
        if os.path.exists(png):
            continue
        u, v, w, th = sec(d["uinterp"]), sec(d["vinterp"]), sec(d["winterp"]), sec(d["th"])
        qc = sec(d["qc"]) * 1000 if "qc" in d.variables else None
        upar = u * ex + v * ey
        spd = np.hypot(u, v)
        fig, ax = plt.subplots(figsize=(16, 6.4), dpi=120, facecolor=BG)
        ax.set_facecolor("#16263b")
        Zk, Sk = Z[:nk] + base, S[:nk]
        if case["style"] == "wave":
            pc = ax.pcolormesh(Sk, Zk, w, cmap=WCM, vmin=-3, vmax=3, shading="gouraud")
            lab = "vertical motion (m/s)"
        else:
            pc = ax.pcolormesh(Sk, Zk, spd, cmap="inferno", vmin=0, vmax=40, shading="gouraud")
            lab = "wind speed (m/s)"
        ax.contour(Sk, Zk, th, levels=np.arange(250, 400, 1.0), colors="k", linewidths=0.55, alpha=0.55)
        ax.contour(Sk, Zk, th, levels=np.arange(250, 400, 5.0), colors="k", linewidths=1.1, alpha=0.8)
        if qc is not None and qc.max() > 0.01:
            ax.contourf(Sk, Zk, qc, levels=[0.01, 0.1, 10], colors=["#ffffff", "#ffffff"], alpha=0.55)
            ax.contour(Sk, Zk, qc, levels=[0.01], colors="white", linewidths=1.0)
        # wind in the plane of the section, every few points, vertical stretched like the axes
        ks = np.unique(np.searchsorted(Z[:nk, 0], np.arange(0.1, ztop, 0.25)))
        js = np.arange(0, len(s), 8)
        aspect = (s[-1] / 16) / (ztop / 6.4)
        ax.quiver(Sk[np.ix_(ks, js)], Zk[np.ix_(ks, js)], upar[np.ix_(ks, js)], w[np.ix_(ks, js)] * aspect,
                  color="#e6edf5", alpha=0.75, scale=900, width=0.0015, headwidth=3)
        ax.fill_between(s, 0, zsec + base, color="#2c3a2a", zorder=5)
        ax.plot(s, zsec + base, color="#6b8f5e", lw=1.2, zorder=6)
        for lb in case.get("labels", []):
            k = int(np.argmin(abs(s - lb["at_km"])))
            ax.annotate(lb["name"], (s[k], zsec[k] + base), xytext=(0, 14), textcoords="offset points",
                        ha="center", color=FG, fontsize=10, zorder=7,
                        arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
        ax.set_xlim(0, s[-1]); ax.set_ylim(base if base > 0 else 0, ztop + base)
        ax.set_xlabel(case["section"].get("xlabel", "distance along the section (km)"), color=MUTED)
        ax.set_ylabel("height (km MSL)", color=MUTED)
        ax.tick_params(colors=MUTED)
        for sp_ in ax.spines.values():
            sp_.set_color("#2a3d57")
        when = (t0 + timedelta(minutes=mins)).astimezone(tz)
        ax.set_title(f"{case['title']}   ·   CM1 250 m   ·   model minute {mins:.0f}   ·   {when:%-I:%M %p %Z}",
                     color=FG, loc="left", fontsize=13)
        cb = fig.colorbar(pc, ax=ax, pad=0.01, fraction=0.025)
        cb.set_label(lab, color=MUTED); cb.ax.tick_params(colors=MUTED)
        fig.tight_layout()
        fig.savefig(png, facecolor=BG)
        plt.close(fig)
        print(png, flush=True)


if __name__ == "__main__":
    main()
