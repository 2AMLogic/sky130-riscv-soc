# Single runner entry point for the cocotb + Icarus harness.
#
#   make -C verification xbar       OBI crossbar/decode + reset synchroniser tests
#   make -C verification periph    UART, GPIO, timer and peripheral-window decode tests
#   make -C verification soc        firmware tests on the SoC: banner, echo, GPIO, timer
#                                   interrupt (checked-in firmware/soc/*.hex; needs the
#                                   same converted CVE2 as boot, no RISC-V compiler)
#   make -C verification soc-negative  the banner test with one expected byte perturbed must fail
#   make -C verification soc-reset  asynchronous rst_ni assertion while firmware/soc/reset.hex runs,
#                                   five seeds (RESET_SEEDS="3" replays one)
#   make -C verification soc-reset-negative  its two negative controls must each fail by name
#   make -C verification soc-gate   the four firmware tests on gate-level netlists
#                                   (banner on netlist/soc_top_synth.v, the others on
#                                   scratch netlists from scripts/synth-soc-gate.sh) with
#                                   sky130_fd_sc_hd cell models and the macro stand-in
#   make -C verification soc-gate-negative  the banner test with one expected byte perturbed
#                                   must fail on the committed netlist
#   make -C verification soc-gate-compare   the scratch netlists against the committed one,
#                                   module by module (Yosys proves any other difference)
#   make -C verification boot       SoC top boots firmware/boot (needs build/cve2/cve2_top.v:
#                                   scripts/fetch-cve2.sh && scripts/convert-cve2.sh)
#   make -C verification archtest   ACT4 architecture tests on the SoC, one cocotb test per
#                                   selected image, through klt functional-verification (needs
#                                   the ACT4 toolchain; scripts/build-archtest.sh builds the images)
#   make -C verification archtest-negative  one corrupted reference result must fail its test
#
# A new test directory under tests/<name>/ adds a target by setting the three
# variables below.
# Needs cocotb (pinned in ../scripts/setup-env.sh) and iverilog on PATH.
# Fails, rather than skips, when cocotb is missing.

SIM ?= icarus
export PYTHON_BIN ?= python3
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))

RTL := $(abspath $(ROOT)/../rtl)

# Guards, stated once and used as a recipe line: every cocotb target starts with
# $(CHECK_COCOTB), and one elaborating soc_top adds $(CHECK_CVE2). Fail, not skip.
define CHECK_COCOTB
@$(PYTHON_BIN) -c 'import cocotb' || { echo "cocotb not importable: see verification/README.md" >&2; exit 1; }
endef

define CHECK_CVE2
@test -r $(CVE2_V) || { echo "$(CVE2_V) missing: run scripts/fetch-cve2.sh && scripts/convert-cve2.sh" >&2; exit 1; }
endef

.PHONY: xbar xbar-fabric xbar-rst
xbar: xbar-fabric xbar-rst

FABRIC_SRC := $(RTL)/obi_xbar.sv $(RTL)/boot_rom.sv $(RTL)/soc_sram_i.sv $(RTL)/uart.sv $(RTL)/gpio.sv $(RTL)/timer.sv $(RTL)/soc_fabric.sv

# 16-word ROM image for the fabric test (0xB0070000 + i; test_xbar.py ROM_IMG), generated.
XBAR_ROM_HEX := $(ROOT)/sim_build/xbar_rom.hex

$(XBAR_ROM_HEX): Makefile
	@mkdir -p $(dir $@)
	@i=0; while [ $$i -lt 16 ]; do printf '%08x\n' $$((0xB0070000 + i)); i=$$((i + 1)); done > $@

xbar-fabric: $(XBAR_ROM_HEX)
	$(CHECK_COCOTB)
	$(MAKE) -f $(ROOT)/cocotb.mk \
	    TESTDIR=$(ROOT)/tests/xbar TOPLEVEL=soc_fabric MODULE=test_xbar \
	    VERILOG_SOURCES="$(FABRIC_SRC)" \
	    PLUSARGS=+rom_hex=$(XBAR_ROM_HEX) \
	    SIM_BUILD=$(ROOT)/sim_build/xbar

