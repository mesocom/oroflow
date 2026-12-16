"""GOES-19 band-2 loop frames for a case (crop, labels, local time) -> OUTDIR/####.png; encode with ffmpeg.

usage: python goes_loop.py GOESDIR OUTDIR "TITLE" [--box S,N,W,E] [--hours 15,16,19,20,21] [--utc-offset -5]
"""
import glob, os, sys
from datetime import datetime, timedelta
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

P = {'Lookout Mtn': (34.99, -85.36), 'Elder Mtn': (35.04, -85.38), 'Chattanooga': (35.045, -85.31), 'Collegedale': (35.053, -85.05),
     'Signal Mtn': (35.12, -85.34), 'Harrison': (35.11, -85.14), 'Ringgold': (34.916, -85.11), 'Soddy-Daisy': (35.24, -85.19),
     'Jasper': (35.074, -85.626), 'Trenton': (34.872, -85.509), 'Cleveland': (35.159, -84.877)}


def arg(n, d):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def main():
    src, out, title = sys.argv[1:4]
    S, N, W, E = (float(v) for v in arg("--box", "34.75,35.35,-85.75,-84.85").split(","))
    hrs = arg("--hours", "15,16,19,20,21").split(",")
    off = float(arg("--utc-offset", -5))
    os.makedirs(out, exist_ok=True)
    fs = sorted(f for f in glob.glob(src + "/*.npz") if f.split("_c02_")[1][7:9] in hrs)
    for n, f in enumerate(fs):
        z = np.load(f)
        t = datetime.strptime(str(z["stamp"])[:11], "%Y%j%H%M") + timedelta(hours=off)
        r = z["refl"]; m = (z["lat"] > S) & (z["lat"] < N) & (z["lon"] > W) & (z["lon"] < E)
        lo, hi = np.percentile(r[m], 1), np.percentile(r[m], 99.7)
        v = np.clip((r - lo) / (hi - lo + 1e-6), 0, 1) ** 0.8
        fig = plt.figure(figsize=(12.8, 10.24), dpi=100, facecolor="#0b1220")
        ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor("#0b1220")
        ax.pcolormesh(z["lon"], z["lat"], v, cmap="gray", shading="auto", vmin=0, vmax=1)
        for k, (la, lon) in P.items():
            ax.plot(lon, la, "o", color="#ff5070", ms=4); ax.text(lon + .008, la + .006, k, color="w", fontsize=11)
        ax.set_xlim(W, E); ax.set_ylim(S, N); ax.set_aspect(1 / np.cos(np.radians((S + N) / 2))); ax.axis("off")
        ax.text(0.015, 0.03, f"{title}\n{t:%-I:%M %p} EST  ·  GOES-19 visible, 0.5 km, every 5 min", transform=ax.transAxes,
                color="w", fontsize=15, va="bottom", bbox=dict(facecolor="#08101c", alpha=0.7, edgecolor="none", pad=8))
        fig.savefig(os.path.join(out, f"{n:04d}.png"), facecolor="#0b1220"); plt.close(fig)
    print(len(fs), "frames")


if __name__ == "__main__":
    main()
