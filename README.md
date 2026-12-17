# oroflow: orographic flow forecasting and visualization (experimental)

Goal: a public site that forecasts and shows terrain-driven flows in 3D: lee waves and rotors, downslope
windstorms (Diablo, Santa Ana, chinook/foehn), katabatic and drainage flows, gap winds.  Pick mountain ranges
of interest, add a "floating sector" that can be dropped on an event, and show the flow as a teaching and
operational tool.  It grew out of the SAMS Chattanooga mountain-wave products (`sams/research/lee-waves`) and
may absorb part of SAMS later.

**Status: experiment, owner-driven.**  Everything runs by hand on npibp (i7-13700KF, RTX 4070).  No timers, no
batch jobs, nothing on the SAMS workers (chris, fong, preston, toby) until the owner says otherwise.

## Layout

```
cases/<case>/case.json   case settings: section line, 3D views, particle seeds, places, times
cases/<case>/data/       HRRR crops, DEM, soundings (gitignored)
cm1/                     CM1 r21.1 build (Containerfile), run.sh, namelist overrides per case, README
cm1/runs/<run>/          CM1 run directories and output (gitignored, ~100 MB per model minute)
linear/                  the linear 3D lee-wave model and its tools, copied from sams/research/lee-waves
post/section.py          animated vertical cross-section (PNG frames)
post/export3d.py         CM1 output -> 3D viewer data (cloud or wind-speed volume, w layers, particle trails)
post/capture.py          renders viewer frames on the GPU (headless Chrome, Vulkan) for video
post/export_blender.py   CM1 qc -> regular 250 m x 50 m grid per model minute (npz) for Blender
post/blender_scene.py    Blender scene + Cycles/OptiX render: terrain + Sentinel-2 texture, far-field DEM, VDB
                         cloud sequence, real sun position, mist haze (run with blender -b --python ... -- ARGS)
post/blender_labels.py   place labels and caption on the Blender frames (PIL)
post/make_blender_chatt.sh, post/make_dec15.sh   the shot lists used for the 2026-12-16 renders
tools/fetch_s2.py        Sentinel-2 L2A visual mosaic for a DEM box (Earth Search STAC; lw-geo image)
tools/make_sflux.py     surface heat/moisture flux maps from the sun on the terrain (CM1 set_flx=1 patch)
tools/plume_stats.py    cloud cover, base, top, w per minute in a box (slope-convection runs)
tools/goes_bands.py, tools/model_bands.py   band direction, spacing and drift on GOES and on CM1 cloud
tools/                   fetch_hrrr.py (BOX env), fetch_dem.py (LAT0/LON0/HALF_X/HALF_Y env), fetch_goes.py,
                         make_terrain.py, make_sounding.py, cm1_namelist.py
viewer/                  three.js viewer (index.html for local testing, viewer.js); data/<case> -> renders/web/<case>
research/prior-art.md    survey of public wave / downslope-wind products (2026-12-15)
renders/                 frames, videos and web exports (gitignored)
```

Python tools run in the `lw-local` podman image (numpy, scipy, netCDF4, matplotlib, cfgrib):
`podman run --rm -v $PWD:/w:z -e HOME=/tmp -w /w lw-local python tools/...`.  `tools/fetch_s2.py` needs
rasterio: `podman build -t lw-geo tools/geo`.

## Cases

| Case | Regime | Model | Notes |
|---|---|---|---|
| `chattanooga-2026-10-16` | trapped lee waves, rotors | linear (SAMS) + CM1 250 m | wave clouds east of Lookout and Elder Mountains, 4-7 pm EDT; owner has video |
| `chattanooga-2026-12-15` | lee waves (am), cloud streets (pm) | CM1 250 m | owner asked about SE-NW bands over east Hamilton County; `NOTES.md` |
| `chattanooga-2026-11-05` | sun-driven slope convection in fog | CM1 100 m + surface flux maps | cloud plumes off the foot of Elder's east face, 08:30-09:00 EST; owner's camera; `NOTES.md` |
| `diablo-tubbs-2017-10-09` | downslope windstorm (Diablo) | CM1 250 m | Mayacamas / Mount St. Helena into Calistoga and Santa Rosa, night the Tubbs fire started |

Each CM1 case uses one upstream HRRR analysis column as a horizontally uniform base state over real terrain.
That isolates the terrain response (good for teaching, and for waves and windstorms set up by the upstream
profile) but leaves out synoptic changes, surface heating and cooling, and inflow that varies along the
boundary.

## Results so far (2026-12-16)

