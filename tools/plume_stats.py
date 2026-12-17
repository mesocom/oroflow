"""Cloud along a strip of a CM1 run, minute by minute: cover, base and top heights, updrafts.

    python plume_stats.py RUNDIR X0,X1,Y0,Y1 [--every N] [--start-local HH:MM]

Box in model km (terrain.npz x, y).  Heights: cloud base is the lowest cloudy level (qc > 0.01 g/kg) above
the ground in each cloudy column, reported as median AGL; top is the 95th percentile of the highest cloudy
level, MSL (terrain base added).  w max is the largest updraft in the box below 2 km.
"""
import glob, os, sys
import numpy as np
import netCDF4 as nc

run = sys.argv[1]; x0, x1, y0, y1 = (float(v) for v in sys.argv[2].split(","))
every = int(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 5
hh, mm = (int(v) for v in (sys.argv[sys.argv.index("--start-local") + 1] if "--start-local" in sys.argv else "0:0").split(":"))
t = np.load(os.path.join(run, "terrain.npz")); base = float(t["base"])
xs, ys = t["x"] / 1000, t["y"] / 1000
I = (xs >= x0) & (xs <= x1); J = (ys >= y0) & (ys <= y1)
print("local   min  cover%  base AGL (m) med/10%   top MSL (m) p95   w max   qc max")
for f in sorted(glob.glob(os.path.join(run, "cm1out_0*.nc")))[::every]:
    d = nc.Dataset(f); m = float(d["time"][0]) / 60
    qc = np.asarray(d["qc"][0])[:, J][:, :, I] * 1000; w = np.asarray(d["winterp"][0])[:, J][:, :, I]
    zh = np.asarray(d["zh"][:]) * 1000; zs = np.asarray(d["zs"][0] if d["zs"].ndim == 3 else d["zs"][:])[J][:, I]
    ztop = float(d["ztop"][:]) * 1000 if "ztop" in d.variables else 4000.0
    d.close()
    # zh is the height of sigma levels over flat ground; actual height z = zs + zh * (1 - zs / ztop)
    z = zs[None] + zh[:, None, None] * (1 - zs[None] / ztop)
    cl = qc > 0.01
    col = cl.any(0)
    s = f"{(hh*60+mm+int(m))//60:02d}:{(hh*60+mm+int(m))%60:02d}  {m:4.0f}  {col.mean()*100:5.1f}"
    if col.any():
        kb = np.argmax(cl, 0); kt = cl.shape[0] - 1 - np.argmax(cl[::-1], 0)
        zb = np.take_along_axis(z, kb[None], 0)[0] - zs; zt = np.take_along_axis(z, kt[None], 0)[0] + base
        s += f"   {np.median(zb[col]):6.0f} / {np.percentile(zb[col], 10):5.0f}      {np.percentile(zt[col], 95):6.0f}"
    else:
        s += "        -                 -   "
    low = z < 2000
    s += f"   {w[low].max():5.1f}   {qc.max():5.2f}"
    print(s, flush=True)
