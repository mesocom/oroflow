"""Band orientation, spacing and drift of CM1 cloud, in the same box and the same way as goes_bands.py.

    python model_bands.py RUNDIR TERRAIN.npz [--every N] [--lat0 35.03 --lon0 -85.2] [--w KM]

Cloud field: column-summed qc (g/kg x levels), a proxy for what the satellite sees.  Box: 30 x 24 km
centred on (lat0, lon0), Lookout to Collegedale by default.  Motion: phase correlation between outputs
N minutes apart, as m/s and bearing; a lee-wave train should stand still.
"""
import glob, os, sys
import numpy as np
import netCDF4 as nc
from scipy.ndimage import gaussian_filter, map_coordinates


def arg(name, default, cast=float):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


run, terr = sys.argv[1], sys.argv[2]
every = arg("--every", 10, int)
WKM = arg("--w", None)        # analyse w (m/s) at this height (km) instead of cloud
lat0, lon0 = arg("--lat0", 35.03), arg("--lon0", -85.2)
t = np.load(terr)
# model x, y are km from the terrain file's own origin (lat 35.03, lon -85.375) plus its centre offset
ox = (lon0 - float(t["lon0"])) * 111.2 * np.cos(np.radians(float(t["lat0"])))
oy = (lat0 - float(t["lat0"])) * 111.2
xs = np.arange(-15, 15.01, 0.5); ys = np.arange(-12, 12.01, 0.5)
X, Y = np.meshgrid(xs + ox, ys + oy)
win = np.outer(np.hanning(len(ys)), np.hanning(len(xs)))
kx = np.fft.fftshift(np.fft.fftfreq(len(xs), 0.5)); ky = np.fft.fftshift(np.fft.fftfreq(len(ys), 0.5))
KX, KY = np.meshgrid(kx, ky); K = np.hypot(KX, KY)

files = sorted(glob.glob(os.path.join(run, "cm1out_0*.nc")))[::every]
prev = None
for f in files:
    d = nc.Dataset(f)
    xh = np.asarray(d["xh"][:]); yh = np.asarray(d["yh"][:])          # CM1 x, y start at 0: centre them
    xh = xh - (xh[0] + xh[-1]) / 2 + float(t["cx"]); yh = yh - (yh[0] + yh[-1]) / 2 + float(t["cy"])
    minute = float(d["time"][0]) / 60
    if WKM is None:
        cwp = np.asarray(d["qc"][0]).sum(0) * 1000          # g/kg summed over levels
    else:                                                   # vertical motion on the level nearest WKM
        k = int(np.argmin(abs(np.asarray(d["zh"][:]) - WKM)))
        cwp = np.asarray(d["winterp"][0, k])
    d.close()
    fi = (X - xh[0]) / (xh[1] - xh[0]); fj = (Y - yh[0]) / (yh[1] - yh[0])
    g = map_coordinates(gaussian_filter(cwp, 1), [fj, fi], order=1)
    cover = (g > 0.05).mean() if WKM is None else 1.0
    if WKM is not None:
        s0 = f"  w rms {g.std():.2f} max {g.max():.1f} m/s"
    a = g - gaussian_filter(g, 6)
    F = np.abs(np.fft.fftshift(np.fft.fft2(a * win))) ** 2
    F[(K < 1 / 15) | (K > 1 / 2)] = 0
    s = f"min {minute:5.0f}  cloudy {cover*100:4.1f}%" if WKM is None else f"min {minute:5.0f}" + s0
    if F.max() > 0 and cover > 0.005:
        j, i = np.unravel_index(np.argmax(F), F.shape)
        lam = 1 / K[j, i]; crest = (np.degrees(np.arctan2(KX[j, i], KY[j, i])) + 90) % 180
        ring = F[abs(K - K[j, i]) < 0.01].mean()
        s += f"  crest line {crest:5.1f}/{crest+180:5.1f} deg, spacing {lam:4.1f} km, peak/ring {F[j,i]/ring:4.1f}"
        if prev is not None:
            dt = (minute - prev[0]) * 60
            C = np.abs(np.fft.fftshift(np.fft.ifft2(np.fft.fft2(a * win) * np.conj(np.fft.fft2(prev[1] * win)))))
            jj, ii = np.unravel_index(np.argmax(C), C.shape)
            dx = (ii - len(xs) // 2) * 0.5; dy = (jj - len(ys) // 2) * 0.5
            s += f"  moved {np.hypot(dx, dy):.1f} km in {dt/60:.0f} min ({np.hypot(dx, dy)*1000/dt:.1f} m/s toward {np.degrees(np.arctan2(dx, dy)) % 360:.0f})"
    print(s, flush=True)
    prev = (minute, a)
