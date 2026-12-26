# soc_top global-route congestion: analysis (issue #37)

State: **not routed.** Six runs at the 3.8 mm² die
([record 0004](../spec/decision-records/0004-sram-macro-organization.md), unchanged) fail global route
(`GRT-0116`). The seventh, the one run at `placement_density` 0.35 of § 9, passes global route with zero
overflow; launched again for twelve hours (§ 10), its detailed route had not converged when the time ran out.
No routed GDS, no timing, no Fmax figure exists. Evidence is under
`verification/records/soc-pnr/20261111T19280{0..3}Z-11a90b0/` (a0 baseline, a1, a3, a4),
`verification/records/soc-pnr/20261219T184429Z-0a34c5b/` (a5) and
`verification/records/soc-pnr/20261221T110812Z-cab9dbf/` (a5 again, on klt 0.10.8).
Tools: klt git `34a20645`, OpenROAD `26Q3-1510-g6cb3f2b704` for a0 to a4; klt 0.9.2 for a5; klt 0.10.8, same
OpenROAD, for the retry of a5 (§ 6) and for the run at 0.35 (§ 9). a0 is a re-run of the earlier
arrangement, not one of the four new arrangements (a1, a3, a4 are three of them; a fourth was not run, see § 3).
a5 is the one attempt of the operator ruling of 2026-12-19: origins on the router's GCell grid and a one-GCell keep-out
([record 0010](../spec/decision-records/0010-sram-macro-arrangement.md)). Its total overflow is 166 against a0's 1490,
on a later klt build and a resynthesised netlist (§ 5). Section 7 analyses the 71 positive-capacity units of the retry in
the gap between instruction banks 1 and 2, from the saved record only (operator ruling r47-o09, 2026-12-22).
Section 8 measures the fill of that gap's placeable strip and of the corridor beside it, from one place-stage run of
the unchanged request (operator ruling r49-q60, 2026-12-24; record `verification/records/soc-pnr/20261224T020712Z-f2521e7/`).
Section 9 is the one full run at `placement_density` 0.35 (operator ruling r49-w04, 2026-12-24; record
`verification/records/soc-pnr/20261224T092656Z-5d62f67/`). Section 10 is that run's launch for twelve hours
(record `verification/records/soc-pnr/20261225T130436Z-0b0c472/`).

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
| a5 at `placement_density` 0.35 (§ 9) | 0 | 0 | 0 of 0 |

The two a5 rows are the same report: the klt 0.10.8 retry reproduces a5's `global_route -congestion_report_file`
byte for byte (§ 6). The last row wrote no report, having no violation to list; its twelve-hour launch (§ 10)
has the same route.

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
  retry on one arrangement does not say whether any router can. At `placement_density` 0.35 FastRoute itself
  converges without crossing a blocked edge (§ 9), on another placement of the same arrangement.
- A fourth arrangement was not run in the 2026-11-11 pass: after a4 the data show arrangement changes move the total by an
  alignment effect, not a capacity trend, so another guess would not follow from the analysis.
  The operator bound is "at most four".
- Which of the four things that changed between a0 and a5 carries the 1490 to 166 difference (§ 5).
- Whether the detailed route of the 0.35 placement converges, and in what time. After twelve hours it had removed
  99.2 % of its first count and was still falling, with 264 violations left (§ 10).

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
`reuse.lock.json`), klt 0.10.8, OpenROAD `26Q3-1510-g6cb3f2b704`. To reproduce the edge, pin and net summaries, run

    python3 -I scripts/pnr_gap_overflow.py \
      verification/records/soc-pnr/20261221T110812Z-cab9dbf/pnr_request.json \
      build/sram_macro/sky130_sram_2kbyte_1rw1r_32x512_8.lef \
      verification/records/soc-pnr/20261221T110812Z-cab9dbf/global_route_congestion.rpt \
      netlist/soc_top_synth.v

### 7.1 Bounds and the 75 units inside them