xbar-rst:
	$(CHECK_COCOTB)
	$(MAKE) -f $(ROOT)/cocotb.mk \
	    TESTDIR=$(ROOT)/tests/xbar TOPLEVEL=rst_sync MODULE=test_rst_sync \
	    VERILOG_SOURCES=$(RTL)/rst_sync.sv \
	    SIM_BUILD=$(ROOT)/sim_build/rst_sync

# uart, gpio and timer differ only in the name (tests/periph/test_<name>.py over
# rtl/<name>.sv). periph-decode stays separate: it elaborates the whole fabric.
PERIPH_TESTS := uart gpio timer

.PHONY: periph periph-decode $(addprefix periph-,$(PERIPH_TESTS))
periph: $(addprefix periph-,$(PERIPH_TESTS)) periph-decode

$(addprefix periph-,$(PERIPH_TESTS)): periph-%:
	$(CHECK_COCOTB)
	$(MAKE) -f $(ROOT)/cocotb.mk \
	    TESTDIR=$(ROOT)/tests/periph TOPLEVEL=$* MODULE=test_$* \
	    VERILOG_SOURCES=$(RTL)/$*.sv \
	    SIM_BUILD=$(ROOT)/sim_build/periph_$*

periph-decode: $(XBAR_ROM_HEX)
	$(CHECK_COCOTB)
	$(MAKE) -f $(ROOT)/cocotb.mk \
	    TESTDIR=$(ROOT)/tests/periph TOPLEVEL=soc_fabric MODULE=test_decode \
	    VERILOG_SOURCES="$(FABRIC_SRC)" \
	    PLUSARGS=+rom_hex=$(XBAR_ROM_HEX) \
	    SIM_BUILD=$(ROOT)/sim_build/periph_decode

CVE2_V := $(abspath $(ROOT)/../$(or $(CVE2_BUILD_REL),build/cve2))/cve2_top.v
BOOT_HEX := $(abspath $(ROOT)/../firmware/boot/boot_rom.hex)

.PHONY: boot
boot:
	$(CHECK_COCOTB)
	$(CHECK_CVE2)
	$(MAKE) -f $(ROOT)/cocotb.mk \
	    TESTDIR=$(ROOT)/tests/boot TOPLEVEL=soc_top MODULE=test_boot \
	    VERILOG_SOURCES="$(SOC_SRC)" \
	    PLUSARGS=+rom_hex=$(BOOT_HEX) \
	    SIM_BUILD=$(ROOT)/sim_build/boot

# SoC firmware tests (issue #48): one simulation per ROM image firmware/soc/<name>.hex,
# because the image is fixed at elaboration (+rom_hex). The images are checked in;
# `firmware/soc/build.sh --check` (needs the pinned RISC-V GCC) verifies them locally.
SOC_SRC := $(FABRIC_SRC) $(RTL)/rst_sync.sv $(CVE2_V) $(RTL)/soc_top.sv
SOC_TESTS := banner echo gpio timer

.PHONY: soc soc-negative $(addprefix soc-,$(SOC_TESTS))
soc: $(addprefix soc-,$(SOC_TESTS))

$(addprefix soc-,$(SOC_TESTS)): soc-%:
	$(CHECK_COCOTB)
	$(CHECK_CVE2)
	$(MAKE) -f $(ROOT)/cocotb.mk \
	    TESTDIR=$(ROOT)/tests/soc TOPLEVEL=soc_top MODULE=test_$* \
	    VERILOG_SOURCES="$(SOC_SRC)" \
	    PLUSARGS=+rom_hex=$(abspath $(ROOT)/../firmware/soc/$*.hex) \
	    SIM_BUILD=$(ROOT)/sim_build/soc_$*

