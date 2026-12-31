# Work Log

Chronological record of merged PRs and closed issues, newest first.
Maintained by the Loom Guide role.

## Entries

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)

### 2026-12-30

- **Issue #357** (closed): Share Yosys hierarchy lookup for gap overflow and placement density
- **PR #361**: Share Yosys hierarchy lookup for gap overflow and placement density
- **Issue #343** (closed): Share one OpenROAD congestion-report parser across the region and gap tools
- **PR #360**: Share one strict congestion-report parser across the region and gap tools
- **PR #359**: docs: Guide document maintenance update

### 2026-12-29

- **PR #358**: chore(loom): resync installed Loom to v0.20.203
- **Issue #352** (closed): Test asynchronous rst_ni assertion during operation, including clock-gated sleep and SRAM writes
- **PR #356**: Test asynchronous rst_ni assertion during operation (#352)
- **Issue #69** (closed): T1 item 8 (characterization), first landing: per-row report skeleton with every unproduced figure marked not_measured
- **PR #354**: T1 item 8, first landing: characterization report skeleton and row check
- **PR #351**: chore(loom): resync installed Loom to v0.20.200
- **PR #350**: chore(loom): resync installed Loom to v0.20.199

### 2026-12-28

- **PR #349**: Revert PR #348: required main CI failed
- **PR #348**: chore(loom): resync installed Loom to v0.20.196

### 2026-12-27

- **PR #346**: chore(loom): resync installed Loom to v0.20.192

### 2026-12-26

- **PR #344**: chore(loom): resync installed Loom to v0.20.187
- **PR #342**: feat: record the twelve-hour launch of the soc_top run at placement_density 0.35: detailed route not converged
- **PR #341**: chore(loom): resync installed Loom to v0.20.186

### 2026-12-25

- **PR #340**: verification: run all four firmware tests on gate-level netlists (issue #333)
- **Issue #333** (closed): Run the echo, GPIO and timer firmware on the synthesized netlist, not only the banner
- **PR #338**: verification: DRC and LVS baseline for the pinned 2 KB SRAM macro
- **Issue #335** (closed): Record a DRC and LVS baseline for the pinned 2 KB SRAM macro before full-chip checks
- **PR #337**: verification: pre-route STA estimate at the slow and fast standard-cell corners
- **Issue #334** (closed): Estimate pre-route timing of the current netlist at the slow and fast standard-cell corners
- **PR #339**: chore(loom): resync installed Loom to v0.20.184

### 2026-12-24

- **PR #332**: refactor: share the LEF, margin and region-table helpers of the pnr analysis scripts
- **Issue #331** (closed): Deduplicate the LEF, margin and region-table helpers copied across the place-and-route analysis scripts
- **PR #329**: feat: record the soc_top place-and-route run at placement_density 0.35: global route 166 to 0
- **PR #328**: chore(loom): resync installed Loom to v0.20.176
- **Issue #325** (closed): Friction: klt tapcell places cells inside the macros[].keepout placement blockages klt writes
- **PR #324**: feat: measure place-stage cell fill of the soc_top strip and corridor
- **PR #322**: docs: name records 0004 and 0005 by filename in rvmodel_macros.h
- **Issue #147** (closed): Two decision records share the number 0004, so a bare "record 0004" citation is ambiguous

### 2026-12-22

- **PR #318**: fix: bound gap-overflow GCell pitch by the bbox, handle empty reports
- **PR #315**: docs: analyze the instruction-bank gap overflow from saved data
- **PR #316**: chore(loom): resync installed Loom to v0.20.165
- **PR #314**: chore(loom): resync installed Loom to v0.20.164
- **Issue #317** (closed): Report correct GCell coordinates for sparse congestion input and handle zero violations

### 2026-12-21

- **PR #312**: chore: pin klt 0.10.8 and record the soc_top routing retry

### 2026-12-20

- **PR #310**: feat: align soc_top macros to the GCell grid and record the attempt

### 2026-12-17

- **PR #308**: Bump Repo Skills 0.26.1 -> 0.29.20

