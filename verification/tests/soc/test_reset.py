"""Asynchronous rst_ni assertion while firmware/soc/reset.S runs (issue #352).

For every seed, each target condition is hit with two pulse classes:

  sub    assert and release between the same two rising edges
  multi  held across 2..8 rising edges, released between edges

The bench boots cleanly, counts how many cycles of one pass satisfy each
condition, picks one of them with the seed, and drives rst_ni low inside that
cycle (never on a clock edge). The `dsram_*`/`isram_*`
targets assert while a data-port write request to one of the four data words
is on that SRAM port, before the edge that would take it; their `_committed`
variants assert one edge later, after the SRAM has taken it, and the data must
survive.

After each assertion: outputs safe and internal reset low before the next
rising edge; no SRAM write request while reset is active; internal reset still
low after the first edge following release and high after the second; no SRAM
word changed except the enabled lanes of the targeted write; then a fresh boot
(first fetch, whole UART transcript captured from release, completion marker
cleared while in reset) must pass within PASS_TIMEOUT cycles.

Zero-delay RTL: this is logical behaviour only. It says nothing about physical
torn writes, reset recovery/removal timing or metastability.

Environment: RESET_SEEDS (default "1 2 3 4 5"), RESET_REPORT (JSON output
path), RESET_NEG (negative control: "outreset" or "noreboot", set by the
Makefile's soc-reset-negative).
"""
import json
import os
import random

import cocotb
from cocotb.handle import Force
from cocotb.triggers import RisingEdge, Timer

from soc_bench import SIG, Soc
from soc_top_bench import CLOCK_NS

BIT = 16                  # firmware sets DIV = 15
PROMPT = b"RST\n"
PASS_TIMEOUT = 8000       # cycles from release to the completion marker
DEPTH = 2048              # words per SRAM
TARGET_WORDS = (64, 65)   # the words reset.S stores to, in each SRAM
FINAL_WORD = 0x87887576   # each target word after a completed pass
MARKER = 0                # D-SRAM word
# Words no firmware store touches, seeded by the bench. 63 and 66 neighbour the targets.
CANARIES = {"dsram": (2, 63, 66, 1000, DEPTH - 1), "isram": (0, 63, 66, 1000, DEPTH - 1)}
WRITABLE = {"dsram": {MARKER, *TARGET_WORDS}, "isram": set(TARGET_WORDS)}

# Conditions the acceptance criteria require, then the after-the-edge write variants.
REQUIRED = ("rom_fetch", "uart_tx", "uart_rx", "gpio_drive", "wfi_sleep",
            "dsram_full", "dsram_partial", "isram_full", "isram_partial")
TARGETS = tuple((c, False) for c in REQUIRED) + tuple(
    (c, True) for c in REQUIRED if "sram" in c)
CLASSES = ("sub", "multi")


def lanes(be):
    return sum(0xFF << (8 * b) for b in range(4) if be >> b & 1)


def classify(pre, be, wdata, post):
    """What a targeted write left behind, relative to its enabled lanes."""
    mask = lanes(be)
    assert all((pre ^ wdata) >> (8 * b) & 0xFF for b in range(4) if be >> b & 1), (
        f"write values not distinguishable: pre {pre:#010x} wdata {wdata:#010x} be {be:#x}")
    if (pre ^ post) & ~mask & 0xFFFFFFFF:
        return "outside_mask"
    if post == pre:
        return "unchanged"
    if post == (pre & ~mask) | (wdata & mask):
        return "applied"
    enabled = [b for b in range(4) if be >> b & 1]
    if all((post >> 8 * b & 0xFF) in (pre >> 8 * b & 0xFF, wdata >> 8 * b & 0xFF)
           for b in enabled):
        return "partial"
    return "corrupt"