**Chattanooga, 2026-10-16, 250 m, 3 h from the 4 pm EDT HRRR column over the Cumberland Plateau.**
- HRRR as-is (`chatt-250`, stopped at minute 54): a clear lee-wave train but only 1-2 % of columns cloudy.
- Tuned (`chatt-tuned`, low-level wind x1.25, RH +4 % below 2.5 km): trapped waves within ~20 min that hold
  for 3 h.  Crest spacing median 6.0 km (IQR 5.3-7.0, n=55) against 6.1-8.7 km on GOES and 5.7-7.1 km from the
  linear model; cloud caps 1.0-1.5 km MSL on 11-17 % of columns; w up to 4-6 m/s; the lowest ~400 m blows
  backward (rotor) in 7-9 % of columns, down to -4 to -6 m/s.
- The tuning is a judgement call that HRRR's upwind wind and moisture were low that afternoon; it is not
  verified against a sounding.

**Diablo / Tubbs, 2017-10-09 04Z, 250 m, 2 h from the HRRR column on the Sacramento Valley side.**
- Flow 32-37 m/s just above the Mayacamas crests, 28-30 m/s at the lowest level (~25 m AGL) on the ridges near
  Mount St. Helena; lee-slope downdrafts to 12-18 m/s; overturning, near-stagnant region at 2-3 km over the lee.
- Valley floors (Calistoga, Santa Rosa) stay at 2-14 m/s, and Santa Rosa warms only ~1 K.  The real wind reached
  the city that night: next steps are night-time surface cooling, a later or stronger HRRR column, and a check
  against RAWS / ASOS records.

**Chattanooga, 2026-12-15 (GOES-19 0.5 km, every 5 min; `cases/chattanooga-2026-12-15/NOTES.md`).**
- Morning (10:00-12:00 EST, again near 14:30): stationary bands with crests NNE-SSW, 4-9 km apart, across the
  NW low-level flow under a 1.2-2 km inversion: lee waves.
- Afternoon (15:00-16:40 EST): bands lying SE-NW, 5-8 km apart, drifting SE at ~7 m/s along the BL wind in a
  ~1.3 km mixed layer: most likely cloud streets, not waves.
- CM1 `dec15-am` from the 15Z HRRR column (35.25 N, 85.7 W, Fr ~1.0).

**Blender (2026-12-16).** Blender 5.3.1 in `~/.local/lib/blender-5.3.1` (`~/.local/bin/blender`), Cycles on
the RTX 4070 with OptiX and the OptiX denoiser: ~4.5-5.5 s a frame top-down at 1250x1000 / 24 spp, ~8 s a
frame at 1080p / 32 spp.  Sky: `MULTIPLE_SCATTERING`; its `sun_rotation` is the azimuth clockwise from north
(+Y north, +X east).  Ground: Sentinel-2 L2A 2026-10-25 (cloud-free) over the 150 m DEM, a 1 km DEM out to
440 km so the horizon is land, compositor mist for haze.  Render inside the script: `blender -b file.blend -f`
uses factory prefs and falls back to the CPU.

**Fixed 2026-12-16: warm bubble.** Every run before `dec15-am` (second start) used CM1's default `iinit=1`, a
1 K warm bubble in the domain centre.  In the dry Oct 16 and Diablo cases it left no visible cloud; on Dec 15 it
made a round cloud drifting off with the wind.  `cm1/chatt.sh` and `cm1/diablo.sh` now set `iinit=0`.

## Workflow for a case

1. Terrain and HRRR: `tools/fetch_dem.py`, `tools/fetch_hrrr.py` (env vars set the box).
2. `tools/make_terrain.py`, `tools/make_sounding.py` into `cm1/runs/<run>/`; pick the upstream column by hand.
3. Run CM1 (`cm1/README.md`).
4. `post/section.py` for the cross-section frames; `post/export3d.py` for the viewer data (stride 1 for video,
   stride 2 for the web); `post/capture.py` for GPU video frames; `ffmpeg` to MP4.

## Roadmap (ideas, not commitments)

- **Regime library** (teaching): lee waves and rotors (Chattanooga; Owens Valley, T-REX 2006), downslope
  windstorms (Tubbs 2017, Kincade 2019, Marshall fire 2021-12-30, Santa Ana / Eaton-Palisades 2025-01-07),
  gap winds (Columbia Gorge east wind, Labor Day 2020), katabatic and cold-pool drainage (needs radiation and
  surface cooling in CM1), foehn on the lee of the Smokies/Blue Ridge.
- **Forecast mode**: screen every HRRR hour with the linear model (seconds per range); start a CM1 run only when
  it flags strong waves or a downslope regime (high amplitude, low Froude number, critical layer).
- **Floating sector**: box picked on a map -> HRRR crop + DEM + upstream sounding -> CM1 at 250-500 m -> export.
  At 500 m the same 100 x 80 km box costs a quarter (same layers) to an eighth (coarser layers) of the 250 m run.
- **Faster solvers to evaluate**: GPU LES codes (for example NCAR FastEddy) on the RTX 4070; nested WRF-LES
  with real lateral boundaries for events where the synoptic flow changes.
- **Site**: case pages like the morning demo (video + interactive 3D + cross-section), a range picker, and
  verification against station winds and satellite cloud bands.
