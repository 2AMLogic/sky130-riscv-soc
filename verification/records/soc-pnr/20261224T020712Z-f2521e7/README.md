# soc_top place-stage density measurement (issue #37, ruling r49-q60)

- **Layout state**: floorplan and placement only (`target_stage: "place"`). No CTS and no routing ran, and no overflow was measured. No routed DEF, GDS or SPEF exists. **No timing or Fmax figure is claimed.** The `fmax_mhz` in `klt_place_result.json` is OpenROAD's place-stage estimate with estimated parasitics; it is kept as raw stage evidence only.
- **Authorisation**: operator ruling r49-q60 (2026-12-23), one place-stage run of the unchanged request, only to measure local standard-cell fill. Not done here, by that ruling: a `placement_density` change, a macro rearrangement, CTS, a routing attempt.
- **What this is**: the measurement that [`layout/pnr-congestion-analysis.md`](../../../../layout/pnr-congestion-analysis.md) § 7.5 names as missing before a `placement_density` value can be judged. Section 8 of that file compares the strip with the corridor.
- **Result in three lines**. The strip (x 20.7–703.8, y 934.04–1000.50 µm) and the central corridor are filled alike: 19.9 % and 19.8 % of the available placement area (synthesized + inserted cells), against 17.3 % over the whole die. The fill is not uniform: the east end of the strip (x 614.1–703.8, the span that holds all 38 horizontal violations of the baseline) is at 41.5 %, the rest of the strip at 16.6 %, and the corridor over the strip's y range at 40.9 %. The east end holds the prefetch buffer's, the ROM's and the crossbar's cells; the corridor opposite it holds the register file's, the load-store unit's, the crossbar's and the ROM's.

## The run

- **Request**: `flow/soc/pnr_request.json` with `target_stage` `"place"` instead of `"route"`. The two files differ in that one line. Netlist `527458fb…`, macro views, die, macro origins, keep-out, PDN and `placement_density` 0.45 are the committed request's. `pnr_request_place.json` is the copy that ran; its sha256 is `942c1940…`, the committed request's is `e2c4d740…`.
- **Command** (from the repository root): `PDK=sky130A OMP_NUM_THREADS=2 uvx --from klayout-tools==0.10.8 klt place-and-route build/pnr_place/pnr_request_place.json --backend local --format json`. `scripts/pnr-soc.sh` always runs the committed request, so the pinned klt was invoked on the copy. The copy sits two levels below the root so the request's relative paths resolve; `outputs.dir` is still `../../build/pnr`.
- **Tools**: klt 0.10.8 (`PIN_KLT`), OpenROAD `26Q3-1510-g6cb3f2b704` with `-threads 1`, sky130A at open_pdks `f6eeac7d…`. Hashes and versions are in `provenance.json`.
- **Time**: 2026-12-24T02:07:12Z to 02:09:13Z, 121 s. klt exited 0; its stderr was empty.
- **Response** (`klt_place_result.json`, unedited): `status: ok`, `stage_reached: place`, `applied.placement_density: 0.45`, `warnings: []`. Its `power` block reports the floorplan-stage PDN (`pdn: true`, `tapcell_master: sky130_fd_sc_hd__tapvpwrvgnd_1`, 18 659 tapcells read from the DEF). Nothing is routed, so that block is not the item-11 evidence.
- **Place stage** (`pnr_soc_top_place.tcl`, `place_stage.log`): `global_placement -density 0.45 -routability_driven -timing_driven -random_seed 1`, `estimate_parasitics -placement`, `repair_design`, `repair_timing`, `detailed_placement`, `write_def`. OpenROAD's own density grid is 256 × 256 bins of 7.538 × 7.533 µm (`GPL-0028`, `GPL-0029`) over the placement bbox; the target is 0.4500 (`GPL-0023`).

## Same floorplan and placement as the baseline `20261221T110812Z-cab9dbf`

- **Floorplan stage**: `pnr_soc_top_floorplan.tcl` is byte-identical to the baseline's (sha256 `ed926341…`), the stage `input_hash` is the same (`fd38b449…`), and `floorplan.log` differs only in the `PDN-0500` runtime line. Both logs carry the same 79 `PDN-0110` warnings and 18 659 tapcells.
- **Place stage**: the `placement_routability` block of `soc_top_place.commit.json` (`total_routing_overflow` 742.9574, `overflowed_tile_count` 45 752, `final_weighted_congestion` 1.1025) equals the block the baseline kept in its `soc_top_cts.commit.json`. The baseline did not keep its place DEF, so the two placements cannot be compared DEF against DEF.
- **Inputs**: the netlist, the committed request and the macro digests equal the baseline's `provenance.json`.

## How the fill is measured

