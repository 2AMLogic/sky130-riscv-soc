# soc_top place-and-route: the twelve-hour launch at `placement_density` 0.35 (issue #37, ruling r49-w04)

- **Layout state**: floorplan, placement, clock-tree synthesis and **global route completed**, the global route with **zero overflow**. **Detailed routing ran for 11 h 55 min and had not converged when the service's 12 h limit stopped it**: after 35 completed optimization iterations 264 violations remained, from 34 590. No klt response, routed DEF, GDS or SPEF exists. **No timing or Fmax figure is claimed.** T1 item 2 stays unmet.
- **Authorisation**: the operator ruling of 2026-12-24 on #37: "one more run of the same request at placement density 0.35, to completion. Start it detached and outside any worktree, so cleanup cannot stop it, with two threads and a 12-hour limit. Commit the evidence whether or not it converges. A further attempt needs a new ruling." It rests on ruling r49-w04 (2026-12-23), one full P&R run with `placement_density` 0.45 → 0.35 and nothing else changed. The request is the one of record `20261224T092656Z-5d62f67`, whose detailed route was still running when that record was closed. The launch note is on #37 (2026-12-25T13:07:14Z). No other request was run.
- **Result in three lines.** (1) The global route is that of analysis § 9.1 again: 11 extra iterations, 181 820 vias, 2 203 584 µm, 21 811 nets, zero overflow, where the committed request at 0.45 ends at `GRT-0116` with 166. (2) The place and CTS DEF files are byte-identical to that record's (`a47d8dbf…`, `d094b1dd…`), and its detailed-route iterations 0 to 2 report the same counts. (3) Detailed routing removed 99.2 % of its first count in 35 completed iterations. The last seven (28–34) removed 135 violations in 2 h 12 min 13 s. Iteration 35 was about 1 h 09 min in when the service stopped.

## The launch

| | |
|---|---|
| Host | `loom-crew-5`, a shared dispatch worker; its other load during the run is not recorded |
| Run directory | `/home/ubuntu/pnr-runs/sky130-riscv-soc-37-20261225T130235Z`, its own clone at `0b0c472`, outside any worktree |
| Service | user unit `sky130-soc-issue37-pnr`, started 2026-12-25T13:04:36Z, 12 h limit |
| Command | `klt place-and-route flow/soc/pnr_request.json --threads 2 --format json`, klt 0.10.8, `PDK=sky130A`, in `repo/` |
| End | 2026-12-26T01:04:36Z: `Service reached runtime time limit. Stopping.` and `Failed with result 'timeout'` |

- **Launcher.** `run.sh` (committed) writes `start_utc`, runs klt with its stdout on `build/pnr_result.json` and its stderr on `klt.stderr.log`, then writes `exit_code` and `end_utc`. systemd stopped the whole service at the limit, so `run.sh` never wrote `exit_code` or `end_utc`, and the two log files are empty (0 bytes). The unit's journal is `service_journal.txt`. The CPU time and memory it reports are the launcher's own: OpenROAD ran in containers outside the service's cgroup.
- **Two deviations from `scripts/pnr-soc.sh`, neither in the request.** `--threads 2` is passed to klt because `OMP_NUM_THREADS` did not set the thread count (`ORD-0030` reads 2 in all four stages). A run-local copy of the `openroad` wrapper, first in `PATH`, adds `docker run --init` (`openroad_wrapper.diff`), so that the container answers SIGTERM; same image digest. The clone's `scripts/fetch-sram-macro.sh` fetched the four macro views at `ebfbf577…`, with the sha256 of the baseline.
- **How the run ended.** klt's route-stage record (`route.invocation.json`) reads `"outcome": "interrupted"`, and OpenROAD's stderr (`route_stage.stderr.log`) reads `got 3 SIGTERM/SIGINTs, forcefully exiting`. Nothing after `soc_top_cts.odb` was written.

## Stages

| Stage | OpenROAD invocation | Wall clock (UTC) | Outcome |
|---|---|---|---|
| floorplan | `4c544d68…` | 13:04:37 – 13:04:42 | exited 0 |
| place | `f1007791…` | 13:04:44 – 13:07:04 | exited 0 |
| cts | `ed5530c8…` | 13:07:04 – 13:07:35 | exited 0 |
| route | `525616ed…` | 13:07:35 – 01:04:36 | **interrupted** |

