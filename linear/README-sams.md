# Lee-wave clouds over Chattanooga: linear wave model + 3-D viewer

Started 2026-12-14. The owner saw a strong standing lee wave downstream of Elder and Lookout Mountains on
2026-10-16, about 16:00-19:00 EDT (20-23Z), and asked whether we can predict and show such wave clouds ahead
of time in 3-D. HRRR on its own cannot: its 3 km grid halves the ridges and does not resolve 5-10 km trapped
waves (see `docs/local-products.md`).

## Method

`lw_model.py` runs a 3-D linear mountain-wave model for one HRRR hour, over real terrain:

- **Background** = the HRRR column 45 km upwind of Lookout Valley (along the mean wind of the lowest 150 hPa),
  averaged over a 15 km radius: U, V, T, total water.  Moist Brunt-Vaisala frequency (Durran & Klemp 1982) where
  the mean air is within 2 % of saturation.
- **Terrain** = AWS Terrain Tiles z11 (`fetch_dem.py`, 150 m local tangent grid, 150 x 120 km centred on
  35.03 N 85.375 W), model grid 200 m, flat lower boundary at 200 m MSL, 100 km padding with a smooth ramp.
- **Waves** = Taylor-Goldstein equation per horizontal wavenumber (non-hydrostatic, with shear curvature),
  integrated top-down through 50 m constant layers with per-step normalisation; radiation / decay condition at
  14 km; Rayleigh friction `eps` (default 2e-4 s^-1) fixes the branch and keeps trapped modes finite.
  Wavelengths under 1.2 km are dropped.  About 11 s per hour on npibp.
- **Clouds** = a parcel's displacement relative to the upstream column (which the plateau has already lifted)
  against the lift it needs to saturate (from mean total water vs saturation): cloud water = beta * excess lift.

`export_3d.py` resamples the runs for the viewer (300 m, 100 m levels to 4.2 km, cloud water uint8, w at 1, 1.5,
2, 3 km int8) and crops GOES-19 visible pictures onto the same grid.  The viewer is the ella dashboard page
`waves3d.html` (`js/waves3d.js`, three.js 0.187 vendored; raymarched clouds lit by the sun at the valid time).

## Result for 2026-10-16

GOES-19 0.64 um (`fetch_goes.py`, 5-min CONUS) shows the plateau deck, a clear foehn gap in the lee of
Lookout and Walden Ridge, then a train of wave-cloud bands over Chattanooga and eastward from about 21:20Z.
Dominant spectral peak over the lee box (-85.30 to -84.80, 34.80 to 35.30), `spectrum.py`:

| Source | Wavelength (km) | Crests (deg from N) |
|---|---|---|
| GOES 21:21-21:56Z | 6.1-8.7 | 5-15 |
| Model, 00Z run f19-f22 (day ahead) | 5.7-7.1 | 15-29 |
| Model, 12Z run f09-f11 (same day) | 5.7-8.4 | 13-25 |
| Model, f00 analyses 20-22Z | 4.3-5.7 | 14-25 |

The forecasts were as good as or better than the analyses.  The analyses' waves are short because HRRR's
low-level wind is weak: the BMX 00Z sounding had 12 m/s from 335 at 600 m against HRRR's 9-10; scaling the
21Z wind by 1.3 gives 6.4 km (`--wind-scale`, a sensitivity test only).

Known weaknesses: the mean-state cloud test misses partial cloud (over the plateau the deck sits in air whose
mean is just under saturation, so the model leaves it clear); linear theory understates large-amplitude and
rotor behaviour; the inversion strength and height come straight from HRRR.

## Running it

```
SP=<scratch>; podman build -t lw-local .          # sams-plotter-local + netCDF4
P="podman run --rm -v $PWD:/w:z -v $SP:/d:z -e HOME=/d -w /w lw-local"
$P python fetch_dem.py /d/dem150.npz 11 150
$P python fetch_hrrr.py /d 20261016 00 18 19 20 21 22 23     # cropped wrfprs + sfc subsets, ~12 s/hour
$P python fetch_goes.py /d/goes 2026 289 20 21 22             # netCDF reads are serialised (HDF5 segfaults)
mkdir -p $SP/model; $P sh run_all.sh
$P python compare.py /d/model/20261016_00z_f22.npz 2892201 /d/cmp.png
$P python export_3d.py /d/web3d "<title>" "<run label>=/d/model/<glob>.npz" ...
```

Copy `web3d/` to ella `~/dashboard/frontend/waves3d/<case>/` and rebuild nginx; open `waves3d.html?case=<case>`
(link options `run`, `t` minutes from the first hour, `w` layer index, `exag`).

## Next step: live forecasts

Run `lw_model.py` as a SAMS local product for each HRRR run (f01-f18, about 15 s an hour on a worker, using the
f-hour's own column), upload the frame files (the upload path rules accept only PNG today: `dispatch/paths.py`
needs a `.bin.gz` rule for local products) and point the viewer at the newest run instead of a fixed case.

## Phone page (claude.ai artifact)

`artifact/` is a standalone copy of the viewer for the phone: `index.html`, `viewer.js`, `vendor/` (three.js
0.187) and `data/` (gitignored).  Build `data/` with `export_3d.py` and `panels.py`, copy the GOES JPEGs and
panels in, then convert every `*.bin.gz` to `{"encoding":"gzip+base64","data":...}` JSON, because the artifact
host serves only web types (no `.gz`).  `viewer.js` `bytes()` reads that JSON.  Published 2026-12-14 as
"Lee waves over Lookout Mountain" (https://claude.ai/artifact/YHrutDBbfEFn8V1PfhbuYr, private).