class Bench(Soc):
    def __init__(self, dut):
        super().__init__(dut)
        fab = dut.u_fabric
        self.ram = {"dsram": fab.u_dsram, "isram": fab.g_isram_1rw1r.u_isram}
        self.arrays = {n: [w.mem[i] for i in range(DEPTH)] for n, w in self.ram.items()}
        self.tasks = []
        self.uart = bytearray()
        self.core_edges = 0
        self.gated = 0       # consecutive sampled cycles without a core clock edge
        self.last_edges = 0

    async def watch_core_clock(self):
        while True:
            await RisingEdge(self.dut.u_core.clk)
            self.core_edges += 1

    # ---- memories ----------------------------------------------------------
    def seed_memories(self, rng):
        for name, array in self.arrays.items():
            for i in TARGET_WORDS:
                array[i].value = 0
            for i in CANARIES[name]:
                array[i].value = self.canary[name, i] = rng.getrandbits(32)
        self.arrays["dsram"][MARKER].value = 0

    def snapshot(self):
        """Every defined word of both SRAMs (never-written words are X: None)."""
        def read(h):
            v = h.value
            return int(v) if v.is_resolvable else None
        return {n: [read(h) for h in a] for n, a in self.arrays.items()}

    def check_canaries(self, when):
        for (name, i), want in self.canary.items():
            got = int(self.arrays[name][i].value)
            assert got == want, f"CANARY: {name}[{i}] {got:#010x} != {want:#010x} {when}"

    def write_request(self, name):
        """(word, byte enables, data) of the write on port 0 of an SRAM, or None."""
        r = self.ram[name]
        if int(r.csb0.value) or int(r.web0.value):
            return None
        word, be = int(r.addr0.value), int(r.wmask0.value)
        assert word in WRITABLE[name], f"firmware wrote {name}[{word}], outside its own words"
        return word, be, int(r.din0.value)

    # ---- conditions --------------------------------------------------------
    def conditions(self):
        """The set of conditions true now (mid-cycle, clk_i high)."""
        d, u = self.dut, self.dut.u_fabric.u_uart
        found = set()
        if int(d.u_fabric.rom_req.value):
            found.add("rom_fetch")
        if int(u.tx_active_q.value):
            found.add("uart_tx")
        if int(u.rx_active_q.value):
            found.add("uart_rx")
        oe = int(d.gpio_oe_o.value)
        if oe and int(d.gpio_o.value) & oe:
            found.add("gpio_drive")
        if int(d.core_sleep_o.value) and self.gated >= 3 and not int(d.u_core.clk.value):
            found.add("wfi_sleep")
        for name in self.ram:
            req = self.write_request(name)
            if req and req[0] in TARGET_WORDS:  # not the completion-marker store
                found.add(f"{name}_{'full' if req[1] == 0xF else 'partial'}")
        return found

    async def step(self, offset):
        """Go to `offset` ns after the next rising edge."""
        await RisingEdge(self.dut.clk_i)
        await Timer(offset, unit="ns")
        self.gated = self.gated + 1 if self.core_edges == self.last_edges else 0
        self.last_edges = self.core_edges

    # ---- host side of the UART, restarted at every release -----------------
    async def host(self, byte):
        """Capture every frame on uart_txd_o; answer the prompt with `byte`."""
        d = self.dut
        sent = False
        while True:
            while int(d.uart_txd_o.value):
                await RisingEdge(d.clk_i)
            await self.wait_cycles(BIT // 2)
            assert not int(d.uart_txd_o.value), "UART: start bit glitch"
            b = 0
            for k in range(8):
                await self.wait_cycles(BIT)
                b |= int(d.uart_txd_o.value) << k
            await self.wait_cycles(BIT)
            assert int(d.uart_txd_o.value), f"UART: bad stop bit after {b:#04x}"
            self.uart.append(b)
            if not sent and bytes(self.uart) == PROMPT:
                sent = True
                self.tasks.append(cocotb.start_soon(self.uart_tx(bytes([byte]), BIT)))

    def stop_host(self):
        for t in self.tasks:
            t.cancel()
        self.tasks = []
        self.dut.uart_rxd_i.value = 1
        self.uart = bytearray()

    def start_host(self, byte):
        self.stop_host()
        self.tasks.append(cocotb.start_soon(self.host(byte)))

    # ---- boot and pass -----------------------------------------------------
    async def boot(self, byte):
        """A clean reset between injections (release on a falling edge)."""
        self.stop_host()
        self.dut.rst_ni.value = 0
        await Timer(1, unit="ns")
        self.arrays["dsram"][MARKER].value = 0
        await self.reset()
        self.start_host(byte)
        self.gated = 0

    async def finish_pass(self, byte, when, fetches=None):
        """Wait, bounded, for the completion marker and the whole transcript."""
        marker = self.arrays["dsram"][MARKER]
        want = PROMPT + bytes([byte])
        for _ in range(PASS_TIMEOUT):
            await RisingEdge(self.dut.clk_i)
            if fetches is not None and not fetches and int(self.dut.u_fabric.rom_req.value):
                fetches.append(int(self.dut.u_fabric.rom_addr.value))
            if marker.value.is_resolvable and int(marker.value) == SIG and len(self.uart) >= len(want):
                break
        else:
            raise AssertionError(
                f"REBOOT-TIMEOUT: no completion {when} in {PASS_TIMEOUT} cycles "
                f"(uart {bytes(self.uart)!r})")
        assert bytes(self.uart) == want, f"UART: {bytes(self.uart)!r} != {want!r} {when}"
        for name, array in self.arrays.items():
            for i in TARGET_WORDS:
                got = int(array[i].value)
                assert got == FINAL_WORD, f"PASS: {name}[{i}] {got:#010x} {when}"

    def check_safe(self, when):
        """Outputs safe and internal reset active while rst_ni is low."""
        d = self.dut
        for name, want in (("gpio_oe_o", 0), ("gpio_o", 0), ("uart_txd_o", 1)):
            v = getattr(d, name).value
            assert v.is_resolvable and int(v) == want, f"ASYNC-OUTPUT: {name} = {v} {when}"
        assert int(d.rst_n.value) == 0, f"RESET-SYNC: internal reset inactive {when}"
        for name, r in self.ram.items():
            assert int(r.csb0.value) or int(r.web0.value), f"SRAM-WRITE: {name} request {when}"

    # ---- one injection -----------------------------------------------------
    async def inject(self, target, after_edge, klass, k, rng, byte, negative, report):
        """Run to the k-th cycle satisfying `target`, pulse rst_ni, check, reboot."""
        dut = self.dut
        await self.boot(byte)
        a = rng.randint(1, 7)  # ns into the cycle: clk_i is high until 10
        seen = 0
        for _ in range(PASS_TIMEOUT):
            await self.step(a)
            found = self.conditions()
            if target in found:
                if seen == k:
                    break
                seen += 1
        else:
            raise AssertionError(f"MISSING: condition {target} occurrence {k} not reached")

        row = {"target": target, "after_edge": after_edge, "class": klass, "occurrence": k}
        pre = self.snapshot()
        write = None
        if "sram" in target:
            name = target.split("_")[0]
            word, be, wdata = self.write_request(name)
            write = {"sram": name, "word": word, "be": be, "wdata": wdata, "pre": pre[name][word]}
        if after_edge:
            await RisingEdge(dut.clk_i)
            await Timer(a, unit="ns")

        # "immediately before assertion": same time step as the rst_ni write.
        row["hits"] = [f"{target}_committed"] if after_edge else sorted(found)
        if target == "gpio_drive":
            report["checkpoints"]["gpio_active_at_assert"] = int(dut.gpio_o.value) != 0
        if target == "wfi_sleep":
            report["checkpoints"]["confirmed_gated_sleep"] = True
        edges_at_assert = self.core_edges
        row["assert_ns_in_cycle"] = a
        dut.rst_ni.value = 0
        self.stop_host()
        await Timer(1, unit="ns")  # settle; still before the next rising edge
        self.check_safe("after assertion, before the next rising edge")
        self.arrays["dsram"][MARKER].value = 0  # no stale completion marker

        if klass == "sub":
            b = rng.randint(a + 2, 18)
            await Timer(b - a - 1, unit="ns")
            self.check_safe("before release of a sub-cycle pulse")
            row["held_rising_edges"] = 0
        else:
            n = rng.randint(2, 8)
            for _ in range(n):
                await RisingEdge(dut.clk_i)
                await Timer(1, unit="ns")
                self.check_safe("during a multi-cycle hold")
            b = rng.randint(2, 18)
            await Timer(b - 1, unit="ns")
            row["held_rising_edges"] = n
        row["release_ns_in_cycle"] = b
        if target == "wfi_sleep":
            row["core_clock_edges_during_reset"] = self.core_edges - edges_at_assert
        dut.rst_ni.value = 1
        self.start_host(byte)

        # Internal release: low through the first rising edge, high at the second.
        await Timer(1, unit="ns")
        assert int(dut.rst_n.value) == 0, "RESET-SYNC: released asynchronously"
        await RisingEdge(dut.clk_i)
        await Timer(1, unit="ns")
        assert int(dut.rst_n.value) == 0, "RESET-SYNC: released at the first edge"
        await Timer(CLOCK_NS - 2, unit="ns")
        assert int(dut.rst_n.value) == 0, "RESET-SYNC: released before the second edge"
        assert int(self.arrays["dsram"][MARKER].value) == 0, "stale completion marker"
        await RisingEdge(dut.clk_i)
        await Timer(1, unit="ns")
        assert int(dut.rst_n.value) == 1, "RESET-SYNC: still asserted after the second edge"

        # Observed state, before the rebooted core can reach a store.
        post = self.snapshot()
        allowed = None
        if write:
            name, word = write["sram"], write["word"]
            write["observed"] = post[name][word]
            write["result"] = classify(write["pre"], write["be"], write["wdata"], write["observed"])
            row["write"] = write
            if after_edge:  # the SRAM took it before reset: it must survive
                assert write["result"] == "applied", f"SRAM-RETENTION: {write}"
            allowed = (name, word)
            assert write["result"] not in ("outside_mask", "corrupt"), f"OUTSIDE-MASK: {write}"
        for name in pre:
            changed = [i for i in range(DEPTH)
                       if pre[name][i] != post[name][i] and (name, i) != allowed
                       and (name, i) != ("dsram", MARKER)]
            assert not changed, f"OUTSIDE-MASK: {name} words {changed[:8]} changed"
        self.check_canaries("after injection")

        if negative == "noreboot":
            # The core never starts fetching again: reset itself released normally.
            dut.u_core.fetch_enable_q.value = Force(0)
        fetches = []
        await self.finish_pass(byte, f"after reset in {target}", fetches)
        assert fetches == [report["first_fetch_word"]], f"BOOT: first fetch {fetches}"
        self.check_canaries("after the reboot pass")
        report["injections"].append(row)

    # ---- one seed ----------------------------------------------------------
    async def run_seed(self, seed, targets, negative, report):
        rng = random.Random(seed)
        byte = rng.randrange(256)
        self.canary = {}
        self.stop_host()
        self.dut.rst_ni.value = 0
        await Timer(1, unit="ns")
        self.seed_memories(rng)

        # Profile one clean pass: the first fetch and the cycles per condition.
        counts = dict.fromkeys(REQUIRED, 0)
        await self.boot(byte)
        first = None
        marker = self.arrays["dsram"][MARKER]
        for _ in range(PASS_TIMEOUT):
            await self.step(4)
            if first is None and int(self.dut.u_fabric.rom_req.value):
                first = int(self.dut.u_fabric.rom_addr.value)
            for c in self.conditions():
                counts[c] += 1
            if int(marker.value) == SIG:
                break
        await self.finish_pass(byte, "at initial boot")
        report["first_fetch_word"] = first
        report["checkpoints"]["initial_boot_passed"] = True
        missing = [c for c in REQUIRED if not counts[c]]
        assert not missing, f"MISSING: conditions never true in a clean pass: {missing}"
        report["seeds"][str(seed)] = {
            "rx_byte": byte, "profile_cycles": counts,
            "canaries": {f"{n}[{i}]": f"{v:#010x}" for (n, i), v in self.canary.items()}}

        for target, after_edge in targets:
            for klass in CLASSES:
                k = rng.randrange(counts[target])
                await self.inject(target, after_edge, klass, k, rng, byte, negative, report)
                report["injections"][-1]["seed"] = seed
                self.check_canaries("at the end of the injection")


def summarise(report, targets):
    """Hit and write-result counts; fail on any missing (condition, pulse class)."""
    names = [f"{c}_committed" if after else c for c, after in targets]
    hits = {n: dict.fromkeys(CLASSES, 0) for n in names}
    results = {}
    for row in report["injections"]:
        for h in row["hits"]:
            if h in hits:
                hits[h][row["class"]] += 1
        if "write" in row:
            key = f"{row['target']}{'_committed' if row['after_edge'] else ''}"
            r = results.setdefault(key, {})
            r[row["write"]["result"]] = r.get(row["write"]["result"], 0) + 1
    report["hit_counts"], report["write_results"] = hits, results
    missing = [f"{n}/{c}" for n, by in hits.items() for c in CLASSES if not by[c]]
    assert not missing, f"MISSING: no hit for {missing}"


@cocotb.test()
async def reset_during_operation(dut):
    seeds = [int(s) for s in os.environ.get("RESET_SEEDS", "1 2 3 4 5").split()]
    negative = os.environ.get("RESET_NEG", "")
    assert seeds and negative in ("", "outreset", "noreboot")
    # Each control only needs the one injection it is about.
    targets = {"": TARGETS, "outreset": (("gpio_drive", False),),
               "noreboot": (("wfi_sleep", False),)}[negative]
    report = {"negative_control": negative, "seeds_requested": seeds, "seeds": {},
              "checkpoints": {}, "injections": [], "verdict": "fail", "failure": None}
    b = Bench(dut)
    b.start_clock()
    cocotb.start_soon(b.watch_core_clock())
    try:
        for seed in seeds:
            await b.run_seed(seed, targets, negative, report)
            dut._log.info("seed %d: %d injections so far", seed, len(report["injections"]))
        summarise(report, targets)
        report["verdict"] = "pass"
    except AssertionError as e:
        report["failure"] = str(e)
        raise
    finally:
        path = os.environ.get("RESET_REPORT")
        if path:
            with open(path, "w") as f:
                json.dump(report, f, indent=1)
