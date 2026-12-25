# soc_top pre-route STA estimate at three standard-cell corners, 2026-12-25

Issue #334. Supersedes `20261113T092526Z-33ebe33` as the current pre-route
estimate. Netlist `netlist/soc_top_synth.v`, sha256 `527458fb…`.

> **Pre-route, netlist-level estimate.** No floorplan, placement, clock tree,
> routing or extraction; interconnect is each library's `Small` wire-load
> table; the clock is ideal; no I/O delays or uncertainty. Nothing here is a
> signoff or measured Fmax, none is claimed, and it is not T1 item 5 evidence.

**Macro view.** The SRAM macro has no slow or fast Liberty view, so it is held at
`TT_1p8V_25C` at all three corners. Every `ss_100C_1v60` or `ff_n40C_1v95`
figure for a macro path, here, in `split_summary.json`, in `split_openroad.log`
and in the unedited `klt` responses, is therefore an interim figure under
`spec/soc.md` § STA corners rule 2: macro paths use the `TT_1p8V_25C` view — not signoff.

## Result in brief

- **At `ss_100C_1v60` the logic does not meet 20 ns.** Worst register-to-register
  logic slack is **−6.079 ns** (1580 endpoints violate).
- **At the 40 ns (25 MHz) fallback period it does:** **+13.921 ns**.
- The worst paths are in the **core**, not the multiplier or the fabric.
- At `tt_025C_1v80` and `ff_n40C_1v95` every group except reset recovery meets
  20 ns. No group has a hold violation at any corner (ideal clock).

## Results by group

Worst slack in ns, setup / hold. Setup-violating endpoint counts in brackets
where not zero.

### 20 ns

| Group | tt | ss | ff |
| --- | --- | --- | --- |
| Register-to-register, logic only | +7.060 / +0.338 | **−6.079** (1580) / +0.684 | +12.003 / +0.210 |
| Macro: launched by a macro pin | +6.514 / +10.910 | +3.196 / +11.428 — macro paths use the `TT_1p8V_25C` view — not signoff | +7.867 / +10.721 — macro paths use the `TT_1p8V_25C` view — not signoff |
| Macro: captured at a macro pin | +8.562 / +0.746 | **−2.823** (10) / +1.435 — macro paths use the `TT_1p8V_25C` view — not signoff | +12.855 / +0.486 — macro paths use the `TT_1p8V_25C` view — not signoff |
| Latch setup / hold (clock-gate latch `D`) | +4.602 / +0.710 | 0.000, by time borrowing / +1.399 | +7.055 / +0.456 |
| Clock-gating check | +9.634 / +0.230 | +7.843 / +0.462 | +9.770 / +0.146 |
| Reset recovery / removal (not a data path) | −65.788 (2778) / +38.445 | −115.719 (2778) / +57.819 | −39.409 (2778) / +31.465 |

### 40 ns

| Group | tt | ss | ff |
| --- | --- | --- | --- |
| Register-to-register, logic only | +27.060 / +0.338 | **+13.921** / +0.684 | +32.003 / +0.210 |
| Macro: launched by a macro pin | +16.514 / +20.910 | +13.196 / +21.428 — macro paths use the `TT_1p8V_25C` view — not signoff | +17.867 / +20.721 — macro paths use the `TT_1p8V_25C` view — not signoff |
| Macro: captured at a macro pin | +28.562 / +0.746 | +17.177 / +1.435 — macro paths use the `TT_1p8V_25C` view — not signoff | +32.855 / +0.486 — macro paths use the `TT_1p8V_25C` view — not signoff |
| Latch setup / hold | +14.602 / +0.710 | +8.293 / +1.399 | +17.055 / +0.456 |
| Clock-gating check | +19.634 / +0.230 | +19.245 / +0.462 | +19.770 / +0.146 |
| Reset recovery / removal (not a data path) | −45.788 (2778) / +38.445 | −95.719 (2778) / +57.819 | −19.409 (2681) / +31.465 |

The violator sets add up to `klt`'s own `setup_violation_count` at ss, 20 ns:
2778 recovery + 1580 logic + 10 macro inputs = 4368.

**Latch check at ss, 20 ns.** The path from `u_fabric/u_timer/_1543_` to
`u_core/core_clock_gate_i/_4_/D` arrives at 11.707 ns, after the latch opens at
10 ns. OpenSTA reports it met by borrowing 1.707 ns of a possible 9.744 ns, so
the `0.000` slack is not the margin. The full report is in `split_openroad.log`.

**Reset recovery** is the unbuffered `rst_n` net, as in the earlier record. It
determines `klt`'s aggregate `worst_slack_ns` and `fmax_mhz` at every corner,
so neither aggregate is used here.

## Ten worst register-to-register logic paths at ss, 20 ns

`ss_worst_logic_paths.json` holds all ten with every stage's cell, delay, fanout,
capacitance, slew and arrival. All ten launch from
`u_core/u_cve2_core/if_stage_i/_716_/Q` and end in the performance counters
(`…cs_registers_i/gen_cntrs[N].gen_imp.mcounters_variable_i/…`). One path per
endpoint; they are one shared cone, not ten independent problems.

