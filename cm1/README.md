# CM1 on npibp

CM1 r21.1 (George Bryan, NCAR; https://www2.mmm.ucar.edu/people/bryan/cm1/) built in a container so nothing
is installed on the host.  Experimental work runs on npibp only, never on the SAMS workers.

## Build

```
mkdir -p cm1/src && cd cm1/src
curl -LO https://www2.mmm.ucar.edu/people/bryan/cm1/cm1r21.1.tar.gz && tar xzf cm1r21.1.tar.gz
podman build -t cm1-build -f ../Containerfile ..        # Debian bookworm: gfortran, OpenMPI, netCDF-Fortran
```

`src/Makefile` edits: uncomment the netCDF block with `OUTPUTINC = -I/usr/include`,
`OUTPUTLIB = -L/usr/lib/x86_64-linux-gnu`; uncomment the "MPI, GNU compiler" block and use
`-O3 -march=native`.  Then `podman run --rm -v $PWD/cm1r21.1:/w:z -w /w/src cm1-build make -j16` (about 1 min).

## Run

```
tools/make_terrain.py DEM.npz NX NY DX CX_KM CY_KM BASE_M cm1/runs/NAME     # perts.dat (itern=4)
tools/make_sounding.py HRRR.npz LAT LON RADIUS_KM BASE_M cm1/runs/NAME/input_sounding
systemd-run --user --unit=cm1-NAME --collect --working-directory=$PWD ./cm1/run.sh cm1/runs/NAME cm1/chatt.sh 16 timax=10800.0
```

`cm1/<case>.sh` holds the namelist overrides; `tools/cm1_namelist.py` patches them into the r21.1 template.
Use a systemd user unit, not a shell background job: runs last hours.

## Setup used (both cases)

- 400 x 320 cells at 250 m (100 x 80 km), 58 levels stretched from 50 m below 500 m to 350 m above 3.5 km,
  top 15 km, Rayleigh damping above 11 km.
- Real terrain from AWS Terrain Tiles, 1-cell Gaussian smoothing (max slope about 0.4), blended to a 6 km
  smoothed copy over the outer 8 km, zero normal gradient in the outer 6 cells (open radiative boundaries).
- Horizontally uniform base state from an upstream HRRR analysis column (`input_sounding`, isnd=7), f-plane
  Coriolis with the base-state wind in geostrophic balance (`lspgrad=1`) so friction does not spin it down.
- LES: TKE subgrid model (`sgsmodel=1`, `tconfig=2`), semi-slip surface with z0 = 0.3-0.4 m, no surface heat
  flux, no radiation, Kessler warm-rain microphysics.
- No initial perturbation (`iinit=0`, `irandp=0`); runs before 2026-12-16 had the default warm bubble.
- Adaptive time step (about 4 s for Chattanooga), output every model minute (netCDF, ~100 MB per output).

## Cost on npibp (i7-13700KF, 16 MPI ranks)

| Run | Grid points | Wall time per model minute | 3 h simulation |
|---|---|---|---|
| Chattanooga lee waves, 250 m | 7.4 M | ~43 s | ~2.2 h |
| Diablo windstorm, 250 m (2 h simulated) | 7.4 M | ~45 s | ~1.5 h for 2 h |
| Chattanooga 2026-12-15 morning, 250 m | 7.4 M | ~45 s (with Blender on the GPU) | ~2.3 h |
| Elder Mountain 2026-11-05, 100 m, 160x140x72 (`cm1/elder.sh`) | 1.6 M | ~12-22 s | ~35 min for 2 h |

## Patch: prescribed surface flux maps (2026-12-16)

`patches/sfcphys-sflux-maps.diff` (against `src/sfcphys.F`; the original is kept as `sfcphys.F.orig`) adds
`sflux_maps` to `sfcflux`: with `set_flx=1`, if `sflux.dat` is in the run directory, the surface heat flux
(theta, K m/s) and moisture flux (qv, kg/kg m/s) come from maps read there and interpolated linearly in time;
without the file CM1 falls back to `cnst_shflx` / `cnst_lhflx`.  Format: direct access, record length
4*nx*ny bytes; record 1 = (nt, t0, dt in s) in its first three values; record 2n = theta flux map n,
2n+1 = qv flux map n.  Rank 0 reads and broadcasts.  `tools/make_sflux.py` writes it from the real sun
(slope incidence, terrain shadows), a cloud-transmission timeline and a Bowen ratio.  Apply with
`patch -p0 < cm1/patches/sfcphys-sflux-maps.diff` in `src/cm1r21.1/src` and rebuild.