- **Gap.** Between instruction SRAM bank 1 (y 510.6–927.14 µm, MY) and bank 2 (y 1007.4–1423.94 µm, R180): y 927.14–1007.40,
  80.26 µm, 11.6 GCells of 6.9 µm; the column spans x 20.7–703.8. The placement blockage (`pnr_soc_top_floorplan.tcl`)
  ends 6.9 µm outside each macro. The strip y 934.04–1000.50 is 66.46 µm high and runs across the core.
  In `floorplan.log`, the 709 rows between y 10.88 and 1939.36 give a 2.72 µm pitch. Only 23 whole rows fit
  in the strip, spanning y 935.68–998.24. Within the macro column their area before horizontal site rounding
  is 683.1 × 62.56 = 42 735 µm².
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

The table gives the ten worst horizontal edges, ordered by overflow and then by lower-left y and x.
The first nine are also the first nine entries of `overflow_regions.json`.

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

- **Where.** All 38 horizontal violations lie within x 614.1–703.8 (cols 89–101) in this gap. Of the
  31 gap-proper edges, cols 89–95 account for 8 edges / 8 units, col 97 for 5 / 15, col 98 for 2 / 2,
  col 99 for 5 / 16, col 100 for 7 / 8 and col 101 for 4 / 5. Including the keep-out bands, rows 134–145
  each carry 1–10 horizontal units. Row 138 (y 952.2) has the most, with 10 of the 64 units.
- **Capacity.** Across all 38 horizontal edges capacity is 19–29 and usage is 20–32. Within the gap proper
  the ranges are 22–29 and 23–32, respectively. The nominal horizontal pitches in `global_route.log`
  (`GRT-0088`) give about 32 tracks per 6.9 µm across met1, met3 and met5. The report prints `Layer -`.
  Its design-wide layer totals in the log (met1 26, met2 23, met3 57, met4 27, met5 33) cannot assign
  the gap overflow to individual layers.
- **Vertical.** All seven positive-capacity violations are on row 134 (y 924.6) at bank 1's top boundary.
  Each has overflow 1. At cols 64, 68, 70 and 74, one bank output and one wrapper resizer net use an edge
  of capacity 1. At col 48 the two users of its single track are bank outputs `bank_dout1[1][16]` and
  `[18]`. At col 66 they are `gpio_rdata[2]` and `net2791`. Col 101 has capacity 3 and four users,
  `instr_rdata[23]`, `clknet_leaf_10_clk_i_regs`, `net2821` and `u_fabric/_01_`.

### 7.3 What carries the demand

The 45 positive-capacity edges name 384 distinct nets in 1 063 net-edge incidences:

| Kind | Nets | Incidences | Where |
|---|---|---|---|
| resizer-created (`net<N>`, not in the netlist) | 178 | 563 | 127 in the instruction SRAM wrapper's scope, 38 in `u_fabric`, 8 top, 5 core / crossbar |
| synthesized | 193 | 459 | below |
| CTS (`clknet_*`) | 10 | 34 | |
| hold repair (`delaynet_*`) | 3 | 7 | |

The synthesized netlist identifies the driver and load regions for all 193 synthesized nets on these edges.
Each net counts once, with all regions containing a load listed together.

| Driver region | Load regions | Nets |
|---|---|---:|
| instruction SRAM wrapper | crossbar | 63 |
| core | core | 52 |
| ROM | ROM | 24 |
| fabric other | fabric other | 13 |
| crossbar | crossbar | 8 |
| core | core, crossbar, instruction SRAM macro | 6 |
| instruction SRAM macro | instruction SRAM wrapper | 6 |
| crossbar | ROM | 5 |
| crossbar | core | 4 |
| ROM | crossbar | 4 |
| core | core, crossbar | 2 |
| top | core, crossbar, fabric other, top | 1 |
| crossbar | core, crossbar | 1 |
| fabric other | core | 1 |
| instruction SRAM wrapper | instruction SRAM wrapper | 1 |
| core | core, crossbar, instruction SRAM wrapper | 1 |
| fabric other | instruction SRAM wrapper | 1 |

