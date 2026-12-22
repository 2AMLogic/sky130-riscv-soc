# soc_top global-route congestion: analysis (issue #37)

State: **not routed.** Six runs at the 3.8 mm² die
([record 0004](../spec/decision-records/0004-sram-macro-organization.md), unchanged) fail global route
(`GRT-0116`). No routed GDS, no timing, no Fmax figure exists. Evidence is under
`verification/records/soc-pnr/20261111T19280{0..3}Z-11a90b0/` (a0 baseline, a1, a3, a4),
`verification/records/soc-pnr/20261219T184429Z-0a34c5b/` (a5) and
`verification/records/soc-pnr/20261221T110812Z-cab9dbf/` (a5 again, on klt 0.10.8).
Tools: klt git `34a20645`, OpenROAD `26Q3-1510-g6cb3f2b704` for a0 to a4; klt 0.9.2 for a5; klt 0.10.8, same
OpenROAD, for the retry of a5 (§ 6). a0 is a re-run of the earlier
arrangement, not one of the four new arrangements (a1, a3, a4 are three of them; a fourth was not run, see § 3).
a5 is the one attempt of the operator ruling of 2026-12-19: origins on the router's GCell grid and a one-GCell keep-out
([record 0010](../spec/decision-records/0010-sram-macro-arrangement.md)). Its total overflow is 166 against a0's 1490,
on a later klt build and a resynthesised netlist (§ 5). Section 7 analyses the 71 positive-capacity units of the retry in
the gap between instruction banks 1 and 2, from the saved record only (operator ruling r47-o09, 2026-12-22).

## 1. Channel capacity against facing pins (done first)

Macro: 683.1 x 416.54 µm, 123 signal pins: 72 S and 35 N (met4), 10 W and 6 E (met3), plus 2 power.
The LEF has full-footprint obstructions on met1-met3 and met4 around the pins, so nothing routes over a
macro below met5. `scripts/pnr_channel_capacity.py` counts pins facing each vertical gap.

| Arrangement | Pins facing each gap (bottom to top) | Gap height (µm) | Pins / µm |
|---|---|---|---|
| a0 baseline | 144 / 70 / 144 | 78.5 each | 1.83 / 0.89 / 1.83 |
| a1 rebalanced | 144 / 70 / 144 | 94.82 / 51.30 / 94.82 | 1.52 / 1.36 / 1.52 |
| a3 all N+S facing | 107 / 107 / 107 | 78.5 each | 1.36 each |
| a4 baseline +5.44 µm | 144 / 70 / 144 | 78.5 each | 1.83 / 0.89 / 1.83 |
| a5 GCell-aligned + keep-out | 144 / 70 / 144 | 73.36 / 80.26 / 80.26 | 1.96 / 0.87 / 1.79 |

The free vertical space is 1930 - 4 x 416.54 = about 264 µm to share between three gaps. The standard
cells are 0.222 mm² (pre-route) in a 564 µm centre corridor, so cell area is not the constraint.
The global-route report of the 2026-10-31 attempts was not kept; the records above replace it.

## 2. What the router reports

`scripts/pnr_congestion_by_region.py` bins `global_route -congestion_report_file` by macro footprint.
In each archived `congestion_by_region.txt`, `tiles` counts one violation per direction and bounding box.
A GCell with both horizontal and vertical overflow counts twice. `tiles cap=0` counts entries with zero
capacity in the reported direction.

| Attempt | Total overflow (units) | Overflow inside footprints (units and % of total) | Interior violations with zero directional capacity / all interior violations |
|---|---|---|---|
| a0 baseline | 1490 | 1368 (92 %) | 1357 of 1360 |
| a1 rebalanced | 8504 | 8274 (97 %) | 7460 of 7493 |
| a3 | 4098 | 3755 (92 %) | 3598 of 3605 |
| a4 (+5.44 µm) | 5119 | 4982 (97 %) | 4709 of 4738 |
| a5 GCell-aligned + keep-out | 166 | 91 (55 %) | 81 of 84 |
| a5 on klt 0.10.8 (retry, § 6) | 166 | 91 (55 %) | 81 of 84 |

