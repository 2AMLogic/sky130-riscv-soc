# Characterization report — skeleton

<!-- Generated from rows.json. Do not edit; run
     python3 -I verification/tools/check_characterization.py --write -->

**This is an inventory of evidence and gaps, not a finished characterization,
and it is not T1 item 8 evidence.** #353 owns the figures and the item 8
attestation. Nothing here is measured silicon data. A `cited` entry names the
record that bears on a row, within the stated scope; it is not a pass verdict.
The row text is in [`spec/soc.md`](../spec/soc.md) § Parameter table.

## Spec rows

| Row | Parameter | Status | Record and run commit | Scope or reason | Open issue |
|---|---|---|---|---|---|
| 1 | Core | `cited` | [`archtest/20261203T014212Z-fad2157`](../verification/records/archtest/20261203T014212Z-fad2157/) at `fad2157` | Simulation only. The suite ran on `rtl/soc_top.sv` with the converted CVE2 `d7f21568`. `rtl/obi_xbar.sv`, `rtl/soc_fabric.sv` and `rtl/uart.sv` have changed since this commit (as of `e2320ee`). | — |
| 2 | ISA configuration | `cited` | [`archtest/20261203T014212Z-fad2157`](../verification/records/archtest/20261203T014212Z-fad2157/) at `fad2157` | Simulation only. 132 of 132 selected tests passed, including the I, M, Zca and Zicsr groups. How this is read against the verification plan depends on decision record 0007, still proposed. `rtl/obi_xbar.sv`, `rtl/soc_fabric.sv` and `rtl/uart.sv` have changed since this commit (as of `e2320ee`). | — |
| 3 | Multiplier variant | `cited` | [`soc-synth/20261225T203000Z-924c1b6`](../verification/records/soc-synth/20261225T203000Z-924c1b6/) at `924c1b6` | Structural, pre-route. `compare_control.json` lists one `cve2_multdiv_fast` instance with `RV32M=2`, the value `rtl/soc_top.sv` names `RV32MFast`, in the netlist compared at this commit. It shows which variant was elaborated, not that the multiplier is correct. | — |
| 4 | Debug module | `not_measured` | — | `rtl/soc_top.sv` ties `debug_req_i` to 0, but no record checks the tie-off. | — |
| 5 | Interconnect | `cited` | [`soc-synth/20261225T203000Z-924c1b6`](../verification/records/soc-synth/20261225T203000Z-924c1b6/) at `924c1b6` | RTL simulation at this commit: crossbar fabric tests 9/9, which include error responses for unmapped and forbidden accesses and instruction-manager priority at the boot ROM. Only the pass counts in `provenance.json` (`rtl_regression`) are committed for the RTL runs, not their logs. | [#40](https://github.com/2AMLogic/sky130-riscv-soc/issues/40) |
| 6 | Memory map, reset vector | `cited` | [`soc-synth/20261225T203000Z-924c1b6`](../verification/records/soc-synth/20261225T203000Z-924c1b6/) at `924c1b6` | Two results. Pre-route, zero-delay gate-level simulation: banner, echo, GPIO and timer firmware boot and run through the mapped ROM, SRAM and peripheral addresses; unmapped and forbidden accesses are not covered at gate level. RTL simulation: crossbar 9/9 and window decode 6, which include unmapped and forbidden accesses, and boot 3/3. Only the pass counts in `provenance.json` (`rtl_regression`) are committed for the RTL runs, not their logs. | [#40](https://github.com/2AMLogic/sky130-riscv-soc/issues/40) |
| 7 | SRAM source | `cited` | [`sram-macro-drc-lvs/20261225T165058Z-0b0c472`](../verification/records/sram-macro-drc-lvs/20261225T165058Z-0b0c472/) at `0b0c472` | Identifies the pinned OpenRAM macro (`ebfbf577`). The record is a DRC and LVS baseline of the macro alone, with a mismatching LVS; it is not a signoff of the macro or of the SoC. | [#38](https://github.com/2AMLogic/sky130-riscv-soc/issues/38), [#39](https://github.com/2AMLogic/sky130-riscv-soc/issues/39) |
| 8 | SRAM size, die budget | `cited` | [`soc-pnr/20261225T130436Z-0b0c472`](../verification/records/soc-pnr/20261225T130436Z-0b0c472/) at `0b0c472` | Unrouted layout: the eight macros are placed on the 1950 x 1950 um die, and detailed routing did not converge. The die size is an input to that run, not a routed area result. | [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| 8a | SRAM macro organization | `cited` | [`soc-pnr/20261225T130436Z-0b0c472`](../verification/records/soc-pnr/20261225T130436Z-0b0c472/) at `0b0c472` | Unrouted layout: eight `32x512` 2 KB macros are placed per decision records 0004 and 0010. No routed layout exists. | [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| 9 | Peripherals | `cited` | [`soc-synth/20261225T203000Z-924c1b6`](../verification/records/soc-synth/20261225T203000Z-924c1b6/) at `924c1b6` | Two results. Pre-route, zero-delay gate-level simulation: boot ROM, UART echo, GPIO and timer interrupt firmware. RTL simulation: register-level tests of UART 11, GPIO 7 and timer 8, and window decode 6. Only the pass counts in `provenance.json` (`rtl_regression`) are committed for the RTL runs, not their logs. | [#40](https://github.com/2AMLogic/sky130-riscv-soc/issues/40) |
| 10 | Clock and reset | `cited` | [`soc-synth/20261225T203000Z-924c1b6`](../verification/records/soc-synth/20261225T203000Z-924c1b6/) at `924c1b6` | RTL simulation at this commit: reset-synchroniser unit tests 2/2 (asynchronous assert, synchronous release after two edges). They test `rst_sync` alone; they say nothing about the clock tree or post-route reset timing. Only the pass counts in `provenance.json` (`rtl_regression`) are committed for the RTL runs, not their logs. | [#40](https://github.com/2AMLogic/sky130-riscv-soc/issues/40) |
| 11 | Signoff Fmax | `not_measured` | — | No routed design exists, so there is no post-route STA. The committed pre-route estimate is not signoff Fmax and is not cited. | [#50](https://github.com/2AMLogic/sky130-riscv-soc/issues/50), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| 12 | PVT corner set | `not_measured` | — | No post-route STA over the three corners exists. The SRAM macros have no Liberty view at `ss_100C_1v60` or `ff_n40C_1v95`. | [#50](https://github.com/2AMLogic/sky130-riscv-soc/issues/50) |
| 13 | Standard cells | `cited` | [`soc-synth/20261225T203000Z-924c1b6`](../verification/records/soc-synth/20261225T203000Z-924c1b6/) at `924c1b6` | Pre-route. The committed netlist of `sky130_fd_sc_hd` cells runs the banner firmware in zero-delay simulation. | — |
| 14 | Signoff | `not_measured` | — | No routed design exists, so there is no SoC DRC, LVS or post-route STA. | [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37), [#38](https://github.com/2AMLogic/sky130-riscv-soc/issues/38), [#39](https://github.com/2AMLogic/sky130-riscv-soc/issues/39), [#50](https://github.com/2AMLogic/sky130-riscv-soc/issues/50) |

## Fmax, area and power per corner

| Figure | Corner | Value | Status | Record and run commit | Scope or reason | Open issue |
|---|---|---|---|---|---|---|
| Signoff Fmax | `ss_100C_1v60` | — | `not_measured` | — | No post-route STA exists. A signoff Fmax needs a routed design. | [#50](https://github.com/2AMLogic/sky130-riscv-soc/issues/50), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Signoff Fmax | `tt_025C_1v80` | — | `not_measured` | — | No post-route STA exists. A signoff Fmax needs a routed design. | [#50](https://github.com/2AMLogic/sky130-riscv-soc/issues/50), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Signoff Fmax | `ff_n40C_1v95` | — | `not_measured` | — | No post-route STA exists. A signoff Fmax needs a routed design. | [#50](https://github.com/2AMLogic/sky130-riscv-soc/issues/50), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Routed area | `ss_100C_1v60` | — | `not_measured` | — | No routed layout is committed. | [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Routed area | `tt_025C_1v80` | — | `not_measured` | — | No routed layout is committed. | [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Routed area | `ff_n40C_1v95` | — | `not_measured` | — | No routed layout is committed. | [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Power | `ss_100C_1v60` | — | `not_measured` | — | No power analysis on a routed design exists, and no stated activity has been run. | [#353](https://github.com/2AMLogic/sky130-riscv-soc/issues/353), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Power | `tt_025C_1v80` | — | `not_measured` | — | No power analysis on a routed design exists, and no stated activity has been run. | [#353](https://github.com/2AMLogic/sky130-riscv-soc/issues/353), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
| Power | `ff_n40C_1v95` | — | `not_measured` | — | No power analysis on a routed design exists, and no stated activity has been run. | [#353](https://github.com/2AMLogic/sky130-riscv-soc/issues/353), [#37](https://github.com/2AMLogic/sky130-riscv-soc/issues/37) |
