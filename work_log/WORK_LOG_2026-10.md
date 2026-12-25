# Work Log Archive — 2026-10

Sections moved byte-for-byte from [WORK_LOG.md](../WORK_LOG.md) by `loom-daemon work-docs archive`.

### 2026-10-25

- **PR #31**: refactor(verification): retire placeholder smoke DUT, run xbar tests in CI
- **Issue #30** (closed): Retire placeholder smoke DUT: CI and npm test simulate nothing of the SoC

### 2026-10-24

- **Issue #19** (closed): SoC integration RTL, step 1: fetch CVE2 at the pin and boot it on the OBI crossbar with boot ROM and behavioural SRAMs

### 2026-10-23

- **PR #27**: feat: add SoC top, boot firmware and RTL boot test
- **PR #23**: feat(rtl): add OBI crossbar, error responder, boot ROM, SRAM wrappers, reset sync
- **Issue #22** (closed): SoC RTL step 1c: SoC top with CVE2 and firmware boot test
- **Issue #21** (closed): SoC RTL step 1b: OBI crossbar, error responder, boot ROM, behavioural SRAM wrappers, reset sync
- **PR #25**: feat: add block manifest, signoff record and CI re-grade
- **PR #24**: feat: fetch, verify and sv2v-convert pinned CVE2 sources
- **Issue #20** (closed): SoC RTL step 1a: fetch CVE2 at the pin, sha256-verify against the lock, sv2v conversion
- **Issue #18** (closed): T1 verdict of record: commit a klt signoff block manifest and a CI job that keeps its report fresh

### 2026-10-22

- **PR #12**: feat(verification): add cocotb smoke harness, record linter and CI
- **Issue #6** (closed): Verification harness and CI skeleton (T1 items 9 and 10)

### 2026-10-21

- **PR #15**: Bump Repo Skills 0.24.3 -> 0.24.7

### 2026-10-18

- **PR #10**: fix(env): bump klt pin and record the smoke P&R leg
- **Issue #9** (closed): Reconcile klt pin in setup-env.sh with the klt on the fleet workers, and re-run the smoke P&R leg on a docker-capable host

### 2026-10-17

- **PR #8**: feat: pin sky130A PDK and toolchain with setup-env.sh and smoke synthesis record
- **PR #7**: docs(spec): ratify SoC spec with core and SRAM decision records
- **PR #3**: chore(loom): commit the Loom merge-driver .gitattributes
- **PR #1**: chore(loom): Install Loom 0.19.1180
- **Issue #5** (closed): Pin the sky130 PDK and open toolchain, and commit a smoke synthesis that proves it runs
- **Issue #2** (closed): Draft and ratify the target spec
