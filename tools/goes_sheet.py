import glob, sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from datetime import datetime, timedelta
d, out = sys.argv[1:3]
fs = sorted(glob.glob(d + '/*.npz'))
P = {'Lookout Mtn': (34.99, -85.36), 'Elder Mtn': (35.04, -85.38), 'Chattanooga': (35.045, -85.31), 'Collegedale': (35.053, -85.05),
     'Ooltewah': (35.075, -85.06), 'Signal Mtn': (35.12, -85.34), 'Soddy-Daisy': (35.24, -85.19), 'Ringgold': (34.916, -85.11), 'Harrison': (35.11, -85.14)}
n = len(fs); c = 5; r = (n + c - 1) // c
fig, axs = plt.subplots(r, c, figsize=(c * 5, r * 4.4), facecolor='k')
for ax, f in zip(axs.flat, fs):
    z = np.load(f); st = str(z['stamp']); t = datetime.strptime(st[:11], '%Y%j%H%M') - timedelta(hours=5)
    ax.pcolormesh(z['lon'], z['lat'], np.clip(z['refl'], 0, 0.8) ** 0.6, cmap='gray', vmin=0, vmax=0.88, shading='auto')
    for k, (la, lo) in P.items():
        ax.plot(lo, la, 'r+', ms=6); ax.text(lo + .01, la + .008, k, color='yellow', fontsize=7)
    ax.set_xlim(-85.6, -84.85); ax.set_ylim(34.8, 35.35); ax.set_aspect(1 / np.cos(np.radians(35)))
    ax.set_title(t.strftime('%b %d %H:%M EST'), color='w', fontsize=10); ax.set_xticks([]); ax.set_yticks([])
for ax in list(axs.flat)[n:]: ax.axis('off')
plt.tight_layout(); plt.savefig(out, dpi=80, facecolor='k')
