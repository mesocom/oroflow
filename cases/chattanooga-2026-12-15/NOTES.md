# Chattanooga, 15 Dec 2026: were there lee waves?

Question (owner): lee waves with wave clouds oriented roughly SE-NW over east Hamilton County, between
Lookout and Collegedale?

Data: GOES-19 ABI band 2 (0.5 km) every 5 min, 10:00-12:00 and 14:00-17:00 EST (`data/goes/`);
HRRR analyses 15, 18, 20, 21Z (`data/`).  Tools: `tools/goes_hourly.py`, `tools/goes_bands.py` (FFT band
orientation and spacing in a 30 x 24 km box from Lookout to Collegedale, phase-correlation motion between
scans), `tools/hrrr_profile.py`, `tools/goes_sheet.py`.  Figure: `dec15-bands.png`.

## Answer

- **Lee waves, yes, in the morning** (about 10:00-12:00 EST, again near 14:30): bands with crests NNE-SSW
  (17-32 deg), 4-9 km apart, **stationary** (shifts under one pixel per 5 min) and roughly across the
  low-level NW flow (315 deg, 5-7 m/s under a strong inversion at 1.2-2 km with SW flow above).  That is a
  trapped lee-wave train off the ridges.
- **The SE-NW bands of the afternoon (15:00-16:40 EST) were most likely cloud streets, not lee waves**:
  crests 130-145 deg, 5-8 km apart, the pattern **drifting SE at about 7 m/s** with the wind, nearly
  parallel to the 295-300 deg boundary-layer wind, in a well-mixed layer (theta constant to ~1.3 km)
  under an inversion, with cold advection.  Horizontal convective rolls give exactly this.

Caveat: 0.5 km pixels and 5-minute steps; a check against the owner's own video (do the clouds hold still
or move along the bands?) would settle the afternoon.

CM1 run of the morning: `cm1/runs/dec15-am` (15Z HRRR column at 35.25 N, 85.7 W, Fr ~1.0, untuned, iinit=0).

## Model against satellite (`tools/model_bands.py ... --w 1.0`)

- Vertical motion at 1 km in the same 30 x 24 km box: stationary wave train, crests 7-17 deg (NNE-SSW),
  5-6 km apart to minute ~100, then a 3 km mode dominates; peak/ring 6-9 (strongly banded).
  Matches the morning GOES bands in direction, spacing and stationarity.
- Weak: w rms 0.2 m/s, max ~1 m/s (Oct 16 tuned: 0.6 rms, up to 3.4).  Cloud on <1 % of the box, mostly caps
  on Walden Ridge and Lookout; GOES had wave cloud across the county, so HRRR's moist layer was likely too dry
  (as on Oct 16).  A tuned run (RH +4 %, wind x1.25 like `chatt-tuned`) is the obvious next test.
- The first start of this run had CM1's default warm bubble (iinit=1): a round cloud drifting SE; restarted.