- The report names 63 of the 64 bits on the two 32-bit wrapper-to-crossbar read-data buses, in 202
  net-edge incidences. All 32 bits of `isi_rdata` appear. Only `isd_rdata[12]` is absent. The other
  130 synthesized nets include 33 prefetch-buffer internals, 17 `fetch_addr_n` bits, 24 ROM internals,
  8 crossbar internals, 8 `instr_addr`, 8 `gpio_rdata`, 6 `bank_dout1[1][*]`, 4 `rom_addr`,
  4 `rom_rdata`, 3 `instr_rdata` and 15 other nets.
- Counting the first and last **reported** horizontal column per net, 80 nets have a first column ≤ 93
  and a last column of 100 or 101. For 111 nets the first is 97–99 and the last is 100 or 101.
  Another 35 have first/last columns 93/99, and 79 appear in a single column.
- The overflow-4 edges at (97, 136), (97, 138) and (99, 142) list 14, 7 and 4 read-data bits,
  respectively. Each also lists 10–16 resizer nets and 1–2 CTS nets.

### 7.4 What the saved record establishes

The largest contribution is horizontal traffic at the east of the gap. All 64 horizontal units lie east
of the facing macro pins (rightmost pin x 560.1, westernmost violated horizontal edge x 614.1).
Read-data, fetch, ROM, crossbar and resizer nets share the reported resources. The six bank-output
nets on positive-capacity edges appear on five vertical edges at the bank boundary. The other two gaps
have 144 facing pins each and zero overflow.

The congestion report lists only violated edges. On row 144, for example, the edges at cols 97 and 99
share 21 named nets, while col 98 has no reported horizontal violation. The first and last listed
columns therefore give a lower bound on each net's horizontal extent. Its endpoints, turns and route
through edges operating within capacity are unknown. Hierarchy identifies driver and load functions,
but their physical locations and the parent signals of the 178 resizer nets are absent from the record.

The request specifies `placement_density` 0.45. The floorplan log gives 222 019 µm² of synthesized cells
(`IFP-0103` less the eight macros) over 1 107 380 placeable sites of 1.2512 µm² (`ODB-0303`).
This gives a design-wide fill of 16.0%, or 17.7% including the 18 659 tapcells. For scale, the IF stage,
instruction SRAM wrapper, ROM and crossbar contain 16 470, 1 826, 1 690 and 1 948 µm² of synthesized
standard cells respectively (netlist instances priced from the pinned HD Liberty), about 21.9k µm² in total. If all those cells occupied
the column's 42.7k µm² of whole rows, they alone would occupy about 51% of that area. Their actual
distribution among bins is unknown.

### 7.5 Recommendation: defer the `placement_density` setting

Defer a new density target until the baseline placement shows how full the strip is compared with the
central corridor. The design-wide average cannot establish whether the instruction-side cells cluster
in the strip. The 64 horizontal units identify the largest observed contribution in this gap. The saved
route cannot predict which cells a different placement target would move, or how horizontal, vertical
and blocked-edge overflow would change.

**Measurement needed.** Use the baseline place-stage DEF (`build/pnr/soc_top.place.def`) to measure
occupied cell area relative to available placement area per bin in the strip (x 20.7–703.8,
y 934.04–1000.50) and in the corridor. Count the instances by module in the same bins. The saved
`realized_placement.txt` contains only the eight macro placements. Recovering the baseline standard-cell
coordinates through a new place-stage run requires an operator ruling.

Higher fill in the strip than in the corridor would support testing a lower target. A similar fill
would give little evidence for selective relief there. Only a subsequent authorized run could measure
the change in overflow against this 166-unit baseline. Routed outputs and item 2 remain open.

## 8. Place-stage density: the strip against the corridor (2026-12-24)

Operator ruling r49-q60 authorizes one place-stage run of the unchanged request, to measure local density, and
nothing else. Record `20261224T020712Z-f2521e7`: `flow/soc/pnr_request.json` with `target_stage: "place"`, klt
0.10.8, the netlist, macro views and die of § 6. The floorplan stage is byte for byte the baseline's, and the
place stage reports the `placement_routability` (742.9574, 45 752 tiles, 1.1025) that the baseline kept in its CTS
commit file. The baseline kept no place DEF, so the DEF itself is not compared. The measurement comes from
`scripts/pnr_place_density.py` on that DEF; the DEF is not committed and its sha256 is in the record.

