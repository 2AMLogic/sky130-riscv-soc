# soc_top place-and-route: retry of attempt a5 on klt 0.10.8 (issue #37)

- **Layout state**: floorplan, placement and CTS completed; **global route failed** (`GRT-0116`), and the GCell detour klt 0.10.8 launched afterwards was rejected. No routed DEF, GDS or SPEF exists. No timing or Fmax figure is claimed (`soc_top_cts.commit.json` is kept as stage evidence only; its pre-route estimate is not a result).
- **Authorisation**: the one retry of the committed a5 arrangement allowed by the operator ruling of 2026-12-19 (attended `/fleet:decide`, round `20261219-r44`, `r44-q02`) after 2AMLogic/klayout-tools#10002: "fix the router once, then retry once". Same request, same macro arrangement, same die; `klt` 0.9.2 → 0.10.8.
- **Like for like this time.** Netlist `527458fb…`, request `e2c4d740…`, CVE2 commit, SRAM macro commit and the Liberty, LEF and GDS digests are all identical to record `20261219T184429Z-0a34c5b` (a5). OpenROAD is the same build, `26Q3-1510-g6cb3f2b704`. The only inputs that differ from a5 are the klt version and the host (a5 ran on loom-crew-1, this run on loom-crew-4).

## Arrangement (unchanged from a5)

2 columns x 4, orientations as a0. Left column x 20.7 µm (GCell 3), right column x 1255.8 µm (GCell 182); rows y 20.7 / 510.6 / 1007.4 / 1504.2 µm (GCells 3 / 74 / 146 / 218). `halo` (PDN) 2.0 µm, `keepout` (placement only) 6.9 µm (one GCell). Die 1950 x 1950 µm.

**Realised placement** (`realized_placement.txt`, read from `soc_top.place.def` of the run): all eight macros are `+ FIXED` at the requested coordinates with the requested orientations (`place_macro -exact`), so realised equals requested, as in a5.

**Die against the budget**: die 1950 x 1950 µm = 3.8025 mm², core 3.72139 mm², unchanged from a0 and a5 and inside the 3.8 mm² budget of record 0004. The floorplan stage reports 27 587 instances of 2 498 326.976 µm², 67.76 % of the core (`IFP-0104` says 0.671; `soc_top_floorplan.commit.json` says 67.7616).

## Result

**Primary global route (FastRoute)**: `GRT-0116`, total congestion **166** (router table `Total` row in `global_route.log`: met1 26, met2 23, met3 57, met4 27, met5 33; max H 10 / max V 2; usage 16.43 %). 21 738 nets, 194 525 vias, wirelength 2 147 079 µm, 47 447 blockages, 555 clock nets. Die unchanged, placement density 0.45, 50 congestion iterations, `route_allow_congestion` false.

This is a5's result exactly. `global_route_congestion.rpt` is byte-identical to a5's (`sha256 6de335e2…`), and so are `congestion_by_region.txt` and the top 20 of `overflow_regions.json` (both from `scripts/pnr_congestion_by_region.py`). `global_route.log` differs from a5's only by one `[INFO ORD-0030] Using 1 thread(s)` line and the `KLT_RETRY_BLOCKED_GCELL` marker. The klt 0.10.8 change does not alter FastRoute's routes; it adds a check after them and a second-chance router.

**What klt 0.10.8 adds** (`pnr_soc_top_route.tcl`, `pnr_soc_top_route_detour.tcl`):

1. After the primary `global_route`, `klt_has_blocked_edge` looks for global-route markers whose comment reads `capacity:0 usage:*`. It found them, printed `KLT_RETRY_BLOCKED_GCELL` and failed the primary pass with `GRT-0116`.
2. klt then generated `pnr_soc_top_route_detour.tcl` and started a second OpenROAD invocation from the same CTS checkpoint (`soc_top_cts.odb`) with `klt_detour_dir` set. It builds FastRoute's adjusted capacity grid, runs `global_route -use_cugr -verbose -congestion_iterations 50`, and accepts the result only if CUGR reports zero fractional overflow, the marker report is empty, and every segment crosses no blocked GCell edge.
3. CUGR did not converge. klt printed `KLT_REJECTED_GCELL_DETOUR` with `CUGR did not report zero fractional overflow` and returned the error document `klt_error.json`. Nothing after that ran: no `detailed_route`, no filler, no parasitics, no DEF or Verilog write.

