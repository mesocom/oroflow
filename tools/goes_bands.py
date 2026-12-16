import glob, sys, numpy as np
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter
from datetime import datetime, timedelta
d = sys.argv[1]; hrs = sys.argv[2:]
lat0, lon0 = 35.03, -85.2
xs = np.arange(-15, 15.01, 0.5); ys = np.arange(-12, 12.01, 0.5)   # km, Lookout (x~-15) to Collegedale (x~+14)
X, Y = np.meshgrid(xs, ys)
def grid(f):
    z = np.load(f)
    x = (z['lon'] - lon0) * 111.32 * np.cos(np.radians(lat0)); y = (z['lat'] - lat0) * 111.0
    m = (abs(x) < 20) & (abs(y) < 16)
    g = griddata((x[m], y[m]), z['refl'][m], (X, Y), method='linear')
    t = datetime.strptime(str(z['stamp'])[:11], '%Y%j%H%M') - timedelta(hours=5)
    return t, g
fs = sorted(f for f in glob.glob(d + '/*.npz') if str(f).split('_c02_')[1][7:9] in hrs)
prev = None
win = np.outer(np.hanning(len(ys)), np.hanning(len(xs)))
for f in fs:
    t, g = grid(f)
    a = g - gaussian_filter(g, 6)            # remove > ~10 km structure
    a = np.nan_to_num(a)
    F = np.abs(np.fft.fftshift(np.fft.fft2(a * win))) ** 2
    kx = np.fft.fftshift(np.fft.fftfreq(len(xs), 0.5)); ky = np.fft.fftshift(np.fft.fftfreq(len(ys), 0.5))
    KX, KY = np.meshgrid(kx, ky); K = np.hypot(KX, KY)
    F[(K < 1 / 15) | (K > 1 / 2)] = 0
    j, i = np.unravel_index(np.argmax(F), F.shape)
    lam = 1 / K[j, i]; kdir = np.degrees(np.arctan2(KX[j, i], KY[j, i])) % 180   # wavevector bearing
    crest = (kdir + 90) % 180
    # anisotropy: peak power vs ring mean at that |k|
    ring = F[(abs(K - K[j, i]) < 0.01)].mean(); ani = F[j, i] / ring if ring > 0 else 0
    s = f"{t:%H:%M} EST  mean refl {np.nanmean(g):.2f}  bands: crest line {crest:5.1f}/{crest+180:5.1f} deg, spacing {lam:4.1f} km, peak/ring {ani:4.1f}"
    if prev is not None and (t - prev[0]).seconds == 300:
        b = prev[1]
        C = np.fft.ifft2(np.fft.fft2(a * win) * np.conj(np.fft.fft2(b * win))); C = np.abs(np.fft.fftshift(C))
        jj, ii = np.unravel_index(np.argmax(C), C.shape)
        dx = (ii - len(xs) // 2) * 0.5; dy = (jj - len(ys) // 2) * 0.5
        sp = np.hypot(dx, dy) * 1000 / 300; dr = np.degrees(np.arctan2(dx, dy)) % 360
        s += f"  pattern moved {np.hypot(dx,dy):.1f} km in 5 min = {sp:.1f} m/s toward {dr:.0f} deg"
    print(s); prev = (t, a)