The last two rows are the same report: the klt 0.10.8 retry reproduces a5's `global_route -congestion_report_file`
byte for byte (§ 6).

For a0 to a4, 92–97 % of the overflow lies inside macro footprints. Nearly all interior violations have
zero capacity in the reported direction. The gaps between macros carry the rest of the overflow. A 5.44 µm
shift alone moves the total from 1490 to 5119 with identical channel demand, so the total tracks where the
macro pin tiles land against the router's g-cell grid (6.9 µm tiles in these reports), not channel width.
Channel width is not the limiting factor at this die size. This is the evidence for klayout-tools#5313
(an edge keep-out and a per-region overflow report). Section 4 traces individual nets across interior tiles.

## 3. Not established

- The mechanism inside OpenROAD's capacity model for pin tiles inside an obstructed macro. Read from the
  reports only; the OpenROAD source was not read. Section 4 says what the tiles are, not why the router
  keeps them.
- Whether an arrangement with every macro edge on the g-cell grid routes. a5 (§ 5) puts all eight origins and
  both vertical edges of every macro on the grid; the top edges cannot be, the height being 60.368 GCells. It
  does not route, on klt 0.9.2 or on klt 0.10.8 (§ 6).
- Whether a global router that refuses capacity-0 GCells can route this arrangement. klt 0.10.8 keeps
  FastRoute's routes unchanged and retries with CUGR; on this layout CUGR did not converge either (§ 6). One
  retry on one arrangement does not say whether any router can.
- A fourth arrangement was not run in the 2026-11-11 pass: after a4 the data show arrangement changes move the total by an
  alignment effect, not a capacity trend, so another guess would not follow from the analysis.
  The operator bound is "at most four".
- Which of the four things that changed between a0 and a5 carries the 1490 to 166 difference (§ 5).

## 4. What the inside-footprint overflow is (2026-12-19)

Record `20261219T182348Z-cdb4bbd`: scratch `global_route` sessions on the place-stage database of the a0
arrangement, klt 0.9.2, the current netlist, no CTS. Not a place-and-route attempt.

- **Grid.** `GRT-0023 Grid origin: (0, 0)`; the GCell is 6.9 µm. The macro is exactly 99 GCells wide.
- **Iteration budget.** Total overflow 23 254 after 1 iteration, 1 188 after 50. With 300 allowed the router
  stopped at 70 with 1 072.
- **Net counts.** After 50 iterations, 1 076 of 1 188 overflow units lie inside two instruction SRAM
  footprints. The report names 19 nets in bank 1 and 22 in bank 2. Their overlap is one net,
  `u_fabric/g_isram_1rw1r.u_isram/net1989`, giving 40 distinct nets across 41 net–footprint pairs.
  Three pairs occur in a single violation each.
- **Observed paths.** In bank 2, `rst_n` follows an L-shaped run of 22 vertical GCells from the south
  edge and 22 horizontal GCells toward the east edge. `u_fabric/g_isram_1rw1r.u_isram/net2821` spans
  the height of the bank in 60 consecutive vertical GCells.
- **Placement blockage.** One more `create_blockage` in open corridor changes neither the blockage count nor
  any routing resource. `macros[].keepout` widens only a placement blockage.

The long runs show that some nets cross zero-capacity GCells in a macro interior. For the L-shaped run,
a detour around the corner would be about as long as the observed path. The report gives no routing cost
for that alternative.
With a 300-iteration budget, the a0 diagnostic still has 956 units of inside-footprint overflow.
The placement blockage test above also leaves routing capacity unchanged.

## 5. Attempt a5 (2026-12-19)

Record `20261219T184429Z-0a34c5b`, route stage, klt 0.9.2: origins on GCell lines (x 20.7 and 1255.8 µm; y
20.7, 510.6, 1007.4, 1504.2 µm), `keepout` 6.9 µm, halo and PDN unchanged, die unchanged. Global route
still fails: **166** total (met1 26, met2 23, met3 57, met4 27, met5 33).

