"""Model cloud / w vs GOES visible.  usage: compare.py MODEL.npz GOES_STAMP OUT.png"""
import sys, glob, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m = np.load(sys.argv[1]); dem = np.load("/d/dem150.npz")
g = np.load(glob.glob(f"/d/goes/*{sys.argv[2]}*.npz")[0])
f = 200 / 150
lat = dem["lat"][::1, ::1]; lon = dem["lon"]
from scipy.ndimage import zoom
ny, nx = m["terrain"].shape
LAT = zoom(dem["lat"], (ny / dem["lat"].shape[0], nx / dem["lat"].shape[1]), order=1)
LON = zoom(dem["lon"], (ny / dem["lon"].shape[0], nx / dem["lon"].shape[1]), order=1)
z = m["z"]; qc = m["qc"].astype(np.float32); w = m["w"].astype(np.float32)
lwp = qc.sum(0) * 50 / 1000          # g/kg*m -> rough
fig, axs = plt.subplots(2, 2, figsize=(17, 13))
ax = axs[0, 0]
ax.pcolormesh(g["lon"], g["lat"], np.sqrt(np.clip(g["refl"], 0, 1)), cmap="gray", vmin=0, vmax=1, shading="auto")
ax.set_title(f"GOES-19 visible {g['stamp']}")
ax = axs[0, 1]
ax.set_facecolor("k")
ax.pcolormesh(LON, LAT, np.sqrt(np.clip(lwp / max(np.nanpercentile(lwp, 99), 1e-3), 0, 1)), cmap="gray", vmin=0, vmax=1, shading="auto")
ax.set_title(f"model cloud water path  valid {m['valid']}")
for ax, zl in ((axs[1, 0], 1000), (axs[1, 1], 1700)):
    k = np.argmin(abs(z - zl))
    pc = ax.pcolormesh(LON, LAT, w[k], cmap="RdBu_r", vmin=-1.5, vmax=1.5, shading="auto")
    ax.contour(LON, LAT, m["terrain"], [450], colors="k", linewidths=.5)
    ax.set_title(f"model w at {z[k]:.0f} m MSL"); plt.colorbar(pc, ax=ax, shrink=.7)
for ax in axs.flat:
    ax.plot(-85.3652, 35.0722, "c^"); ax.set_xlim(-86.05, -84.7); ax.set_ylim(34.55, 35.45)
    ax.set_aspect(1 / np.cos(np.radians(35)))
for a_ in axs[0]: a_.contour(LON, LAT, m["terrain"], [450], colors="orange", linewidths=.5)
plt.tight_layout(); plt.savefig(sys.argv[3], dpi=55)
p = {k[5:]: m[k] for k in m.files if k.startswith("prof_")}; zr = m["zr"]
for zz in range(200, 4001, 200):
    i = np.argmin(abs(zr - zz)); U, V = p["U"][i], p["V"][i]
    print(f"{zz:5d} {np.degrees(np.arctan2(-U,-V))%360:4.0f}/{np.hypot(U,V):4.1f} across(300){-(U*np.sin(np.radians(300))+V*np.cos(np.radians(300))):5.1f} N2 {p['n2'][i]*1e4:6.2f} dry {p['n2_dry'][i]*1e4:6.2f} RH {p['r'][i]:3.0f} qc {p['qc'][i]*1e3:.2f} dzsat {p['dz_sat'][i]:5.0f}")
