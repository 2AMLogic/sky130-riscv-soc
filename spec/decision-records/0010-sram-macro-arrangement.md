# 0010 — SRAM macro arrangement for place-and-route: GCell-aligned origins, one-GCell keep-out, die budget unchanged

- **Status**: accepted 2026-12-19 for the committed P&R request (operator ruling `d19-w5-f10`). The arrangement does not route yet: record a5 ends at `GRT-0116` with 166 overflow.
- **Supersedes**: the 2 x 4 arrangement first committed in PR #95 (attempt a0), which had no record. [0004](0004-sram-macro-organization.md) Decision 3 set the die budget and left the arrangement to place-and-route.
- **Superseded by**: none
- **Spec rows**: `spec/soc.md` row 8 (die budget 3.8 mm², unchanged)

## Provenance of the ruling

Operator ruling of 2026-12-19 (attended `/fleet:decide`, round `decide-20261219T142700Z`, question `d19-w5-f10`): one bounded `klt >= 0.9.2` pass with macro origins on the GCell grid and `macros[].keepout`, inside the 3.8 mm² die budget, then back to the operator if `GRT-0116` remains. It rests on the ruling of 2026-11-11: keep the die, rearrange the macros, no area-relaxation record. Both are on #37.

## Measurements

All on klt 0.9.2 and netlist `527458fb…`; records under `verification/records/soc-pnr/`.

- **Router grid**: OpenROAD 26Q3-1510 reports `Grid origin: (0, 0)`; the GCell is 6.9 µm. The macro is 683.1 µm wide, exactly 99 GCells; 416.54 µm high, 60.368 GCells.
- **What the overflow was made of** (record `20261219T182348Z-cdb4bbd`, a0 arrangement, place stage, no CTS): after 50 iterations, 1 076 of 1 188 overflow units are inside two instruction SRAM footprints. The report names 19 nets in bank 1 and 22 in bank 2, with one shared net (40 distinct nets, 41 net–footprint pairs). Three pairs occur in one violation each. Other nets form long runs, including a 60-GCell vertical run in bank 2. A 300-iteration budget stopped at 70 iterations with 1 072. One more placement blockage in open space changes neither the blockage count nor any routing resource.
- **The attempt** (record `20261219T184429Z-0a34c5b`, route stage):

| | a0 (PR #95) | a5 |
|---|---|---|
| Origins, x | 10.12 / 1256.72 | 20.7 / 1255.8 (GCells 3 / 182) |
| Origins, y | 21.76 / 516.80 / 1011.84 / 1506.88 | 20.7 / 510.6 / 1007.4 / 1504.2 (GCells 3 / 74 / 146 / 218) |
| Gaps between rows | 78.5 µm | 73.36 / 80.26 / 80.26 µm |
| `keepout` | none | 6.9 µm |
| Global-route overflow | 1490 (klt git `34a20645`, netlist `0e03ac74…`) | 166 |

  Inside the two middle instruction SRAM banks, 84 directional violations account for 91 of the 166 overflow units. They span 71 distinct GCells, 13 of which overflow in both directions. The 81 violations with zero capacity in the reported direction contribute 85 units. The three with positive capacity contribute six. All 75 outside units lie between instruction SRAM banks 1 and 2 (second gap, y = 927.14–1007.40 µm). Entries with positive capacity in the reported direction contribute 64 horizontal and seven vertical units. Entries with zero vertical capacity contribute four. The first gap carries zero. A 300-iteration budget on the same CTS database stopped at 61 with 172. The floorplan log has 79 `PDN-0110` warnings; the a0 arrangement on the same klt and netlist has 26.
- **Not like for like**: a0's 1490 is on another klt build and another netlist (resynthesised in #205). The only same-netlist reference for a0 is the place-stage diagnostic above.

## Decision

1. **Arrangement.** `flow/soc/pnr_request.json` keeps 2 columns x 4 rows with the a0 orientations and puts every macro origin on a GCell line: x = 20.7 µm (instruction column) and 1255.8 µm (data column); y = 20.7, 510.6, 1007.4, 1504.2 µm. Both vertical edges of each macro are then on GCell lines.
2. **Keep-out.** `macros[].keepout` is 6.9 µm (one GCell) on every macro. It widens the placement blockage only; the PDN halo stays 2.0 µm.
3. **Die budget unchanged.** Die 1950 x 1950 µm, core 3.72139 mm², as in a0. [0004](0004-sram-macro-organization.md) Decision 3 is not touched and its 16 KB fallback (Decision 4) is not taken.
4. **Lower bound for the instruction column.** Its origin is GCell 3 or further in. At GCell 2 (13.8 µm) the strip between the core edge and the halo is 1.68 µm and `pdngen` fails with `PDN-0179`.
5. **Not claimed.** This record does not say the arrangement routes. It is adopted because it is the lowest measured overflow on the current netlist and the one the ruling authorised. A routed layout, a `power.pdn` response and any timing figure remain open on #37.

## Consequences

- T1 item 2 stays unmet and #38, #39, #40, #42, #45, #50 and #69 stay blocked behind it.
- The remaining overflow includes paths through zero-capacity cells inside macro footprints and congestion in the second gap between instruction SRAM banks 1 and 2. A higher iteration budget leaves interior overflow, and a placement keep-out cannot change routing capacity. The interior paths are a question for the operator and for klayout-tools#5313.
- The `PDN-0110` warnings are on met5 strap pieces 0.16 to 1.08 µm long at y 1425.6, 1922.4 and 1923.3 µm, just above the top edges (1423.94 and 1920.74 µm) of the third and fourth rows. Their cause is not established; they need a PDN review before any power-complete claim.