### 2026-12-16

- **PR #307**: chore(loom): resync installed Loom to v0.20.144

### 2026-12-13

- **PR #304**: chore(loom): resync installed Loom to v0.20.125

### 2026-12-10

- **PR #302**: chore: remove the dangling worktree-return script from package.json
- **PR #300**: build(archtest): re-pin riscv-arch-test to 55b568d5 and carry the mtime guard (Part of #296)
- **Issue #290** (closed): Remove package.json: its one script, worktree:return, has pointed at a script Loom retired since 2026-11-01

### 2026-12-08

- **PR #299**: chore(loom): resync installed Loom to v0.20.112

### 2026-12-07

- **PR #297**: chore(loom): resync installed Loom to v0.20.108
- **PR #295**: docs: stop calling spec row 8a deferred in the T1 item-6 statement
- **PR #294**: chore(loom): resync installed Loom to v0.20.103
- **PR #292**: refactor: load UART shifter directly from the holding register
- **PR #291**: chore(loom): resync installed Loom to v0.20.101
- **PR #289**: refactor: narrow obi_xbar.rom_addr_o to the 10 bits boot_rom reads
- **Issue #293** (closed): Remove the stale "deferred" wording for row 8a from the item-6 statement: record 0004 ratified the row before the statement landed
- **Issue #227** (closed): Remove the unreachable UART transmit bypass at frame start
- **Issue #225** (closed): Remove the 22 dead bits of obi_xbar.rom_addr_o: boot_rom reads [11:2] only, and 23 cells (+152.65 um2) drive the rest into dangling wires

### 2026-12-05

- **PR #286**: chore(loom): resync installed Loom to v0.20.92
- **PR #283**: chore(loom): resync installed Loom to v0.20.87

### 2026-12-04

- **PR #279**: chore(loom): resync installed Loom to v0.20.84

### 2026-12-03

- **PR #273**: chore(loom): resync installed Loom to v0.20.78
- **PR #272**: docs: report all-pass ACT4 run in README and ROADMAP, re-attest item 10
- **Issue #269** (closed): Update README and ROADMAP with the all-pass ACT4 run and re-attest item 10
- **PR #270**: test: record the all-pass ACT4 run under the 0008 generator guard
- **Issue #49** (closed): T1 item 5: riscv-arch-test on the RTL SoC via klt functional-verification
- **PR #266**: fix: gate ACT4 mtime CSR reads in a pinned build copy
- **Issue #221** (closed): ACT4 Sm_mcsr_cntr-00 fails at the pinned commit: cp_mtime_write is generated for a DUT without a time CSR

### 2026-12-02

- **PR #260**: test: remove dead helper, unused locals and duplicate unmapped addresses
- **Issue #257** (closed): Remove dead test helper, unused locals, and duplicate UNMAPPED addresses across verification/

### 2026-12-01

- **PR #251**: docs: prune completed Now items and stale blockers from docs/ROADMAP.md
- **Issue #250** (closed): Remove stale completed items and self-contradictions from docs/ROADMAP.md
- **PR #246**: chore(loom): resync installed Loom to v0.20.59

### 2026-11-30

- **PR #241**: chore: resync installed Loom surfaces

### 2026-11-27

- **PR #239**: docs: record first ACT4 run in README and re-attest item 10
- **Issue #237** (closed): Update the README maturity status with the first ACT4 run
- **PR #231**: test: run the pinned riscv-arch-test (ACT4) suite on the SoC through klt functional-verification

### 2026-11-26

- **PR #235**: chore: ignore Loom's .loom/account-ranking.codex runtime file
- **Issue #233** (closed): .loom/account-ranking.codex is untracked in the main checkout and not ignored: check-main-clean.sh exits 3
- **PR #224**: fix: cite record 0004 item 2 for the no-1rw-view note, re-attest T1 item 1
- **Issue #169** (closed): Follow-on: Work identified in PR #163

### 2026-11-23

