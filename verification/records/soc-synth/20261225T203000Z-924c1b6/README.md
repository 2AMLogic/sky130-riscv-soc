# All four firmware tests on gate-level netlists (issue #333), 2026-12-25

The verification plan's "netlist equals RTL" row asks for the same firmware on
the post-synthesis netlist as on the RTL. Until this record only the banner had
run at gate level, because the boot ROM image is fixed at synthesis and the
GPIO and timer tests read D-SRAM words, which the netlist does not expose where
the RTL bench looked. This record runs banner, echo, GPIO and timer each on a
netlist that carries its image, with every assertion that runs on RTL, and
compares those netlists with the committed one module by module. Append-only;
it does not supersede any synthesis record, because **no netlist was
regenerated**: `netlist/soc_top_synth.v` is byte-for-byte what it was (sha256
`527458fb…`, below). **Pre-route synthesis only**, zero-delay cell models: this
record makes **no Fmax or timing claim**.

## What was run

From the repository root at commit `924c1b6` (the harness changes; the
synthesis inputs are those of `main`):

```
env -u TMPDIR make -C verification soc-gate-negative   # banner, expected first byte flipped, must fail
env -u TMPDIR make -C verification soc-gate            # banner, echo, gpio, timer on netlists
env -u TMPDIR make -C verification soc-gate-compare    # the netlists against the committed one
KLT_SPEC=klayout-tools==0.10.8 scripts/synth-soc-gate.sh banner   # the pin-drift control
make -C verification soc soc-negative boot xbar periph # the RTL side, unchanged
python3 -I verification/tools/tests/test_compare_netlists.py
python3 -I verification/tools/tests/test_prove_netlist_differences.py
```

`TMPDIR` was unset for every synthesis, as each `records/soc-synth/`
provenance before this one notes: `klt synthesize` deadlocks in Yosys' abc
pass on a dispatch worker's loom-sandbox `TMPDIR`. The four gate-level
simulations ran two at a time on `loom-crew-2`.

**The netlists.** banner runs on the committed `netlist/soc_top_synth.v`,
which carries `firmware/soc/banner.hex` from `flow/soc/synth_request.json`.
Each other image runs on a scratch netlist from `scripts/synth-soc-gate.sh`:
a copy of that request with `SOC_ROM_HEX` changed and its relative paths
re-based, synthesized by the same flow into the git-ignored
`build/soc_gate/<image>/` (`synth_request_echo.json`, `synth_soc_top_echo.ys`
and `synth_result_<image>.json` here are klt's unedited request, script and
outputs). `attest/` and `evidence/` are untouched.

**Tool pin, and the one departure from it.** The scratch netlists were made
with klt **0.9.2** (`uvx --from "klayout-tools==0.9.2" klt`; the host's own klt
is a 0.10.12 dev build and was not used), which is *not* `PIN_KLT`
(`scripts/setup-env.sh` says 0.10.8 since `cab9dbf`). The reason is the control
below: the committed netlist was synthesized by klt 0.9.2 (PR #205, when that
was the pin), and the pinned klt maps the same inputs to a different netlist.
Yosys `0.67+post` (git `b8e7da6f`), sv2v `v0.0.13`, Icarus `13.0`, cocotb
`2.0.1`; open_pdks `f6eeac7d…`.

## Per-module comparison (`compare_*.txt`, `compare_*.json`)

`verification/tools/compare_netlists.py` compares each module's declaration
text, its multiset of instances (cell type and pin-to-net connections) and
their order. One normalisation: klt 0.9 writes its sv2v scratch directory
into function-argument wire names (`\sv2v_cast_32$func$<dir>/soc_top_sv2v.v:…`),
15 wires with their 15 assigns in six modules (`timer` 6, `cve2_id_stage` 2,
`cve2_cs_registers` 3, `obi_xbar` 2, `cve2_controller` 1, `cve2_core` 1); the
directory is dropped, the file name and line kept.