### 8.1 Definitions

- **Bin.** 6.9 µm, the router's GCell, on a grid with origin (0, 0), clipped to the region. Bins map one to one
  onto the columns and rows of § 7.2.
- **Bounds.** Strip x 20.7–703.8, y 934.04–1000.50 µm, as § 7.5 names it. Corridor x 703.8–1255.8 µm between the
  two macro columns, y 10–1940 µm. Two derived regions are reported as well: the corridor over the strip's y
  range, and the whole die.
- **Available placement area.** Each DEF row's x span minus the x span of every placement blockage that overlaps
  the row in y. klt writes the eight blockages for `macros[].keepout`; a row that one clips is unusable over its
  whole x span. OpenROAD has already cut the rows around the macros. LEF obstructions, PDN straps and the PDN
  halo do not enter.
- **Occupied area.** Each standard cell's rectangle (DEF placement point, LEF size), clipped to the bin:
  synthesized (an instance of the netlist), inserted (not in the netlist; all 1 468 carry `+ SOURCE TIMING`) and
  tapcells. An instance is counted in the bin holding its placement point. No cell's module is unresolved.
- **The placer's own grid.** OpenROAD applies `placement_density` 0.45 on 256 × 256 bins of 7.54 µm (`GPL-0028`
  and `GPL-0029` of the place log). Its density is not this geometric fill and is not measured here.

### 8.2 The strip and the corridor are filled alike

| Region | Available (µm²) | Synthesized (µm²) | Inserted (µm²) | Fill s | Fill s+i | With tapcells | Cells s / i |
|---|---|---|---|---|---|---|---|
| strip | 42 735 | 7 836 | 666 | 18.3 % | 19.9 % | 21.6 % | 557 / 62 |
| corridor | 1 040 598 | 200 012 | 5 883 | 19.2 % | 19.8 % | 21.5 % | 23 756 / 718 |
| whole die | 1 313 058 | 215 215 | 11 326 | 16.4 % | 17.3 % | 18.9 % | 26 041 / 1 468 |

Per bin (s+i) the two distributions are alike as well: median 8.9 % against 7.9 %, mean 19.4 % against 19.7 %,
90th percentile 53.8 % against 54.6 %, maximum 100 % in both.

### 8.3 The fill sits at the east end of the strip and in the corridor opposite it

| Region | Available (µm²) | Cells s / i | Fill s+i | Median bin | Bins at 45 % or more |
|---|---|---|---|---|---|
| strip, cols 3–63 (x 20.7–441.6) | 26 332 | 78 / 28 | 7.6 % | 0.0 % | 15 of 610 |
| strip, cols 64–88 (x 441.6–614.1) | 10 792 | 273 / 25 | 38.7 % | 37.3 % | 90 of 250 |
| strip, cols 89–101 (x 614.1–703.8) | 5 612 | 206 / 9 | 41.5 % | 41.7 % | 61 of 130 |
| strip, cols 3–88 (x 20.7–614.1) | 37 123 | 351 / 53 | 16.6 % | 0.0 % | 105 of 860 |
| corridor over the strip's y range | 36 632 | 1 308 / 38 | 40.9 % | 40.6 % | 332 of 800 |
| corridor, x 710.7–1069.5 | 691 939 | 18 843 / 526 | 22.6 % | | |
| corridor, x 1069.5–1242 | 332 663 | 4 749 / 96 | 14.1 % | | |
| corridor, y 10–552 | 292 044 | | 5.6 % | | |
| corridor, y 552–1242 | 372 221 | | 37.7 % | | |
| corridor, y 1242–1518 | 149 407 | | 26.0 % | | |
| corridor, y 1518–1940 | 226 926 | | 4.6 % | | |

