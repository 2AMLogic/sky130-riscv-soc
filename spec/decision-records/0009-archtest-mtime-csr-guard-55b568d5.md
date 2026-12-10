# 0009 — Carry the ACT4 mtime CSR guard forward to riscv-arch-test 55b568d5

Record 0008 authorized the one-line `cp_mtime_write` guard only at
`9929db1c3a84f90f808f39f21678d9cd98776147` and required a new decision
before it is applied at another commit. This is that decision, for the re-pin
to `55b568d5cf3d12bf69117b0a2d8f44348ebfc256` that
2AMLogic/2am#9321 coordinates with the worker toolchain (Ruby 3.4.12, `udb`
0.1.18, `udb-gen` 0.1.17).

## Provenance of the ruling

Option `a` of the decision block on #296 was **auto-selected under `--yolo`**
(confidence 88%, round `20261209-r33`, question `r33-q76`). It is **not an
operator ruling**; the operator can overturn it by re-applying
`loom:operator` or replying on #296, and the Judge may as well.

## Decision

At `55b568d5` the generator still emits both `cp_mtime_write` bins under
`#ifdef RVMODEL_MTIME_ADDRESS` alone
(`generators/testgen/src/testgen/priv/extensions/Sm.py:1620`), and they read
`time` and `timeh` (lines 1626 and 1637). CVE2 implements neither CSR, which
is the defect behind #221. Record 0008's patch no longer applies there (its
hunk moved from line 1480 to 1620 and its context changed from `LA(` to
`LI_FIXED_LEN(`).

`scripts/patches/act4-55b568d5-mtime.patch` replaces
`act4-9929db1c-mtime.patch` and makes the same one-line change:

```c
#if defined(RVMODEL_MTIME_ADDRESS) && (defined(ZICNTR_SUPPORTED) || defined(UDB_TIME_CSR_IMPLEMENTED))
```

`scripts/build-archtest.sh` applies it only when the lock's commit is
`55b568d5…`, with `--fuzz=0`, so a patch mismatch stops the build before
generation. Record 0008 stays as the history of the first pin; its patch is
removed with the old pin.

## Retirement

The same test as in 0008: on the next re-pin, check how upstream handles
both CSR-read bins, rerun `make -C verification archtest-negative` and the
selected suite, and retire the patch once upstream enforces the prerequisite.
Applying it at any other commit requires a new decision.

## Other changes in the same re-pin

- Upstream's `config/cores/cve2/cv32e20/` now carries 40-bit HPM counters,
  the `mcountinhibit` masks, `archid` 35 and `impid` 0 that this repo already
  derived from `rtl/soc_top.sv`; the local `sail.json` and UDB configuration
  already hold those values.
- Upstream adds `Zicclsm` to the CV32E20 configuration. The local UDB
  configuration now claims it too: the CVE2 load-store unit splits a
  misaligned access into two aligned bus transactions and the local
  `sail.json` already models no misaligned exception for the SoC memory
  regions. This is read from the RTL and configuration, not yet shown by a run.
- `RVMODEL_MAX_CYCLES_PER_TIMER_TICK` is dropped from `rvmodel_macros.h`, as
  upstream did.
