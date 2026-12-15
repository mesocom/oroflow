"""GOES-19 ABI channel 2 (0.64 um, 0.5 km) CONUS scans, cropped to the Chattanooga box as reflectance.

usage: python fetch_goes.py OUTDIR YYYY DOY HH [HH ...]   (every scan in those UTC hours, 5 min apart)
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import threading

import numpy as np
import requests

_NC_LOCK = threading.Lock()      # netCDF4/HDF5 is not thread-safe: parallel opens segfault

B = "https://noaa-goes19.s3.amazonaws.com"
BOX = (34.55, 35.45, -86.05, -84.70)


def keys(y, doy, hh):
    t = requests.get(f"{B}/?list-type=2&prefix=ABI-L1b-RadC/{y}/{doy}/{hh}/", timeout=60).text
    return [k for k in re.findall(r"<Key>([^<]+)</Key>", t) if "M6C02_" in k]


def latlon(ds):
    """ABI fixed grid -> lat/lon (GOES-R PUG 4.2.8)."""
    p = ds["goes_imager_projection"]
    H = p.perspective_point_height + p.semi_major_axis
    a, b, lon0 = p.semi_major_axis, p.semi_minor_axis, np.radians(p.longitude_of_projection_origin)
    x, y = np.meshgrid(ds["x"].values, ds["y"].values)
    sx2, cx = np.sin(x) ** 2, np.cos(x)
    A = sx2 + cx ** 2 * (np.cos(y) ** 2 + (a / b) ** 2 * np.sin(y) ** 2)
    Bq = -2 * H * cx * np.cos(y)
    C = H ** 2 - a ** 2
    with np.errstate(invalid="ignore"):
        rs = (-Bq - np.sqrt(Bq ** 2 - 4 * A * C)) / (2 * A)
    s1, s2, s3 = rs * cx * np.cos(y), -rs * np.sin(x), rs * cx * np.sin(y)
    lat = np.degrees(np.arctan((a / b) ** 2 * s3 / np.sqrt((H - s1) ** 2 + s2 ** 2)))
    lon = np.degrees(lon0 - np.arctan(s2 / (H - s1)))
    return lat, lon


def one(outdir, key):
    import xarray as xr
    stamp = re.search(r"_s(\d{13})", key).group(1)
    out = os.path.join(outdir, f"goes19_c02_{stamp}.npz")
    if os.path.exists(out):
        return out
    tmp = out + ".nc"
    with requests.get(f"{B}/{key}", stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(tmp, "wb") as fh:
            for c in r.iter_content(1 << 20):
                fh.write(c)
    with _NC_LOCK:
        _crop(tmp, out, stamp)
    os.remove(tmp)
    return out


def _crop(tmp, out, stamp):
    import xarray as xr
    ds = xr.open_dataset(tmp)
    # Crop in scan-angle space first using a coarse lat/lon (every 50th pixel).
    sub = ds.isel(x=slice(None, None, 50), y=slice(None, None, 50))
    la, lo = latlon(sub)
    S, N, W, E = BOX
    m = (la > S - .2) & (la < N + .2) & (lo > W - .2) & (lo < E + .2)
    jj, ii = np.where(m)
    ys = slice(jj.min() * 50 - 50, jj.max() * 50 + 50)
    xs = slice(ii.min() * 50 - 50, ii.max() * 50 + 50)
    c = ds.isel(x=xs, y=ys)
    lat, lon = latlon(c)
    refl = (c["Rad"].values * float(ds["kappa0"].values)).astype(np.float32)
    np.savez_compressed(out, refl=refl, lat=lat.astype(np.float32), lon=lon.astype(np.float32), stamp=stamp)
    ds.close()


if __name__ == "__main__":
    outdir, y, doy = sys.argv[1:4]
    os.makedirs(outdir, exist_ok=True)
    ks = [k for hh in sys.argv[4:] for k in keys(y, doy, hh)]
    with ThreadPoolExecutor(4) as ex:
        def safe(k):
            for attempt in range(3):
                try:
                    return one(outdir, k)
                except Exception as exc:          # one bad scan must not end the run
                    err = f"FAILED {k}: {exc!r}"
            return err
        for r in ex.map(safe, ks):
            print(r, flush=True)