**The named diagnostic** (`route_blocked_gcell_overflow`, `klt_error.json` → `congestion.global_route.blocked_gcell_segments`): **85 blocked GCell edges carrying 89 overflow units on 14 named nets.** The diagnostic states these edges have zero capacity on every signal routing layer, which is the fact a5 could not establish from directional violation data. The per-net rows below sum to 89 net-edge incidences and 97 overflow units because four distinct edges are shared by two nets.

| Net | Per-net blocked edges | Per-net edge overflow | Where |
|---|---|---|---|
| `u_core/u_cve2_core/if_stage_i/fetch_addr_n[18]` | 17 | 17 | inside instruction SRAM bank 2 |
| `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_110_` | 16 | 17 | inside instruction SRAM bank 2 |
| `clknet_0_clk_i_regs` | 13 | 13 | inside instruction SRAM bank 1 |
| `core_sleep_o` | 9 | 10 | inside instruction SRAM bank 2 |
| `u_fabric/g_isram_1rw1r.u_isram/net2756` | 7 | 8 | inside instruction SRAM bank 2 |
| `net192` | 7 | 7 | inside instruction SRAM bank 1 |
| `rst_n` | 6 | 9 | inside instruction SRAM bank 2 |
| `u_core/u_cve2_core/if_stage_i/fetch_addr_n[22]` | 5 | 5 | inside instruction SRAM bank 1 |
| `delaynet_27_clk_i` | 4 | 6 | inside instruction SRAM bank 2 |
| `u_fabric/g_isram_1rw1r.u_isram/net2724` | 1 | 1 | inside instruction SRAM bank 2 |
| `u_fabric/g_isram_1rw1r.u_isram/bank_dout1\[1\][13]` | 1 | 1 | keep-out band of instruction SRAM bank 1 |
| `u_fabric/g_isram_1rw1r.u_isram/bank_dout1\[1\][15]` | 1 | 1 | keep-out band of instruction SRAM bank 1 |
| `u_fabric/g_isram_1rw1r.u_isram/bank_dout1\[1\][17]` | 1 | 1 | keep-out band of instruction SRAM bank 1 |
| `u_fabric/g_isram_1rw1r.u_isram/net2759` | 1 | 1 | keep-out band of instruction SRAM bank 1 |

By footprint, assigning each zero-capacity directional marker in `global_route_congestion.rpt` once by its GCell centre: bank 2 has 7 nets on 56 distinct edges carrying 60 overflow units (60 net-edge incidences and 68 summed per-net units). Bank 1 has 3 nets on 25 distinct edges carrying 25 units inside and 4 nets on 4 distinct edges carrying 4 units in its keep-out band. The physical totals are 85 distinct edges and 89 units. No data SRAM bank is named. Seven of the 14 also appear among the 290 distinct nets named in the 20 worst overflow regions.

**Where the 166 sits** (klt's `overflow_by_region`, equal to the script's table): inside instruction SRAM footprints 91 units (52 horizontal, 39 vertical), of which 85 are on zero-capacity tiles (46 horizontal, 39 vertical); keep-out bands 21 (10 horizontal, 11 vertical, 4 vertical tiles with zero capacity); elsewhere 54, all horizontal. This is a5's breakdown unchanged: 91 inside footprints, 85 of them on zero-capacity tiles, 75 outside.