Depth counts the cells between the launch flop and the capture pin.

| # | Slack (ns) | Arrival (ns) | Depth | Max fanout | Counter / endpoint |
| --- | --- | --- | --- | --- | --- |
| 1 | −6.079 | 25.784 | 46 | 88 | `gen_cntrs[8]` `_631_/D` |
| 2 | −6.071 | 25.776 | 46 | 88 | `gen_cntrs[4]` `_631_/D` |
| 3 | −6.068 | 25.772 | 46 | 88 | `gen_cntrs[6]` `_631_/D` |
| 4 | −6.066 | 25.771 | 46 | 88 | `gen_cntrs[0]` `_631_/D` |
| 5 | −6.059 | 25.764 | 46 | 88 | `gen_cntrs[1]` `_631_/D` |
| 6 | −6.059 | 25.764 | 46 | 88 | `gen_cntrs[2]` `_631_/D` |
| 7 | −6.059 | 25.764 | 46 | 88 | `gen_cntrs[3]` `_631_/D` |
| 8 | −6.059 | 25.764 | 46 | 88 | `gen_cntrs[5]` `_631_/D` |
| 9 | −6.044 | 25.715 | 47 | 88 | `gen_cntrs[8]` `_629_/D` |
| 10 | −6.044 | 25.715 | 47 | 88 | `gen_cntrs[8]` `_630_/D` |

Path 1 by segment (cumulative arrival):

| Segment | Arrival at end (ns) | Note |
| --- | --- | --- |
| Launch flop | 2.07 | fanout 88 on one `dfrtp_1` |
| `id_stage_i/decoder_i` | 5.61 | |
| `ex_block_i/alu_i` | 19.09 | the largest share, about 13.5 ns: a long serial chain |
| `id_stage_i` | 20.44 | |
| `cs_registers_i` | 23.01 | |
| counter increment to `D` | 25.78 | includes a `dlygate4sd3_1` driving 10 pins, 1.37 ns |

Required time is 19.71 ns.

**Fanout.** Stages with fanout of 10 or more account for about 5.3 ns of the
25.8 ns. Unplaced, unbuffered wire-load delays can move either way after
placement and resizing. Even with all of those 5.3 ns subtracted, path 1 would
still be about 0.8 ns short.

## What limits: core, multiplier or fabric

Worst ss setup slack at 20 ns for each selection (`split_summary.json`):

| Selection (flop to flop) | Slack (ns) |
| --- | --- |
| core to core | **−6.079** |
| core to fabric (ends at `u_fabric/u_rom/_277_/D`) | −5.079 |
| through any output of the `multdiv_i` cells | −3.581 |
| fabric to fabric | −1.530 |
| fabric to core | −1.404 |

**The core limits.** None of the ten paths touches the multiplier or the fabric.
Paths through the multiplier and divider block miss 20 ns too, by 2.5 ns less.
Path 1 already reaches the counter block at 23.0 ns, past the 19.7 ns required
time, so shortening the counters alone would not close this estimate.

For Gate 2 of `spec/decision-records/0001-core-choice.md`: the earlier
typical-corner estimate showed every data path closing 20 ns. At the slow corner
this one does not. This record decides nothing: post-route timing (#50) is what
can, and `rtl/`, `spec/` and `netlist/` are unchanged. Whether the path is one
the core can really exercise in a single cycle was not examined.

## Control: old netlist at tt

`control_oldnetlist_tt_20ns_*` times netlist `0e03ac74…` with the earlier
request. It reproduces the earlier **+5.45667 ns** exactly (same latch-setup
path, `u_fabric/u_timer/_1529_/Q` → `u_core/core_clock_gate_i/_4_/D`), and the
same −65.850 ns recovery and +0.230 ns hold. So the change from +5.457 to
+4.602 ns on that check is the netlist, not the tool version.

## Other limits of this estimate

`klt` also reports electrical violations on this netlist at every corner: at ss,
20 ns, 3443 maximum-transition pins on 38 nets, 35 maximum-capacitance, and 2421
minimum-pulse-width. The first two are worst on the reset net and the third on a
clock pin; none of them is repaired before placement. The largest slew on any
stage of the ten listed paths is 1.86 ns.

## How it was run

- `sta_20ns_*`, `sta_40ns_*`: `klt sta` request and unedited response, three
  corners each, `klt` 0.10.8 (`PIN_KLT`), OpenROAD `26Q3-1510-g6cb3f2b704`.
- `split_paths.py`: `klt sta` 0.10.8 has no query for the N worst paths of a
  selection or for fanout per stage
  (`2AMLogic/klayout-tools#11198`; see also `#10952`). The script reuses the
  design load and constraints from the Tcl `klt` generated, then queries
  OpenSTA directly. It needs that Tcl, so run it after the `klt` requests; the
  exact commands are in `provenance.json`.
- Groups: "logic" is non-macro flop clock pins to non-macro flop data pins, with
  asynchronous set/reset pins removed. A macro-to-macro path would appear in
  both macro rows.
- `split_openroad.log` is the script's OpenROAD output, without the per-endpoint
  violator rows (they are counted in `split_summary.json`).