# The transcript comparison must be able to fail: perturb the expected banner's first byte.
soc-negative:
	@rm -rf $(ROOT)/sim_build/soc_banner
	@if SOC_PERTURB=1 $(MAKE) soc-banner >$(ROOT)/sim_build/soc-negative.log 2>&1; then \
	    echo "soc-negative: the perturbed transcript was accepted" >&2; exit 1; \
	else grep -m1 'AssertionError' $(ROOT)/sim_build/soc-negative.log; echo "soc-negative: perturbed transcript rejected, as required"; fi

# Asynchronous reset during operation (issue #352, tests/soc/test_reset.py).
# RESET_SEEDS picks the seeds; the JSON report (hit counts, canaries, write
# observations, verdict) goes to RESET_REPORT.
RESET_SEEDS ?= 1 2 3 4 5
RESET_BUILD := $(ROOT)/sim_build/soc_reset
RESET_REPORT ?= $(RESET_BUILD)/report.json

# cocotb.mk on the reset test: $1 sources, $2 sim_build.
define RESET_MAKE
$(MAKE) -f $(ROOT)/cocotb.mk \
    TESTDIR=$(ROOT)/tests/soc TOPLEVEL=soc_top MODULE=test_reset \
    VERILOG_SOURCES="$(1)" \
    PLUSARGS=+rom_hex=$(abspath $(ROOT)/../firmware/soc/reset.hex) \
    SIM_BUILD=$(2)
endef

.PHONY: soc-reset soc-reset-negative
soc-reset:
	$(CHECK_COCOTB)
	$(CHECK_CVE2)
	@mkdir -p $(dir $(RESET_REPORT))
	@rm -f $(RESET_REPORT)
	RESET_SEEDS="$(RESET_SEEDS)" RESET_NEG= RESET_REPORT=$(abspath $(RESET_REPORT)) \
	    $(call RESET_MAKE,$(SOC_SRC),$(RESET_BUILD))

# Control 1 builds a scratch gpio.sv whose output and direction registers are
# cut off from reset (cleared once at time zero instead, so boot still passes);
# the sed must change exactly those lines. Control 2 runs the unmodified RTL and
# the bench stops the core from fetching again after a reset in gated sleep.
# rtl/ is never edited. tools/reset_negative.py accepts only the named failure.
NEG_GPIO := $(RESET_BUILD)_neg_outreset/gpio.sv

soc-reset-negative:
	$(CHECK_COCOTB)
	$(CHECK_CVE2)
	@rm -rf $(RESET_BUILD)_neg_outreset $(RESET_BUILD)_neg_noreboot
	@mkdir -p $(RESET_BUILD)_neg_outreset $(RESET_BUILD)_neg_noreboot
	@sed -e "/^      out_q      <= 8'h0;$$/d" -e "/^      dir_q      <= 8'h0;$$/d" \
	    -e "s/^endmodule$$/  initial begin out_q = 8'h0; dir_q = 8'h0; end\nendmodule/" $(RTL)/gpio.sv > $(NEG_GPIO)
	@test $$(diff $(RTL)/gpio.sv $(NEG_GPIO) | grep -c '^<') -eq 2 || \
	    { echo "soc-reset-negative: rtl/gpio.sv changed; update the mutation" >&2; exit 1; }
	@for c in outreset noreboot; do \
	    b=$(RESET_BUILD)_neg_$$c; \
	    if [ $$c = outreset ]; then src="$(subst $(RTL)/gpio.sv,$(NEG_GPIO),$(SOC_SRC))"; else src="$(SOC_SRC)"; fi; \
	    rc=0; RESET_SEEDS=1 RESET_NEG=$$c RESET_REPORT=$$b/report.json \
	        $(call RESET_MAKE,$$src,$$b) >$$b/sim.log 2>&1 || rc=$$?; \
	    python3 -I $(ROOT)/tools/reset_negative.py $$c $$b/report.json $$rc || { tail -n 20 $$b/sim.log >&2; exit 1; }; \
	done

