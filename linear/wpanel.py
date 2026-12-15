import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fs=sys.argv[2:]; fig,axs=plt.subplots(2,len(fs),figsize=(6*len(fs),9))
for c,f in enumerate(fs):
    m=np.load(f); z=m["z"]; w=m["w"].astype(np.float32); qc=m["qc"].astype(np.float32)
    k=np.argmin(abs(z-1700)); axs[0,c].imshow(w[k],origin="lower",cmap="RdBu_r",vmin=-1.5,vmax=1.5); axs[0,c].set_title(f.split("/")[-1]+" w 1700")
    lwp=qc.sum(0); axs[1,c].imshow(np.sqrt(lwp/np.nanpercentile(lwp,99)),origin="lower",cmap="gray",vmin=0,vmax=1)
    axs[0,c].contour(m["terrain"],[450],colors="k",linewidths=.4); axs[1,c].contour(m["terrain"],[450],colors="orange",linewidths=.4)
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=50)