**Control: does the scratch flow reproduce the committed netlist?**
`build/soc_gate/banner/out/soc_top_synth.v` (sha256 `69de783e…`, 145 390 lines,
the committed netlist's line count) against `netlist/soc_top_synth.v`: **40 of
40 modules identical** after that normalisation, generator line included
(`compare_control.txt`). So the scratch flow is the committed flow, and a
difference in another image's netlist is the image's.

**The same control with the pinned klt, 0.10.8** (`compare_pinned_klt_0108.*`,
`synth_result_pinned_klt_0108_banner.json`): sha256 `c3618afe…`, reproduced
byte-for-byte by a second run. It is a different netlist: 123 836 lines,
22 118 instances, 201 490.7456 um^2 against 27 587 and 222 019.184 (sequential
area the same, 70 829.1808), with 1 120 `conb_1` tie cells against 6 197
(the tie-cell policy changed between the two releases) — **32 of 39 modules differ**. That
is a tool-version difference, not a design change, and it is why
`verification/Makefile` sets `KLT_SPEC ?= klayout-tools==0.9.2` for the
scratch netlists rather than following `PIN_KLT`. It also means the pinned klt
no longer regenerates the committed netlist as attested; regenerating it is a
resynthesis with its own record, STA and place-and-route, and is not done here.

**Each image against the banner scratch netlist** (same klt, same flow;
`compare_images.txt`), `boot_rom` allowed to differ:

| module | echo | gpio | timer |
| --- | --- | --- | --- |
| `boot_rom` | differs, 158 -> 193 cells | differs, 158 -> 200 | differs, 158 -> 249 |
| `cve2_register_file_ff` | order-only, 4257 -> 4257 | order-only, 4257 -> 4257 | order-only, 4257 -> 4257 |
| `cve2_compressed_decoder` | differs, 271 -> 265 | differs, 271 -> 265 | differs, 271 -> 265 |
| the other 36 modules | identical | identical | identical |

- **`boot_rom` differs as intended.** The image lives there: a different
  combinational decode per image, and 32 `edfxtp_1` output-register flops for
  banner against 30 for echo and 31 for gpio and timer, because Yosys merges
  register bits that hold the same value at every address into one flop:
  echo's words have bits 28, 29 and 31 equal in every word, gpio's bits 28 and
  31, timer's bits 0 and 1 (checked against the hex files; banner has no such
  pair). `sequential_area_um2` moves with
  it (70 829.1808 -> 70 769.1232 / 70 799.152 / 70 799.152) and nowhere else.
- **`cve2_register_file_ff` is order-only**: the same declaration lines, the
  same cell-type counts and the same multiset of cell-type + pin-to-net
  connections, its 4257 instances emitted in another order. The same
  order-only difference sits between the netlists of the three records before
  this one; the circuit is the same.
- **`cve2_compressed_decoder` is not the same cells.** Changing only the ROM
  image re-maps this combinational core module: 271 -> 265 cells, another cell
  mix (`nand2_1` 44 -> 40, `nand3_1` 19 -> 14, `nor2_1` 21 -> 18,
  `nor3_1` 9 -> 12, `o21ai_0` 34 -> 33, `o21ai_1` 8 -> 4, `a21oi_1` 19 -> 16,
  `or2_1` 3 -> 0, `or2_2` 0 -> 2, `buf_4` 1 -> 0, `buf_6` 0 -> 1, ...). Its
  source does not depend on the image; the re-mapping is ABC's, inside one Yosys
  run in which only `boot_rom`'s input changed. The issue asked for this to be
  reported rather than glossed: **the logic outside the boot ROM is not
  textually unchanged**, so it was proved instead (next section). The echo,
  gpio and timer netlists carry the *same* re-mapped module (the three extracted
  pairs hash alike: gold `ce8cbf25…`, gate `02a4d8a7…`), so it is one proof.

## Equivalence proof of the re-mapped module (`equiv/`)

`verification/tools/prove_netlist_differences.py` takes every module the
comparison left `differs` outside `boot_rom` and proves the two versions with
Yosys 0.67+post: `read_liberty` (the `tt_025C_1v80` Liberty's `function`s, not
`-lib` black boxes), `equiv_make` (one `$equiv` cell per output bit, inputs
tied), `flatten`, `equiv_simple -seq 5`, `equiv_induct -seq 5`,
`equiv_status -assert`. Every cell name and every auto-named wire is hidden
first: `equiv_make` pairs cells as well as wires by name, and after a
re-mapping the same `_NNN_` is a different object (paired by name, 57 of 65
cells stayed unproven before the cells were hidden as well).

**Result: `Found 34 $equiv cells in equiv: Of those cells 34 are proven and 0
are unproven. Equivalence successfully proven!`** -- the module's 34 output
bits (`instr_o[31:0]`, `is_compressed_o`, `illegal_instr_o`), for every input
sequence (`cve2_compressed_decoder.equiv.log`, `equiv.json`). The banner
scratch module is the gold side; it is identical to the committed netlist's
(control), so the proof is against the committed netlist's own decoder.

**The check bites** (`test_prove_netlist_differences.py`, run here): on toy
cells from a Liberty written in the test, a re-mapped `y = a & b` is proven
(1 of 1), the same cells wired to `y = a | b` stays **unproven** and the tool
exits 1, a netlist rewritten since the comparison is refused by sha256, and a
module missing from one side is refused (exit 2). **The proof's limit is
stated in the tool and pinned by a test**: the Liberty gives the sequential
`sky130_fd_sc_hd` cells no `function`, so they become no logic; a re-mapped
module with registers would be reported `error`, never passed. It did not
arise: the one re-mapped module is combinational.

## Gate-level regression (`soc-gate-*.log`)