`scripts/pnr_place_density.py` reads the place DEF, the netlist and the two LEF files. Its docstring has the full definitions.

- **Bin**: 6.9 × 6.9 µm, the router's GCell, on a grid with origin (0, 0), clipped to the region. Bins therefore map one to one on the columns and rows of the baseline's congestion report.
- **Bounds**: strip x 20.7–703.8, y 934.04–1000.50 µm; corridor x 703.8–1255.8, y 10–1940 µm (between the two macro columns). Two derived regions are also reported: the corridor over the strip's y range, and the whole die. Two more split the strip at x 614.1 µm, where the baseline's horizontal violations begin.
- **Available placement area**: each DEF row's x span, minus the x span of every `PLACEMENT RECT` blockage in the DEF that overlaps the row in y. klt writes those eight rectangles for `macros[].keepout` (6.9 µm). A row that a blockage clips is unusable over the blockage's whole x span, because a cell placed in it would overlap the blockage. OpenROAD has already cut the rows around the macros (1 334 rows, 1 107 380 sites). LEF obstructions, PDN straps and the 2.0 µm PDN halo enter neither area. Over the whole die, 1 385 554 µm² of row area leaves 1 313 058 µm² available.
- **Occupied standard-cell area**: the cell's rectangle (DEF placement point, LEF `SIZE`), clipped to the bin, by kind. `synthesized` is an instance of the netlist at that hierarchical path; `inserted` is not in the netlist (every one of the 1 468 carries `+ SOURCE TIMING` in the DEF); `tapcell` is the tap master. The eight macros are excluded. An instance is counted in the bin and region holding its placement point; a cell that straddles a boundary contributes area without being counted.
- **Module**: the netlist module instance the cell's parent path names, resolved through the netlist hierarchy. No cell's module is unresolved.
- **Outputs**: `place_density.txt` (the report), `place_density.json` (its tables), `strip_bins.csv` and `corridor_bins.csv` (one row per bin, areas in 0.01 µm²). Instance counts by module at any bin or group of bins come from `strip_cells.csv` and `corridor_cells.csv`: one row per synthesized or inserted cell in the region, with its bin, kind and module, the module being an index into `modules.csv`. Tapcells are counted per bin only. The script's fixture test is `verification/tools/tests/test_pnr_place_density.py`.

## Results

Areas in µm². Fill is against the available area: **s** synthesized cells, **s+i** synthesized + inserted, **+tap** with tapcells.

| Region | Bins with area / all | Available | s | inserted | tap | fill s | fill s+i | fill +tap | n s / i / tap |
|---|---|---|---|---|---|---|---|---|---|
| strip | 990 / 990 | 42 735 | 7 836 | 666 | 719 | 18.3 % | **19.9 %** | 21.6 % | 557 / 62 / 575 |
| corridor | 21 984 / 22 480 | 1 040 598 | 200 012 | 5 883 | 17 636 | 19.2 % | **19.8 %** | 21.5 % | 23 756 / 718 / 14 095 |
| corridor over the strip's y range | 800 / 800 | 36 632 | 14 625 | 350 | 610 | 39.9 % | **40.9 %** | 42.5 % | 1 308 / 38 / 479 |
| whole die | 28 666 / 80 089 | 1 313 058 | 215 215 | 11 326 | 22 095 | 16.4 % | **17.3 %** | 18.9 % | 26 041 / 1 468 / 17 659 |
| strip, x 614.1–703.8 (cols 89–101) | 130 / 130 | 5 612 | 2 217 | 111 | 100 | 39.5 % | **41.5 %** | 43.3 % | 206 / 9 / 80 |
| strip, x 20.7–614.1 (cols 3–88) | 860 / 860 | 37 123 | 5 619 | 554 | 619 | 15.1 % | **16.6 %** | 18.3 % | 351 / 53 / 495 |

The strip's available area is 42 735 µm²: the 23 whole rows between the two keep-out bands (y 935.68–998.24), as § 7.1 of the analysis counted by hand.

**Per bin** (s+i; bins with available area):

| Region | median | mean | p90 | p99 | max | bins ≥ 45 % | bins ≥ 50 % |
|---|---|---|---|---|---|---|---|
| strip | 8.9 % | 19.4 % | 53.8 % | 81.0 % | 100 % | 166 | 123 |
| corridor | 7.9 % | 19.7 % | 54.6 % | 77.4 % | 100 % | 3 948 | 3 027 |
| corridor over the strip's y range | 40.6 % | 41.0 % | 66.5 % | 87.2 % | 100 % | 332 | 257 |
| strip, x 614.1–703.8 | 41.7 % | 41.5 % | 65.6 % | 86.7 % | 100 % | 61 | 43 |
| strip, x 20.7–614.1 | 0.0 % | 16.0 % | 48.3 % | 80.3 % | 100 % | 105 | 80 |
| whole die | 6.1 % | 16.9 % | 51.8 % | 76.4 % | 100 % | 4 255 | 3 251 |