- **Floorplan, place and CTS repeat record `20261224T092656Z-5d62f67`.** Each stage log has 0 differing lines from that record's once the repository root, the thread count and the runtimes are normalised. The three metrics files are byte-identical. The three commit files differ only in what names the run: `threads` (2 against 1), `input_hash`, the invocation ids and the script hashes, which carry the repository root in their paths. The four stage scripts equal that record's once the repository root is normalised. The place commit keeps its `placement_routability` (847.1585, 45 756, 1.1019).
- **Databases.** `soc_top_floorplan.odb`, `soc_top_place.odb`, `soc_top_cts.odb`, `soc_top.place.def` and `soc_top.cts.def` have the sha256 that record lists under `not_committed`. The place and CTS DEF files are not committed here either.
- **Arrangement.** `realized_placement.txt` is that record's file: the eight `+ FIXED` macro lines of this run's place DEF are identical to it, so all eight macros sit at the origins and orientations of record 0010 on the 1950 × 1950 µm die. `channel_capacity.txt`, from `scripts/pnr_channel_capacity.py` on this request and the fetched macro LEF, is identical to that record's too.
- **Floorplan figures.** 27 587 instances (`IFP-0105`) of 2 498 326.976 µm² (`IFP-0103`), 1 334 rows (`ODB-0303`), 18 659 tapcells (`TAP-0005`), 79 `PDN-0110` warnings.

## Global route

The global-route section of `route_stage.log` (from `GRT-0020` to `GRT-0303`) has 0 differing lines from that record's `route_stage.log` once paths and runtimes are normalised. The comparison with the baseline is analysis § 9.1; the figures:

| | baseline, 0.45 (`20261221T110812Z-cab9dbf`) | this launch, 0.35 |
|---|---|---|
| Primary global route | `GRT-0116`, **166** | converged, **0** |
| Overflow met1 / met2 / met3 / met4 / met5 | 26 / 23 / 57 / 27 / 33 | 0 / 0 / 0 / 0 / 0 |
| Extra iterations | 50 of 50 | 11 of 50 |
| Blocked edges / units / nets (klt diagnostic) | 85 / 89 / 14, CUGR detour rejected | none; no marker, no detour |
| Demand, total / usage | 242 779 / 16.43 % | 252 252 / 17.07 % |
| Wirelength / vias / routed nets | 2 147 079 µm / 194 525 / 21 738 | 2 203 584 µm / 181 820 / 21 811 |

- **The gap between instruction banks 1 and 2.** The baseline's 166 units are 91 inside the instruction SRAM footprints and 75 in that gap or its keep-out bands (71 on positive-capacity edges, 4 on zero-capacity markers; analysis § 7.1). Every layer's `Max H / Max V / Total` column reads 0 here, so there is no violated GCell edge on the die: none in the gap, none inside a footprint. OpenROAD wrote no congestion report, so `scripts/pnr_congestion_by_region.py` and `scripts/pnr_gap_overflow.py` have nothing to tabulate: zero edges, zero units, zero named nets.

## Detailed route

`detailed_route_trace.txt`, `detailed_route_trace.json` and `detailed_route_iterations.csv` come from `scripts/pnr_detailed_route_trace.py` on `route_stage.log`. The log carries no clock; the times below are OpenROAD's own, per iteration.

| | |
|---|---|
| Optimization iterations | 36 started, **35 completed** (0 to 34); iteration 35 in progress at its 50 % line |
| Violations after iteration 0 / after 34 | **34 590 / 264** (−99.2 %) |
| First iteration ending below 10 000 / 1 000 / 500 / 300 | 3 / 14 / 21 / 28 |
| First iteration staying below each threshold through iteration 34 | 3 / 26 / 27 / 28 |
| Elapsed, the 35 completed iterations | 10 h 45 min 50 s (CPU 12 h 15 min 09 s) |
| Elapsed per completed iteration | least 0 min 46 s (33), most 1 h 15 min 40 s (26) |
| Mean elapsed per iteration | 13 min 20 s over 0–16 (3 h 46 min 52 s); 23 min 16 s over 17–34 (6 h 58 min 58 s) |
| Ended with more violations than the one before | 2: iteration 17 (637 → 1 404) and 25 (318 → 1 104) |
| After iteration 34, by type | Short 195, Metal Spacing 68, Cut Spacing 1 |
| After iteration 34, by layer | met1 134, met2 121, met4 5, met3 3, mcon 1 |