# Post-synthesis regression (issues #35, #333): every firmware test on a
# gate-level netlist. banner runs on netlist/soc_top_synth.v, the committed
# netlist, which carries the banner image from synthesis
# (flow/soc/synth_request.json). The image is fixed at synthesis, so each other
# image runs on a scratch netlist of its own: scripts/synth-soc-gate.sh runs the
# same flow with only SOC_ROM_HEX changed and writes it under build/soc_gate/
# <image>/ (git-ignored); the committed netlist, attest/ and evidence/ are not
# touched. Cell models: the PDK's sky130_fd_sc_hd verilog (primitives.v +
# sky130_fd_sc_hd.v, FUNCTIONAL, zero delay); SRAM macros: models/..._standin.v
# (the pinned macro model does not elaborate in Icarus). The D-SRAM result block
# is read out of the stand-in (tests/lib/soc_top_bench.py).
# PDK_VERILOG overrides the cell-model directory (default: the ciel/volare install).
PDK_VERILOG ?= $(or $(wildcard $(PDK_ROOT)/$(PDK)/libs.ref/sky130_fd_sc_hd/verilog),$(wildcard $(HOME)/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/verilog))
GATE_MODELS := $(PDK_VERILOG)/primitives.v $(PDK_VERILOG)/sky130_fd_sc_hd.v $(ROOT)/models/sky130_sram_2kbyte_1rw1r_32x512_8_standin.v
GATE_COMMITTED := $(abspath $(ROOT)/../netlist/soc_top_synth.v)
GATE_BUILD ?= $(abspath $(ROOT)/../build/soc_gate)
# The klt that synthesized the committed netlist (0.9.2, PR #205). PIN_KLT has
# moved on since and maps these inputs to a different netlist, so the pinned klt
# no longer reproduces the committed one; the scratch netlists must, since
# soc-gate-compare holds them against it. Move this to PIN_KLT when the
# committed netlist is regenerated with it.
KLT_SPEC ?= klayout-tools==0.9.2
export KLT_SPEC
export SOC_GATE_BUILD := $(GATE_BUILD)

define CHECK_GATE
$(CHECK_COCOTB)
@test -r $(PDK_VERILOG)/sky130_fd_sc_hd.v || { echo "sky130_fd_sc_hd verilog models not found (set PDK_VERILOG)" >&2; exit 1; }
endef

# cocotb.mk on a gate-level netlist: $1 netlist, $2 image, $3 build suffix.
define GATE_MAKE
$(MAKE) -f $(ROOT)/cocotb.mk \
    TESTDIR=$(ROOT)/tests/soc TOPLEVEL=soc_top MODULE=test_$(2) \
    VERILOG_SOURCES="$(1) $(GATE_MODELS)" \
    COMPILE_ARGS="-DFUNCTIONAL -DUNIT_DELAY=#0" \
    SIM_BUILD=$(ROOT)/sim_build/soc_gate$(3)
endef

define GATE_RUN
SOC_GATE=1 $(call GATE_MAKE,$(1),$2,$(3))
endef

.PHONY: soc-gate soc-gate-synth soc-gate-compare soc-gate-negative $(addprefix soc-gate-,$(SOC_TESTS))
soc-gate: soc-gate-synth $(addprefix soc-gate-,$(SOC_TESTS))

# One scratch netlist per image other than banner. One invocation, before any
# simulation: the script re-fetches the pinned inputs under build/ in place, so
# two at once race on them (a parallel `make -j soc-gate` is safe from here on,
# each test compiling into its own sim_build).
soc-gate-synth:
	$(ROOT)/../scripts/synth-soc-gate.sh $(filter-out banner,$(SOC_TESTS))

