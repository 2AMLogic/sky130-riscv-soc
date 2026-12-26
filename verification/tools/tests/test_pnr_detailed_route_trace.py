"""Exercise the detailed-route trace CLI on completed, interrupted and malformed logs."""
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "pnr_detailed_route_trace.py"

LOG = """[INFO DRT-0194] Start detail routing.
[INFO DRT-0195] Start 0th optimization iteration.
    Completing 30% with 5 violations.
    elapsed time = 00:00:02, memory = 1.00 (MB).
    Completing 100% with 9 violations.
    elapsed time = 00:00:10, memory = 1.00 (MB).
[INFO DRT-0199]   Number of violations = 9.
Viol/Layer        mcon   met1   met2
Cut Spacing          1      0      0
Metal Spacing        0      2      1
Short                0      4      1
[INFO DRT-0267] cpu time = 00:00:12, elapsed time = 00:00:11, memory = 1.00 (MB), peak = 1.00 (MB)
Total wire length = 100 um.
Total wire length on LAYER li1 = 0 um.
Total number of vias = 10.

[INFO DRT-0195] Start 1st optimization iteration.
    Completing 10% with 9 violations.
    elapsed time = 00:00:00, memory = 1.00 (MB).
    Completing 100% with 3 violations.
    elapsed time = 00:01:00, memory = 1.00 (MB).
[INFO DRT-0199]   Number of violations = 3.
Viol/Layer        met1   met2
Metal Spacing        1      1
Short                1      0
[INFO DRT-0267] cpu time = 00:01:30, elapsed time = 00:01:01, memory = 1.00 (MB), peak = 1.00 (MB)
Total wire length = 110 um.
Total number of vias = 12.

[INFO DRT-0195] Start 2nd optimization iteration.
    Completing 50% with 3 violations.
    elapsed time = 00:00:40, memory = 1.00 (MB).
"""


CLEAN_COUNT = """[INFO DRT-0199]   Number of violations = 0.
[INFO DRT-0267] cpu time = 00:00:42, elapsed time = 00:00:41, memory = 1.00 (MB), peak = 1.00 (MB)
Total wire length = 110 um.
Total number of vias = 12.
"""


class DetailedRouteTrace(unittest.TestCase):
    def run_trace(self, log=LOG, options=("--json", "trace.json", "--csv", "trace.csv")):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "route.log").write_text(log)
            proc = subprocess.run(
                [sys.executable, "-I", SCRIPT, "route.log", *options],
                cwd=root, capture_output=True, text=True, timeout=5)
            trace = json.loads((root / "trace.json").read_text()) if (root / "trace.json").exists() else None
            rows = list(csv.DictReader(io.StringIO((root / "trace.csv").read_text()))) \
                if (root / "trace.csv").exists() else []
            return proc, trace, rows

    def test_completed_and_interrupted_iterations(self):
        proc, trace, _ = self.run_trace()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(trace["passes_started"], 1)
        first, second, third = trace["iterations"]
        self.assertEqual((first["state"], first["violations"], first["cpu_s"], first["elapsed_s"]),
                         ("completed", 9, 12, 11))
        self.assertEqual(first["types"]["Short"], {"mcon": 0, "met1": 4, "met2": 1})
        self.assertEqual((first["wirelength_um"], first["vias"]), (100, 10))
        self.assertEqual(first["progress"][-1], [100, 9])
        self.assertEqual((second["violations"], second["elapsed_s"]), (3, 61))
        self.assertEqual(third["state"], "in_progress")
        self.assertEqual(third["progress"], [[50, 3]])
        self.assertNotIn("violations", third)

    def test_csv_delta_and_breakdown(self):
        proc, _, rows = self.run_trace(options=("--json=trace.json", "--csv=trace.csv"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual([(r["iteration"], r["state"]) for r in rows],
                         [("0", "completed"), ("1", "completed"), ("2", "in_progress")])
        self.assertEqual((rows[0]["delta"], rows[1]["delta"]), ("", "-6"))
        self.assertEqual(rows[1]["by_type"], "Metal Spacing:2;Short:1")
        self.assertEqual(rows[1]["by_layer"], "met1:2;met2:1")
        self.assertEqual((rows[2]["violations"], rows[2]["by_type"], rows[2]["elapsed_s"]), ("", "", ""))
        self.assertEqual((rows[2]["last_progress_pct"], rows[2]["progress_violations"]), ("50", "3"))

    def test_summary_names_the_interrupted_iteration(self):
        proc, _, _ = self.run_trace()
        self.assertIn("3 started, 2 completed, 1 in progress at the end of the log", proc.stdout)
        self.assertIn('iteration 2 of pass 1: last line "Completing 50% with 3 violations."', proc.stdout)
        self.assertIn("after iteration 0: 9; after iteration 1: 3 (-66.7 %)", proc.stdout)

    def test_table_must_sum_to_the_count(self):
        proc, trace, _ = self.run_trace(LOG.replace("Short                0      4      1",
                                                    "Short                0      3      1"))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Viol/Layer table sums to 8, DRT-0199 says 9", proc.stderr)
        self.assertIsNone(trace)

    def test_convergence_without_table_keeps_the_timing_line(self):
        proc, trace, rows = self.run_trace(LOG + CLEAN_COUNT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        last = trace["iterations"][-1]
        self.assertEqual((last["state"], last["violations"], last["layers"], last["types"]),
                         ("completed", 0, [], {}))
        self.assertEqual((last["cpu_s"], last["elapsed_s"], last["wirelength_um"], last["vias"]),
                         (42, 41, 110, 12))
        self.assertEqual((rows[-1]["violations"], rows[-1]["delta"], rows[-1]["by_type"]),
                         ("0", "-3", ""))
        self.assertIn("after iteration 2: 0 (-100.0 %)", proc.stdout)

    def test_clean_first_iteration_with_or_without_table(self):
        start = ("[INFO DRT-0194] Start detail routing.\n"
                 "[INFO DRT-0195] Start 0th optimization iteration.\n")
        for table in ("", "Viol/Layer        met1\nShort                0\n"):
            with self.subTest(table=table):
                count, timing = CLEAN_COUNT.split("\n", 1)
                proc, trace, rows = self.run_trace(start + count + "\n" + table + timing)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(trace["iterations"][0]["elapsed_s"], 41)
                self.assertEqual((rows[0]["violations"], rows[0]["delta"]), ("0", ""))
                self.assertIn("violations after iteration 0: 0; after iteration 0: 0", proc.stdout.splitlines())

    def test_positive_count_requires_a_table(self):
        proc, trace, _ = self.run_trace(LOG + CLEAN_COUNT.replace("violations = 0.", "violations = 1."))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("expected a Viol/Layer header after DRT-0199", proc.stderr)
        self.assertIsNone(trace)

    def test_duplicate_type_reports_its_line(self):
        proc, trace, _ = self.run_trace(LOG.replace("Short                0      4", "Cut Spacing          0      4"))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("route.log: line 11: duplicate violation type 'Cut Spacing'", proc.stderr)
        self.assertIsNone(trace)

    def test_unknown_option_is_rejected(self):
        proc, _, _ = self.run_trace(options=("--unknown",))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("--unknown", proc.stderr)


if __name__ == "__main__":
    unittest.main()
