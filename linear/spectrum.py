"""Dominant wavelength and crest orientation of a field over the lee region (east of Lookout Mtn)."""
import sys, glob, math, numpy as np
from scipy.interpolate import griddata
LAT0, LON0 = 35.03, -85.375
BOX = (-85.30, -84.80, 34.80, 35.30)      # lon0 lon1 lat0 lat1
dx = 500.0
xs = np.arange(0, 44000, dx); ys = np.arange(0, 54000, dx)
def regrid(lat, lon, f):
    x = (lon - BOX[0]) * 111200 * math.cos(math.radians(35)); y = (lat - BOX[2]) * 111200
    m = (x > -2000) & (x < 46000) & (y > -2000) & (y < 56000) & np.isfinite(f)
    X, Y = np.meshgrid(xs, ys)
    return griddata((x[m], y[m]), f[m], (X, Y), method="linear")
def peak(F):
    F = np.nan_to_num(F - np.nanmean(F)); F *= np.outer(np.hanning(F.shape[0]), np.hanning(F.shape[1]))
    P = np.abs(np.fft.fftshift(np.fft.fft2(F))) ** 2
    ky = np.fft.fftshift(np.fft.fftfreq(F.shape[0], dx)); kx = np.fft.fftshift(np.fft.fftfreq(F.shape[1], dx))
    KX, KY = np.meshgrid(kx, ky); K = np.hypot(KX, KY)
    P[(K < 1 / 15000) | (K > 1 / 2000)] = 0
    out = []
    for _ in range(3):
        j, i = np.unravel_index(np.argmax(P), P.shape)
        lam = 1 / K[j, i]; vec = math.degrees(math.atan2(KX[j, i], KY[j, i])) % 180
        out.append((round(lam / 1000, 1), round((vec + 90) % 180)))   # crest orientation (deg from N)
        P[np.hypot(KX - KX[j, i], KY - KY[j, i]) < 1 / 40000] = 0; P[np.hypot(KX + KX[j, i], KY + KY[j, i]) < 1 / 40000] = 0
    return out
if __name__ == "__main__":
    for f in sys.argv[1:]:
        d = np.load(f)
        if "refl" in d:
            F = regrid(d["lat"].ravel(), d["lon"].ravel(), d["refl"].ravel()); tag = str(d["stamp"])
        else:
            dem = np.load("/d/dem150.npz"); from scipy.ndimage import zoom
            ny, nx = d["terrain"].shape
            la = zoom(dem["lat"], (ny / dem["lat"].shape[0], nx / dem["lat"].shape[1]), order=1)
            lo = zoom(dem["lon"], (ny / dem["lon"].shape[0], nx / dem["lon"].shape[1]), order=1)
            z = d["z"]; k = np.argmin(abs(z - 1300))
            F = regrid(la.ravel(), lo.ravel(), d["w"][k].astype(np.float32).ravel()); tag = f.split("/")[-1] + " w1300"
        print(tag, "(wavelength km, crest deg):", peak(F))
