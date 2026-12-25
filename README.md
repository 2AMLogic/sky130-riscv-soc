# sky130-riscv-soc

A small RISC-V microcontroller SoC on
[SkyWater sky130](https://github.com/google/skywater-pdk), the 130 nm open
PDK — an Ibex/CVE2-class RV32 core, an OBI crossbar, SRAM macros and a
minimal peripheral set — designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the
open-source cocotb + Icarus, Yosys and OpenROAD flow.

**Status: RTL verified in simulation and synthesized; not placed and routed.**
The SoC RTL (`rtl/`), the checked-in firmware and its cocotb testbenches
(`verification/tests/`) and a synthesized `soc_top` netlist
(`netlist/soc_top_synth.v`) are committed; the boot and firmware tests pass on
the RTL in simulation, and the banner test passes again on the synthesized
netlist. Place-and-route has not completed — the recorded runs reach global
routing and fail there (`verification/records/soc-pnr/`) — so there is no
routed layout. A pre-route, netlist-level static timing estimate at the three
standard-cell corners, with the SRAM macro held at its typical view, is recorded
([record](verification/records/soc-sta-preroute/20261225T140716Z-0b0c472/)); it
has no placement, no clock tree, no routing and no extraction, and it is not
signoff timing. **No signoff timing and no Fmax is claimed here.**

**Built agent-native.** Every specification, decision record, testbench, and
line of documentation here is produced by AI agents working from a ratified
spec and an append-only evidence trail — not human-authored work that agents
merely assisted with. Verification is the product: every claim traces to a
recorded result. Where the agents hit friction with the open-source tooling —
most often [klayout-tools](https://github.com/2AMLogic/klayout-tools) — that
friction is filed as a public issue against the tool itself, so the fix
benefits everyone using sky130, not just this repo.

## Why this block, on this node

The fleet's earlier digital canaries are single-function blocks. An SoC is
the first **integration** problem: a third-party processor core, a bus
fabric, hard SRAM macros placed among standard cells, and a clock and reset
tree that has to reach all of them. Macro placement, macro-aware routing,
and timing paths that leave the standard-cell fabric, enter a macro and come
back are tool surface no sibling has exercised.

The gap it targets is a **frequency claim with evidence behind it**. Open
RISC-V cores have been taped out on sky130 many times; to our knowledge, few
of those designs publish a maximum clock frequency tied to multi-corner
signoff timing of the routed layout, and fewer still to a bench measurement.
This repo's deliverable is an Fmax stated from post-route static timing
across the library's corners — and, only after tape-out, a measured Fmax,
reported separately and never conflated with the first.

## Standing on public prior art

- **Core**: [Ibex](https://github.com/lowRISC/ibex) (lowRISC, Apache-2.0) or
  its OpenHW Group fork [CVE2](https://github.com/openhwgroup/cve2) — both
  small in-order RV32 cores. CVE2 was chosen
  ([record 0001](spec/decision-records/0001-core-choice.md)) and is used
  unmodified, pinned to an upstream commit.
- **Bus**: OBI (the OpenHW Open Bus Interface), the native interface of
  both cores.
- **Compliance**: the RISC-V architectural test suite
  ([riscv-arch-test](https://github.com/riscv-non-isa/riscv-arch-test)).
- **SRAM**: not designed here. The OpenRAM-generated sky130 macros were
  adopted ([record 0002](spec/decision-records/0002-sram-source.md)); the
  fleet's `sky130-sram-compiler` canary was named but not adopted, and
  standard-cell RAM is the fallback.

## Scope

- **In scope**: SoC integration — core configuration, OBI crossbar,
  instruction and data SRAM placement, boot ROM, UART, GPIO, timer, clock and
  reset distribution, and the physical design and timing closure of the
  whole.
- **Not in scope**: designing the core (local core edits are a decision
  record, not a patch), designing a bitcell or SRAM macro, a PLL (the clock
  is an input), and the pad ring.

## Target specification (ratified — see [spec/soc.md](spec/soc.md))

| Parameter | Target | Fallback | Stretch |
|---|---|---|---|
| Core | RV32IMC, CVE2 (pinned, unmodified) | RV32EC | + RISC-V debug module over JTAG |
| Interconnect | OBI crossbar, instruction + data managers | single shared OBI bus | — |
| SRAM | 8 KB instruction + 8 KB data, 4 x `sky130_sram_2kbyte_1rw1r_32x512_8` OpenRAM macros per memory | 4 KB unified | 32 KB total |
| Peripherals | boot ROM, UART, 8-bit GPIO, timer | boot ROM, UART, GPIO | SPI flash execute-in-place |
| Signoff Fmax (post-route STA, slow corner `ss_100C_1v60`) | 50 MHz | 25 MHz | 100 MHz |
| Standard cells | `sky130_fd_sc_hd` | — | — |
| Signoff | DRC + LVS clean, STA closed at every ratified corner that has a macro view (see spec) | — | — |

All frequencies are targets for a signoff Fmax from static timing, not
measurements. The macro Liberty views cover only the typical corner today;
`spec/soc.md` § STA corners states what that means for the slow and fast
corners.

Maturity ladder: spec ratified → SoC RTL passing the architectural tests and
firmware tests in simulation → synthesized with timing met at the target →
placed and routed with the SRAM macros, DRC/LVS-clean → post-route
multi-corner STA closed → shuttle seat → measured silicon (bench Fmax).
**Current position: part-way through "SoC RTL passing the architectural tests
and firmware tests in simulation".** The firmware half is done — the cocotb
boot and firmware tests pass on the RTL under Icarus. The architectural half
(`riscv-arch-test`, ACT4) has run on the SoC
([record](verification/records/archtest/20261203T014212Z-fad2157/)): all 132
selected tests passed, none failed and none were skipped, with the generator
guard of [decision record 0008](spec/decision-records/0008-archtest-mtime-csr-guard.md)
applied by the build
([#49](https://github.com/2AMLogic/sky130-riscv-soc/issues/49), closed).
[Decision record 0007](spec/decision-records/0007-archtest-self-check-halt.md)
(proposed) still awaits ratification. `soc_top` has
also been synthesized ahead of that rung
([record](verification/records/soc-synth/20261126T082834Z-69d441b/), and all
four firmware tests pass on netlists, the banner on the committed one and each
other image on a netlist of its own), but the *next* rung is "synthesized with
timing met at the target" — timing met at the slow corner `ss_100C_1v60`. The
timing recorded is a pre-route, netlist-level estimate
([record](verification/records/soc-sta-preroute/20261225T140716Z-0b0c472/)):
at `ss_100C_1v60` register-to-register logic does not meet 20 ns (it does meet
the 40 ns fallback period), and the pinned SRAM macro has no Liberty view at
either `ss_100C_1v60` or `ff_n40C_1v95`. That rung is therefore not reached and
no Fmax is claimed.

What each unmet signoff item is waiting on, and the order the remaining work is
planned in: [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Repo layout

```
spec/          ratified spec + decision records
rtl/           SoC integration RTL (the core is pinned upstream, not copied in by hand)
verification/  cocotb testbenches, evidence records, architectural-test and firmware runs
layout/        GDS + DRC/LVS reports + STA reports (klayout-tools driven)
measurements/  silicon characterization (empty until tape-out)
```

## Reproduce

Cold-start commands, from a clean checkout (tool and PDK pins are in
[`scripts/setup-env.sh`](scripts/setup-env.sh); setup notes in
[`docs/environment.md`](docs/environment.md)):

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1
. .venv/bin/activate && scripts/setup-env.sh --check    # environment matches the pins
make -C verification xbar                       # cocotb + Icarus: OBI crossbar, fabric, reset sync
python3 -I verification/tools/lint_records.py   # evidence-record linter
verification/tools/lint_rtl.sh                  # Verilator RTL lint (LINT_REQUIRE_CORE=1 after converting CVE2)
make -C verification periph                     # GPIO, timer, UART and peripheral-window decode tests
scripts/fetch-cve2.sh && scripts/convert-cve2.sh     # pinned CVE2 -> build/cve2/cve2_top.v (needs sv2v)
make -C verification boot                       # SoC top boots firmware/boot (needs the converted core)
make -C verification soc                        # firmware tests: banner, echo, GPIO, timer interrupt (checked-in firmware/soc/*.hex)
make -C verification archtest                   # riscv-arch-test (ACT4) on the SoC, through klt; builds the images first (needs the ACT4 toolchain: scripts/setup-env.sh --check-act4)
scripts/synth-soc.sh                            # fetch, convert, klt synthesize soc_top -> netlist/soc_top_synth.v, rewrites attest/item1.json (needs klt, Yosys, sv2v, the sky130A PDK)
make -C verification soc-gate                   # the four firmware tests on gate-level netlists, ~10 min, local only (needs the PDK cell models; echo/GPIO/timer synthesize a netlist per image)
make -C verification soc-gate-compare            # those netlists against the committed one, module by module; Yosys proves any other difference
firmware/soc/build.sh --check                   # soc hex files match their .S sources (needs the pinned RISC-V GCC)
firmware/boot/build.sh --check                  # boot_rom.hex matches boot.S (needs the pinned RISC-V GCC)
VER="$(sed -n 's/^PIN_KLT="\([0-9][0-9.]*\)".*/\1/p' scripts/setup-env.sh)"
KLT=(uvx --from "klayout-tools==${VER}" klt)
"${KLT[@]}" signoff --manifest manifests/sky130-riscv-soc.json \
  --check manifests/sky130-riscv-soc.signoff.json         # evidence report reproduces
"${KLT[@]}" signoff --attest 10 --inventory attest/item10.json \
  --check evidence/item10.json                            # repo-hygiene attestation reproduces
"${KLT[@]}" signoff --attest 1 --inventory attest/item1.json \
  --check evidence/item1.json                             # sources + synthesized netlist attestation reproduces
```

The toolchain-smoke records under
[`verification/records/toolchain-smoke/`](verification/records/toolchain-smoke/)
(and the `flow/smoke/` inputs they ran) prove the synthesis and place-and-route
tools run; each dated record's README gives the commands that produced it.
They are toolchain evidence, not design evidence.

Two workflows run in CI. `.github/workflows/ci.yml` runs the lint and
simulation legs; the complete list of what it runs, with the local legs beside
it, is in
[`verification/README.md`](verification/README.md#what-ci-runs-and-what-stays-local)
and is not repeated here.
`.github/workflows/signoff.yml` runs the three `klt signoff` checks above — the
manifest report and the item 10 and item 1 attestations — on the pinned klt.
`firmware/boot/build.sh --check` and `firmware/soc/build.sh --check` stay
local: CI installs no RISC-V GCC and simulates the checked-in hex images as
they are.
Synthesis, the post-synthesis `soc-gate` regression, place-and-route, DRC and
LVS also stay local (see
[`verification/README.md`](verification/README.md)), so a green CI says nothing
about timing or layout. Regenerating the
attestation after an edit to an attested file (including this README):
`klt signoff --attest 10 --inventory attest/item10.json -o evidence/item10.json`
(item 1 the same way after `scripts/synth-soc.sh`, with `--attest 1 --inventory
attest/item1.json -o evidence/item1.json`), then regenerate the signoff report as described in
[`manifests/README.md`](manifests/README.md).

## License

Apache License 2.0 — see [LICENSE](LICENSE).
