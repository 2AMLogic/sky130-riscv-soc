# Workload for the asynchronous-reset test (verification/tests/soc/test_reset.py,
# issue #352). One pass per boot: print "RST\n" (DIV = 15), drive GPIO with
# nonzero data, echo one received byte, write two words of each SRAM with
# SW/SB/SH, sleep in WFI until the machine timer is pending (mstatus.MIE = 0,
# so no trap is taken), then write SIG to D-SRAM word 0 and spin.
# Stores go only to D-SRAM words 0, 64, 65 and I-SRAM words 64, 65; the bench
# holds canaries elsewhere. Every byte a store writes differs from the byte it
# replaces, so the bench can tell an applied lane from an unchanged one.
#include "soc.inc"
    .equ ISRAM, 0x10000000
    .equ TARGET, 0x100                # word 64 of either SRAM
    .equ SLEEP, 400                   # mtime cycles

    .macro STORES base
    li   s1, \base + TARGET
    li   s3, 2
1:  li   t1, 0x11121314
    sw   t1, 0(s1)
    li   t1, 0x21222324
    sw   t1, 0(s1)
    li   t1, 0x31
    sb   t1, 0(s1)
    li   t1, 0x42
    sb   t1, 1(s1)
    li   t1, 0x53
    sb   t1, 2(s1)
    li   t1, 0x64
    sb   t1, 3(s1)
    li   t1, 0x7576
    sh   t1, 0(s1)
    li   t1, 0x8788
    sh   t1, 2(s1)
    addi s1, s1, 4
    addi s3, s3, -1
    bnez s3, 1b
    .endm

    VECTORS
_entry:
    li   s0, UART
    li   t1, 15
    sw   t1, UART_DIV(s0)
    la   s1, prompt
1:  lbu  a0, 0(s1)
    beqz a0, 2f
    PUTC a0
    addi s1, s1, 1
    j    1b
2:  li   s2, GPIO
    li   t1, 0xFF
    sw   t1, GPIO_DIR(s2)
    li   t1, 0xA5
    sw   t1, GPIO_OUT(s2)
3:  lw   t1, UART_STATUS(s0)
    andi t1, t1, 2                    # RX_VALID
    beqz t1, 3b
    lbu  a0, UART_DATA(s0)
    PUTC a0
    STORES DSRAM
    STORES ISRAM
    li   s2, TIMER
    li   t2, -1
    sw   t2, MTIMECMP_LO(s2)
    sw   zero, MTIMECMP_HI(s2)
    lw   t1, MTIME_LO(s2)
    addi t1, t1, SLEEP
    sw   t1, MTIMECMP_LO(s2)
    li   t1, 0x80                     # mie.MTIE
    csrw mie, t1
    wfi
    li   s2, DSRAM
    li   t1, SIG
    sw   t1, 0(s2)
_spin:
    j    _spin
    .section .rodata
prompt:
    .asciz "RST\n"
