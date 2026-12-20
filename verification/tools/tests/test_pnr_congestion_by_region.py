"""Exercise both congestion-report CLI modes on a GCell in a wide keep-out."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "pnr_congestion_by_region.py"
INSTANCE = r"g_bank\[0\].u_macro"


class CongestionByRegion(unittest.TestCase):
    def run_report(self, *args):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            request, lef, report = (root / name for name in ("request.json", "macro.lef", "cong.rpt"))
            request.write_text(json.dumps({"macros": [
                {"instance": INSTANCE, "x_um": 20.7, "y_um": 20.7, "keepout": 40},
            ]}))
            lef.write_text("SIZE 683.1 BY 416.54 ;\n")
            # The centre (734.85, 106.95) is 31.05 um beyond the macro's right edge.
            report.write_text("violation type: Horizontal congestion\n"
                              "  srcs: net:a\n"
                              "  comment: capacity:0 usage:1 congestion:1\n"
                              "  bbox = (731.4, 103.5) - (738.3, 110.4) on Layer -\n")
            return subprocess.check_output([sys.executable, "-I", SCRIPT, request, lef, report, *args],
                                           text=True)

    def test_table_uses_fixed_column_margin(self):
        self.assertRegex(self.run_report(),
                         r"Horizontal\s+open \(std-cell region / die edge\)\s+1\s+1\s+1\n")

    def test_json_uses_request_keepout_and_instance(self):
        region, = json.loads(self.run_report("1"))
        self.assertEqual(region["where"], "keepout_band")
        self.assertEqual(region["macro"], INSTANCE)


if __name__ == "__main__":
    unittest.main()