- **PR #217**: lock: drop the unfetched VLSIDA/OpenRAM pin and re-attest T1 item 1
- **Issue #122** (closed): Remove the unfetched VLSIDA/OpenRAM import from reuse.lock.json: candidate B was declined in record 0004
- **PR #215**: scripts: drop the non-gating Verilator lint from convert-cve2.sh, re-attest T1 item 1
- **Issue #132** (closed): Remove the no-op Verilator lint from scripts/convert-cve2.sh: it prints ok when Verilator is absent
- **PR #212**: chore: remove npm check scripts, point README at direct commands
- **Issue #103** (closed): Remove the npm check scripts: check:ci runs 4 of CI's 13 commands
- **PR #211**: fix: un-ignore record evidence logs under verification/records
- **Issue #162** (closed): Remove the repo-wide *.log ignore rule: it silently blocks record evidence, and four soc-pnr records cite a log it swallowed
- **PR #210**: docs: relabel PIN_RISCV_GCC_SHA256 as an unchecked provenance digest
- **Issue #159** (closed): Remove PIN_RISCV_GCC_SHA256, or say it is unchecked: the pin table advertises a tarball sha256 that nothing in the repo verifies
- **Issue #209** (closed): WORK_PLAN priority sections do not show holds, and hand-added *(held)* annotations are wiped on every regeneration

### 2026-11-20

- **PR #205**: chore: pin klt 0.9.2 and regenerate the signoff records
- **Issue #203** (closed): Bump PIN_KLT 0.9.1 -> 0.9.2 and regenerate the signoff records; report on #37 what the release does and does not change for the soc_top congestion

### 2026-11-18

- **PR #168**: refactor: narrow the UART TX shifter to 9 bits; bit 0 was write-only
- **Issue #153** (closed): Remove the dead tx_sh_q[0] bit in rtl/uart.sv: the start bit is driven directly, so bit 0 is never read
- **PR #198**: fix: exact-match the workflow concurrency contract in check_workflow_triggers
- **Issue #197** (closed): check_workflow_triggers.py: substring heuristics accept two merge-queue concurrency drift shapes
- **PR #195**: ci: declare merge_group and give each queue entry its own concurrency group
- **Issue #194** (closed): Merge queue: add the merge_group trigger and adapt the PR-metadata gates

### 2026-11-17

- **PR #191**: chore(loom): resync installed Loom to v0.19.1306
- **PR #188**: rtl: delete the dead per_gnt tie-off and re-cover the alternate SRAM depth
- **Issue #182** (closed): Two leftovers from dropping ISRAM_1RW: a dead per_gnt signal, and no remaining coverage for non-default ISRAM_AW/DSRAM_AW

### 2026-11-16

- **PR #184**: chore(loom): resync installed Loom to v0.19.1302

### 2026-11-15

- **PR #181**: rtl: drop the ISRAM_1RW single-port I-SRAM option and its dead grant/retry path
- **Issue #172** (closed): Remove the unratified ISRAM_1RW single-port I-SRAM option: sim-only, no macro view, ~130 LOC of rtl/test/lint
- **PR #179**: rtl: drop the instruction manager's unused write payload ports
- **Issue #161** (closed): Remove the dead instruction-side write channel: obi_xbar never reads i_be_i or i_wdata_i, and 36 tie cells exist only to feed them
- **PR #176**: rtl: alias soc_sram_i's off-port dout1 to bank_dout1[0] in the macro build, dropping 32 tie cells
- **Issue #173** (closed): USE_PORT1=0 macro build ties dout1 to 32 conb_1 cells (+120.12 um2) for an output no instance connects
- **PR #171**: rtl: gate soc_sram_i's port 1 behind USE_PORT1, dropping u_dsram's dead logic
- **Issue #149** (closed): u_dsram carries a dead bsel1 register and dout1 mux after the soc_sram_d removal: +1022 um2 pre-route
- **PR #163**: docs: cite record 0004 by filename at 9 of the 14 sites that named only the number
- **PR #160**: ci: extract the sv2v install and CVE2 convert prelude into one composite action
- **Issue #157** (closed): Dedupe .github/workflows/ci.yml: the sv2v install and CVE2 convert prelude is copied byte-for-byte into both jobs

