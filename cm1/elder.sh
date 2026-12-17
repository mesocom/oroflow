# Namelist overrides for the Elder Mountain morning-convection runs (sourced by run.sh):
# 100 m grid, 20 m layers near the ground, surface heat and moisture fluxes from sflux.dat
# (tools/make_sflux.py, read by patches/sfcphys-sflux-maps.diff via set_flx=1).
NL="nx=160 ny=140 nz=72 terrain_flag=.true. ppnode=64
iinit=0 irandp=1 dx=100.0 dy=100.0 dz=20.0 dtl=1.0 timax=7200.0 tapfrq=60.0 statfrq=60.0 rstfrq=3600.0
adapt_dt=1 cm1setup=1 sgsmodel=1 tconfig=2 ptype=1 icor=1 lspgrad=1 fcor=8.37e-5
irdamp=1 zd=3000.0 rdalpha=3.3333333333e-3 isnd=7 itern=4 iorigin=1 imove=0 bbc=3 wbc=2 ebc=2 sbc=2 nbc=2 irbc=4
stretch_z=1 ztop=4000.0 str_bot=600.0 str_top=1800.0 dz_bot=20.0 dz_top=100.0
sfcmodel=1 isfcflx=1 set_flx=1 cnst_shflx=0.0 cnst_lhflx=0.0 set_znt=1 cnst_znt=0.4 xland0=1.0 lu0=11 ramp_sgs=1
output_format=2 output_filetype=2 output_rain=0 output_sws=0 output_svs=0 output_sps=0 output_srs=0 output_sgs=0 output_sus=0 output_shs=0
output_zs=1 output_zh=1 output_prs=0 output_km=0 output_kh=0 output_dbz=0 output_u=0 output_v=0 output_w=0 output_tke=1
output_sfcflx=1 output_thpert=1"
