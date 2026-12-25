# Work Plan

The Loom Guide generates this backlog snapshot from GitHub labels. The [project roadmap](docs/ROADMAP.md) describes the milestones and why they matter.

<!-- guide:plan-body:start -->
_Generated: 2026-12-25T04:16:02Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#37**: T1 item 2 (Layout): klt place-and-route of soc_top with macros and PDN, committed routed GDS

## Important

`loom:important`; taken before unlabelled work.

- **#40**: T1 item 5 (Full corner verification): klt sta over the ratified corners plus riscv-arch-test and SoC suites via klt functional-verification *(held)*
- **#50**: T1 item 5: klt sta over the three ratified corners on the routed design, macro gap stated *(held)*
- **#69**: T1 item 8 (characterization): per-row report with Fmax, area and power per ratified corner, attested with klt signoff --attest 8 *(held)*

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

- **#37**: T1 item 2 (Layout): klt place-and-route of soc_top with macros and PDN, committed routed GDS

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

_None._

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

_None._

## Proposed

Issues carrying `loom:curated`.

- **#4**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#37**: T1 item 2 (Layout): klt place-and-route of soc_top with macros and PDN, committed routed GDS *(curated)*
- **#43**: T1 item 9 (Testbenches shipped): inventory the benches and attest with klt signoff --attest 9 *(curated)* *(held)*
- **#69**: T1 item 8 (characterization): per-row report with Fmax, area and power per ratified corner, attested with klt signoff --attest 8 *(curated)* *(held)*
- **#232**: archtest: retire the testbench-top workarounds now that PIN_KLT is 0.10.8 *(curated)* *(held)*
- **#296**: Re-pin riscv-arch-test to 55b568d5 and decide the mtime CSR guard again: the SoC half of 2AMLogic/2am#9321 *(curated)* *(held)*
- **#333**: Run the echo, GPIO and timer firmware on the synthesized netlist, not only the banner *(curated)*
- **#334**: Estimate pre-route timing of the current netlist at the slow and fast standard-cell corners *(curated)*
- **#335**: Record a DRC and LVS baseline for the pinned 2 KB SRAM macro before full-chip checks *(curated)*

## Proposed (Architect / Hermit)

_None._

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 1 |
| Important | 3 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 1 |
| In Progress (`loom:building`) | 0 |
| Held, no other bucket | 5 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 0 |
| Curated | 9 |
| Architect / Hermit proposals | 0 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
