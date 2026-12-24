# soc_top place-and-route: one run at `placement_density` 0.35 (issue #37, ruling r49-w04)

- **Layout state**: floorplan, placement, clock-tree synthesis and **global route completed**. The primary FastRoute pass ends with **zero overflow** on every layer, where the baseline at 0.45 ends at `GRT-0116` with 166. klt's blocked-GCell check found nothing and no CUGR detour ran. **Detailed routing started and had not finished when this record was closed** (section "Detailed route"): no earlier recorded run of this arrangement has passed global route to reach it. No klt response, routed DEF, GDS or SPEF is committed. **No timing or Fmax figure is claimed.**
- **Authorisation**: operator ruling r49-w04 (2026-12-23): one full P&R run with `placement_density` changed from 0.45 to 0.35 and nothing else changed, compared with the 166-unit baseline.
- **Like for like.** Netlist `527458fb…`, macro views, die, macro origins, keep-out, PDN, clock target, `route_congestion_iterations` 50, `route_allow_congestion` false, klt 0.10.8 and OpenROAD `26Q3-1510-g6cb3f2b704` are those of the baseline `20261221T110812Z-cab9dbf`. The only input that differs is the request's `placement_density` line: request sha256 `e2c4d740…` (baseline) against `dd86b8d2…` (this run).
- **Result in three lines**. Global-route overflow 166 → **0** (met1 26 → 0, met2 23 → 0, met3 57 → 0, met4 27 → 0, met5 33 → 0), reached at extra iteration 11 of the 50 allowed where the baseline spent all 50. The gap between instruction banks 1 and 2, which held 75 of the 166 units, holds none; neither do the instruction SRAM footprints, which held the other 91. The lower target moved cells out of the two crowded regions that § 8.3 of the analysis named: the east end of the strip (41.5 % → 31.0 %) and the corridor opposite it (40.9 % → 32.8 %), with the die-wide fill unchanged at 17.3 %.

## The run

- **Request**: `flow/soc/pnr_request.json` with `placement_density` 0.35 instead of 0.45. The two files differ in that one line. `pnr_request.json` here is the copy that ran (sha256 `dd86b8d2…`).
- **Command** (from the repository root): `OMP_NUM_THREADS=2 scripts/pnr-soc.sh`, the baseline's command. It runs `klt place-and-route flow/soc/pnr_request.json --format json` with `PIN_KLT` 0.10.8 and `target_stage` route.
- **Tools**: klt 0.10.8 (`PIN_KLT`), OpenROAD `26Q3-1510-g6cb3f2b704` with `-threads 1`, sky130A at open_pdks `f6eeac7d…`. Hashes and versions are in `provenance.json`.
- **Launched twice, one run.** The first launch (2026-12-24T08:30:01Z) completed floorplan, placement, CTS and the global route, and was about 50 minutes into detailed routing when the session's command timeout ended the `klt` process (09:20:01Z). The OpenROAD route process it had started was left without its orchestrator and could not produce a klt response; it was stopped at 09:26:38Z, and its route-stage log to 09:26:17Z is kept as `launch1_route_stage_interrupted.log`. The same request was then launched again through the same script at 2026-12-24T09:26:56Z; that launch is the run of record. The flow is deterministic here: the two launches' floorplan, place and CTS logs differ only in `Runtime` lines, their place and CTS DEF files are byte-identical (`a47d8dbf…`, `d094b1dd…`), and their global routes are the same route (section "Global route"). Nothing differs between the launches but wall-clock time.

## Same floorplan and arrangement as the baseline

- **Floorplan stage**: `pnr_soc_top_floorplan.tcl` is byte-identical to the baseline's (sha256 `ed926341…`), and `floorplan.log` differs only in the `PDN-0500` runtime line. 27 587 instances of 2 498 326.976 µm² (`IFP-0103`), 67.1 % of the core (`IFP-0104`), 1 334 rows of 1 107 380 sites (`ODB-0303`), 18 659 tapcells (`TAP-0005`), the core grid and eight macro grids.
- **Arrangement** (`realized_placement.txt`, read from `build/pnr/soc_top.place.def`): all eight macros `+ FIXED` at the requested coordinates and orientations of record 0010; the file equals the baseline's. Die 1950 × 1950 µm = 3.8025 mm², core 3.72139 mm², inside the 3.8 mm² budget of record 0004.
- **Stage scripts**: `pnr_soc_top_route.tcl` is byte-identical to the baseline's (sha256 `17fff04e…`). `pnr_soc_top_place.tcl` differs from the baseline's in one word: `global_placement -density 0.35` against `-density 0.45`. `pnr_soc_top_cts.tcl` differs only in its paths.

## What the lower target did to the placement

