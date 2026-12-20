# soc_top router diagnostics on the a0 arrangement (issue #37), before attempt a5

- **What this is**: scratch `global_route` sessions on the place-stage database of the a0 arrangement (the `flow/soc/pnr_request.json` of PR #95, unchanged), on klt 0.9.2 and the current netlist. Not a place-and-route attempt and not a klt route-stage run: no CTS, no detailed route. No routed DEF, GDS or SPEF exists and no timing or Fmax figure is claimed.
- **Why**: the operator ruling of 2026-12-19 asks for the placement to be justified from the measured overflow before the one authorised attempt. These sessions measure what the overflow inside macro footprints is made of.

## What was measured

1. **The router's GCell grid.** `GRT-0023 Grid origin: (0, 0)`; every `bbox` in the congestion report is 6.9 by 6.9 um with corners at multiples of 6.9 (`gr_place_iter1.log`, report not kept: 2 MB). The macro is 683.1 um wide, exactly 99 GCells.
2. **Overflow against iteration budget** (`global_route -congestion_iterations N`, total congestion from the `GRT-0096` table):

| Budget | Iterations run | Total overflow | Inside macro footprints |
|---|---|---|---|
| 1 | 1 | 23 254 | not binned |
| 50 | 50 | 1 188 | 1 076 |
| 300 | 70 (router stopped) | 1 072 | 956 |

   A larger budget does not clear the overflow: with 300 allowed, the router stopped at 70 with 1 072.
3. **Inside the footprints.** After 50 iterations, violations centred in instruction SRAM banks 1 and 2 account for 1 076 of 1 188 overflow (91 % rounded). Their `srcs` fields in `gr_place_iter50_congestion.rpt` name 19 nets in bank 1 and 22 in bank 2. One net, `u_fabric/g_isram_1rw1r.u_isram/net1989`, occurs in both, giving 40 distinct nets across 41 net–footprint pairs. The other six footprints have zero overflow.

   Three pairs occur in just one reported violation each. Others trace long runs in bank 2. For example, `rst_n` appears in 22 consecutive vertical GCells from the south edge and 22 horizontal GCells toward the east edge. The 60 consecutive vertical GCells for `u_fabric/g_isram_1rw1r.u_isram/net2821` span the height of bank 2.
4. **A placement blockage does not change routing capacity** (`gr_place_blockage_test.log`): with one more `create_blockage -region {900 900 969 969}` in the open corridor, the router reports the same 47 457 blockages, the same per-layer resources and the same totals as `gr_place_iter1`. So `macros[].keepout`, which only widens a placement blockage, cannot reduce channel capacity; neither can it change the zero capacity inside a macro.

## Limits

- Place stage only. The route stage adds clock nets and buffers, so the counts differ from a route-stage run; attempt a5 (record `20261219T184429Z-0a34c5b`) is the route-stage measurement on the same klt and netlist.
- Read from the reports only. The OpenROAD source of this build was not available, so why the router keeps a path through zero-capacity GCells instead of a detour of about the same length is not established here.
- The diagnostics are deterministic for the seed and database but were run once each.

Files: `pnr_request_place.json` (the a0 request with `target_stage: place`), `klt_place_result.json` and `place_stage.log` (the klt place stage that produced the database), `pnr_soc_top_place.tcl`, then one `.tcl` and `.log` per session, with the congestion report for the 50-iteration and 300-budget sessions.
