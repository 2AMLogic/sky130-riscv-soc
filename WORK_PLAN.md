# Work Plan

The Loom Guide generates this backlog snapshot from GitHub labels. The [project roadmap](docs/ROADMAP.md) describes the milestones and why they matter.

<!-- guide:plan-body:start -->
_Generated: 2026-12-29T07:36:16Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

- **#37**: T1 item 2 (Layout): klt place-and-route of soc_top with macros and PDN, committed routed GDS *(held)*

## Important

`loom:important`; taken before unlabelled work.

- **#40**: T1 item 5 (Full corner verification): klt sta over the ratified corners plus riscv-arch-test and SoC suites via klt functional-verification *(held)*
- **#50**: T1 item 5: klt sta over the three ratified corners on the routed design, macro gap stated *(held)*
- **#69**: T1 item 8 (characterization), first landing: per-row report skeleton with every unproduced figure marked not_measured

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

_None._

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#69**: T1 item 8 (characterization), first landing: per-row report skeleton with every unproduced figure marked not_measured

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

- **#354**: T1 item 8, first landing: characterization report skeleton and row check

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides), and PRs marked `*(draft: not queued)*` are drafts the Champion queue skips.

_None._

## Proposed

Issues carrying `loom:curated`.

- **#4**: Track the gap to T1 (klayout-tools design-evidence-tiers.md) *(curated)*
- **#37**: T1 item 2 (Layout): klt place-and-route of soc_top with macros and PDN, committed routed GDS *(curated)* *(held)*
- **#43**: T1 item 9 (Testbenches shipped): inventory the benches and attest with klt signoff --attest 9 *(curated)* *(held)*
- **#69**: T1 item 8 (characterization), first landing: per-row report skeleton with every unproduced figure marked not_measured *(curated)*
- **#232**: archtest: retire the testbench-top workarounds now that PIN_KLT is 0.10.8 *(curated)* *(held)*
- **#296**: Re-pin riscv-arch-test to 55b568d5 and decide the mtime CSR guard again: the SoC half of 2AMLogic/2am#9321 *(curated)* *(held)*
- **#352**: Test asynchronous rst_ni assertion during operation, including clock-gated sleep and SRAM writes *(curated)*

## Proposed (Architect / Hermit)

- **#343**: Share one OpenROAD congestion-report parser across the region and gap tools *(hermit)* *(held)*

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 1 |
| Important | 3 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 0 |
| In Progress (`loom:building`) | 1 |
| Held, no other bucket | 6 |
| PRs awaiting review | 1 |
| Approved PRs awaiting merge | 0 |
| Curated | 7 |
| Architect / Hermit proposals | 1 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