The place stage ran `global_placement -density 0.35 -routability_driven -timing_driven -random_seed 1` (`GPL-0023` target 0.3500, on the placer's own 256 × 256 bins of 7.54 µm), then `repair_design`, `repair_timing` and `detailed_placement`. Standard-cell fill is measured with `scripts/pnr_place_density.py` on this run's place DEF, with the definitions of record `20261224T020712Z-f2521e7` (analysis § 8.1); the 0.45 column is that record.

| Region | Fill s+i at 0.45 | Fill s+i at 0.35 | Cells s / i at 0.45 | Cells s / i at 0.35 |
|---|---|---|---|---|
| strip (x 20.7–703.8, y 934.04–1000.50) | 19.9 % | **15.4 %** | 557 / 62 | 380 / 55 |
| strip, cols 89–101 (x 614.1–703.8) | 41.5 % | **31.0 %** | 206 / 9 | 132 / 8 |
| strip, cols 64–88 (x 441.6–614.1) | 38.7 % | **26.5 %** | 273 / 25 | 172 / 15 |
| strip, cols 3–63 (x 20.7–441.6) | 7.6 % | 7.6 % | 78 / 28 | 76 / 32 |
| corridor (x 703.8–1255.8, y 10–1940) | 19.8 % | 19.9 % | 23 756 / 718 | 23 832 / 794 |
| corridor over the strip's y range | 40.9 % | **32.8 %** | 1 308 / 38 | 1 101 / 36 |
| whole die | 17.3 % | 17.3 % | 26 041 / 1 468 | 26 041 / 1 529 |

- **Where the cells went.** The two regions at about 41 % at 0.45 hold 18 % fewer synthesized and inserted cells (the east end of the strip 215 → 140, the corridor band opposite 1 346 → 1 137), while the west 421 µm of the strip kept its 7.6 % and the die kept its 17.3 %. The placer spread them over the rest of the corridor: its bottom band (y 10–552) went from 5.8 % to 9.6 % and its band y 552–1242 from 37.7 % to 31.9 % (both bands summed from `corridor_bins.csv` of the two records).
- **Which cells left the east end.** Of its 206 synthesized cells at 0.45 (111 prefetch buffer, 55 ROM, 36 crossbar, 1 instruction SRAM wrapper cell and 3 others), 132 remain: 107 prefetch buffer, 12 crossbar, 9 ROM, 3 wrapper cells and 1 other (the script's area-label table). The ROM's 146 cells are now 9 in the strip and 137 in the corridor, against 55 and 91 at 0.45. The instruction SRAM wrapper keeps 74 synthesized cells in the strip west of x 614.1, as at 0.45 (77 in the strip, 3 of them in its east end), and the GPIO controller's 159 cells are in the strip, at most one of them east of x 614.1.
- **The placer's own numbers did not predict the outcome.** The place commit's `placement_routability` block reads `total_routing_overflow` 847.1585, `overflowed_tile_count` 45 756, `final_weighted_congestion` 1.1019, against 742.9574, 45 752 and 1.1025 at 0.45: its estimate of routing overflow is 14 % higher at 0.35, while the real global route went from 166 to 0. The estimate is not the router.
- **Cost of the spread.** Place-stage wirelength 1 119 450 → 1 205 390 µm (+7.7 %), CTS-stage wirelength 1 165 950 → 1 257 730 µm (+7.9 %), inserted cells 1 468 → 1 529 (`RSZ-0038` 798 → 809 buffers in `repair_design`). The stage logs' slack and `fmax_mhz` figures are the stages' own estimates with estimated parasitics and are not results.

## Global route

`global_route -verbose -congestion_report_file … -congestion_iterations 50` on the CTS database, then klt's `klt_has_blocked_edge`. `route_stage.log` is the route-stage OpenROAD stdout.

| | baseline, 0.45 (`20261221T110812Z-cab9dbf`) | this run, 0.35 |
|---|---|---|
| Primary global route | `GRT-0116`, total congestion **166** | converged, total congestion **0** |
| Overflow per layer met1 / met2 / met3 / met4 / met5 | 26 / 23 / 57 / 27 / 33 | 0 / 0 / 0 / 0 / 0 |
| Max H / max V overflow | 10 / 2 | 0 / 0 |
| Extra iterations run | all 50 allowed | 11 of 50 |
| klt blocked-GCell marker (`KLT_RETRY_BLOCKED_GCELL`) | printed | absent |
| CUGR detour | launched, rejected (1719.10 remaining) | not launched |
| Routing resources, total | 1 477 510 | 1 477 519 |
| Demand, total | 242 779 | 252 252 |
| Usage, total | 16.43 % | 17.07 % |
| Usage met1 / met2 / met3 / met4 / met5 | 18.23 / 25.75 / 7.08 / 10.30 / 2.71 % | 18.78 / 26.89 / 7.11 / 11.09 / 3.37 % |
| Wirelength | 2 147 079 µm | 2 203 584 µm (+2.6 %) |
| Vias | 194 525 | 181 820 |
| Routed nets / clock nets | 21 738 / 555 | 21 811 / 567 |
| Blockages / maximum degree | 47 447 / 194 | 47 452 / 173 |

- **Inside footprints and the gap between instruction banks 1 and 2.** The baseline's 166 units are 91 inside the instruction SRAM footprints (85 on zero-capacity tiles) and 75 in that gap or its keep-out bands (71 on positive-capacity edges: 64 horizontal, 7 vertical; 4 on zero-capacity markers). This run reports zero congestion in every layer's `Max H / Max V / Total` columns, so it has no violated GCell edge anywhere on the die: none inside a footprint, none in the gap, none elsewhere. OpenROAD wrote no `soc_top_route_congestion.rpt` for this run, so `scripts/pnr_congestion_by_region.py` and `scripts/pnr_gap_overflow.py` have nothing to tabulate: zero edges, zero units, zero named nets.
- **Blocked edges.** With no `capacity:0 usage:*` marker, klt's `route_blocked_gcell_overflow` diagnostic did not fire: the baseline's 85 blocked GCell edges, 89 overflow units and 14 named nets have no counterpart here, and the second OpenROAD invocation (the CUGR detour) was never generated.
- **Both launches, the same route.** Launch 1 and launch 2 report the same global route: 11 extra iterations, 181 820 vias, final usage 3D 797 712, wirelength 2 203 584 µm, 21 811 nets, zero congestion. The only difference is the reported runtime (17 s against 13 s).
- **What the usage says.** Demand rose 3.9 % design-wide and usage is still 17 %, so the baseline's overflow was not a shortage of total track. The routes are 2.6 % longer: the cells the lower target spread out are further from what they drive.

## Detailed route

With no blocked edge to retry, the route script went from the primary global route straight to `detailed_route` (its pass 0, `-or_seed 1`). No earlier recorded run of this arrangement has passed global route to reach it, and it is where this record stops. `route_stage.log` is the stage's stdout as of 2026-12-24T10:41:23Z.

- **Initial detailed route (0th iteration).** 7 572 violations at 30 % of its progress, 16 184 at 60 %, 23 467 at 80 % and 31 769 at 100 %; `DRT-0199` counts **34 590** after 18:30. By type: shorts 25 420 (18 355 on met1, 5 224 on met2, 1 353 on met3, 345 on met4, 99 on met5, the rest on cuts), metal spacing 6 255, recheck 2 821, cut spacing 77, min hole 16, non-sufficient metal 1.
- **Optimization iterations so far.** Violations after each: 1st 22 219, then 2nd 19 489. Elapsed time per iteration: 16:29, 14:31. The route script sets no iteration budget of its own, so OpenROAD's default applies.
- **State at the close.** When the record was closed at 2026-12-24T10:41:23Z the 3rd optimization iteration was in progress and had reported 10 618 violations at 80 %. **Not converged, and not failed.** klt was still running and writes nothing until the stage ends: there is no `soc_top_route_metrics.json`, no route-stage commit record, no DEF or Verilog. The antenna check and repair, the second `detailed_route` pass, the timing reports and the file writes at the end of `pnr_soc_top_route.tcl` had not run.
- **What it says.** A first detailed route opens with shorts where nets share tracks and removes them iteration by iteration; the count fell by 36 % in the first optimization iteration. Whether it reaches zero within the budget on this placement, and how long that takes on a shared host, is not something this record can say. The first launch, stopped during its 2nd iteration, had reported the same counts (`launch1_route_stage_interrupted.log`).


## PDN

`floorplan.log` carries the same 79 `PDN-0110` warnings as the baseline and a5, all on VDD, on the met5 strap pieces above the third and fourth rows of both macro columns; their cause is still not established. The stage also inserted the core grid, the eight macro grids and 18 659 tapcells. No `klt` response with `power.pdn` exists for this run, because klt did not finish.

## Not claimed

This record does not say the arrangement is routed, DRC-clean or LVS-clean, and it gives no timing figure. It says that one request with one changed line takes `soc_top` through global route with zero overflow where the committed request stops at 166, and it shows where the cells moved. Whether detailed routing converges on this placement is the open question this record leaves. T1 item 2 stays unmet. Any other value, a second run after this one, or a macro, die, netlist or spec change needs a new ruling.

Files: `pnr_request.json` (the request that ran), `pnr_soc_top_floorplan.tcl`, `pnr_soc_top_place.tcl`, `pnr_soc_top_cts.tcl`, `pnr_soc_top_route.tcl` (the four stage scripts), `floorplan.log`, `place_stage.log`, `cts_stage.log`, `route_stage.log` (the OpenROAD stdout of the four stages of the run of record), `launch1_route_stage_interrupted.log` (the first launch's route-stage log), `realized_placement.txt`, `channel_capacity.txt` (unchanged: the arrangement is the baseline's), `soc_top_floorplan_metrics.json`, `soc_top_place_metrics.json`, `soc_top_cts_metrics.json` and the three commit files, `place_density.txt`, `place_density.json`, `strip_bins.csv`, `corridor_bins.csv`, `strip_cells.csv`, `corridor_cells.csv`, `modules.csv` (the fill measurement of this run's place DEF), `provenance.json`.
