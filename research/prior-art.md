# Prior art: public forecasts and visualizations of mountain waves and terrain-driven flows

*Survey compiled 2026-12-14 from web searches and page fetches. Each claim links to its source. Vendor claims are reported as the vendor states them and have not been tested. "Not verified" means the page was unreachable, paywalled, or silent on the point.*

## Bottom line

Real-time forecasts of mountain waves and terrain-driven winds exist in four separate communities, and none of them combines what this project proposes:

1. **Soaring services** (SkySight, TopMeteo, RASP, XCSkies, Meteo-Parapente). They are the most wave-aware, but they are paid or patchy, show 2D maps plus at most a 2D cross-section, and serve pilots, not teaching.
2. **Aviation turbulence products** (NOAA GTG, Met Office, MetService NZ). These are hazard polygons or gridded indices from 3 to 13 km models, and they give no view of wave or rotor structure.
3. **Wildfire and utility wind models** (SDG&E, PG&E POMMS, CANSAC, UW WRF, RRFS fire nest). These run at 1 to 2 km and are mostly closed or show 2D surface wind maps. Downslope dynamics are never shown in section or in 3D.
4. **General visualizers** (Windy, Ventusky, nullschool, meteoblue). They use coarse global and regional models, and none of them displays vertical velocity cross-sections or 3D fields. Browser 3D viewers of real forecast data are only now appearing as hobby and thesis projects.

Teaching material for downslope windstorms is old, static, and separate from any live forecast. I found **no public site that runs sub-km simulations for chosen ranges or a movable sector and renders waves, rotors, and downslope compression in interactive 3D.**

## Summary table