# soc-gate-<image>: test_<image> on the netlist that carries that image.
$(addprefix soc-gate-,$(SOC_TESTS)): soc-gate-%:
	$(CHECK_GATE)
	@test -r $(if $(filter banner,$*),$(GATE_COMMITTED),$(GATE_BUILD)/$*/out/soc_top_synth.v) || \
	    { echo "$(if $(filter banner,$*),netlist missing: run scripts/synth-soc.sh,scratch netlist missing: run make soc-gate-synth)" >&2; exit 1; }
	$(call GATE_RUN,$(if $(filter banner,$*),$(GATE_COMMITTED),$(GATE_BUILD)/$*/out/soc_top_synth.v),$*,$(if $(filter banner,$*),,_$*))

$(filter-out soc-gate-banner,$(addprefix soc-gate-,$(SOC_TESTS))): soc-gate-synth

# The transcript comparison must be able to fail on a netlist too: the banner
# test with SOC_PERTURB=1 (its expected first byte flipped, as soc-negative) has
# to fail. It compiles the committed netlist (only compiles it: cocotb's sim
# target re-runs unconditionally, so this does not go through soc-gate-banner)
# into soc-gate-banner's sim_build and writes its own results file. The
# rejection has to be the transcript assertion itself (`AssertionError:
# transcript`, the tests' own message): any other failure -- a bench that cannot
# reach the netlist, a simulator error -- fails the target instead of passing
# for it.
soc-gate-negative:
	$(CHECK_GATE)
	@test -r $(GATE_COMMITTED) || { echo "netlist missing: run scripts/synth-soc.sh" >&2; exit 1; }
	$(call GATE_MAKE,$(GATE_COMMITTED),banner,) $(ROOT)/sim_build/soc_gate/sim.vvp
	@mkdir -p $(ROOT)/sim_build/soc_gate_negative
	@if SOC_GATE=1 SOC_PERTURB=1 $(call GATE_MAKE,$(GATE_COMMITTED),banner,) \
	    COCOTB_RESULTS_FILE=$(ROOT)/sim_build/soc_gate_negative/results.xml \
	    >$(ROOT)/sim_build/soc_gate_negative/soc-gate-negative.log 2>&1; then \
	    echo "soc-gate-negative: the perturbed transcript was accepted" >&2; exit 1; \
	else log=$(ROOT)/sim_build/soc_gate_negative/soc-gate-negative.log; \
	    if grep -m1 'AssertionError: transcript' $$log; then echo "soc-gate-negative: perturbed transcript rejected, as required"; \
	    else echo "soc-gate-negative: the run failed, but not on the transcript:" >&2; tail -n 15 $$log >&2; exit 1; fi; fi

# The scratch netlists against the committed one, module by module
# (tools/compare_netlists.py). Control first: the banner scratch netlist must
# reproduce netlist/soc_top_synth.v in every module, which shows the scratch
# flow itself changes nothing, so a difference in another image is the image's.
# Then each other image against the banner scratch netlist (same klt, same
# flow): boot_rom is where the image lives, so it may differ; every module that
# differs elsewhere goes to Yosys equiv (tools/prove_netlist_differences.py),
# and one left unproven fails the target. For these images ABC re-maps
# cve2_compressed_decoder (record soc-synth, issue #333): not the same cells,
# proven the same logic.
soc-gate-compare:
	$(ROOT)/../scripts/synth-soc-gate.sh $(SOC_TESTS)
	rm -f $(GATE_BUILD)/compare.json
	python3 -I $(ROOT)/tools/compare_netlists.py --json $(GATE_BUILD)/compare_banner.json \
	    $(GATE_COMMITTED) $(GATE_BUILD)/banner/out/soc_top_synth.v
	python3 -I $(ROOT)/tools/compare_netlists.py --allow-differ boot_rom \
	    --json $(GATE_BUILD)/compare.json \
	    $(GATE_BUILD)/banner/out/soc_top_synth.v $(foreach i,$(filter-out banner,$(SOC_TESTS)),$(GATE_BUILD)/$i/out/soc_top_synth.v) \
	    || python3 -I $(ROOT)/tools/prove_netlist_differences.py $(GATE_BUILD)/compare.json \
	        $(abspath $(PDK_VERILOG)/../lib/sky130_fd_sc_hd__tt_025C_1v80.lib)