- **Strip.** Along y the strip is even (14.3 % to 23.0 % in each GCell row from 135 to 144); along x it is not.
  436 of the 860 bins west of x 614.1 hold no cell. The fill rises from 38.7 % at x 441.6–614.1 to 41.5 % in the
  89.7 µm where all 38 horizontal violations of the gap lie (§ 7.2: 54 units in the gap proper, 10 in the
  keep-out bands).
- **Corridor.** Its average equals the strip's, but the band opposite the strip is at 40.9 %. By bands of 69 µm
  the corridor runs from 5.6 % (y 10–552) through 37.7 % (y 552–1242) to 4.6 % (y 1518–1940); its west part
  (x 710.7–1069.5) is at 22.6 % and its east part at 14.1 %.
- **Which cells.** The east end of the strip holds 111 prefetch buffer cells, the 55 ROM cells that are in the
  strip, and 36 crossbar cells. The corridor opposite it holds the register file (520), the load-store unit (229),
  the crossbar (170) and the ROM (91). All 146 ROM cells and 206 of the 275 crossbar cells are in these two
  regions. 74 of the instruction SRAM wrapper's 75 cells in the strip and all 159 GPIO controller cells are
  west of x 614.1.
- **Tapcells.** 1 000 of the 18 659 tapcells lie inside the eight keep-out rectangles, in the rows next to the
  bands: `tapcell` does not honor the placement blockage. They have power pins only and are left out of every
  area.

### 8.4 What this does and does not support

**Answers § 7.5's comparison.** The strip is not fuller than the corridor: 19.9 % against 19.8 %, with alike
per-bin distributions. By § 7.5's own test that is no evidence for relieving the strip as a whole.

**Adds a gradient that the strip's average hides.** The 89.7 µm of the strip that carry the gap's horizontal
violations are at 41.5 %, about 2.4 times the die's 17.3 % and within 3.5 points of the request's 0.45 target.
The corridor opposite is at 40.9 %. On this measure a `placement_density` value of 0.45 is above both regions
and a value would have to be below about 0.41 to be under their mean fill.

**Does not say what a lower target would do.** Whether it would move those cells, where to, or with what effect
on the 166 units is not in this measurement:

- The placer acts on its own 7.54 µm bins with its own density, which is not measured.
- Inside the strip only the empty west is free; north and south are the keep-out bands and the macros. Whether
  cells would go there, or into the empty north and south of the corridor, is not shown.
- The place stage has no CTS buffers and no hold buffers, so it has fewer cells than the placement the baseline
  routed, and it shows no overflow. Only a later authorized run can measure a change against the 166-unit
  baseline.

A value, or no experiment, is the operator's decision under r49-q60. Routed outputs and item 2 remain open.

## 9. One full run at `placement_density` 0.35 (2026-12-24)

Operator ruling r49-w04 authorizes one full P&R run with `placement_density` 0.45 → 0.35 and nothing else changed.
Record `verification/records/soc-pnr/20261224T092656Z-5d62f67/`: the committed request with that one line changed
(sha256 `dd86b8d2…` against `e2c4d740…`), through `scripts/pnr-soc.sh`, on klt 0.10.8 with the netlist, macro
views, die, arrangement of record 0010 and OpenROAD build of § 6. 0.35 is a chosen test value below the 41 % local
fill of § 8.3, not a measured optimum. The floorplan stage script and log, the route stage script and the realized
placement are the baseline's; the place stage script differs in one word.

### 9.1 Global route passes

| | baseline, 0.45 (§ 6) | this run, 0.35 |
|---|---|---|
| Primary global route | `GRT-0116`, **166** | converged, **0** |
| Overflow met1 / met2 / met3 / met4 / met5 | 26 / 23 / 57 / 27 / 33 | 0 / 0 / 0 / 0 / 0 |
| Max H / max V overflow | 10 / 2 | 0 / 0 |
| Extra iterations run | 50 of 50 | 11 of 50 |
| Blocked-GCell marker, CUGR detour | printed, rejected | none, not launched |
| Blocked edges / units / nets (klt diagnostic) | 85 / 89 / 14 | 0 / 0 / 0 |
| Usage, all layers | 16.43 % | 17.07 % |
| Wirelength, vias | 2 147 079 µm, 194 525 | 2 203 584 µm, 181 820 |

