import sys, glob, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d=np.load("/d/dem150.npz")
fs=sorted(glob.glob("/d/goes/*.npz"))
fs=[f for f in fs if any(s in f for s in sys.argv[1:])] or fs[::3]
fig,axs=plt.subplots(2,2,figsize=(16,12))
for ax,f in zip(axs.flat,fs):
    g=np.load(f)
    ax.pcolormesh(g["lon"],g["lat"],np.sqrt(np.clip(g["refl"],0,1)),cmap="gray",vmin=0,vmax=1,shading="auto")
    ax.contour(d["lon"],d["lat"],d["z"],[450],colors=["orange"],linewidths=.6)
    ax.plot(-85.3652,35.0722,"c^"); ax.set_xlim(-86.05,-84.7); ax.set_ylim(34.55,35.45); ax.set_title(str(g["stamp"]))
    ax.set_aspect(1/np.cos(np.radians(35)))
plt.tight_layout(); plt.savefig("/d/goes_quick.png",dpi=60)
