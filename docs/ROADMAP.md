# Roadmap

A small RV32IMC microcontroller SoC on sky130 (pinned CVE2 core, OBI crossbar, eight OpenRAM
SRAM macros, boot ROM, UART, GPIO, timer) whose deliverable is a signoff Fmax backed by
post-route multi-corner timing, built with klayout-tools (`klt`) and the open flow.

Status as of 2026-12-01, `main` @ `000a895`.

[`WORK_PLAN.md`](../WORK_PLAN.md) and [`WORK_LOG.md`](../WORK_LOG.md) are generated from labels
and merges and do not say why an item waits; this file does. The verdict of record is
[`manifests/sky130-riscv-soc.signoff.json`](../manifests/sky130-riscv-soc.signoff.json); the
tracker is [#4](https://github.com/2AMLogic/sky130-riscv-soc/issues/4).

## Where it stands

On the README's ladder the repo is part-way through **RTL passing the architectural and
firmware tests in simulation**: the spec is ratified, `soc_top` is synthesized ahead of that
rung with no timing claim, and place-and-route stops at global routing.

Graded against the T1 checklist of klayout-tools `docs/design-evidence-tiers.md` by `klt signoff`
0.10.8: **2 of 11 met, 1 not applicable, 8 unmet.**

| Item | Verdict | Evidence or owning issue |
|---|---|---|
| 1 Design sources | met | `rtl/`, `netlist/soc_top_synth.v`, `evidence/item1.json` (PR #84) |
| 2 Layout | unmet | #37: six global-route failures recorded, the last on klt 0.10.8; one run at `placement_density` 0.35 passes global route, and after twelve hours its detailed route had not converged (264 violations); no routed GDS |
| 3 DRC clean | unmet | #38, waits on #37 |
| 4 LVS clean | unmet | #39, waits on #37 |
| 5 Corner verification | unmet | #40, split into #49 (riscv-arch-test) and #50 (`klt sta`) |
| 6 Monte Carlo | not applicable | `spec/statistical-claims-na.json`, bound by hash; `spec/statistical-claims-na.md` is its checked human-readable mirror (#41) |
| 7 Post-layout verification | unmet | #42, waits on #37 and #40 |
| 8 Characterization report | unmet | #353; the skeleton (#69, `characterization/`) is not item 8 evidence |
| 9 Testbenches shipped | unmet | #43, PR #55 open and conflicting |
| 10 Repo hygiene | met | `evidence/item10.json` |
| 11 Power delivery | unmet | #45, waits on #37 and #39 |

- **Simulation.** CI (`.github/workflows/ci.yml`) runs the crossbar, peripheral, boot and
  firmware tests (banner, echo, GPIO, timer interrupt). `riscv-arch-test` (ACT4) does not run
  in CI; its committed record (`verification/records/archtest/20261203T014212Z-fad2157/`) has
  all 132 selected tests passing, under the generator guard of decision record 0008 (see Next).
- **Synthesis.** `verification/records/soc-synth/20261126T082834Z-69d441b/`: 27 592 cells,
  221 982 µm² of standard cells, the eight macros as black boxes, banner test passing on the
  netlist. It makes no timing claim: the only figure is ABC's estimate, and `sta` is `null`.
- **Place-and-route.** Floorplan, PDN, placement and clock-tree synthesis pass; global route
  fails with `GRT-0116` in all six recorded runs at the 3.8 mm² die of
  [record 0004](../spec/decision-records/0004-sram-macro-organization.md)
  (`verification/records/soc-pnr/`, [`layout/pnr-congestion-analysis.md`](../layout/pnr-congestion-analysis.md), PR #95).
  In the first four runs, 92–97% of the overflow was inside macro footprints. The a0 baseline
  recorded 1490 units, and the a4 run with a 5.44 µm shift recorded 5119. The GCell-aligned a5
  run (record 0010) recorded 166 with a different netlist and klt build from a0. The a5 retry
  held the design inputs fixed and reproduced the congestion report byte for byte on klt
  0.10.8. In both a5 runs, 91 of 166 units (55%) were inside footprints, including 85 on tiles
  with zero capacity in the reported direction (51% of the total). The retry named 14 nets
  crossing 85 blocked GCell edges and rejected the CUGR detour. One run with `placement_density` 0.35
  instead of 0.45 and nothing else changed (operator ruling r49-w04,
  `verification/records/soc-pnr/20261224T092656Z-5d62f67/`) passes global route with zero overflow
  after 11 of 50 iterations; its detailed routing had not finished when its record was closed.
  Launched again for twelve hours
  (`verification/records/soc-pnr/20261225T130436Z-0b0c472/`), the same request and the same
  route, its detailed routing removed 99.2% of its first violations in 35 iterations and had
  not converged (264 left) when the time ran out.
- **Timing.** A pre-route, netlist-level estimate of the current netlist at three standard-cell
  corners
  ([`verification/records/soc-sta-preroute/20261225T140716Z-0b0c472/`](../verification/records/soc-sta-preroute/20261225T140716Z-0b0c472/README.md),
  `klt sta`, SRAM macro held at `TT_1p8V_25C`): at `ss_100C_1v60` register-to-register logic
  misses 20 ns by 6.079 ns and meets the 40 ns (25 MHz) fallback period by +13.921 ns. The worst
  paths are in the core, ending in the performance counters, not in the multiplier or the fabric.
  At `tt_025C_1v80` and `ff_n40C_1v95` every group except reset recovery meets 20 ns. Reset
  recovery fails at all three corners on the unbuffered reset net and is reported separately.
  **No Fmax is claimed.** It has no placement, no clock tree, no routing and no extraction, and
  it is not signoff timing and not item 5 evidence. Post-route timing at `ss_100C_1v60` still
  waits on #37 and #50.

## Now

1. **Characterization report skeleton (#69).** One row per id in `spec/soc.rows.json`, each
   cited to a record or marked `not_measured`, with Fmax, area and power slots per corner, under
   [`characterization/`](../characterization/report.md). *Done when:* the report and `rows.json`
   are committed and `verification/tools/check_characterization.py` passes in CI. The figures
   and the item 8 attestation are the second landing, #353.

## Next

- **Decide the next step for the `soc_top` run at `placement_density` 0.35 (#37).** The arrangement
  search is closed (ruling of 2026-11-11) and the committed request (`placement_density` 0.45) still
  ends at `GRT-0116` with 166 on klt 0.10.8 (`PIN_KLT` in `scripts/setup-env.sh`). The one run at 0.35
  that ruling r49-w04 authorized (`verification/records/soc-pnr/20261224T092656Z-5d62f67/`) passes
  global route with zero overflow. Launched for twelve hours
  (`verification/records/soc-pnr/20261225T130436Z-0b0c472/`), its detailed routing fell from 34 590
  violations to 264 in 35 iterations and had not converged when the time ran out: neither routed nor
  shown not to converge. The evidence is with the operator.
  *Done when:* a completed run of that request has its routed DEF, GDS, Verilog, SPEF and klt response
  committed with `power.pdn: true`, and the item-2 envelope is created; or its detailed route is shown
  not to converge. A further attempt, any other value, or a die or spec change needs a ruling.
  *Blocked by:* the operator's decision.
- **Item 9 attestation (#43, PR #55).** *Done when:* the PR is merged onto current `main`, the
  item-9 envelope is regenerated from a run of the cold-start commands, and item 9 renders
  `met`. *Blocked by:* the operator's hold on the PR and its conflict with `main`; the host run
  the hold asked for was done on 2026-11-19. The inventory also needs the peripheral and
  firmware benches added since.
- **riscv-arch-test on the RTL SoC (#49).** Ruled 2026-10-28: run the pinned self-checking
  suite against a testbench-only flat RAM. The [December 3 `klt functional-verification`
  report](../verification/records/archtest/20261203T014212Z-fad2157/report.json) records all
  132 selected tests passing, with zero failures and zero skips, under the generator guard of
  [record 0008](../spec/decision-records/0008-archtest-mtime-csr-guard.md).
  [Record 0007](../spec/decision-records/0007-archtest-self-check-halt.md) (proposed) maps the
  self-check halt onto the spec's pass criterion. #49 is closed. *Outstanding:* the operator's
  ratification of record 0007, which decides how the all-pass run is read against
  `spec/soc.md` § Verification plan row 1.
- **After a routed design exists:** DRC (#38), LVS (#39), three-corner `klt sta` (#50), ERC and
  power delivery (#45), SDF-annotated regression (#42), then the second landing of the characterization report (#353). Each
  issue already states its done-criterion.

## Later

- **Slow- and fast-corner macro timing.** The macro Liberty covers only `tt_025C_1v80`
  (`spec/soc.md` § STA corners). First question: where does a view at `ss_100C_1v60` and
  `ff_n40C_1v95` come from, regenerated or produced by a sibling?
- **The 50 MHz target against the 25 MHz fallback.** First question: what does post-route STA
  report at the corner that has a macro view? Nothing is decided before that number exists.
- **Stretch rows** (debug module over JTAG, 32 KB of SRAM, SPI flash execute-in-place, 100 MHz).
  First question: has the target row closed? `CLAUDE.md` bars stretch work before it does.
- **Shuttle seat and measured silicon**, the last two ladder steps. First question: are all
  eleven T1 items met?

## Blocked and waiting

**Nothing in the tracker is dispatchable today.** [`WORK_PLAN.md`](../WORK_PLAN.md), generated
from the labels, has the live list; this section says only why each item waits.

- **#37 waits on a decision.** The 2026-11-11 ruling kept the 3.8 mm² die, allowed at most four
  arrangements and said to stop and return if none routed. That stop was reached. The choices
  posted on #37 are: more arrangements, a retry on an upstream keep-out, or accepting
  `route_allow_congestion` with a long detailed-route run (an earlier one did not converge in
  about 70 minutes). The keep-out now exists upstream (see Next), and klayout-tools#5313 is
  still open for a live before-and-after run with one.
- **PR #55** waits on an operator decision: the hold on PR #55. #49 is complete; ratification
  of record 0007 is the outstanding decision for reading its run against the spec (see Next).
- Seven issues (#38, #39, #40, #42, #45, #50, #353) wait on #37 directly or through each other.

## Not planned

- Growing the die or relaxing a spec row to make the route pass (ruled out on #37).
- Designing the core, a bitcell or SRAM macro, a PLL, or the pad ring (README § Scope); local
  edits to CVE2, which need a decision record.
- Any frequency stated as measured before silicon is on a bench.
