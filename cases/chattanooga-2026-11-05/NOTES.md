# Elder Mountain east face, morning cloud plumes, 5 Nov 2026

Owner's request (2026-12-16): low clouds forming ~100 m above the ground at the foot of Elder Mountain's east
face, just west of Browns Ferry Rd, from about halfway up Williams Island south to Elder Mountain Rd; rising
500-800 m, convecting, then lifting off and drifting east; vigorous from about 08:30.  The owner said
Nov 6; the Elder Mountain East time-lapse on npibp with this sequence is stamped **Nov 5**
(`~/Downloads/time-lapse/elder-east_4K_2026-11-05_0735_to_1124_5s_30fps.mp4`), so this case is Nov 5.

## Observations

- Nov 4: heavy rain and thunderstorms.  Overnight fog, saturated at ~62 F.
- Time-lapse (video second t is about 07:46 + 2.5 t min): 07:51 the brow is in cloud; 08:26 breaking;
  08:41 plumes rising from the fields at the foot of the slope; 08:51 lifting off and drifting east.
- KCHA: 07:53 BCFG; 08:53 FEW002 BKN019, NW 3 kt, 64 F, RH 90 % (dew-point spread ~1.7 K, so a surface
  parcel's cloud base is ~150-200 m).  Dew point falls after 09:00 (post-frontal drying).
- Elder East station (~540 m, 951 hPa): RH 100 % until 10:00 (wet sensor likely), 59-61 F, light W wind;
  PV power ramps 08:20-09:40 as the sun breaks through.
- Theta: valley 290.8 K at 210 m, brow 292.8 K at 540 m (6.2 K/km, stable even when saturated).
- Sun at 08:30: elevation ~15 deg, azimuth ~122 deg: square onto the east face, which is what heats it first.

## Model

CM1 r21.1, 160 x 140 x 72 at 100 m (16 x 14 km centred 35.045 N, 85.37 W), 20 m layers near the ground
stretched to 100 m, top 4 km; terrain from the 50 m DEM smoothed to max slope 0.41 (0.55 blew up);
base state from the HRRR 12Z f01 column with the station theta and a moist low layer; 07:30-09:30 EST.

New: **prescribed surface heat and moisture flux maps** (`set_flx=1` + `sflux.dat`,
`cm1/patches/sfcphys-sflux-maps.diff`, written by `tools/make_sflux.py`): the real sun on each 100 m cell
(slope incidence and terrain shadows), a cloud-transmission timeline (0.15 at 07:30 -> 0.7 from 08:25),
albedo 0.15, a net-longwave and ground-flux loss, and a Bowen ratio splitting what is left into sensible and
latent heat.  No radiation code, so cloud shading is only the prescribed timeline.

| Run | Low-level RH | Bowen | Result in the box x -0.2..1.5, y -0.5..4.5 km (east face) |
|---|---|---|---|
| `elder-1105` (A) | 97 % below 900 m | 0.25 | fog never lifts: base at the ground through 09:10, 82 % cover by 09:30; camera inside cloud |
| `elder-1105-b07` (B) | 97 % below 900 m | 0.7 | fog thins 08:10-08:20, new cloud on the lower east face 08:25, base lifts 08:40 -> ~100 m 09:00 -> ~290 m 09:30, tops 580 -> 830 m MSL, spreads east over Browns Ferry Rd 09:00-09:20; w <= 2 m/s |
| `elder-1105-c92` (C) | 92 % below 700 m MSL | 0.7 | no fog; bases 120-180 m but cloud on < 4 % of the box, thin |
| `elder-1105-d95` (D) | 95 % below 800 m MSL | 0.7 | **best**: brief fog 07:40-07:50; cloud on the lower east face from 08:30, base 30-80 m then ~100 m at 09:05 and ~200 m at 09:20, tops 550 -> 790 m MSL, spreads east after 09:10; w <= 2 m/s |

`tools/plume_stats.py RUN -0.2,1.5,-0.5,4.5 --every 5 --start-local 07:30` gives the per-5-minute table.

Runs B and D put the cloud where the camera saw it, along the foot of the east face from about Williams Island to
Elder Mountain Rd, and move it east later.  B runs ~20-30 min late; D starts on time (08:30) but lifts off ~15-25 min late.  Both are weak: qc mostly < 0.1 g/kg and
updrafts < 2 m/s, because a 100 m grid cannot resolve plumes a few hundred metres across.  Seen from the
camera position the cloud renders as a milky veil, not towers.

## Rendering notes

- Camera view: `--cam 0.255,2.558,0.60 --tgt 2.974,1.290,0.52 --fov 90 --spec 0`.  `--spec 0` matters:
  looking into a 15 deg sun, the default specular turns flat ground white at grazing angles.
- Close views need `--density` ~200-400, not the 1200 used for far views.

Renders: `post/make_elder1105.sh RUN` (SE oblique and north-up top view, 08:10-09:30) ->
`renders/media/RUN-se.mp4`, `RUN-top.mp4`.

## Next, if wanted

- 50 m grid over a smaller box around the east face to get stronger, narrower plumes (cost ~8x per km^2 of
  domain; ~2-3 h for 2 h simulated on a ~8 x 9 km box).
- Drying after 09:00 (KCHA dew point falls): a time-varying base state or a large-scale moisture sink, so the
  cloud burns off as observed rather than growing.