### 2026-11-14

- **PR #165**: check: compare item-6 row class and reason against the hash-bound JSON
- **Issue #164** (closed): Remove the hand-maintained sync between the two item-6 statements: CI compares ids only, so the human-readable .md can contradict the hash-bound .json
- **PR #166**: refactor: factor the soc_top bench core into tests/lib, drop two dead counters
- **Issue #155** (closed): Remove the duplicate soc_top bench: test_boot.Soc and soc_bench.Soc reimplement one reset and D-SRAM preload, plus two write-only cycle counters
- **PR #158**: refactor: hoist the shared cocotb reset sequence and bus contract into tests/lib/obi_bench
- **Issue #154** (closed): Remove the duplicate soc_fabric bus driver: periph_bus.Bus reimplements the reset sequence and response contract that test_xbar.Fab already has
- **PR #150**: refactor(rtl): fold the OBI error responder into obi_xbar's own response flops
- **Issue #142** (closed): Remove rtl/obi_err_resp.sv: its grant is a constant and its error flag repeats what obi_xbar already registers
- **PR #152**: test: assert the granted store responded, and drop two dead xbar-test constructs
- **Issue #151** (closed): Tighten three weak spots in verification/tests/xbar/test_xbar.py
- **PR #148**: refactor: instantiate soc_sram_i with port 1 tied off, drop soc_sram_d
- **Issue #139** (closed): Remove rtl/soc_sram_d.sv: it is soc_sram_i with port 1 tied off, in both the behavioural and macro builds
- **PR #144**: docs: name the PIN_* variables in environment.md instead of copying values
- **Issue #137** (closed): Remove the hand-copied pin values and stale statements from docs/environment.md: scripts/setup-env.sh is the one source
- **PR #146**: docs: replace five README statements that records now contradict
- **Issue #141** (closed): Remove the stale statements from README.md, spec/README.md and layout/README.md: each contradicts a committed record

### 2026-11-13

- **PR #140**: docs: point item-10 regeneration at the cocotb venv on PATH
- **Issue #136** (closed): docs: manifests/README.md item 10 regeneration note omits putting the cocotb venv on PATH
- **PR #135**: docs: keep one complete CI inventory in verification/README.md
- **Issue #133** (closed): Remove two of the three prose lists of what CI runs: each copy omits steps ci.yml executes
- **PR #134**: chore: drop the SPICE harness .gitignore rules and fix the stale UART-page headers
- **Issue #131** (closed): Remove the SPICE sim/ harness rules from .gitignore and the stale UART-page comment in soc_fabric.sv
- **PR #130**: build: take the klt version in pnr-soc.sh from PIN_KLT
- **Issue #125** (closed): Remove the separate klt commit pin in scripts/pnr-soc.sh: release 0.9.1 contains it
- **PR #128**: refactor: move the T1 item-1 netlist freshness check onto klt's recorded record
- **Issue #126** (closed): Remove scripts/check-soc-netlist.py and flow/soc/synth.sha256: pinned klt 0.9.1 has the recorded freshness record
- **PR #129**: refactor: state each verification/Makefile guard once, pattern the periph tests
- **Issue #121** (closed): Dedupe verification/Makefile: the cocotb guard is copied 11 times and three periph recipes are identical
- **PR #124**: refactor(firmware): fold both ROM image builders onto one encoder
- **Issue #116** (closed): Merge the two firmware build scripts: firmware/soc/build.sh is a looped copy of firmware/boot/build.sh
- **PR #123**: docs: point the klt pin note at PIN_KLT instead of calling it a dev build
- **Issue #119** (closed): docs: correct the stale "klt pin is a development build" note in docs/environment.md
- **PR #114**: docs: check the pins after creating the venv in the README Reproduce block
- **Issue #112** (closed): README Reproduce block runs setup-env.sh --check before the venv that provides cocotb exists
- **PR #120**: ci: run the lint_rtl and setup-env --check exit-code tests in the lint job
- **Issue #117** (closed): Run test_lint_rtl.sh and test_setup_env_check.sh in CI: two exit-code tests nothing invokes
- **PR #118**: chore: pin klayout-tools to 0.9.1 and regenerate the signoff records
- **Issue #115** (closed): Bump PIN_KLT to 0.9.1 so attestation regeneration works through the documented uvx recipe
- **PR #111**: refactor(scripts): fold both reuse.lock fetchers onto one tested path
- **Issue #108** (closed): Merge the two reuse.lock fetch scripts: fetch-sram-macro.sh is an untested copy of fetch-cve2.sh
- **PR #110**: fix: fail the RTL lint on an empty tree and the env check on absent cocotb
- **Issue #106** (closed): Remove the bootstrap vacuous-pass branches: RTL lint passes on zero files, env check treats cocotb as optional
- **PR #105**: test(verification): check the SRAM stand-in against the pinned macro model
- **Issue #101** (closed): Check the SRAM stand-in simulation model against the pinned macro model
- **PR #107**: evidence: record the first pre-route klt sta estimate of the soc_top netlist
- **Issue #102** (closed): Pre-route klt sta estimate on the synthesized netlist, to answer Gate 2 of record 0001
- **PR #104**: docs: replace stale README status, ladder position and CI paragraph; re-attest item 10
- **Issue #100** (closed): README status and ladder position are stale: update them and re-attest T1 item 10
- **PR #99**: docs: roadmap as of 2026-11-13

