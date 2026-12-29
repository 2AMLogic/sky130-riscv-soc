#!/usr/bin/env python3
"""Judge one negative control of the asynchronous-reset test (issue #352).

    python3 -I verification/tools/reset_negative.py CONTROL REPORT.json SIM_EXIT

The control passes only if the simulation failed, on the named assertion, after
the checkpoints that make the failure meaningful. A missing report (build or
simulator failure), a passing run or any other failure rejects it. Stdlib only.
"""
import json
import sys

EXPECT = {
    "outreset": ("ASYNC-OUTPUT: gpio_", ("initial_boot_passed", "gpio_active_at_assert")),
    "noreboot": ("REBOOT-TIMEOUT: ", ("initial_boot_passed", "confirmed_gated_sleep")),
}


def judge(control, report, sim_exit):
    """None if the control behaved as required, else why not."""
    prefix, checkpoints = EXPECT[control]
    if sim_exit == 0:
        return "the simulation passed"
    if report.get("negative_control") != control:
        return f"report is for {report.get('negative_control')!r}"
    failure = report.get("failure") or ""
    if not failure.startswith(prefix):
        return f"failed on something else: {failure[:200]!r}"
    missed = [c for c in checkpoints if not report.get("checkpoints", {}).get(c)]
    return f"checkpoints not reached: {missed}" if missed else None


def main(argv):
    control, path, sim_exit = argv[1], argv[2], int(argv[3])
    try:
        with open(path) as f:
            report = json.load(f)
    except (OSError, ValueError) as e:
        print(f"soc-reset-negative {control}: REJECTED: no report ({e})", file=sys.stderr)
        return 1
    why = judge(control, report, sim_exit)
    if why:
        print(f"soc-reset-negative {control}: REJECTED: {why}", file=sys.stderr)
        return 1
    print(f"soc-reset-negative {control}: rejected as required: {report['failure']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
