"""Both congestion-report CLI modes: wide keep-out attribution and report validation."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "pnr_congestion_by_region.py"
INSTANCE = r"g_bank\[0\].u_macro"
# The centre (734.85, 106.95) is 31.05 um beyond the macro's right edge.
REPORT = ("violation type: Horizontal congestion\n"
          "  srcs: net:a\n"
          "  comment: capacity:0 usage:1 congestion:1\n"
          "  bbox = (731.4, 103.5) - (738.3, 110.4) on Layer -\n")


class CongestionByRegion(unittest.TestCase):
    def run_cli(self, text, *args):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            request, lef, report = (root / name for name in ("request.json", "macro.lef", "cong.rpt"))
            request.write_text(json.dumps({"macros": [
                {"instance": INSTANCE, "x_um": 20.7, "y_um": 20.7, "keepout": 40},
            ]}))
            lef.write_text("SIZE 683.1 BY 416.54 ;\n")
            report.write_text(text)
            return subprocess.run([sys.executable, "-I", SCRIPT, request, lef, report, *args],
                                  capture_output=True, text=True, check=False)

    def run_report(self, *args, text=REPORT):
        run = self.run_cli(text, *args)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def test_table_uses_fixed_column_margin(self):
        self.assertRegex(self.run_report(),
                         r"Horizontal\s+open \(std-cell region / die edge\)\s+1\s+1\s+1\n")

    def test_json_uses_request_keepout_and_instance(self):
        region, = json.loads(self.run_report("1"))
        self.assertEqual(region["where"], "keepout_band")
        self.assertEqual(region["macro"], INSTANCE)
        self.assertEqual(region["direction"], "horizontal")

    def test_empty_report_gives_an_empty_result(self):
        self.assertEqual(self.run_report(text="").splitlines()[1:], ["total overflow 0 in 0 tiles"])
        self.assertEqual(json.loads(self.run_report("5", text="")), [])

    def test_incomplete_violation_does_not_borrow_the_next_record(self):
        incomplete = "violation type: Vertical congestion\n  srcs: net:b\n"
        for text, number in ((incomplete + REPORT, 1), (REPORT + incomplete + REPORT, 2),
                             (REPORT + incomplete, 2)):
            for args in ((), ("5",)):
                with self.subTest(number=number, args=args, text=text):
                    run = self.run_cli(text, *args)
                    self.assertNotEqual(run.returncode, 0)
                    self.assertEqual(run.stdout, "")
                    self.assertIn(f"invalid violation record {number}", run.stderr)


if __name__ == "__main__":
    unittest.main()