# ACT4 architecture tests (issue #49): one cocotb test per self-checking image
# riscv-arch-test selects for the SoC, each ending in ACT4's own pass/fail
# halt. scripts/build-archtest.sh (needs the ACT4 toolchain,
# ../scripts/setup-env.sh --check-act4) fetches, generates and builds the
# images; nothing is checked in. The run goes through `klt
# functional-verification` at PIN_KLT rather than cocotb.mk because its report
# is the evidence: klt prints its report (ARCHTEST_FORMAT, text or json), or
# writes the JSON report to ARCHTEST_REPORT when that is set (a record's
# report.json). On a test failure klt exits 3 and GNU Make exits 2.
# The request names its boot ROM image relative to klt's output directory, so
# ARCHTEST_SIM has to stay exactly this deep inside verification/.
KLT ?= klt
# The negative run changes directory to resolve paths in the request.
KLT_BIN := $(if $(findstring /,$(KLT)),$(abspath $(KLT)),$(KLT))
ARCHTEST_DIR := $(ROOT)/tests/archtest
ARCHTEST_SIM ?= $(ROOT)/sim_build/archtest
ARCHTEST_FORMAT ?= text
ARCHTEST_REPORT ?=

.PHONY: archtest archtest-build archtest-negative
archtest-build:
	KLT="$(KLT_BIN)" $(ROOT)/../scripts/build-archtest.sh

archtest: archtest-build
ifneq ($(ARCHTEST_REPORT),)
	@"$(KLT_BIN)" functional-verification $(ARCHTEST_DIR)/fv_request.json -o $(ARCHTEST_SIM) --format json > $(ARCHTEST_REPORT) && echo "report: $(ARCHTEST_REPORT)"
else
	@"$(KLT_BIN)" functional-verification $(ARCHTEST_DIR)/fv_request.json -o $(ARCHTEST_SIM) --format $(ARCHTEST_FORMAT)
endif

# The self-check must be able to fail: with one reference result of I-add-00
# corrupted (ARCHTEST_PERTURB, read by the bench), that test alone is run and
# has to fail with ACT4's fail code. (cocotb 2.0 lists the tests a testcase
# filter leaves out as skipped, so the check counts the non-skipped ones. It
# runs in its own output directory and leaves the suite's in place.)
archtest-negative: archtest-build
	@mkdir -p "$(dir $(ARCHTEST_SIM))"
	@rm -rf $(ARCHTEST_SIM)-negative
	@python3 -I -c 'import json, sys; r = json.load(open(sys.argv[1])); r["testbench"]["testcase"] = "rv32i/I/I-add-00"; json.dump(r, sys.stdout)' \
	    $(ARCHTEST_DIR)/fv_request.json > $(ARCHTEST_SIM)-negative.request.json
	@cd $(ARCHTEST_DIR) && ARCHTEST_PERTURB=rv32i/I/I-add-00 "$(KLT_BIN)" functional-verification - -o $(ARCHTEST_SIM)-negative --format json \
	    < $(ARCHTEST_SIM)-negative.request.json > $(ARCHTEST_SIM)-negative.json; rc=$$?; \
	if [ $$rc -ne 3 ]; then echo "archtest-negative: klt exited $$rc (3 = tests ran, one failed): $$(head -c 300 $(ARCHTEST_SIM)-negative.json)" >&2; exit 1; fi; \
	python3 -I -c 'import json, sys; r = json.load(open(sys.argv[1])); f = [t for t in r["tests"] if t["status"] == "failed"]; \
	    ok = len(f) == 1 and f[0]["name"] == "rv32i/I/I-add-00" and "ACT4 self-check FAILED" in f[0]["error_message"]; \
	    print("archtest-negative: corrupted reference result rejected:", f[0]["error_message"].splitlines()[0]) if ok else sys.exit("archtest-negative: the corrupted reference result was not rejected: " + json.dumps(f))' \
	    $(ARCHTEST_SIM)-negative.json
