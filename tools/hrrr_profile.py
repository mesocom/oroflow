import sys, numpy as np
for f in sys.argv[1:]:
    z = np.load(f); 
    if f == sys.argv[1]: print(list(z.keys()))
    lat, lon = z['lat'], z['lon']
    j, i = np.unravel_index(np.argmin((lat-35.05)**2 + ((lon+85.2)*0.82)**2), lat.shape)
    sl = (slice(None), slice(j-3, j+4), slice(i-3, i+4))
    lev = z['p']
    H = z['gh'][sl].mean((1, 2)); T = z['t'][sl].mean((1, 2)); U = z['u'][sl].mean((1, 2)); V = z['v'][sl].mean((1, 2)); R = z['r'][sl].mean((1, 2))
    W = z['w'][sl].mean((1,2)); C = z['clwmr'][sl].max((1,2))
    print(f)
    for k in range(len(H)):
        if H[k] > 4500 or H[k] < 150: continue
        p = lev[k]; th = T[k] * (1000 / p) ** 0.2857
        sp = np.hypot(U[k], V[k]); dr = (np.degrees(np.arctan2(-U[k], -V[k])) + 360) % 360
        print(f"{p:5.0f} hPa {H[k]:6.0f} m  th {th:6.1f}  wind {dr:4.0f} deg {sp:5.1f} m/s  RH {R[k]:4.0f}  clmr {C[k]*1e3:.3f}")