- Inside instruction SRAM banks 1 and 2, 84 directional violations account for 91 overflow units across
  71 distinct GCells. Thirteen GCells overflow in both directions. The 81 entries with zero capacity in
  the reported direction account for 85 units, and the three with positive capacity account for six.
- All 75 outside-footprint units lie between instruction SRAM banks 1 and 2, the second gap from the
  bottom (y = 927.14–1007.40 µm, 80.26 µm wide, 70 facing pins). Entries with positive capacity in the reported direction account for
  64 horizontal and seven vertical units. Entries with zero vertical capacity account for the other four.
  The first gap (banks 0 and 1, y = 437.24–510.60 µm, 73.36 µm wide, 144 facing pins) has zero overflow.
- A 300-iteration budget on the same CTS database stopped at 61 iterations with 172.
- The floorplan log has 79 `PDN-0110` warnings; the a0 arrangement on the same klt and netlist has 26.

**Not like for like.** a0's 1490 is on klt git `34a20645` and netlist `0e03ac74…`; a5 is on klt 0.9.2 and
netlist `527458fb…` (resynthesised in #205). The only same-netlist number for a0 is the place-stage 1 188 of
§ 4, which has no CTS. The difference is consistent with the arrangement helping, and the operator's bound of
one attempt does not separate arrangement, keep-out, klt build and netlist.

## 6. Retry of a5 on klt 0.10.8 (2026-12-21)

Record `20261221T110812Z-cab9dbf`: the one retry the operator ruling of 2026-12-19 (`r44-q02`) allowed after
2AMLogic/klayout-tools#10002, which was to make capacity-0 GCells impassable and name the nets that cross them.
Request, arrangement, die, netlist (`527458fb…`), macro digests and OpenROAD build are all those of a5; only klt
(0.9.2 → 0.10.8) and the host differ. This is the first like-for-like comparison in this file.

- **FastRoute is unchanged.** The primary `global_route` ends at **166** (met1 26, met2 23, met3 57, met4 27,
  met5 33) and writes a congestion report byte-identical to a5's. The 91 inside-footprint units, the 85 on
  zero-capacity tiles and the 75 outside are a5's numbers exactly.
- **The diagnostic now names the nets.** klt 0.10.8 fails the pass with `route_blocked_gcell_overflow`: 85
  blocked GCell edges carrying 89 overflow units on 14 nets, on edges it reports as having zero capacity on
  every signal routing layer. Counting each zero-capacity directional marker in
  `global_route_congestion.rpt` once and assigning it by GCell centre gives 56 distinct edges / 60 overflow
  units inside instruction SRAM bank 2, 25 / 25 inside bank 1 and 4 / 4 in bank 1's keep-out band.
  The seven bank 2 nets account for 60 net-edge incidences and 68 summed per-net overflow units because
  four edges are shared by two nets. The per-net edge counts are
  `u_core/u_cve2_core/if_stage_i/fetch_addr_n[18]` 17, `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_110_`
  16, `core_sleep_o` 9, `u_fabric/g_isram_1rw1r.u_isram/net2756` 7, `rst_n` 6, `delaynet_27_clk_i` 4 and
  `u_fabric/g_isram_1rw1r.u_isram/net2724` 1. Bank 1 has three interior nets
  (`clknet_0_clk_i_regs` 13, `net192` 7, `u_core/u_cve2_core/if_stage_i/fetch_addr_n[22]` 5) and four
  keep-out-band nets with one edge each (`u_fabric/g_isram_1rw1r.u_isram/bank_dout1[1][13]`, `[15]`, `[17]`
  and `u_fabric/g_isram_1rw1r.u_isram/net2759`). No data SRAM bank is named. This confirms § 4's
  reading of the inside-footprint overflow with the tool's own attribution.
- **The retry does not converge.** klt then runs CUGR (`global_route -use_cugr`, 50 iterations) from the CTS
  checkpoint and accepts it only at zero overflow. CUGR finishes with congestion remaining (1719.10 on its own
  fractional scale, not comparable to FastRoute's 166), bottleneck on met1 one GCell inside bank 2's south
  edge. The detour log records 1 000 intermediate `EST-0026 Missing route to pin` warnings, followed by
  the message-limit notice before stages 4 and 5. The final unrouted-pin count is unknown. klt rejects the
  detour for nonzero fractional overflow (`KLT_REJECTED_GCELL_DETOUR`); no detailed route runs.
- **PDN unchanged**: the same 79 `PDN-0110` lines as a5, byte for byte.

What this settles: the 166 and the blocked interior edges are not a klt 0.9.2 artefact. The same FastRoute
result appears on 0.10.8, and the nets that cross blocked edges are now named by the tool. A second global
router, CUGR, whose result klt accepts only if it reports zero overflow and crosses no blocked edge, does not
converge within its budget on this layout either. What it leaves open: whether CUGR would converge with
another budget, whether any router routes this arrangement, and whether any arrangement at this die routes.
Those are for the operator; the ruling closed the arrangement search and allowed one retry.

## 7. The gap between instruction banks 1 and 2: saved-record analysis (2026-12-22)

Operator ruling r47-o09 authorizes analysis of saved inputs only. Nothing was placed or routed for this section. Inputs:
record `20261221T110812Z-cab9dbf` (`global_route_congestion.rpt` sha256 `6de335e2…`, `pnr_request.json` sha256
`e2c4d740…`, equal to `flow/soc/pnr_request.json`; netlist `527458fb…`), the macro LEF (sha256 `e35072ac…` in
`reuse.lock.json`), klt 0.10.8, OpenROAD `26Q3-1510-g6cb3f2b704`. Every table below is printed by

    python3 -I scripts/pnr_gap_overflow.py \
      verification/records/soc-pnr/20261221T110812Z-cab9dbf/pnr_request.json \
      build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef \
      verification/records/soc-pnr/20261221T110812Z-cab9dbf/global_route_congestion.rpt \
      netlist/soc_top_synth.v

### 7.1 Bounds and the 75 units inside them

- **Gap.** Between instruction SRAM bank 1 (y 510.6–927.14 µm, MY) and bank 2 (y 1007.4–1423.94 µm, R180): y 927.14–1007.40,
  80.26 µm, 11.6 GCells of 6.9 µm; the column spans x 20.7–703.8. The placement blockage (`pnr_soc_top_floorplan.tcl`)
  ends 6.9 µm outside each macro, so the strip y 934.04–1000.50 (66.46 µm, 24 rows) is placeable and runs the full core
  width: `ODB-0303` cut the rows with the eight macro blockages only. Its column portion is 683.1 × 65.28 = 44.6k µm².
- **Pins facing it.** 70: 64 `dout1` bits (both banks' port-1 read data), 4 `addr1[0:1]`, 2 `clk1`, all on met4, at
  x 49.5–560.1 µm (`dout1` at x 173.2–560.1); `channel_capacity.txt` gives the same 70 for this gap. The first and third
  gaps face 144 port-0 data, byte-mask and address pins each (`din0`, `dout0`, `addr0[0:1]`, `addr1[7:8]`, `wmask0`) and
  have no overflow (§ 5).
- **Units with a GCell centre in the gap or its keep-out bands: 75 on 49 edges**, by class:

| Direction | Where | Edges | Units | Capacity | Usage |
|---|---|---|---|---|---|
| horizontal | gap proper | 31 | 54 | 22–29 | 23–32 |
| horizontal | keep-out bands (rows y 924.6 and 1000.5) | 7 | 10 | 19–27 | 20–29 |
| vertical | bank 1's top boundary (row y 924.6) | 7 | 7 | 1–3 | 2–4 |
| vertical | same row, zero capacity | 4 | 4 | 0 | 1 |

- **Reconciled with the 166.** 91 inside footprints (85 on zero-capacity tiles, 6 on positive) + 75 here (71 on
  positive-capacity edges: 64 horizontal, 7 vertical; 4 on zero-capacity markers). The four markers are bank 1's
  keep-out-band share of klt's 85 blocked edges: `bank_dout1[1][17]`, `[15]`, `[13]` and `net2759`, one each at
  x 303.6, 386.4, 400.2 and 538.2 µm. klt's `overflow_by_region` "elsewhere 54" is the gap-proper row and its
  "keep-out band 21" is 10 horizontal + 11 vertical units.

### 7.2 The limiting positive-capacity edges

Worst positive-capacity edges of the gap region; the first nine are also the first nine entries of
`overflow_regions.json`:

| col | row | x (µm) | y (µm) | capacity | usage | overflow |
|---|---|---|---|---|---|---|
| 97 | 136 | 669.3 | 938.4 | 25 | 29 | 4 |
| 97 | 138 | 669.3 | 952.2 | 28 | 32 | 4 |
| 99 | 142 | 683.1 | 979.8 | 28 | 32 | 4 |
| 99 | 135 | 683.1 | 931.5 | 26 | 29 | 3 |
| 99 | 137 | 683.1 | 945.3 | 25 | 28 | 3 |
| 99 | 139 | 683.1 | 959.1 | 26 | 29 | 3 |
| 97 | 143 | 669.3 | 986.7 | 24 | 27 | 3 |
| 99 | 144 | 683.1 | 993.6 | 28 | 31 | 3 |
| 97 | 145 | 669.3 | 1000.5 | 26 | 29 | 3 (bank 2's keep-out band) |
| 99 | 134 | 683.1 | 924.6 | 19 | 21 | 2 (bank 1's keep-out band) |

- **Where.** All 38 horizontal edges lie at x 614.1–703.8 (cols 89–101), the east quarter of the column. By column
  (gap proper): cols 89–95 eight edges / eight units, col 97 five / 15, col 99 five / 16, col 100 seven / 8,
  col 101 four / 5. No edge west of x 614.1 and none east of x 703.8 is violated. By row, rows 135–145 carry 1–10 units
  each (row 138, y 952.2: 10); no single row is the bottleneck.
- **Capacity.** 22–29 tracks per horizontal edge against about 32 from the logged `GRT-0088` pitches (met1 20.3 +
  met3 10.1 + met5 2.0 per 6.9 µm). The record does not say which layers carry the 3–10 missing tracks, nor which layer
  carries the overflow: the directional report prints `Layer -`, and the design-wide table (met1 26 / met2 23 / met3 57 /
  met4 27 / met5 33, per-layer maxima H 4 / – / 4 / – / 2) is consistent with the worst gap edges being met1, met3 or a mix.
- **Vertical.** The seven positive vertical edges sit on bank 1's top boundary. Five (capacity 1) carry a
  `bank_dout1[1][*]` pin net with one wrapper resizer net; col 66 (capacity 1) carries `gpio_rdata[2]` with `net2791`;
  col 101 (capacity 3) carries `instr_rdata[23]`, `clknet_leaf_10_clk_i_regs`, `net2821` and `u_fabric/_01_`. Five of
  the seven are pin access competing with one crossing net.

### 7.3 What carries the demand

The 45 positive-capacity edges name 384 distinct nets in 1 063 net-edge incidences:

| Kind | Nets | Incidences | Where |
|---|---|---|---|
| resizer-created (`net<N>`, not in the netlist) | 178 | 563 | 127 in the instruction SRAM wrapper's scope, 38 in `u_fabric`, 8 top, 5 core / crossbar |
| synthesized | 193 | 459 | below |
| CTS (`clknet_*`) | 10 | 34 | |
| hold repair (`delaynet_*`) | 3 | 7 | |

Synthesized nets by driver region → load region (`netlist/soc_top_synth.v`, output pin = driver): 63 instruction SRAM
wrapper → crossbar; 51 core → core; 24 ROM → ROM; 13 fabric → fabric; 9 core → core + crossbar; 8 crossbar → crossbar;
6 instruction SRAM macro → wrapper; 5 crossbar → ROM; 4 crossbar → core; 4 ROM → crossbar; 6 other.

- The 63 wrapper → crossbar nets are every bit of both read-data buses, 31 `isd_rdata` and 32 `isi_rdata` (202
  incidences). The rest: 33 prefetch-buffer internals, 17 `fetch_addr_n`, 24 ROM internals, 8 crossbar internals,
  8 `instr_addr`, 8 `gpio_rdata`, 6 `bank_dout1[1][*]`, 4 `rom_addr`, 4 `rom_rdata`, 3 `instr_rdata`, 15 singletons.
- Over the listed edges, 80 nets run from col 93 or further west to col 100–101, 124 from col 97–99 to col 100 or 101,
  35 span 93–99, 79 sit on one column. The lists cover violated edges only, so spans are lower bounds.
- The three overflow-4 edges each carry 10–16 resizer nets, 14–17 synthesized nets (4–13 read-data bits) and 1–2 CTS nets.

### 7.4 Established, and not established

Established from the record:

1. The demand is not pin access. Every facing pin is at x ≤ 560.1; every violated horizontal edge is at x ≥ 614.1;
   only six `bank_dout1[1][*]` nets reach the listed edges, one edge each.
2. It is east-west traffic across the east quarter of the gap: a plateau of 23–32 nets per violated horizontal edge
   over x 614–704, which falls to capacity or below east of x 703.8. Traffic that only passed through toward the corridor
   would keep rising to x 703.8; instead nets end or turn within cols 97–101.
3. What runs there is the instruction side: both read-data buses, the fetch address path, ROM, crossbar and IF-stage
   internals, and 178 resizer nets, 127 of them on the wrapper's own nets. The resizer created those after global
   placement (`repair_design`, `repair_timing` in the place stage).
4. The gap is the column's and the die's vertical centre (975 µm) and the only gap level with the corridor's middle.
   The other two gaps have twice the facing pins and no overflow.
5. The strip is placeable, and the request's `placement_density` 0.45 is 2.8× the design's average fill: synthesized
   cells are 222 026 µm² (IFP-0103 less the eight macros) over 1 107 380 placeable sites of 1.2512 µm² (ODB-0303),
   16.0 %, or 17.7 % with the 18 659 tapcells. The instruction-side clusters (IF stage 16 470, wrapper 1 826, ROM 1 690,
   crossbar 1 948 µm²: 21.9k µm²) could fill the strip's 44.6k µm² column portion to 49 % at most, so the netlist
   does not rule the target binding there, nor slack.

Not established:

1. The bin fill of the strip at the baseline placement. The record keeps no placement DEF or density report
   (`realized_placement.txt` quotes the eight macro lines of `soc_top.place.def`; nothing else). Whether 0.45 binds in
   the strip, and so whether any lower target would move cells out of it, is unknown.
2. The layer of the gap's overflow (7.2).
3. Which synthesized nets the 178 resizer nets buffer.
4. Where cells sit. Region attribution in 7.3 is by net scope, not by position.

### 7.5 Recommendation: defer the `placement_density` setting

A `placement_density` target acts only on bins whose fill exceeds it. Set above the strip's fill, a new value changes
nothing in the gap and the run is spent without testing the hypothesis; set below the fill the placer needs in the
corridor, it spreads the core instead. The record gives neither fill. The two anchors it gives are the baseline, 0.45,
and the design average, 0.16–0.18; a justified value has to lie between them and below the strip's measured fill, and
no such measurement exists. So no value is proposed.

A density change could also only reach the 64 horizontal units. The 7 vertical units and 4 zero-capacity markers on
bank 1's boundary are pin access, and the 85 units on zero-capacity tiles inside footprints stay for klt's CUGR detour
either way.

**Evidence gap.** Per-bin fill, and the instance count by module, of the strip x 20.7–703.8, y 934.04–1000.5 at the
baseline placement, beside the corridor's fill. The place-stage DEF that klt writes (`build/pnr/soc_top.place.def`)
carries it and was not committed. Producing it needs a place-stage run of the unchanged request, which is a P&R
invocation and needs a ruling. Once measured: a strip fill clearly above the corridor's justifies a target between the
two; a strip fill within a few points of the corridor's means no target acts on the strip selectively, and density is
not the lever. Keeping cells out of the strip with a placement blockage would be a different request change, outside
this ruling.

This section changes no request, flow or arrangement. Routed outputs and item 2 remain open.
