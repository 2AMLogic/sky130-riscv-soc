# SRAM macro DRC and LVS baseline

Macro `sky130_sram_2kbyte_1rw1r_32x512_8`, GDS
`sha256:c91d35525d6aa4f42053773eef80ecfc9e3e6eba20c6c6f3ca792a2a1422bb2c` from
`efabless/sky130_sram_macros` at `ebfbf577`, checked on its own, unmodified
(issue #335). Deck hashes, PDK revision and tool versions are in
`provenance.json`.

**This is a baseline, not a signoff.** It waives nothing. It is not evidence
for T1 item 3 (DRC) or item 4 (LVS) and must not be cited for them. It says
nothing about `soc_top`.

## Results

| check | deck | result |
|---|---|---|
| DRC | `klt drc --deck sky130` (curated) | 1,563,042 findings in 12 rules, all in bitcell-family cells |
| DRC | `sky130A_mr.drc`, `sram_exclude=false` | 0 findings; `klt` status `coverage_unknown` (exit 4) |
| DRC | `sky130A_mr.drc`, `sram_exclude=true` | 0 findings; `klt` status `coverage_unknown` (exit 4) |
| LVS | PDK `sky130.lvs` through `klt lvs` | `mismatch`; not a usable compare (below) |

### PDK deck

Both runs passed `feol=true beol=true offgrid=true` (the deck checks none of
them when unset). `floating_met` was left off. `seal` was not passed; the
deck's own logic enables the seal-ring checks in that case. The deck declares
256 rule categories. **No rule's count differs between `sram_exclude=false` and
`true`: every count is zero in both.** `klt` does not grade a zero-finding run
as clean without a coverage assertion, and none was made. The negative control
below shows the deck executed. The deck restricts or relaxes many rules inside
`areaid.ce`, so its zero does not mean the core cells meet periphery rules.

### Curated deck: findings by rule, cell and class

Column names are cells `sky130_fd_bd_sram__openram_*`. Every finding lies
wholly inside the `areaid.ce` (81/2) core marker (`curated-summary.json`).
There is **no periphery finding**: no finding is attributed to any other cell.
The curated report lists `81/2` under `coverage.marker_blind_layers_in_stream`:
this deck does not condition its rules on the core marker.

| rule | dp_cell | dp_cell_replica | dp_cell_dummy | dp_cell_cap_col | total | class |
|---|--:|--:|--:|--:|--:|---|
| `li1.width.1` | 32896 | 388 | 776 | 0 | 34060 | core exception [1] |
| `li1.space.1` | 390720 | 4770 | 5822 | 0 | 401312 | core exception [2] |
| `li1.enclosing.licon1.1` | 98560 | 1292 | 1292 | 0 | 101144 | core exception [3] |
| `diff.width.1` | 16384 | 258 | 0 | 0 | 16642 | core exception [4] |
| `tap.width.1` | 16384 | 258 | 0 | 0 | 16642 | core exception [5] |
| `poly.space.1` | 33024 | 258 | 518 | 0 | 33800 | core exception [6] |
| `met1.enclosing.mcon.1` | 164864 | 2568 | 532 | 1040 | 169004 | core exception [7] |
| `diff.enclosing.licon.1` | 410880 | 6192 | 2856 | 0 | 419928 | open [8] |
| `poly.enclosing.licon.1` | 180480 | 2836 | 2584 | 0 | 185900 | open [8] |
| `tap.enclosing.licon.1` | 16384 | 258 | 0 | 0 | 16642 | open [8] |
| `poly.endcap.diff.1` | 147968 | 2318 | 1040 | 0 | 151326 | open [8] |
| `tap.enclosed.nwell.1` | 16384 | 258 | 0 | 0 | 16642 | open [8] |

"Core exception" means the PDK's own deck does not apply the periphery limit
to geometry inside `areaid.ce`. Sources are line numbers in `sky130A_mr.drc`
(`sha256:caf4a6b0...`). It is a statement about the rule, not a waiver.

1. `li.1` (887-896) covers li outside or crossing `areaid.ce`; core width is
   `li.8`, 0.14 um (920-923).
2. `li.3` (897-900), same selection; core spacing is `li.7`, 0.14 um (916-919).
3. `li.5` (901-909) uses `licon.not(areaid_ce)`.
4. `difftap.1_a` (413-418) covers diff outside `areaid.ce`; core width is
   `difftap.2`, 0.14 um (419-425).
5. `difftap.1_c` (439-442) uses `tap.not(areaid_ce)`.
6. `poly.2` (491-494) uses `poly.not(areaid_ce)`; core spacing is `poly.3`
   (495-499).
7. `mconnotace = mcon.not(areaid_ce)` (936) feeds the `m1.4` checks (1006-1015).
8. The PDK deck has no counterpart rule, so its zero says nothing about these
   and no source for a core exception is cited here. Lying inside `areaid.ce`
   is not by itself an exception.

## Negative control

`plant.py` adds two met1 squares 0.10 um apart (minimum 0.14) to a scratch copy
of the macro, outside its outline. The gap is x = -9.000 to -8.900 um,
y = 0.000 to 1.000 um.

- PDK deck (`sram_exclude=false`, full deck): exactly one finding, `m1.2`, at
  that box (`negative-control-pdk.json`).
- Curated deck, run with `--rules met1.space.1` only: exactly one finding,
  `met1.space.1`, at that box (`negative-control-curated.json`).

The control is outside `areaid.ce`. It shows that the decks execute and report
location; it does not exercise the core-area selections.

## LVS

Reference: upstream `sky130_sram_2kbyte_1rw1r_32x512_8.lvs.sp`,
`sha256:6224991d3eb44c9135ef6764cf1d739da7e8def1985b08cc39b02fd385511aef`, at
the same commit, now pinned in `reuse.lock.json`. `klt lvs` reported `mismatch`
(189 entries, 187 errors; 0 nets, devices or pins matched). Do not read this as
a defect found in the macro:

- the netlist calls `sky130_fd_pr__special_nfet_latch` and
  `sky130_fd_pr__special_pfet_latch`, which it does not define and which were
  not mapped to any extracted device (44 `reference.unresolved_subckt_call`);
- the runset skipped the top circuit (`runset.incomplete`).

So the macro's connectivity is **not verified**.

**For #39:** a full-chip compare cannot currently lean on transistor-level LVS
of this macro. The straightforward treatment is to abstract it as a pin-level
black box on both sides, check SoC connectivity to its pins, and state that the
macro's inside is unverified. #39 decides.

## For #38

A full-chip run with the curated deck can be expected to carry these macro
findings for every instance (eight instances: about 12.5 million, by
multiplication, not run). Separate findings inside the macro from routing
findings by `source_cell`.

## Files

- `pdk-sram_exclude-{false,true}.json`: PDK-deck reports.
- `curated-report-header.json`: the curated report without `violations[]` (the
  full report is about 1.4 GB), with the full report's sha256.
  `curated-summary.json`: counts by rule, cell, region and `areaid.ce`
  containment (`analyze.py`).
- `negative-control-*.json`, `plant.py`.
- `lvs-request.json`, `lvs-report.json.gz`.
- `reproduce.sh`: the commands.