- **The gap between instruction banks 1 and 2.** The baseline has 75 units there (§ 7.1: 71 on positive-capacity
  edges, 64 horizontal and 7 vertical; 4 on zero-capacity markers), all 38 horizontal violations within x 614.1–703.8.
  This run has no violated edge on the die, so none in the gap. OpenROAD wrote no congestion report.
- **Inside the footprints.** The baseline has 91 units inside the instruction SRAM banks, 85 on zero-capacity tiles
  (§ 5, § 6). This run has none. Routing resources are unchanged within nine tracks on met1 (1 477 510 → 1 477 519),
  and § 4 showed that a placement blockage moves no routing resource. The nets that crossed the macro interiors at
  0.45 do not do so at 0.35: the interior overflow followed the router's choice of paths, which the placement
  changed, and was not fixed by the macro interiors alone.
- **Both launches.** The run was launched twice with the same request after a session timeout ended the first
  launch's `klt` process during detailed routing. The two global routes are the same route (11 iterations, 181 820
  vias, 2 203 584 µm, 21 811 nets, zero overflow), and the two place and CTS DEF files are byte-identical.

### 9.2 What moved

Fill of synthesized + inserted cells against available placement area, measured with `scripts/pnr_place_density.py`
on this run's place DEF with the definitions of § 8.1; the 0.45 column is record `20261224T020712Z-f2521e7`.

| Region | Fill at 0.45 | Fill at 0.35 | Cells s / i at 0.45 | Cells s / i at 0.35 |
|---|---|---|---|---|
| strip, cols 89–101 (x 614.1–703.8) | 41.5 % | 31.0 % | 206 / 9 | 132 / 8 |
| corridor over the strip's y range | 40.9 % | 32.8 % | 1 308 / 38 | 1 101 / 36 |
| strip, cols 64–88 (x 441.6–614.1) | 38.7 % | 26.5 % | 273 / 25 | 172 / 15 |
| strip | 19.9 % | 15.4 % | 557 / 62 | 380 / 55 |
| corridor | 19.8 % | 19.9 % | 23 756 / 718 | 23 832 / 794 |
| whole die | 17.3 % | 17.3 % | 26 041 / 1 468 | 26 041 / 1 529 |

The two regions § 8.3 put at about 41 % lost 18 % of their cells; the west 421 µm of the strip kept its 7.6 % and
the die its 17.3 %. The east end of the strip kept 107 of 111 prefetch-buffer cells but only 9 of 55 ROM cells and
12 of 36 crossbar cells. The placer's own routability estimate did not predict the outcome: the place commit's
`total_routing_overflow` is 847.16 against 742.96 at 0.45, while the global route went from 166 to 0. The spread
cost wirelength: +7.7 % at the place stage and +2.6 % after global route.

### 9.3 Detailed routing

Detailed routing started in the same OpenROAD invocation and had not finished when the record was
closed (2026-12-24T10:41:23Z). The initial detailed route reports 34 590 violations (25 420 of them shorts, 18 355 on met1) in 18:30; the optimization iterations then report 1st 22 219, then 2nd 19 489, at 16:29, 14:31 per iteration on this host. At the close its 3rd optimization iteration was in progress (10 618 violations at 80 %). No routed DEF, klt response or `power.pdn` exists for the run, and whether the detailed route converges on this placement is open.

### 9.4 What this does and does not support

**Supports.** The 166 is a property of the 0.45 placement, not of the arrangement alone: with the die, macros,
keep-out, PDN, netlist and tools unchanged, one placement target takes the primary global route from 166 units and
85 blocked edges to zero. The cells left the two regions § 8.3 named, which is the local effect § 8.4 asked a later
run to test.

**Does not support.** That `soc_top` is routed: detailed routing had not converged when the record was closed, and
no klt response, routed DEF, GDS or SPEF exists. That 0.35 is the right value or the only one: one value was run.
Which nets changed course, and why the inside-footprint overflow vanished, is not traced. Any timing statement:
the stage logs' figures are estimates with estimated parasitics. Item 2 and the downstream issues remain open, and
another value or a further attempt needs a new ruling.

