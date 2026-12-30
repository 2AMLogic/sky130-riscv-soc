# verification

Testbenches, the evidence-record trail and the checks that keep both valid.
Verification is the product: no claim without a testbench committed here with a
cold-start command a third party can run.

| Path | Holds |
| --- | --- |
| `Makefile`, `cocotb.mk` | the single runner entry point (cocotb + Icarus Verilog) |
| `tests/soc/` | SoC firmware tests (`make soc`): banner, UART echo, GPIO toggle/readback and timer interrupt on `firmware/soc/*.hex`; `make soc-negative` checks a perturbed golden transcript fails. The same four tests run on gate-level netlists (`make soc-gate`, below). `test_reset.py` is separate: asynchronous reset during operation (`make soc-reset`, below) |
| `tests/boot/` | SoC top boot test (`make boot`): CVE2 + fabric run `firmware/boot`; needs the converted core |
| `tests/archtest/` | the riscv-arch-test (ACT4) suite on the SoC (`make archtest`): `test_archtest.py` is one cocotb test per selected ACT4 image, `soc_top_archtest.sv` the testbench top, `fv_request.json` the `klt functional-verification` request, `dut/` the SoC's ACT4 configuration (UDB config, linker script, RVMODEL macros, Sail model) and `selection.txt` the generated list of the selected tests and of every other candidate with the reason it is skipped. The images are built, not checked in (`scripts/build-archtest.sh`); needs the ACT4 toolchain |
| `tests/<name>/` | one directory per testbench (DUT sources + cocotb module); `tests/xbar/` holds the fabric and reset-synchroniser tests, `tests/periph/` the GPIO, timer and peripheral-window decode tests |
| `tests/lib/` | not a testbench: the shared bench cores every testbench may import -- `obi_bench.py` (one definition of the `soc_fabric`/peripheral reset-clocking sequence and of the request/accept/response contract) and `soc_top_bench.py` (one definition of the `soc_top` clock, reset, D-SRAM result-block peek and preload, shared by `tests/boot` and `tests/soc`; with `SOC_GATE=1` the peek reads the SRAM stand-in's memory instead of `soc_sram_i.mem`). `cocotb.mk` puts it on `PYTHONPATH` after `TESTDIR`; testbenches still cannot import each other |
| `models/` | `sky130_sram_2kbyte_1rw1r_32x512_8_standin.v`, the Icarus-simulable stand-in `make soc-gate` uses in place of the pinned macro model; its header lists every difference |
| `tools/compare_netlists.py` | compares two Yosys-written netlists module by module -- declaration text, the multiset of instances (cell type and pin-to-net connections), and their order -- so an instance-emission-order difference is not read as a circuit change (stdlib only)
| `tools/prove_netlist_differences.py` | takes every module `compare_netlists.py` left `differs` to Yosys `equiv` against the Liberty cell functions: proven equivalent, or unproven and the run fails (needs Yosys)
| `tools/reset_negative.py` | judges one `make soc-reset-negative` control: the simulation must fail, on the named assertion, after the checkpoints that make the failure meaningful |
| `tools/lint_records.py` | linter for `records/` (stdlib only) |
| `tools/check_sram_standin.py` | fails unless the SRAM stand-in differs from the pinned macro model (sha256 against `reuse.lock.json`) only in the ways its `ALLOWED_EDITS` list documents |
| `tools/lint_rtl.sh` | Verilator lint over `../rtl/`; fails if that tree holds no sources |
| `tools/archtest_select.py` | the tests ACT4 selects for the SoC configuration and, for every other candidate, the select_tests criteria it fails; run inside riscv-arch-test's Python environment by `scripts/build-archtest.sh` |
| `tools/archtest_manifest.py` | turns an ACT4 build into `build/archtest/manifest.json` for the bench (images, RAM, halt codes); refuses a build whose selection differs from the committed `tests/archtest/selection.txt`, or that is inconsistent with the request or the linker script |
| `tools/tests/` | good and bad record fixtures, the tools' own fixture tests, and exit-code tests for the check scripts (`test_lint_rtl.sh`, `test_setup_env_check.sh`, `test_fetch_cve2.sh`) |
| `records/` | append-only evidence; layout in [`records/README.md`](records/README.md) |

## Cold start

Needs `iverilog` 13.0 and `cocotb` 2.0.1 (pins in
[`../scripts/setup-env.sh`](../scripts/setup-env.sh), the one pin source).

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1
. .venv/bin/activate
make -C verification xbar       # fabric + reset-synchroniser tests; fails if cocotb is missing
make -C verification periph     # GPIO, timer and peripheral-window decode tests
```

Adding a testbench: put it in `tests/<name>/` and add a target to the
`Makefile` that sets `TESTDIR`, `TOPLEVEL`, `MODULE` and `VERILOG_SOURCES`.
Drive reset through `obi_bench.reset_dut` (or, for a `soc_top` DUT, build on
`soc_top_bench.SocTop`) rather than reimplementing the sequence, and state the
bus timing by referring to `tests/lib/obi_bench.py` instead of restating it, so
there stays one copy to keep true.

## Asynchronous reset during operation

```
make -C verification soc-reset                    # seeds 1 2 3 4 5, about 4 min
make -C verification soc-reset RESET_SEEDS=3      # replay one seed
make -C verification soc-reset-negative           # both negative controls, under a minute
```

Needs what `make soc` needs. The DUT is the unmodified RTL running
`firmware/soc/reset.hex` (UART TX and RX, GPIO, SB/SH/SW to both SRAMs, WFI).
For each seed, `rst_ni` is driven low between clock edges during ROM fetch,
UART TX, UART RX, GPIO drive, gated WFI sleep and full and partial SRAM writes
(before and after the SRAM takes them), each as a sub-cycle pulse and as a hold
over several edges. A condition and pulse class with no hit fails the run. The
checks are listed in `tests/soc/test_reset.py`. The JSON report (hit counts,
canaries, write observations, verdict) is written to
`sim_build/soc_reset/report.json` (`RESET_REPORT` to change it). Recorded runs
are under `records/soc-reset/`.

**Limits.** This is zero-delay RTL with behavioural SRAMs, so it covers logical
behaviour only. It cannot establish physical torn-write behaviour, reset
recovery/removal timing or metastability, and it says nothing about the macro
build or a netlist. An `unchanged` result for a write still on the port means
the RTL withdraws the request before the clock edge, not that a physical SRAM
is safe against reset near that edge.

## Architecture tests (`riscv-arch-test`, ACT4)

The ISA conformance suite of spec/soc.md § Verification plan row 1. It stays
local: besides the klt, Icarus and cocotb the other targets need, it takes
Sail, a newer RISC-V GCC, Ruby with the `udb` gems and `uv`, and CI has none
of those four. Check the host with `scripts/setup-env.sh --check-act4`, then:

```
make -C verification archtest            # build the images, run the suite, print klt's report
make -C verification archtest ARCHTEST_REPORT=report.json   # the same run, the JSON report written to a file
make -C verification archtest-negative   # one corrupted reference result must fail its test
```

When a test fails, klt exits 3 and GNU Make exits 2.

`make archtest` is the cold start: `scripts/build-archtest.sh` fetches
riscv-arch-test at the commit pinned in `reuse.lock.json` (every file verified
against `reuse.lock.d/`), generates the tests, builds the self-checking ELFs
ACT4 selects for the SoC (`tests/archtest/dut/` is the configuration; Sail
produces the reference results), and writes `build/archtest/` — nothing is
checked in except `tests/archtest/selection.txt`, the selected tests and the
reason every other candidate is skipped, which the build regenerates and
refuses to differ from. At the pinned commit the build then applies
`scripts/patches/act4-55b568d5-mtime.patch` to its copy of the tree before
generating anything: ACT4's generator reads `mtime` back through the `time`
CSR for any DUT with an `mtime` address, and CVE2 has no `time` CSR
([decision records 0008](../spec/decision-records/0008-archtest-mtime-csr-guard.md) and [0009](../spec/decision-records/0009-archtest-mtime-csr-guard-55b568d5.md)).
The fetched import is never edited, so a re-pin drops the patch. The suite then runs through `klt functional-verification` at
`PIN_KLT`: the executable selected by `KLT` (default `klt` on `PATH`) must match the pin and its Python must import
cocotb (a worktree-local venv with both, first on `PATH`, as the records
describe). The target takes about seven minutes on a dispatch worker: two to
build, five to run.

How the tests reach the SoC, and why the result is what it is, is in the
record under `records/archtest/` (its `README.md`); `tests/archtest/test_archtest.py`'s
and `soc_top_archtest.sv`'s headers describe the testbench. In short: the DUT
is `rtl/soc_top.sv` with its instruction SRAM elaborated 512 KB deep
(testbench-only, behind the fabric) and a boot ROM that jumps to the test;
pass/fail is ACT4's own self-check halt, read from the D-SRAM. The recorded
result is 132 of 132 selected tests passing
(`records/archtest/20261203T014212Z-fad2157`); the two records of 2026-11-26,
from before the patch, hold the runs with one failure.

## Post-synthesis regression (gate level)

`spec/soc.md`'s verification plan asks for the same firmware on the
post-synthesis netlist as on the RTL. `make -C verification soc-gate` runs all
four firmware tests that way (issue #333; the banner alone before it):

| test | netlist | how the netlist is had |
| --- | --- | --- |
| banner | `netlist/soc_top_synth.v`, the committed one | it carries the banner image from synthesis (`flow/soc/synth_request.json`) |
| echo, GPIO, timer | `build/soc_gate/<image>/out/soc_top_synth.v` | `scripts/synth-soc-gate.sh`: the same flow with only `SOC_ROM_HEX` changed, re-synthesized by the target into the git-ignored `build/` |

```
make -C verification soc-gate            # the four tests on netlists; about 10 min, nearly all of it the banner (17 bytes at 434 clocks a bit)
make -C verification soc-gate-negative   # the banner's expected first byte perturbed must fail the transcript comparison, on the committed netlist
make -C verification soc-gate-compare    # the scratch netlists against the committed one, module by module (about 2 min)
make -C verification soc-gate-echo       # one image on its netlist
```

Needs what `soc` needs plus the PDK's `sky130_fd_sc_hd` Verilog cell models,
and for the scratch netlists Yosys, sv2v, the SRAM-macro Liberty and klt through
`uvx` at `KLT_SPEC` (default `klayout-tools==0.9.2`, see below). The committed
netlist, `attest/` and `evidence/` are never touched by these targets. On a
dispatch worker run with `TMPDIR` unset: `klt synthesize` deadlocks in Yosys'
abc pass under the loom sandbox `TMPDIR`, as every `records/soc-synth/`
provenance notes.

**How the GPIO and timer tests read the netlist.** They check their results
in D-SRAM words. On the netlist the D-SRAM is four macro stand-ins
(`u_fabric.u_dsram.g_bank[k].u_macro`); the result block is the first 512
words, bank 0, so `soc_top_bench.SocTop` reads them out of that stand-in's
`mem` array. No assertion is skipped: the signal word, the readbacks, the
interrupt count, `mcause` and the handler-entry latency are the same checks on
both. Under Icarus nothing below that escaped instance name can be looked up
by name, which is why the bench finds it by iterating the D-SRAM's children.

**`KLT_SPEC`, and why it is not `PIN_KLT`.** The committed netlist was
synthesized by klt 0.9.2 (PR #205). `PIN_KLT` has moved on since, and the
pinned klt maps the same inputs to a different netlist (0.10.8: 123 836 lines
against 145 390, fewer `conb_1` tie cells), so it no longer reproduces the
committed one. `soc-gate-compare` holds each scratch netlist against the
committed netlist, which only a scratch netlist from the same klt can stand up
for; hence the default. When `netlist/soc_top_synth.v` is regenerated with the
pinned klt, move `KLT_SPEC` to it.

**What `soc-gate-compare` checks.** `tools/compare_netlists.py` compares
module by module: the declaration text, the multiset of instances (cell type
and pin-to-net connections) and their order, so a module whose instances are
emitted in another order is `order-only`, not `differs`. First the control: the
banner scratch netlist against the committed netlist, every module. Then each
other image against the banner scratch netlist, where `boot_rom` is the one
module that may differ. Any other module that differs goes to
`tools/prove_netlist_differences.py` (Yosys `equiv_make` / `equiv_simple` /
`equiv_induct` over the Liberty cell functions); one left unproven fails the
target. The proof covers combinational logic: the Liberty gives the sequential
cells no function, so a re-mapped module with registers is reported, never
passed. The one klt-0.9 path klt 0.10 no longer writes -- the sv2v scratch
directory inside function-argument wire names -- is normalised away.

The record of the first full run, with the per-module tables, the proof logs
and the four gate-level runs, is
[`records/soc-synth/20261225T203000Z-924c1b6/`](records/soc-synth/20261225T203000Z-924c1b6/README.md).
Its stated limits, repeated here:
the cell models are zero-delay functional models (no timing is checked), and
the SRAM is the stand-in, not the macro's own model.

## What CI runs, and what stays local

This is the one complete list of what CI runs; `README.md` and the `ci.yml`
header point here rather than repeating it, so a new or changed CI step is
added here and nowhere else. Every command the two jobs of
`.github/workflows/ci.yml` (on pull requests, merge-group queue entries and
`main`) run, in order, paths
relative to the repository root:

| Job | Runs | What it covers |
| --- | --- | --- |
| `lint` | `apt-get install -y verilator iverilog` | Verilator for RTL lint; Icarus because the CVE2 convert smoke test elaborates with it |
| `lint` | `verification/tools/lint_records.py`, `verification/tools/tests/test_lint_records.py` | the record linter over `records/`, and its good/bad fixture test |
| `lint` | `verification/tools/tests/test_pnr_congestion_by_region.py` | table binning and JSON macro attribution for a GCell in a wide keep-out; an empty report and rejection of an incomplete violation record |
| `lint` | `verification/tools/tests/test_pnr_gap_overflow.py` | gap tabulation from a saved congestion report: edge classes, pin sides, net kinds, and the recorded totals of the committed baseline report |
| `lint` | `verification/tools/tests/test_pnr_place_density.py` | per-bin standard-cell fill of a placed DEF on a fixture: the available area after a placement blockage, clipping at bin and region edges, cell kinds against the netlist and the DEF flags, module attribution, and the refusal of an unparsed DEF |
| `lint` | `verification/tools/tests/test_pnr_detailed_route_trace.py` | the detailed-route trace of a route-stage log on a fixture: completed and interrupted iterations, the per-iteration type and layer breakdown into JSON and CSV, and the refusal of a `Viol/Layer` table that does not sum to its `DRT-0199` count |
| `lint` | `verification/tools/tests/test_fetch_cve2.sh` | the CVE2, SRAM and ACT4 importers against local fixtures, including archive member types and staging cleanup |
| `lint` | `verification/tools/tests/test_lint_rtl.sh`, `verification/tools/tests/test_setup_env_check.sh` | `lint_rtl.sh` on an empty `rtl/` tree, the cocotb preflight, and ACT4 checks for the selected klt executable and matching toolchain pins |
| `lint` | `verification/tools/tests/test_archtest_manifest.py` | the ACT4 manifest tool with faked inputs: a consistent build becomes a manifest, and each inconsistency the tool promises to refuse fails naming its cause |
| `lint` | `verification/tools/check_workflow_triggers.py`, `verification/tools/tests/test_check_workflow_triggers.py` | the workflow triggers satisfy the merge-queue contract — `merge_group` declared with no path filters, each queue entry its own concurrency group, never cancelled — and its fixture test |
| `lint` | `verification/tools/check_soc_rows.py`, `verification/tools/tests/test_check_soc_rows.py` | the spec row projections match `spec/soc.md`, and its fixture test |
| `lint` | `verification/tools/check_characterization.py`, `verification/tools/tests/test_check_characterization.py` | `characterization/rows.json` has exactly one entry per spec row id and every cited record exists at the stated commit; every figure slot is still `not_measured` (until #353); `report.md` is generated from it; and its failure test |
| `lint` | `verification/tools/tests/test_compare_netlists.py` | the per-module netlist comparison on synthetic netlists: identical, order-only, differs, missing, `--allow-differ`, and the sv2v scratch-directory normalisation |
| `lint` | `scripts/fetch-sram-macro.sh`, `verification/tools/check_sram_standin.py`, `verification/tools/tests/test_check_sram_standin.py` | the SRAM stand-in against the pinned macro views (fetched hash-verified), and its fixture test |
| `lint`, `sim` | sv2v at `PIN_SV2V` (sha256 `PIN_SV2V_SHA256` in `scripts/setup-env.sh`) | the pinned converter, downloaded and hash-checked per job; both jobs run it from the one shared composite action, `.github/actions/cve2-core` |
| `lint`, `sim` | `scripts/fetch-cve2.sh`, `scripts/convert-cve2.sh` | the second step of that same shared action: the pinned CVE2 core, hash-verified against `reuse.lock.json` and converted on every run; the converted output is never checked in |
| `lint` | `LINT_REQUIRE_CORE=1 verification/tools/lint_rtl.sh` | RTL lint with `rtl/soc_top.sv` included |
| `sim` | `apt-get install -y iverilog`, then `cocotb==PIN_COCOTB` in a venv | Icarus from the runner image; cocotb at `PIN_COCOTB` in `scripts/setup-env.sh` |
| `sim` | `make -C verification xbar` | OBI crossbar, fabric and reset-synchroniser tests |
| `sim` | `make -C verification periph` | GPIO, timer, UART and peripheral-window decode tests |
| `sim` | `make -C verification boot` | SoC top boot test |
| `sim` | `make -C verification soc`, `make -C verification soc-negative` | SoC firmware tests, and the perturbed-transcript negative check |

What the commands alone do not say: the stand-in check is what keeps the
gate-level runs (`make soc-gate`, below) honest, because they simulate the netlist against
`models/…_standin.v` rather than the macro model, so if the `reuse.lock.json`
pin moves or the stand-in is edited, CI fails instead of passing against a
model that no longer matches the macro. `LINT_REQUIRE_CORE=1` is what makes a
missing core fail rather than skip. The boot run uses the checked-in
`firmware/boot/boot_rom.hex`.

The `soc` images (`firmware/soc/*.hex`) are checked in and CI simulates them as they are, so CI needs no
RISC-V compiler. `firmware/soc/build.sh --check` (pinned xPack GCC, local) rebuilds them and compares.

The PDK-heavy legs stay **local**, run by hand and recorded under `records/`:
synthesis, the post-synthesis regression, pre-route STA, place-and-route, DRC
and LVS (they need the pinned sky130 PDK, Yosys, OpenROAD and `klt`; see
[`../docs/environment.md`](../docs/environment.md)). CI does not check them, so
a green CI says nothing about timing or layout. In particular CI runs no
`soc-gate` target: besides the PDK cell models the scratch netlists need the
whole synthesis stack, and the banner alone is about ten minutes. What CI still
covers of the gate level is the comparison and proof tooling that does not
need the PDK (`test_compare_netlists.py`); the four firmware tests themselves
are covered on RTL (`make soc`), which is the same testbench code.

| Local leg | Command | Records under |
| --- | --- | --- |
| synthesis | `scripts/synth-soc.sh` | `records/soc-synth/` |
| post-synthesis regression | `make -C verification soc-gate`, then `soc-gate-negative`; `make -C verification soc-gate-compare` | `records/soc-synth/` |
| `test_prove_netlist_differences.py` | `python3 -I verification/tools/tests/test_prove_netlist_differences.py` (needs Yosys) | the proof tool's own test |
| pre-route STA | `scripts/fetch-sram-macro.sh` then `klt sta flow/soc/sta_preroute_request.json --format json` | `records/soc-sta-preroute/` |
| place-and-route | `scripts/pnr-soc.sh`; `scripts/pnr_place_density.py PLACE.def NETLIST.v LEF…` measures a place-stage DEF | `records/soc-pnr/` |
| architecture tests | `make -C verification archtest` (ACT4 toolchain, see above) | `records/archtest/` |

Pre-route STA times `netlist/soc_top_synth.v` directly (`klt sta`'s DEF-free
`verilog` mode) at `tt_025C_1v80` against a liberty wire-load model: a
netlist-level estimate with no placement, clock tree or routing. It is never a
signoff Fmax.
