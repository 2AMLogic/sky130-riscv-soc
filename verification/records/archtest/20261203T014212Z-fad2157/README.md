# archtest: riscv-arch-test (ACT4) on the SoC, every selected test passing (simulation)

Issue #49, the functional half of T1 item 5: riscv-arch-test at `9929db1c`
(run on `rtl/soc_top.sv` with the converted CVE2 `d7f21568`), recorded at
commit `fad2157`. **Simulation evidence only. It says nothing about timing.**

| Run | Result |
| --- | --- |
| `make -C verification archtest` (klt 0.9.2, Icarus 13.0, cocotb 2.0.1) | **132 of 132 passed, 0 failed, 0 skipped** (`report.json`, `results_icarus.xml`, `test_icarus.log`) |
| `make -C verification archtest-negative` | the corrupted reference result is rejected (`archtest-negative.json`, `negative-test_icarus.log`) |

**This record meets the issue's "all selected tests passed".** The one
failure of both November 26 runs, `priv/Sm/Sm_mcsr_cntr-00`, passes now that
`scripts/build-archtest.sh` applies the generator guard of
[decision record 0008](../../../../spec/decision-records/0008-archtest-mtime-csr-guard.md)
to its build copy. That patch is the operator's ruling on #221 (2026-12-02,
option b: a one-line local guard on top of the pinned commit, not a waiver).
All 132 tests selected in both November 26 runs ran to completion. The DUT
configuration matches the November 26 repeat run (`20261126T233012Z-ab320f4`).

Pass/fail is ACT4's self-check halt, as in the two earlier records;
[record 0007](../../../../spec/decision-records/0007-archtest-self-check-halt.md),
which lets `spec/soc.md` § Verification plan row 1 be read that way, is still
proposed.

## The three committed runs

| Record | Generator | Selected | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: | ---: |
| [20261126T222213Z-534a1a7](../20261126T222213Z-534a1a7/README.md) | as fetched at `9929db1c` | 132 | 131 | 1 | 0 |
| [20261126T233012Z-ab320f4](../20261126T233012Z-ab320f4/README.md) | as fetched at `9929db1c` | 132 | 131 | 1 | 0 |
| `20261203T014212Z-fad2157` (this one) | build copy with the 0008 guard | 132 | **132** | **0** | **0** |

The two November 26 runs stay as they were, so #40 can cite the result before
and after the patch. Reconciled against them and against the selection:

- `report.json` lists the same 132 tests, in the same order, as both earlier
  reports and as the selected list of
  `verification/tests/archtest/selection.txt` (klt names a test without its
  `.S`). The build regenerated that list from the patched generator and it did
  not differ from the committed one.
- One status changed: `priv/Sm/Sm_mcsr_cntr-00` failed in both earlier runs
  and passes here. The other 131 passed in all three runs.