## 10. The same run for twelve hours (2026-12-25)

Record `verification/records/soc-pnr/20261225T130436Z-0b0c472/`: the request of § 9 (`dd86b8d2…`) launched again
under the operator ruling of 2026-12-24 on #37 (one more run of the same request, detached, with two threads and a
12-hour limit; its evidence committed whether or not it converges), as a user service on `loom-crew-5` with
nothing else changed, so that the detailed route § 9.3 left running could run unattended. It repeats § 9 as far as
§ 9 goes, then continues to iteration 35.

### 10.1 The same placement and the same global route

The place and CTS DEF files, the three ODB files and the three metrics files are byte-identical to those of record
`20261224T092656Z-5d62f67`; the floorplan, place and CTS logs, the global-route section of the route log and its
detailed-route iterations 0 to 2 match after normalising paths, the thread count, runtimes and memory figures. So
this is the third launch of one run and not a second data point: § 9.1 is its global route and § 9.2 its
placement. Against the 166-unit baseline the comparison is that of § 9.1: zero overflow on every layer, no
blocked edge, no CUGR detour, none of the baseline's 75 units in the gap between instruction banks 1 and 2 and
none of its 91 inside the footprints.

### 10.2 The detailed route after twelve hours

`scripts/pnr_detailed_route_trace.py` on the route-stage log gives the record's `detailed_route_iterations.csv`;
the times are OpenROAD's own, per iteration.

| | |
|---|---|
| Optimization iterations | 36 started, 35 completed (0 to 34); 35 in progress at its 50 % line |
| Violations after iteration 0 / 34 | 34 590 / 264 |
| Elapsed per iteration, mean | 13 min 20 s over 0–16; 23 min 16 s over 17–34 |
| Iterations 28–34 | 399 → 264 (135 fewer in 2 h 12 min 13 s) |
| Iterations 29–34 | 280 → 264 (16 fewer in 1 h 30 min 24 s) |
| After 34, by layer | met1 134, met2 121, met4 5, met3 3, mcon 1 |

| Iteration | 0 | 3 | 7 | 10 | 14 | 17 | 21 | 25 | 28 | 31 | 34 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Violations | 34 590 | 7 162 | 3 162 | 2 173 | 761 | 1 404 | 427 | 1 104 | 280 | 267 | 264 |
| Elapsed | 10:21 | 11:57 | 8:04 | 18:13 | 33:19 | 7:12 | 4:29 | 2:46 | 41:49 | 12:57 | 19:43 |

- **Falling, then nearly flat.** The count stayed below 10 000 from iteration 3. It first fell below 1 000 at iteration 14
  and below 500 at 21. It stayed below 1 000 from iteration 26, below 500 from 27 and below 300 from 28.
  Of the 34 iterations after the first, 29 ended lower, 3 level (23 as 22; 32 and 33 as 31) and 2 higher (17:
  637 → 1 404; 25: 318 → 1 104).
- **Slower as it goes.** The 35 completed iterations took 10 h 45 min 50 s: the first 17 3 h 47 min, the last 18
  6 h 59 min. Iteration 35 ran 1 h 09 min without reaching 60 % when the service stopped it.
- **What is left** is 195 shorts and 68 metal spacings, 255 of the 264 on met1 and met2.

### 10.3 What this does and does not support

**Supports.** That the § 9.1 result is reproducible across three launches on the same host with the same tools,
and that the detailed route of the 0.35 placement is deterministic at least through its first three iterations.
That this detailed route removes 99.2 % of its first count and is still removing violations after 35 iterations.

**Limits.** The run ended with 264 violations and produced no klt response, routed DEF, GDS or SPEF. Item 2 remains
open. The last six completed iterations (29–34) removed 16 violations in 1 h 30 min 24 s. Whether the router would
reach zero with more time is still open. The run provides no timing result. A further attempt, any other value,
or a macro, die, netlist or spec change needs a new ruling.