### 2026-11-12

- **PR #97**: Bump Repo Skills 0.25.10 -> 0.26.1

### 2026-11-11

- **PR #95**: docs: record failed soc_top global-route attempts and congestion analysis

### 2026-11-07

- **PR #93**: Bump Repo Skills 0.25.1 -> 0.25.10

### 2026-10-31

- **PR #90**: Bump Repo Skills 0.24.7 -> 0.25.1
- **PR #87**: chore: drop tracked synth_result.json, default scratch result to flow/build
- **Issue #85** (closed): Remove flow/soc/synth_result.json: byte-identical duplicate of the committed synthesis record
- **PR #88**: build: reuse SOC_SRC in boot and boot-1rw sim targets
- **Issue #77** (closed): Dedupe verification/Makefile boot source lists (boot-1rw omits gpio/timer)
- **PR #84**: feat: synthesize soc_top with gate-level banner regression and T1 item 1 attestation
- **Issue #35** (closed): T1 item 1 (Design sources): synthesize soc_top to sky130_fd_sc_hd and attest RTL plus netlist
- **PR #82**: feat: add SoC firmware tests (banner, echo, GPIO, timer interrupt) and CI leg
- **Issue #48** (closed): T1 item 1: SoC firmware tests (banner, echo, GPIO, timer interrupt) and CI leg
- **PR #80**: ci: build pinned CVE2 core and run soc_top lint and boot tests
- **Issue #79** (closed): CI does not build or simulate soc_top (make boot, soc_top lint skipped)
- **Issue #34** (closed): T1 item 1 (Design sources): UART, GPIO and machine-timer RTL per spec/soc.md Peripherals, with tests
- **PR #78**: feat: add 8N1 UART peripheral and register-map record 0005
- **Issue #47** (closed): T1 item 1: UART RTL (8N1, baud divisor, TX/RX interrupt) with tests
- **PR #54**: feat(rtl): add peripheral window decoder, GPIO and machine timer
- **Issue #46** (closed): T1 item 1: peripheral window decoder, GPIO and machine timer RTL, register-map record, with tests

### 2026-10-30

- **PR #71**: test: record boot and boot-1rw simulation evidence
- **Issue #59** (closed): Run firmware boot at default and ISRAM_1RW=1 / 1024-word parameters once the converted CVE2 core is available
- **PR #73**: refactor: reuse soc_sram_d for ISRAM_1RW=1, drop duplicate soc_sram_i_1rw
- **Issue #72** (closed): Remove soc_sram_i_1rw: duplicate of soc_sram_d behavioural model

