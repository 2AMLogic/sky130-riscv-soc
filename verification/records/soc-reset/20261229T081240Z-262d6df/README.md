# Asynchronous reset during operation (issue #352)

RTL simulation of the unmodified SoC RTL at commit `262d6df` running
`firmware/soc/reset.hex`. Seeds 1 to 5, 130 injections, verdict **pass**.
Tool versions and the invocation are in `provenance.json`.

## Hits immediately before assertion

A hit is counted for every condition true at the moment `rst_ni` is driven low,
so the unqualified rows include incidental hits from injections aimed elsewhere.
The `_committed` rows count writes the SRAM had taken one edge before.

| target | sub | multi | write results |
| --- | --- | --- | --- |
| `rom_fetch` | 38 | 36 | - |
| `uart_tx` | 32 | 31 | - |
| `uart_rx` | 6 | 6 | - |
| `gpio_drive` | 41 | 44 | - |
| `wfi_sleep` | 7 | 9 | - |
| `dsram_full` | 5 | 5 | unchanged 10 |
| `dsram_partial` | 5 | 5 | unchanged 10 |
| `isram_full` | 5 | 5 | unchanged 10 |
| `isram_partial` | 5 | 5 | unchanged 10 |
| `dsram_full_committed` | 5 | 5 | applied 10 |
| `dsram_partial_committed` | 5 | 5 | applied 10 |
| `isram_full_committed` | 5 | 5 | applied 10 |
| `isram_partial_committed` | 5 | 5 | applied 10 |

## Observations

- Outputs were safe and internal reset active before the next rising edge after
  every assertion; internal reset released at the second edge after `rst_ni`.
- Every reboot fetched ROM word 0 first and completed with a fresh transcript.
- Canaries (values per seed under `seeds` in `report.json`) were retained at
  every check, and no SRAM word changed outside the enabled lanes of a targeted write.
- A write still on the port at assertion was withdrawn before the edge
  (`unchanged`); a write already taken survived (`applied`). No `partial` result.
- Core clock edges while reset was held after a sleep injection: 0 in total.
  Per-write pre-data, byte enables, write data and observed word are in `report.json`.

## Negative controls (seed 1)

| control | what is broken | verdict |
| --- | --- | --- |
| `outreset` | scratch `gpio.sv` with `out_q`/`dir_q` cut off from reset | rejected: `ASYNC-OUTPUT` |
| `noreboot` | `fetch_enable_q` forced 0 after release from gated sleep | rejected: `REBOOT-TIMEOUT` |

Both passed their initial boot first (`checkpoints` in `negative_*.json`).

Replaying `RESET_SEEDS=3` alone reproduced that seed's rows exactly (checked at
record time). The other firmware tests (`make soc`, `make soc-negative`) still pass.
`reset.hex` rebuilds identically from `reset.S` with GCC 16.1.0, as do the four
older images; the pinned `riscv-none-elf-gcc` 14.2.0 is not on this host, so it
was not checked with the pinned compiler.

## Limits

Zero-delay RTL with behavioural SRAMs: logical behaviour only. It cannot
establish physical torn-write behaviour, reset recovery/removal timing or
metastability, and says nothing about the SRAM macro build or a netlist.