**The GCell detour** (`gcell_detour.log`, `pnr_soc_top_route_detour.metrics.json`): CUGR routed 21 738 nets through its stages 1 (pattern), 3 (pattern with detours), 4 (maze on a sparsified graph) and 5 (iterative rip-up and reroute, 50 iterations), soft-demoting 17 NDR nets (`GRT-0306`). It finished with congestion remaining (`GRT-0118`): **total 1719.10**, minimum resource −8.37, bottleneck GCell (1, 97, 147): layer index 1, which is met1 in CUGR's own report, at x 669.3–676.2 µm and y 1014.3–1021.2 µm, inside instruction SRAM bank 2 one GCell above its south edge. Its per-layer table gives wire overflow met1 1049.56, met2 340.91, met3 204.15, met4 17.77, met5 12.95 and via overflow 43.39, 16.78, 10.95, 20.57, 2.07. Wirelength 2 178 537 µm. The log carries 1 000 intermediate `EST-0026 Missing route to pin` warnings (lines 47–1046), followed by the message-limit notice (line 1047), accounting for 1 001 tagged messages in the raw metrics. All precede stages 4 and 5. The final unrouted-pin count is unknown. The final rejection cites nonzero fractional overflow (line 1129). Global route took 2 min 18 s.

CUGR's 1719.10 is **not comparable** to FastRoute's 166: CUGR is a different router, its overflow is fractional and includes via demand, and it counts resources differently (its met1 resource is 486 137 against FastRoute's 521 443, its met5 81 841 against 44 575). What the record says is only that the detour was tried and rejected, not that congestion grew tenfold.

## Comparison with a5 (`20261219T184429Z-0a34c5b`)

| | a5, klt 0.9.2 | this run, klt 0.10.8 |
|---|---|---|
| Inputs (netlist, request, macros, die) | `527458fb…` / `e2c4d740…` | identical |
| Primary global-route overflow | 166 (26 / 23 / 57 / 27 / 33) | 166 (26 / 23 / 57 / 27 / 33), identical report |
| Diagnostic | `GRT-0116` only | `GRT-0116`, then `route_blocked_gcell_overflow`: 85 edges, 89 units, 14 nets named |
| Zero capacity on all signal layers | not established (directional data only) | stated by klt for the 85 blocked edges |
| Blocked-GCell retry | none | CUGR detour, rejected (1719.10 remaining) |
| Overflow inside footprints / on zero-capacity tiles | 91 / 85 | 91 / 85 |
| `PDN-0110` warnings | 79 | 79, the same 79 lines |
| Wall time | 260 s | 387 s |

## PDN

The floorplan log (`floorplan.log`) shows the core grid and eight macro grids inserted and 18 659 tapcells. It carries 79 `[WARNING PDN-0110] No via inserted between met4 and met5`, all on VDD: the 79 lines are identical to a5's, on met5 strap pieces 0.16, 0.46 and 1.08 µm long at y = 1425.62 (35), 1922.42 (37) and 1923.34 (7), from x = 36.46 to 1937.86 µm, just above the top edges of the third and fourth rows of both columns. Their cause is still not established here. No `klt` response with `power.pdn` exists for this run: the route stage failed, so `klt_error.json` is an error document.

## Not claimed

This record does not say the arrangement routes, and it does not evaluate the router change beyond this layout: one request, one netlist, one arrangement. T1 item 2 stays unmet. Any further routing or arrangement attempt, or a die or spec change, needs a new ruling.

Files: `pnr_request.json` (the request run, equal to `flow/soc/pnr_request.json` at the commit), `klt_error.json` (klt's stderr document: the error, per-layer overflow, `overflow_regions`, `overflow_by_region`, `blocked_gcell_segments`), `global_route.log` (primary route-stage OpenROAD stdout), `gcell_detour.log` and `gcell_detour.invocation.json` (the detour invocation), `floorplan.log` (tapcells, grids, PDN-0110), `global_route_congestion.rpt` (the `global_route -congestion_report_file` of the primary pass, byte-identical to a5's), `congestion_by_region.txt` and `overflow_regions.json` (both from `scripts/pnr_congestion_by_region.py` on that report), `realized_placement.txt`, `channel_capacity.txt`, `soc_top_route_metrics.json`, `pnr_soc_top_route_detour.metrics.json`, the floorplan and CTS commit files, and the three stage scripts `pnr_soc_top_floorplan.tcl`, `pnr_soc_top_route.tcl`, `pnr_soc_top_route_detour.tcl`.
