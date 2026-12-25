"""Shared cocotb bench core for rtl/soc_top.sv: the whole SoC running one ROM
image.  Importable from every testbench directory (verification/cocotb.mk puts
this directory on PYTHONPATH).

Two testbenches drive this DUT -- verification/tests/boot (the boot test) and
verification/tests/soc (the firmware tests, including the synthesized-netlist
run) -- and the Makefile builds it from one source list (`SOC_SRC`,
verification/Makefile) at one clock period for both.  So the clocking, the
reset sequence, the D-SRAM peek and the result-block preload are stated once
here instead of twice.

**The reset sequence, stated once.**  Hold `rst_ni` low, four rising edges,
release it on a falling edge.  `reset` is callable on its own, separately from
`start_clock`, because verification/tests/boot/test_boot.py resets a running
SoC three times in one test.

**The D-SRAM peek.**  The firmware writes its result block into the first
words of D-SRAM, and the tests read them straight out of the memory array.
`words` lets a bench address those words by name (the boot firmware's block
has a fixed, documented layout) as well as by index.  On RTL the array is
`u_fabric.u_dsram.mem`, the behavioural `soc_sram_i` memory.  With
`SOC_GATE=1` the DUT is the synthesized netlist instead, whose D-SRAM is four
macro stand-ins (`u_fabric.u_dsram.g_bank[k].u_macro`, 512 words each, bank =
addr[10:9]), so the block is bank 0's `mem`: the stand-in model's memory, not
a model of the macro's own (verification/models/).  Either way the same
`word`/`wait_word`/`preload` run, so every assertion that runs on RTL also
runs on a netlist (issue #333).

**Not shared, deliberately: what each bench watches.**  The boot test's
data-side OBI error monitor (verification/tests/boot/test_boot.py) and the
firmware tests' UART codecs (verification/tests/soc/soc_bench.py) have no
counterpart on the other side; each bench keeps its own.
"""
import os

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge

#: Clock period the soc_top benches run at, nanoseconds.
#: (tests/xbar and tests/periph clock soc_fabric at obi_bench.CLOCK_NS.)
CLOCK_NS = 20

#: Rising edges `rst_ni` is held low for before it is released.
RESET_CYCLES = 4

#: D-SRAM result-block words zeroed before a run, so a value left by an
#: earlier run cannot pass for one the firmware wrote this time.
PRELOAD_WORDS = 8

#: Netlist D-SRAM, bank 0 (`g_bank[0].u_macro` in soc_sram_i: bank = addr[10:9],
#: 512 words a bank), which holds the first 512 words of D-SRAM: the whole
#: result block. Icarus reports the escaped instance name without its backslash.
GATE_DSRAM_BANK0 = "g_bank[0].u_macro"


class SocTop:
    """`soc_top`'s shared half: clock, reset, and the D-SRAM result block.

    `words` is an optional name -> index map for `word`/`wait_word`; a bench
    whose firmware has a documented result-block layout passes it and then
    addresses words by name.
    """

    def __init__(self, dut, words=None):
        self.dut = dut
        self.gate = os.environ.get("SOC_GATE") == "1"
        self.mem = self.dsram_words()
        self.words = words or {}

    def dsram_words(self):
        """The D-SRAM word array: `soc_sram_i.mem` on RTL, bank 0 of the macro
        stand-ins on the netlist (module docstring, "The D-SRAM peek")."""
        if not self.gate:
            return self.dut.u_fabric.u_dsram.mem
        # The instance name is escaped in the netlist (`\\g_bank[0].u_macro`), and
        # under Icarus nothing below it can be looked up by name: a lookup of the
        # instance hands back a second, array-typed handle with no children, and
        # `mem` is not found under the instance either. Iterating the children
        # does reach them, so both the bank and its `mem` are found that way.
        for bank in self.dut.u_fabric.u_dsram:
            if bank._name == GATE_DSRAM_BANK0:
                for child in bank:
                    if child._name == "mem":
                        return child
                break
        raise LookupError(f"no {GATE_DSRAM_BANK0}.mem under u_fabric.u_dsram: the netlist's D-SRAM changed")

    def word(self, i):
        """D-SRAM word `i`, an index or a `words` name."""
        return int(self.mem[self.words.get(i, i)].value)

    def preload(self, nwords=PRELOAD_WORDS):
        """Zero the result block."""
        for i in range(nwords):
            self.mem[i].value = 0

    def start_clock(self):
        """Idle the non-bus inputs and start `clk_i`.  Does not reset."""
        self.dut.uart_rxd_i.value = 1
        self.dut.gpio_i.value = 0  # GPIO pins undriven would feed X into the irq inputs
        cocotb.start_soon(Clock(self.dut.clk_i, CLOCK_NS, unit="ns").start())

    async def reset(self, cycles=RESET_CYCLES):
        """Hold `rst_ni` low for `cycles` rising edges, release on a falling edge."""
        self.dut.rst_ni.value = 0
        for _ in range(cycles):
            await RisingEdge(self.dut.clk_i)
        await FallingEdge(self.dut.clk_i)
        self.dut.rst_ni.value = 1

    async def wait_word(self, i, value, timeout):
        """Wait for D-SRAM word `i` to read `value`; fail after `timeout` cycles."""
        index = self.words.get(i, i)
        for _ in range(timeout):
            await RisingEdge(self.dut.clk_i)
            if int(self.mem[index].value) == value:
                return
        raise AssertionError(f"D-SRAM word {i} never became {value:#x} in {timeout} cycles")