- Compared by `image_sha256` with the `20261126T233012Z-ab320f4` manifest, 131
  of the 132 flattened images the bench loaded are byte-identical. Only the
  `priv/Sm/Sm_mcsr_cntr-00` image differs. (Every `elf_sha256` differs: the
  ELFs carry the build directory's absolute path in their DWARF line tables.)
- The SHA-256 digests for the RTL sources, converted core, testbench, DUT
  configuration and `selection.txt` match the November 26 repeat run
  (`20261126T233012Z-ab320f4`). The first run records different digests for
  `test_archtest.py` and `dut/sky130-riscv-soc.yaml`, and its manifest omits
  flattened-image hashes. Compared with the repeat run, the build script
  now applies the generator patch and `scripts/setup-env.sh` has an updated
  `--check-act4` preflight.

## The patch and its provenance

`provenance.json` → `generator_patch` holds the digests; `make.log` the
build's own output.

| What | Evidence |
| --- | --- |
| The fetched import is the pinned commit, unmodified | `make.log`: 4610 files fetched at `9929db1c`, every file and symlink verified against `reuse.lock.d/riscv-arch-test-9929db1c.json`; the fetched `Sm.py` hashes to that manifest's entry (`dde20761…`) |
| The patch is the authorized one | `scripts/patches/act4-9929db1c-mtime.patch` (`66631ae3…`): at `Sm.py:1480`, `#ifdef RVMODEL_MTIME_ADDRESS` becomes `#if defined(RVMODEL_MTIME_ADDRESS) && (defined(ZICNTR_SUPPORTED) \|\| defined(UDB_TIME_CSR_IMPLEMENTED))` |
| It is applied to a copy, once, before anything is generated | `build/archtest/source` is a fresh copy of the fetched tree; `make.log` shows `patching file generators/testgen/src/testgen/priv/extensions/Sm.py` before `uv sync`, `testgen` and `act`. Its `Sm.py` (`6208d620…`) differs from the fetched one by exactly that line. `reuse.lock.json` is unchanged, so a re-pin drops the patch |
| Sail and the DUT see the same generator | both the reference results and the DUT image come from `act` run inside that copy |
| The guard is false for this SoC | neither `ZICNTR_SUPPORTED` nor `UDB_TIME_CSR_IMPLEMENTED` is defined in the SoC's ACT4 configuration (`build/archtest/work/sky130-riscv-soc/env/rvtest_config.h`, `rvmodel_macros.svh`; `dut/rvmodel_macros.h`), while `RVMODEL_MTIME_ADDRESS` is |

## Effect on coverage

The generator emits 255 cases for `priv/Sm/Sm_mcsr_cntr-00`, numbered 296
through 550 in `build/archtest/source/tests/priv/Sm/Sm_mcsr_cntr-00.S`.

- **Compiled out:** cases 546 and 547, `cp_mtime_write` in both its bins. The
  case writes `mtime` (and `mtimeh`) through memory and reads them back through
  the `time` and `timeh` CSRs. CVE2 implements neither CSR, so the readback
  could never be checked on this core: on the SoC it trapped and left the
  register holding the timer's address, which is how case 547 failed on
  November 26 (#221). In the DUT ELF of this run (`elf_sha256` `a1168193…`) no
  `csrr*` to `time` or `timeh` remains, and the earlier failing instruction
  `0xc8102373` (`csrrs x6, timeh`) is gone.
- **Still exercised:** everything else in the test, including the cases after
  the guard: 548 `cp_mcycle_wraparound`, 549 `cp_minstret_wraparound` and 550
  `cp_mtime_wraparound`, which writes all-ones to the memory-mapped `mtime`
  and reads it back through memory. The `mcycle`, `minstret` and
  `mhpmcounter3..31` accesses of `cp_cntr_access` are all in the ELF. The test
  now reaches ACT4's pass halt, after 6248 clocks; on November 26 it halted
  with the fail code at case 547, three cases short of the end.
- **The memory-mapped `mtime` write of the removed case** is still covered by
  case 550 here and by the timer's own bench (`make periph`,
  `write_mtime_halves_and_carry`).

What the suite does not cover is unchanged from the earlier records: tests
ACT4 does not select (their reasons are in `selection.txt`), and the cases
inside selected tests that need a machine external or software interrupt.

## What ran

ACT4 selects 132 tests for the SoC's configuration. Each is one cocotb test in
`verification/tests/archtest/test_archtest.py`: the image is loaded into the
testbench-only 512 KB RAM, the SoC comes out of reset through a boot ROM that
jumps to the test's entry point, and ACT4's own self-check decides. The bench
refuses to run unless every image hashes to `manifest.json`. Every image's
reference results were produced by the Sail model of the same configuration
(`dut/sail.json`).

| Suite | Selected | Passed | Failed |
| --- | ---: | ---: | ---: |
| `priv/ExceptionsSm` | 4 | 4 | 0 |
| `priv/ExceptionsZc` | 1 | 1 | 0 |
| `priv/InterruptsSm` | 7 | 7 | 0 |
| `priv/Sm` | 27 | 27 | 0 |
| `rv32i/I` | 39 | 39 | 0 |
| `rv32i/M` | 8 | 8 | 0 |
| `rv32i/Misalign` | 9 | 9 | 0 |
| `rv32i/Zca` | 26 | 26 | 0 |
| `rv32i/Zicsr` | 6 | 6 | 0 |
| `rv32i/Zifencei` | 1 | 1 | 0 |
| `rv32i/Zmmul` | 4 | 4 | 0 |

26.2 ms of simulated time in 502 s of wall time; the longest test is
`priv/Sm/Sm_csr_ro-00` at 2.45 ms (about 122 000 clocks), so the bench's 50
million clock hang limit is some 400 times the longest test. `test_icarus.log`
holds the console transcript of every test, decoded from the SoC's UART: 132
read `RVCP-SUMMARY: TEST PASSED`.

The negative check ran first, from the same build: with the first reference
result of `rv32i/I/I-add-00.S` corrupted in memory, that test alone ran
(`archtest-negative.json`: one failed, the other 131 left out by the filter)
and halted with ACT4's fail code on test 1, the corrupted entry (`0x3d120729`
against `0x3d120728`). klt exited 3 for it, as the Makefile requires, and
GNU Make exited 0 for the whole command.

## What this record does and does not show

- It is ISA-conformance evidence for the core as the SoC wires it: through the
  OBI fabric, with the shipped UART as console and the shipped timer as the
  machine timer, on RTL under Icarus. It is not gate-level, timing or silicon
  evidence.
- The 132 passes are against reference results that ACT4 computed with Sail
  for this configuration; they say nothing about a configuration with a `time`
  CSR, for which the patched case would compile in.
- The pass criterion is the one record 0007 proposes; until that record is
  ratified, `spec/soc.md` § Verification plan row 1 reads as before.
- `--check` of the committed report is not available: klt 0.9.2's report
  schema (2) carries no source hashes. `provenance.json` records the sha256 of
  the request, every RTL source, the converted core, the bench, the patch and
  the build scripts instead, and the two reports' own hashes of their
  `results_icarus.xml`, `test_icarus.log` and `build_icarus.log` match the
  copies here.

## Files

| File | What it is |
| --- | --- |
| `provenance.json` | commit, tool versions, the command, input digests, the patch's provenance, the reconciliation with the baseline, result |
| `make.log` | the recorded command's output: toolchain check, verified fetches, the patch, the build, the negative check's verdict, the suite's report path |
| `request.json` | the `klt functional-verification` request, byte-identical to `verification/tests/archtest/fv_request.json` |
| `report.json` | klt's report for the suite (`--format json`) |
| `results_icarus.xml`, `test_icarus.log`, `build_icarus.log` | the suite's own results file, console transcript and build transcript |
| `manifest.json` | the 132 images the bench loaded, each with its image's and ELF's sha256 |
| `archtest-negative.json` | klt's report for the negative check |
| `negative-results_icarus.xml`, `negative-test_icarus.log`, `negative-build_icarus.log` | the negative check's results file, console transcript and build transcript |

Re-run from the repository root at this commit with the ACT4 toolchain
(`scripts/setup-env.sh --check-act4`): `make -k -C verification
archtest-negative archtest ARCHTEST_REPORT="$PWD/report.json"`. On a dispatch
worker that took about 14 minutes: five to build, nine to run.