- **The first iterations are those of the earlier launches.** Iterations 0 to 2 have 0 differing lines from record `20261224T092656Z-5d62f67`'s `route_stage.log` after normalising runtimes and memory figures. The counts were 34 590 (25 420 shorts, 18 355 of them on met1), 22 219, 19 489, the same progress lines, 1 793 104 µm after iteration 0. With two threads they took 10 min 21 s, 8 min 50 s and 8 min 26 s; on one thread on 2026-12-24, 18 min 30 s, 16 min 29 s and 14 min 31 s. The host is shared and its other load is not recorded for either day.
- **What fell when.** `Recheck` appears in iteration 0 only (2 821). The met5 violations end with iteration 2, the via layers with 25, `Min Hole` with 18. Cut spacing is in 26 of the 35 iterations, last as one `mcon` count. 255 of the 264 after iteration 34 are on met1 and met2: 101 shorts and 33 spacings on met1, 89 and 32 on met2.
- **The tail.** Iteration 27 ended at 399. Iterations 28–34 reduced that count to 264 in 2 h 12 min 13 s. Iteration 28 alone removed 119 violations, leaving 280. Iterations 29–34 removed a further 16 violations in 1 h 30 min 24 s. Iteration 23 ended exactly as 22 (351, the same table and wire length), and 32 and 33 as 31 (267).
- **Two threads, little parallelism.** The detailed router's CPU time is 1.14 times its elapsed time over the 35 iterations.
- **Iteration 35** began at about 23:55:43Z, reported 264 violations at 50 % after 33 min 30 s (the log's last line, written 00:29:13Z), and had not reached 60 % when the service stopped it at 01:04:36Z. At 1 h 09 min it was already longer than every completed iteration but the 26th.
- **Not reached.** The end of the first `detailed_route` pass, `check_antennas`, `repair_antennas`, the second pass, the timing reports and the file writes at the end of `pnr_soc_top_route.tcl`. The route script sets no iteration budget of its own, so OpenROAD's default applies; the run did not reach it.

## PDN

`floorplan.log` carries the same 79 `PDN-0110` warnings as the baseline, a5 and the earlier records, all on VDD; their cause is still not established. The stage inserted the core grid, the eight macro grids and 18 659 tapcells. No klt response with `power.pdn` exists, because klt did not finish.

## Not claimed

This record does not say the arrangement is routed, DRC-clean or LVS-clean, and it gives no timing figure. It says that the 0.35 request's global route with zero overflow reproduces on a third launch, and that its detailed route, which no earlier record had followed past its third iteration, was still falling after 35 iterations and 12 hours but had not reached zero. **It does not say that the detailed route does not converge**: of the 34 iterations after the first, 29 ended lower, 3 level and 2 higher, and the last was 3 lower. Whether it converges with more time, and how much, is not in this record; the last six completed iterations (29–34) removed 16 violations. That 0.35 is the right value is not said either: one value was run. What happens next is the operator's decision under r49-w04: a further attempt, any other value, or a macro, die, netlist or spec change needs a new ruling.

Files: `run.sh` (the launcher), `service_journal.txt`, `openroad_wrapper.diff`, `pnr_request.json` (the request that ran, `dd86b8d2…`), `pnr_soc_top_floorplan.tcl`, `pnr_soc_top_place.tcl`, `pnr_soc_top_cts.tcl`, `pnr_soc_top_route.tcl` (the four stage scripts), `floorplan.log`, `place_stage.log`, `cts_stage.log`, `route_stage.log`, `route_stage.stderr.log` (the OpenROAD stdout of the four stages and the route stage's stderr), the four `*.invocation.json`, `soc_top_floorplan_metrics.json`, `soc_top_place_metrics.json`, `soc_top_cts_metrics.json` and the three commit files, `realized_placement.txt`, `channel_capacity.txt`, `detailed_route_trace.txt`, `detailed_route_trace.json`, `detailed_route_iterations.csv`, `provenance.json`.
