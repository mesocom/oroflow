"""Fetch HRRR pressure-level subsets for the Chattanooga box and save them cropped as .npz.

usage: python fetch_hrrr.py OUTDIR YYYYMMDD HH FHR [FHR ...]
Runs inside the sams-plotter image (cfgrib, requests).  Only the byte ranges of the wanted
messages are downloaded (from the .idx), then cropped and the GRIB deleted.
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

BASE = "https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{d}/conus/hrrr.t{h}z.wrf{kind}f{f:02d}.grib2"
LEVELS = list(range(1000, 75, -25))                  # 1000 ... 100 hPa
VARS = ["HGT", "TMP", "RH", "UGRD", "VGRD", "VVEL", "CLMR"]
PRS_RE = re.compile(r"^(%s):(%s) mb:" % ("|".join(VARS), "|".join(map(str, LEVELS))))
SFC_RE = re.compile(r"^(HGT|PRES):surface:")
BOX = tuple(float(v) for v in os.environ.get('BOX', '34.30,35.70,-86.40,-84.40').split(','))  # S N W E


def ranges(url, rx):
    lines = requests.get(url + ".idx", timeout=60).text.strip().splitlines()
    out = []
    for i, ln in enumerate(lines):
        p = ln.split(":")
        if rx.match(":".join(p[3:5]) + ":"):
            start = int(p[1])
            end = int(lines[i + 1].split(":")[1]) - 1 if i + 1 < len(lines) else ""
            out.append((start, end))
    return out


def fetch(url, rx, path):
    # Merge ranges separated by small gaps (fewer requests), then fetch the pieces in parallel.
    merged = []
    for a, b in ranges(url, rx):
        if merged and b != "" and merged[-1][1] != "" and a - merged[-1][1] < 2_000_000:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))

    def get(ab):
        a, b = ab
        for attempt in range(4):
            try:
                r = requests.get(url, headers={"Range": f"bytes={a}-{b}"}, timeout=120)
                r.raise_for_status()
                return r.content
            except requests.RequestException:
                if attempt == 3:
                    raise

    with ThreadPoolExecutor(12) as ex, open(path, "wb") as fh:
        for chunk in ex.map(get, merged):
            fh.write(chunk)


def crop(prs, sfc, out):
    import cfgrib
    import xarray as xr
    res = {}
    ds = xr.open_dataset(prs, engine="cfgrib", backend_kwargs={"indexpath": "", "filter_by_keys": {"typeOfLevel": "isobaricInhPa"}})
    lat, lon = ds.latitude.values, ds.longitude.values
    lon = np.where(lon > 180, lon - 360, lon)
    S, N, W, E = BOX
    m = (lat >= S) & (lat <= N) & (lon >= W) & (lon <= E)
    jj, ii = np.where(m)
    sl = (slice(jj.min(), jj.max() + 1), slice(ii.min(), ii.max() + 1))
    res["lat"], res["lon"] = lat[sl], lon[sl]
    res["p"] = ds.isobaricInhPa.values.astype(np.float32)
    for name, key in [("gh", "gh"), ("t", "t"), ("r", "r"), ("u", "u"), ("v", "v"), ("w", "w"), ("clwmr", "clwmr")]:
        res[name] = ds[key].values[:, sl[0], sl[1]].astype(np.float32)
    for d in cfgrib.open_datasets(sfc, backend_kwargs={"indexpath": ""}):
        for k in ("orog", "sp", "gh"):
            if k in d:
                res["orog" if k == "gh" else k] = d[k].values[sl].astype(np.float32)
    res["valid"] = str(np.datetime_as_string(ds.valid_time.values, unit="m"))
    np.savez_compressed(out, **res)


def one(outdir, d, h, f):
    out = os.path.join(outdir, f"hrrr_{d}_{h}z_f{f:02d}.npz")
    if os.path.exists(out):
        return out + " (cached)"
    prs, sfc = out + ".prs.grib2", out + ".sfc.grib2"
    fetch(BASE.format(d=d, h=h, kind="prs", f=f), PRS_RE, prs)
    fetch(BASE.format(d=d, h=h, kind="sfc", f=f), SFC_RE, sfc)
    crop(prs, sfc, out)
    os.remove(prs)
    os.remove(sfc)
    return out


if __name__ == "__main__":
    outdir, d, h = sys.argv[1:4]
    fhrs = [int(x) for x in sys.argv[4:]]
    os.makedirs(outdir, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(lambda f: one(outdir, d, h, f), fhrs):
            print(r, flush=True)
