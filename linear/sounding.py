import sys, numpy as np
f=np.load(sys.argv[1]); lat,lon=f["lat"],f["lon"]
plat,plon=float(sys.argv[2]),float(sys.argv[3])
j,i=np.unravel_index(np.argmin((lat-plat)**2+((lon-plon)*0.82)**2),lat.shape)
print(f["valid"], "orog",f["orog"][j,i].round(), "sp",(f["sp"][j,i]/100).round())
p=f["p"]; 
for k in range(len(p)):
    z=f["gh"][k,j,i]
    if z<f["orog"][j,i] or p[k]<300: continue
    u,v=f["u"][k,j,i],f["v"][k,j,i]; sp=np.hypot(u,v); d=(np.degrees(np.arctan2(-u,-v))%360)
    th=f["t"][k,j,i]*(1000/p[k])**0.2857
    print(f"{p[k]:5.0f} z{z:6.0f} T{f['t'][k,j,i]-273.15:6.1f} th{th:6.1f} RH{f['r'][k,j,i]:4.0f} {d:4.0f}/{sp:4.1f} w{f['w'][k,j,i]:6.2f} qc{f['clwmr'][k,j,i]*1e3:5.2f}")
