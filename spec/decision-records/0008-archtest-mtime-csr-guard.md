# 0008 — Require a time CSR for ACT4's mtime write/readback cases

On 2026-12-02, rjwalters approved option b for #221 in attended decision
round `20261201-r23`, question `r23-soc221`. The ruling authorizes a
one-line local patch to the ACT4 generator at commit
`9929db1c3a84f90f808f39f21678d9cd98776147`. [Operator ruling on #221](https://github.com/2AMLogic/sky130-riscv-soc/issues/221#issuecomment-7361895234)

The SoC exposes memory-mapped `mtime` at `0x40002000`. CVE2 implements
neither the `time` nor the `timeh` CSR. ACT4's `cp_mtime_write` tests write
the timer through memory and then read it through those CSRs. Guarding only
on the timer address caused an unsupported CSR read to leave the address in
the destination register. Case 547 then compared a value derived from the
SoC timer address with one derived from Sail's CLINT address.

## Decision

At `generators/testgen/src/testgen/priv/extensions/Sm.py:1480`, emit the
following guard around both `cp_mtime_write` bins. This matches the time CSR
prerequisite in the upstream Sm test plan. [Pinned generator](https://github.com/riscv-non-isa/riscv-arch-test/blob/9929db1c3a84f90f808f39f21678d9cd98776147/generators/testgen/src/testgen/priv/extensions/Sm.py#L1470-L1503)

```c
#if defined(RVMODEL_MTIME_ADDRESS) && (defined(ZICNTR_SUPPORTED) || defined(UDB_TIME_CSR_IMPLEMENTED))
```

The build copies the verified import, applies the patch at this pin, then
generates the assembly for both Sail and the DUT. The selected
`priv/Sm/Sm_mcsr_cntr-00` test still exercises the subsequent `mcycle`,
`minstret` and memory-mapped `mtime` wraparound cases.

## Retirement

On a re-pin, check how upstream handles both CSR-read bins and rerun the
negative control and the selected suite. Retire the local patch and its
build step once the new upstream generator enforces the prerequisite.
Applying a patch at another commit requires a new decision.