`make -C verification soc-gate`: cocotb 2.0.1, Icarus 13.0, the PDK's
`sky130_fd_sc_hd` Verilog cell models with `-DFUNCTIONAL -DUNIT_DELAY=#0`
(zero delay), and `models/sky130_sram_2kbyte_1rw1r_32x512_8_standin.v` for the
8 SRAM macros. The testbench is the RTL one (`tests/soc/`, `tests/lib/
soc_top_bench.py`); with `SOC_GATE=1`, `SocTop` reads the D-SRAM result block
out of the macro stand-in's bank 0 (`u_fabric.u_dsram.\g_bank[0].u_macro.mem`,
the first 512 words) instead of `soc_sram_i.mem`.

| test | netlist | result | sim time | wall | RTL run |
| --- | --- | --- | ---: | ---: | --- |
| banner | committed `527458fb…` | **PASS** 1/1 | 1 476 100 ns | 557 s | PASS, 1 476 100 ns |
| echo | `afcda557…` | **PASS** 1/1 | 36 040 ns | 22 s | PASS, 36 040 ns |
| gpio | `7ef28798…` | **PASS** 1/1 | 4 660 ns | 2 s | PASS, 4 660 ns |
| timer | `6dc17ce8…` | **PASS** 1/1 | 241 440 ns | 133 s | PASS, 241 440 ns |
| banner, `SOC_PERTURB=1` | committed | **FAIL, as required** | 1 476 100 ns | 608 s | (`soc-negative`: rejected) |

`TESTS=1 PASS=1 FAIL=0 SKIP=0` for each of the four: **nothing skipped**. Each
gate-level run ends at the same simulation time as its RTL run, to the
nanosecond.

**Every assertion that runs on RTL ran at gate level.** No test module was
changed. In detail:

- *banner*: the decoded UART transcript equals `firmware/soc/banner.golden`.
- *echo*: the prompt plus the echo of `Hi!\x00\xff` equals
  `firmware/soc/echo.golden` -- UART receive at gate level. The transcript is
  the RTL transcript: both are compared with the same golden bytes and both
  match.
- *gpio*: the signal word `0x600DC0DE` appears in D-SRAM word 0;
  `gpio_oe_o == 0xFF`; the four IN readbacks (words 1-4) and four OUT readbacks
  (words 5-8) equal `A5 5A FF 00`; the distinct `gpio_o` values seen are
  `00 A5 5A FF 00` in order. All read through the stand-in's memory.
- *timer*: `mtimecmp == mtime + 1000`; `mtime` at programming below 100;
  the interrupt taken exactly once; `mcause == 0x80000007`; handler entry in
  `[mtimecmp, mtimecmp + 40]`. The logged values are the RTL run's own:
  `mtime at programming 16, mtimecmp 1016, mtime at handler entry 1024
  (latency 8)` on both.

**Negative control.** `make -C verification soc-gate-negative` runs the banner
test on the committed netlist with `SOC_PERTURB=1` and requires the failure to
be the transcript assertion itself:
`AssertionError: transcript b'sky130-riscv-soc\n' != golden b'rky130-riscv-soc\n'`
(`soc-gate-negative-cocotb.log`). The target is strict about that on purpose:
its first form here passed on a `Traceback` (a recipe that had dropped
`SOC_GATE=1`, so the bench could not find the netlist's D-SRAM) because it
only looked for the word `AssertionError`, which cocotb's own "install pytest
to enable better AssertionError messages" line also contains. It now matches
`AssertionError: transcript` and fails on any other reason.

## Known limits, restated

- **Zero-delay cell models.** The cells are FUNCTIONAL Verilog with
  `UNIT_DELAY=#0`: no delay, no timing, no SDF (#42). A pass says the logic is
  right cycle by cycle; it says nothing about how fast it is.
- **The SRAM is a stand-in, not the macro's model.** The pinned macro model
  does not elaborate in Icarus; the stand-in reproduces its behaviour and its
  header lists every difference (`check_sram_standin.py` keeps the two in
  step). The D-SRAM peek reads the stand-in's behavioural `mem` array, so the
  gate-level GPIO and timer results are read out of a model of a model.
- **The netlists the other three images ran on are not committed.** They are
  regenerable (`scripts/synth-soc-gate.sh`, 30 s an image, byte-for-byte for a
  given klt: echo gave `afcda557…` on each of the five syntheses in this
  session) and are tied to
  the committed netlist by the control above, but they exist only under
  `build/`. The committed netlist stays the banner one.
- **The proof covers combinational re-mappings only** (above).

## Out of scope, noted

SDF-annotated simulation (#42), the architecture tests at gate level, a
writable boot ROM. The pin drift (`PIN_KLT` 0.10.8 against a 0.9.2 committed
netlist) predates this record and is recorded here, not resolved: when the
committed netlist is regenerated with the pinned klt, `KLT_SPEC` in
`verification/Makefile` moves with it and `soc-gate-compare`'s control says so
until it does.

## CI

CI runs no `soc-gate` target (PDK cell models, the synthesis stack for the
scratch netlists, ten minutes for the banner). It runs the comparison tool's
test (`verification/tools/tests/test_compare_netlists.py`, synthetic netlists,
no PDK) and the four firmware tests on RTL with this same testbench code. The
proof tool's test needs Yosys and is local.
