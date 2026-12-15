"""2-D map panels per model frame: cloud water path over terrain, and vertical velocity at 1000 m MSL.

usage: python panels.py OUTDIR MODEL.npz [MODEL.npz ...]
Writes OUTDIR/<id>_cloud.png and OUTDIR/<id>_w1000.png on the export_3d.py viewer extent (the whole model
window, north up), so they line up with the GOES crops.
"""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import zoom

from export_3d import TOWNS, PEAKS

dem = np.load("/d/dem150.npz")
LAT0, LON0 = float(dem["lat0"]), float(dem["lon0"])
X0, X1 = dem["x"][0] / 1000, dem["x"][-1] / 1000
Y0, Y1 = dem["y"][0] / 1000, dem["y"][-1] / 1000
km = lambda la, lo: ((lo - LON0) * 111.2 * math.cos(math.radians(LAT0)), (la - LAT0) * 111.2)


def hillshade(z, dx):
    gy, gx = np.gradient(z, dx)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    return np.clip(np.sin(math.radians(45)) * np.cos(slope) +
                   np.cos(math.radians(45)) * np.sin(slope) * np.cos(math.radians(315) - aspect), 0, 1)


HS = hillshade(dem["z"].astype(np.float32), float(dem["dx"]))
EXT = (X0, X1, Y0, Y1)


def frame(ax, title):
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y0, Y1)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    for la, lo, n in TOWNS:
        x, y = km(la, lo)
        ax.plot(x, y, "o", ms=2.5, color="#f4f1ea", mec="#1a1a1a", mew=0.5)
        ax.text(x + 1.2, y + 0.8, n, fontsize=7.5, color="#f4f1ea",
                path_effects=[matplotlib.patheffects.withStroke(linewidth=2, foreground="#1a1a1a")])
    x, y = km(*PEAKS[0][:2])
    ax.plot(x, y, "^", ms=6, color="#ffcc33", mec="#1a1a1a", mew=0.6)
    ax.text(0.015, 0.975, title, transform=ax.transAxes, fontsize=9.5, color="#f4f1ea", va="top",
            path_effects=[matplotlib.patheffects.withStroke(linewidth=2.5, foreground="#1a1a1a")])


def main():
    import matplotlib.patheffects  # noqa: F401
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for path in sys.argv[2:]:
        m = np.load(path)
        fid = os.path.basename(path)[:-4]
        z = m["z"]
        qc = m["qc"].astype(np.float32)
        w = m["w"].astype(np.float32)
        lwp = qc.sum(0) * 50.0 / 1000.0                        # g/kg * km, a cloud-depth proxy
        terr = m["terrain"]
        for kind in ("cloud", "w1000"):
            fig = plt.figure(figsize=(7.6, 6.1), dpi=110)
            ax = fig.add_axes([0, 0, 1, 1])
            fig.patch.set_facecolor("#1a1a1a")
            ax.imshow(HS, origin="lower", extent=EXT, cmap="gray", vmin=-0.2, vmax=1.9)
            if kind == "cloud":
                a = np.clip(np.sqrt(lwp / 0.3), 0, 1)
                rgba = np.ones(a.shape + (4,), np.float32)
                rgba[..., 3] = a
                ax.imshow(rgba, origin="lower", extent=EXT, interpolation="bilinear")
                title = "Model cloud water (white = deeper cloud)"
            else:
                k = int(np.argmin(abs(z - 1000.0)))
                wk = np.nan_to_num(w[k])
                rgba = plt.get_cmap("RdBu_r")(np.clip((wk + 1.5) / 3.0, 0, 1))
                rgba[..., 3] = np.clip((np.abs(wk) - 0.1) / 0.5, 0, 0.9)      # weak motion lets the terrain show
                ax.imshow(rgba, origin="lower", extent=EXT, interpolation="bilinear")
                ax.contour(np.linspace(X0, X1, terr.shape[1]), np.linspace(Y0, Y1, terr.shape[0]), terr,
                           [450], colors="#1a1a1a", linewidths=0.5)
                title = "Vertical motion at 1000 m (red up, blue down, +-1.5 m/s)"
            frame(ax, title)
            fig.savefig(os.path.join(out, f"{fid}_{kind}.png"), facecolor=fig.get_facecolor())
            plt.close(fig)
        print(fid, flush=True)


if __name__ == "__main__":
    import matplotlib.patheffects  # noqa: F401
    main()