| Service | What it shows | Model / Δx | 2D / 3D | Access | Regions | Cadence |
|---|---|---|---|---|---|---|
| [SkySight](https://skysight.io/) | Wave & convergence maps, interactive wave X-section, 100 m ridge/rotor/sink layer | In-house "900 m operational models" + AI-downscaled 100 m near-surface ([news](https://skysight.io/news/100-metre-wind-and-ridge-forecast/)) | 2D maps + 2D section | Paid, $89/yr, 7-day trial | Europe, US, Canada, AU, NZ, Japan, Argentina, Brazil | Daily+ |
| [TopMeteo](https://topmeteo.eu/en/2022/09/28/wave-flight-how-to-prepare-optimally/) | Lee-wave climb maps FL70/120/170/250, slope wind | DWD data (ICON-D2 class), time-filtered w ([blog](https://topmeteo.eu/en/?p=16233)) | 2D | Paid subscription | Central Europe | Hourly steps |
| DWD pc_met / [flugwetter.de](https://www.flugwetter.de/) lee-wave chart | Lee-wave chart, linked by [MWP](http://www.mountain-wave-project.com) | DWD COSMO/ICON-D2 | 2D | Free in Germany only; pc_met login elsewhere (per MWP) | Germany/Alps | — |
| RASP sites (e.g. [Williams CA](https://leonardzl.dyndns.org/rasp), [Newcastle](https://mail.rkriz.net/Projects/RASP/NEWCASTLE)) | w at 850/700/500 hPa, "Vert. velocity slice at w-max" | Volunteer WRF, 4/1 km | 2D maps + 1 slice | Free, volunteer | Scattered sites | 1–2×/day |
| [XCSkies](https://www.xcskies.com) | Route cross-sections, Skew-T, time-height | Repackaged GFS/ICON/HRRR/RRFS/AROME (2.2–24 km) | 2D | Paid after 30-day trial | Global | Per source model |
| [Meteo-Parapente](https://portal.meteo-parapente.com/about/model/) | Paragliding winds/thermals | In-house HREM, 2.5 km / 7.5 km | 2D | €3/month | W/C Europe | 4×/day (per search) |
| NOAA [GTG](https://ral.ucar.edu/solutions/products/graphical-turbulence-product-gtg-3) on [aviationweather.gov](https://aviationweather.gov/gfa/help/?page=products) | Combined CAT + mountain-wave turbulence (EDR) | NCEP NWP; GTG-Global & Nowcast ([FAA](https://www.faa.gov/nextgen/programs/weather/awrp/turbulence), [NWS](https://weather.gov/news/260803-gtgn)) | 2D by FL | Free | CONUS/global | Hourly, 0–18 h |
| MetService NZ [GNZSIGWX](https://developer.metservice.com/docs/api-catalog/aviation/graphical-nz-significant-weather-gnzsigwx-charts/) | Forecaster-drawn mountain-wave areas | Human + NWP | 2D chart | Aviation portals / API | NZ FIR | 3×/day |
| Met Office lee-wave system ([Sheridan & Vosper](https://www.mdpi.com/2073-4433/8/1/24)) | Lee-wave severity, surface-wind impact | 3DVOM linear 1 km + UKV 1.5 km | 2D | Internal/aviation customers | UK (5 regions) | Operational since 2006 |
| [SAWTI](https://toolkit.climate.gov/tool/santa-ana-wildfire-threat-index) (USFS/SDG&E/UCLA) | 4-level Santa Ana threat index | WRF 3 km ([escholarship](https://escholarship.org/uc/item/4s84k92w)) | Index/maps | Free | S. California | Daily, 6 days |
| [CW3E SDG&E](https://cw3e.ucsd.edu/sdge/) West-WRF | Santa Ana index from ensemble | West-WRF ensemble | 2D | Free; page says paused during validation | S. California | — |
| PG&E POMMS ([preprint](https://www.preprints.org/manuscript/202409.0093/v1)) | Feeds Fire Potential Index / PSPS | WRF 4.1.2, 2 km, ensemble, 30-yr reanalysis | — | Not public | N. California | Operational |
| [CANSAC (DRI)](https://cansac.dri.edu/cansac_output.php?model=wrf) | 10 m wind, gust, HDWI/FFWI, 700 hPa w, fixed-city cross-sections | WRF 9/3/1 km | 2D | "Experimental… public for testing"; login box present | CA/NV | 00 UTC, 72 h |
| [UW WRF](https://a.atmos.washington.edu/wrfrt/) | Standard NWP graphics | WRF 36/12/4/1.33 km | 2D | Free | Pacific NW | 2×/day |
| RRFS fire-weather domain ([SCN 26-048](https://www.weather.gov/media/notification/pdf_2026/scn26-048_Updated_RRFS_and_REFS_Implementation_aae.pdf)) | NWS-placed relocatable nest (replaces NAM 1.33 km fire nest) | RRFS/FV3 1.5 km, 5°×5° | Gridded data | Free (NOMADS) | Anywhere in CONUS, NWS chooses | 4×/day, 36 h |
| [WindNinja](https://research.fs.usda.gov/firelab/products/dataandtools/windninja) | Terrain-downscaled surface wind | Mass/momentum-conserving diagnostic, ~100 m | 2D | Free (desktop, mobile) | Anywhere | On demand |
| WRF-SFIRE / [WRFX](https://www.cira.colostate.edu/seminars/a-numerical-framework-for-operational-coupled-fire-atmosphere-fuel-moisture-smoke-forecasting/) | Coupled fire-atmosphere runs started from the web | WRF-SFIRE, sub-km | 2D web | Research | User-placed, CONUS | On demand |
| [Santa Fe 333 m](https://santa-fe-woof.pages.dev/) | Surface forecast, verified vs HRRR | GPU WRF-class ([WOOF](https://github.com/recastsystems/woof/wiki)), 1 km → 333 m | 2D | Free, CC BY 4.0 | Sangre de Cristo, NM | 48 h runs |
| [Whiffle](https://repository.tudelft.nl/record/uuid:24260aa0-3e3e-4897-8699-eb1ffd39814a) | Operational GPU LES | GRASP LES forced by ECMWF | — | Commercial (energy) | Customer sites | Operational |
| Windy / Ventusky / nullschool / Zoom Earth | Horizontal winds at pressure levels | GFS/ECMWF/ICON etc. (≥2 km) | 2D (globe) | Free / freemium | Global | Per model |
| [meteoblue air cross-section](https://content.meteoblue.com/en/private-customers/website-help/aviation/cross-section/) | T, cloud, wind, RH sections | meteoblue multimodel | 2D section | point+ (paid) | Global | Per model |
| [weBIGeo clouds](https://www.webindex.page/project/webigeo-clouds) | Volumetric clouds on 3D terrain | ICON-D2 2.2 km | **3D (WebGPU)** | Free demo, thesis | Alps/Austria | Demo |
| [3dweatherviewer](https://github.com/andrewnakas/3dweatherviewer) | Wind particles, billboard clouds, smoke volume | HRRR 3 km | **3D (WebGL2)** | MIT, hobby | CONUS | Hourly |

## 1. Soaring and glider wave forecasts

**SkySight** is the most capable commercial wave product. Its Gliding plan includes "Wave & Convergence Forecasts" and an "Interactive Wave X-section" ([skysight.io](https://skysight.io/)). On 9 Sept 2026 SkySight released a **100 m Wind and Ridge Forecast** ([announcement](https://skysight.io/news/100-metre-wind-and-ridge-forecast/)). It takes the company's 900 m operational models and applies an AI downscaler trained on CFD runs at 100 m or finer. Output is near-surface wind, lift, sink and turbulence on 50 layers below 3 km AGL, and the layer flags rotor-prone areas and lee-side recirculation. The announcement says mountain waves are *not* the target of the 100 m model. The product is 2D charts in a pilot app, priced at $89/yr. Users find the wave forecasts helpful but "often a little optimistic" ([Patagonia report](https://topfly-aero.com/index.php/2020/07/01/15-20-the-meteorological-forecast/)). This is the closest commercial neighbour, and it validates demand for sub-km terrain flow. It is still closed, 2D, and aimed at pilots.

**TopMeteo** publishes lee-wave maps at four flight levels using DWD data that is "temporally filtered so that mainly stationary structures become visible" ([TopMeteo blog](https://topmeteo.eu/en/?p=16233), [how-to](https://topmeteo.eu/en/2022/09/28/wave-flight-how-to-prepare-optimally/)). It is paid and covers central Europe. I could not confirm a cross-section view.

The **Mountain Wave Project (MWP)** is a research and record-flight group, not a forecast publisher ([Wikipedia](https://en.wikipedia.org/wiki/Mountain_Wave_Project)). Its site links to DWD's pc_met lee-wave chart, which is free only for Germany, and to an empirical "rotor-wave global positions" page ([MWP](http://www.mountain-wave-project.com)). Wikipedia describes an experimental relocatable "Global and Regional Assessment Tool" for the Sierra Nevada, Andes and Tibet. I found no public front end for it. The flugwetter.de chart link redirected to a DWD error page.

**RASP** is volunteer-run WRF following DrJack's BLIPMAP lineage. Some sites run 4/1 km nests and publish 850/700/500 hPa vertical velocity plus a single "vertical velocity slice at w-max" ([Williams CA](https://leonardzl.dyndns.org/rasp), [Newcastle](https://mail.rkriz.net/Projects/RASP/NEWCASTLE)). Quality and uptime vary by host. rasp-uk.uk did not resolve when I checked.

**XCSkies** repackages GFS, ICON, HRRR, RRFS and AROME with route cross-sections ([xcskies.com](https://www.xcskies.com)). Its page mentions no wave-specific product.

**Meteo-Parapente** runs its in-house HREM model at 2.5 km for €3/month ([model page](https://portal.meteo-parapente.com/about/model/)). The page mentions no wave product.

The **Perlan Project** plans its stratospheric wave flights with private 2 km WRF runs at El Calafate ([SouthTRAC/Dörnbrack slides](https://events.ecmwf.int/event/129/contributions/705/attachments/314/573/Stratospheric-WS-Doernbrack.pdf), [Austin, NWS](https://www.weather.gov/media/zla/Austin_Perlan.pdf)). These runs are not public.

Research by Rogers (2018, [CCNY PDF](https://ccny.cuny.edu/sites/default/files/2025-04/2018_Validating_mountain-wave_updraft_speed_predictions.pdf)) and the NWS workshop on HRRR ω standard deviation for mountain-wave turbulence ([Connelly](https://www.weather.gov/media/zla/Connelly%20SAWSX%20HRRR%20StDev%20of%20Omega.pdf)) shows that HRRR-class models resolve some wave updrafts. Nobody packages this into a public wave viewer.

## 2. Aviation products

**NOAA GTG** (GTG-3, Global, Nowcast) includes a mountain-wave turbulence (MWT) diagnostic. It is combined with CAT into an EDR field, shown free on aviationweather.gov out to roughly 12–18 h ([RAL](https://ral.ucar.edu/solutions/products/graphical-turbulence-product-gtg-3), [FAA](https://www.faa.gov/nextgen/programs/weather/awrp/turbulence), [GTGN notice](https://weather.gov/news/260803-gtgn)). The MWT term is parameterized from coarse NWP output and is a hazard index, not a depiction of waves.

The **Met Office** has run a 3DVOM linear lee-wave model at 1 km over five UK regions since 2006. Its research has moved toward diagnostics from resolved waves in UKV ([Sheridan et al. 2017](https://www.mdpi.com/2073-4433/8/1/24), [Elvidge et al.](https://ueaeprints.uea.ac.uk/id/eprint/67485/)) and toward deep-learning lee-wave climatologies ([Coney 2025](https://eprints.whiterose.ac.uk/id/eprint/229305/)). These are not public products.

**MetService NZ** draws mountain-wave areas on the GNZSIGWX chart three times a day ([API doc](https://developer.metservice.com/docs/api-catalog/aviation/graphical-nz-significant-weather-gnzsigwx-charts/)).

**MeteoSwiss** publishes an *observed* foehn index every 10 min ([foehn index](https://www.meteoswiss.admin.ch/weather/weather-and-climate-from-a-to-z/foehn-index.html)). Its 1 km ICON-CH1-EPS is open data ([open data](https://opendatadocs.meteoswiss.ch/e-forecast-data)), but I found no public foehn *forecast* product built on it. The open data is an obvious input for the Alps.

## 3. Wildfire and downslope-wind products

**SAWTI** is free, uses 3 km WRF, and gives a categorical 6-day index ([methodology](https://escholarship.org/uc/item/4s84k92w), [NOAA toolkit](https://toolkit.climate.gov/tool/santa-ana-wildfire-threat-index)). SDG&E runs 2 km operational ensembles ([WIFIRE catalog](https://wifire-data.sdsc.edu/organization/sdge?tags=WRF)), and Cao & Fovell's research used 667 m nests ([2016](https://www.atmos.albany.edu/facstaff/rfovell/papers/2016-cao-fovell.pdf)). CW3E's West-WRF Santa Ana index page said the ensemble was paused during validation ([CW3E](https://cw3e.ucsd.edu/sdge/)).

**PG&E POMMS** is v3: WRF 4.1.2 at 2 km, a stochastic ensemble, and a 30-year reanalysis that drives its Fire Potential Index and PSPS decisions ([preprint](https://www.preprints.org/manuscript/202409.0093/v1)). It is not public. The authors note a fast, dry wind bias in the Sierra foothills during offshore events.

**CANSAC (DRI)** now shows WRF 9/3/1 km output with 1 km surface wind, gust, HDWI/FFWI, 700 hPa w and fixed-city cross-sections ([CANSAC](https://cansac.dri.edu/cansac_output.php?model=wrf)). The pages are labelled "experimental… public for testing" and show a login box.

The **UW** real-time WRF still runs a 1.33 km Pacific Northwest domain ([wrfrt](https://a.atmos.washington.edu/wrfrt/), [Mass](https://atmos.washington.edu/~cliff/HighResModel.html)).

The **SJSU Fire Weather Research Lab** runs real-time WRF and incident-scale domains, according to its slides ([Clements](https://www.sierraclub.org//sites/default/files/sce-authors/u2897/Clements_LomoPrieta_SierraClub_SanMateo.pdf)). I could not find a public product page.

**NWS Boulder** relies on HRRR and the NBM for Front Range windstorms. Studies document HRRR's leeward biases and the limited predictability of downslope events ([JOM 2024](https://repository.library.noaa.gov/view/noaa/69421), [Metz & Durran 2023](https://www.atmos.washington.edu/~durrand/pdfs/AMS/2023_Metz_Durran_WAF.pdf), [GSL HRRR eval](https://repository.library.noaa.gov/view/noaa/67853/noaa_67853_DS1.pdf)).

**Movable domains.** The NAM 1.33 km relocatable fire-weather nest ([READY domains](https://www.ready.noaa.gov/ready2-bin/domain_fw.pl)) is being replaced by a **relocatable 1.5 km RRFS fire-weather domain** (5°×5°, 36 h, four cycles a day; [SCN 26-048](https://www.weather.gov/media/notification/pdf_2026/scn26-048_Updated_RRFS_and_REFS_Implementation_aae.pdf), [webinar](https://www.weather.gov/media/wrn/calendar/RRFS_webinar_20260625.pdf)). NWS chooses where it goes, and the output is raw GRIB. **WRF-SFIRE/WRFX** lets a user define a fire and domain anywhere in CONUS from a web control ([CIRA](https://www.cira.colostate.edu/seminars/a-numerical-framework-for-operational-coupled-fire-atmosphere-fuel-moisture-smoke-forecasting/), [arXiv](https://ar5iv.arxiv.org/html/1208.1061)), but it is a research system, not a public site. **WindNinja** downscales surface wind to ~100 m anywhere ([USFS](https://research.fs.usda.gov/firelab/products/dataandtools/windninja)). It is diagnostic and cannot produce waves or rotors, and it performs worst in thermally driven slope flow ([Wagenbrenner 2016](https://acp.copernicus.org/articles/16/5229/2016/acp-16-5229-2016.html)).

## 4. General visualizers and 3D

Windy, Ventusky, earth.nullschool and Zoom Earth show horizontal wind at pressure levels from global and regional models. Windy has no vertical-velocity layer or cross-section; users have requested one, and the forum workaround is the airgram ([Windy community](https://community.windy.com/topic/14949/cross-section-of-the-omega-vertical-velocity)). meteoblue's air cross-sections show T, cloud, wind and RH on the paid point+ tier ([help](https://content.meteoblue.com/en/private-customers/website-help/aviation/cross-section/)). I found no evidence that any of them displays vertical velocity.

Browser 3D is emerging:

- **weBIGeo clouds** (TU Wien thesis, March 2026) ray-marches ICON-D2 cloud volumes over 3D Alpine terrain in WebGPU ([project](https://www.webindex.page/project/webigeo-clouds), [demo](https://webigeo.alpinemaps.org/), [thesis](https://www.cg.tuwien.ac.at/research/publications/2026/muth-2026-clouds/muth-2026-clouds-thesis.pdf)).
- **3dweatherviewer** renders HRRR wind particles, billboard clouds and an HRRR-Smoke volume in WebGL2, MIT-licensed ([GitHub](https://github.com/andrewnakas/3dweatherviewer)).

Both are cloud and wind eye-candy at 2–3 km. Neither shows isentropes, w, rotors or downslope warming. Desktop tools such as NCAR VAPOR and Met.3D do 3D properly but are not web products.

## 5. Education and case studies

COMET MetEd has Mesoscale Primer modules on mountain waves and downslope winds (2004) and on gap winds. They are static, they predate any live data, and the old URLs fail TLS checks ([module record](https://meted.ucar.edu/mobile/moddescription.php?id=140); the new MetEd platform likely requires free registration, which I did not verify). EUMeTrain has a Zonda case module with cross-section interpretation ([EUMeTrain](https://resources.eumetrain.org/satmanu/CM4SH/Argentina/Zonda/navmenu.php?page=4.0.0)) and a Scorer-parameter page ([EUMeTrain](https://resources.eumetrain.org/data/4/452/navmenu.php?tab=4&page=5.0.0)). An FSU "Interactive Model for 2-D Mountain Wave Visualization" exists ([FSU](http://moe.met.fsu.edu/~rhart/mtnwave.html)), but its certificate failed and it appears unmaintained. UW provides trapped-wave codes for MATLAB ([UW](https://atmos.uw.edu/~bloss/TrappedWavesMATLAB/)), and NWS Grand Junction has a 1999 windstorm case study ([GJT](https://www.weather.gov/gjt/mtnwave)).

For research visuals, T-REX/Sierra Rotors and the CM1 LES of the Medicine Bow rotor exist only as papers and posters ([EOL T-REX](https://www.eol.ucar.edu/node/666), [Doyle et al. 2009](https://physics.csuchico.edu/~sdmayor/papers/Doyle_et_al_2009.pdf), [Grubišić AMS 2012](https://ams.confex.com/ams/92Annual/webprogram/Paper203068.html)). The University of Reading GLIMFLO rotor results are web pages of static figures ([GLIMFLO](https://www.met.reading.ac.uk/~qh904213/research/GLIMFLO/results/rotors.php)). I found no public interactive regime library.

## 6. Real-time sub-km and LES

**Whiffle** runs operational GPU LES (GRASP) forced by ECMWF, for wind-energy customers ([TU Delft](https://repository.tudelft.nl/record/uuid:24260aa0-3e3e-4897-8699-eb1ffd39814a), [EMS 2024](https://meetingorganizer.copernicus.org/EMS2024/EMS2024-464.html)). It is commercial.

The **Santa Fe 333 m** site is an individual's free CC BY forecast built on a GPU WRF-class model ([site](https://santa-fe-woof.pages.dev/)). Its WOOF and "ArWen/gpuwm" lineage claims km-scale limited-area runs on a single consumer GPU ([WOOF wiki](https://github.com/recastsystems/woof/wiki), [gpuwm](https://pypi.org/project/gpuwm/), [EGUsphere preprint](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-7568/)). That is the most interesting enabling technology found: cheap sub-km runs make a movable sector feasible. The site itself is 2D surface weather for one fixed domain, and I have not verified the claims.

NCAR's FastEddy is a GPU LES used for research ([RAL](https://ral.ucar.edu/node/3242)).

## Gap analysis

What nobody offers publicly, as far as this survey found:

1. **Structure, not just indices.** Every public product reduces terrain flow to a 2D map, a threshold index (SAWTI, GTG-MWT, FPI) or, at best, one cross-section. None shows isentropes, w, wave breaking, hydraulic-jump and rotor structure, or adiabatic warming along descending trajectories.
2. **Interactive 3D from model output.** The 3D web viewers that exist render clouds, particles and smoke at 2–3 km. None renders wave-cloud lenticulars, rotor circulations, or downslope compression (θ surfaces, trajectory warming) from a sub-km dynamical run.
3. **Sub-km dynamics on a user-movable sector.** The relocatable options are either placed by NWS and delivered as raw GRIB (RRFS 1.5 km fire domain), research-only (WRFX), diagnostic-only and unable to produce waves (WindNinja), or paid AI downscaling of near-surface wind that excludes waves (SkySight 100 m). No public site lets a user drop a sector on an event and get a ~100–500 m dynamical run.
4. **Cross-regime coverage under one roof.** Soaring tools ignore foehn, Diablo, Santa Ana and gap winds, while fire tools ignore trapped lee waves and rotors. Nobody treats the shared physics (Froude number, Scorer profile, critical layers, inversion height) across regimes.
5. **A teaching layer tied to live data.** MetEd and EUMeTrain are static and dated, and the only interactive 2D wave applet appears dead. Nothing provides a regime library of curated cases (Boulder 1972/2021, Sierra T-REX IOPs, Diablo 2017, Santa Ana 2007/2025, foehn, Zonda) in which learners can scrub the same 3D views used operationally, with idealized companion runs (CM1) that vary U, N and h.
6. **Openness and verification.** Utility models (POMMS, SDG&E) and the commercial products publish no routine verification. A public site with station verification, like the Santa Fe 333 m example, would itself be differentiating.

**Where this project would sit:** a free, public site with pinned ranges plus a floating sector, sub-km GPU WRF-class or CM1/LES-class runs, a browser 3D view (WebGPU or WebGL) of θ surfaces, w, wave cloud and rotor vortices with trajectory warming, plus a regime and teaching library. No existing service covers more than one or two of these pieces.

## What could not be verified

- TopMeteo and XCSkies wave cross-sections, and Meteo-Parapente wave products: the vendor pages are silent and the products sit behind login.
- SkySight's wave model resolution and its 100 m accuracy: there is no independent validation, and the backtest claim is the vendor's.
- rasp-uk.uk did not resolve. The DWD flugwetter.de lee-wave chart redirected to an error page. MetEd and FSU applet pages failed TLS. I found no SJSU lab product page, and sdgeweather.com was not checked directly.
- Whether the CANSAC 1 km pages require login. Whether CW3E West-WRF has resumed. GTG's current driving-model resolution.
- The claims behind WOOF and ArWen GPU WRF, which come from project pages and a preprint.