**Where the cells are** (`strip_bins.csv`, `corridor_bins.csv`, `strip_cells.csv`, `corridor_cells.csv`; per-column and per-band tables in `place_density.txt`):

- **Strip, west to east.** Columns 3–63 (x 20.7–441.6) hold 7.6 %; columns 64–88 (x 441.6–614.1) 38.7 %; columns 89–101 (x 614.1–703.8) 41.5 %. 436 of the 860 bins west of x 614.1 hold no cell at all. By GCell row the strip is even: 14.3 % to 23.0 % in rows 135 to 144.
- **Corridor, west to east.** Columns 103–154 (x 710.7–1069.5) hold 22.6 %, columns 155–179 (x 1069.5–1242) 14.1 %.
- **Corridor, south to north.** Bands of 10 GCells: 5.6 % for y 10–552, 37.7 % for y 552–1242, 26.0 % for y 1242–1518, 4.6 % for y 1518–1940.
- **By module in the strip**: prefetch buffer 220 synthesized + 1 inserted, `u_fabric/u_gpio` 159, instruction SRAM wrapper 75 + 43, ROM 55, crossbar 40 + 1. The east end (x 614.1–703.8) holds 111 of the prefetch buffer's cells, all 55 ROM cells of the strip, 36 crossbar cells and one wrapper cell; the instruction SRAM wrapper's and the GPIO controller's cells sit west of x 614.1.
- **By module in the corridor over the strip's y range**: register file 520 + 9, load-store unit 229 + 4, crossbar 170 + 2, ROM 91, decoder 82, ALU 57, fetch FIFO 51.
- **ROM and crossbar overall.** Of the ROM's 146 synthesized cells, 55 are in the east end of the strip and 91 in the corridor opposite it. Of the crossbar's 275, 36 are in that east end, 170 opposite it, 4 elsewhere in the strip and 217 in the corridor in total.

**Instance accounting.** The DEF has 46 176 components: 26 041 synthesized, 1 468 inserted, 18 659 tapcells and 8 macros. The netlist has 27 579 standard cells; 1 538 of them are not in the DEF after the place stage's `repair_design` and `repair_timing` passes. Every inserted cell has `+ SOURCE TIMING` and every synthesized cell no `SOURCE` flag.

**Tapcells inside the keep-out.** 1 000 of the 18 659 tapcells (1 251 µm²) lie inside the eight keep-out blockage rectangles: `tapcell` placed them in the rows next to the keep-out bands (13 row positions), at its 13.8 µm pitch, within each macro column. The script leaves them out of every area and lists them. The tap cell has power pins only (LEF `CLASS CORE WELLTAP`), so they add no signal net. This is a measurement, not a finding about legality; nothing here says whether they are intended.

## What the result supports

Section 7.5 said that a higher fill in the strip than in the corridor would support testing a lower `placement_density` target, and that a similar fill would give little evidence for selective relief there. The strip and the corridor are filled alike, 19.9 % against 19.8 %, with alike per-bin distributions. The per-bin data shows that the fill is concentrated instead: about 41 % in the east 89.7 µm of the strip, where the baseline's horizontal violations are, and in the corridor opposite the strip, against 7.6 % in the west 421 µm of the strip and 17.3 % over the die. What that does and does not support is set out in § 8 of the analysis.

## Not claimed

This record does not say that any `placement_density` value would move those cells or change the 166-unit overflow. A place stage has no CTS buffers and no hold buffers, so it has fewer cells than the placement the baseline routed, and it shows no overflow. OpenROAD's own per-bin density is not measured: its bins are 7.54 µm, and its density is not this geometric fill. Item 2 stays unmet, and routed outputs stay open.

Files: `pnr_request_place.json` (the request copy that ran), `klt_place_result.json` (klt's response, unedited), `pnr_soc_top_floorplan.tcl` and `pnr_soc_top_place.tcl` (the two stage scripts), `floorplan.log` and `place_stage.log` (the two OpenROAD stdout logs), `soc_top_floorplan_metrics.json`, `soc_top_place_metrics.json`, `soc_top_floorplan.commit.json`, `soc_top_place.commit.json`, `realized_placement.txt` (the eight macro lines of the DEF), `place_density.txt`, `place_density.json`, `strip_bins.csv`, `corridor_bins.csv`, `strip_cells.csv`, `corridor_cells.csv`, `modules.csv` (the measurement), `provenance.json`.
