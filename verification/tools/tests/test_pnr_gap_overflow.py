"""Gap tabulation from a saved congestion report: edge classes, pin sides, net kinds."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "pnr_gap_overflow.py"
LEF = ("MACRO sky130_sram_2kbyte_1rw1r_32x512_8\n  SIZE 683.1 BY 416.54\n"
       "  PIN dout1[0]\n    LAYER met4\n      RECT 143.0 415.5 144.3 416.54\n  END dout1[0]\n"
       "  PIN din0[0]\n    LAYER met4\n      RECT 115.0 0.0 116.3 1.04\n  END din0[0]\n"
       "  PIN vssd1\n    LAYER met4\n      RECT 680.0 208.0 682.0 209.0\n  END vssd1\n"
       "END sky130_sram_2kbyte_1rw1r_32x512_8\n")
REQUEST = {"macros": [
    {"instance": "u_fabric/g_isram_1rw1r.u_isram/g_bank\\[1\\].u_macro", "x_um": 20.7, "y_um": 510.6,
     "orientation": "MY", "halo": 2.0, "keepout": 6.9},
    {"instance": "u_fabric/g_isram_1rw1r.u_isram/g_bank\\[2\\].u_macro", "x_um": 20.7, "y_um": 1007.4,
     "orientation": "R180", "halo": 2.0, "keepout": 6.9},
]}
REPORT = (
    "violation type: Horizontal congestion\n"
    "  srcs: net:u_fabric/isd_rdata[0] net:u_fabric/g_isram_1rw1r.u_isram/net2756 net:clknet_0_clk_i_regs\n"
    "  comment: capacity:25 usage:29 congestion:4\n"
    "  bbox = (669.3, 938.4) - (676.2, 945.3) on Layer -\n"
    "violation type: Vertical congestion\n"
    "  srcs: net:u_fabric/g_isram_1rw1r.u_isram/bank_dout1\\[1\\][17]\n"
    "  comment: capacity:0 usage:1 congestion:1\n"
    "  bbox = (303.6, 924.6) - (310.5, 931.5) on Layer -\n"
    "violation type: Horizontal congestion\n"
    "  srcs: net:elsewhere\n"
    "  comment: capacity:20 usage:30 congestion:10\n"
    "  bbox = (1104.0, 952.2) - (1110.9, 959.1) on Layer -\n"
    "violation type: Horizontal congestion\n"
    "  srcs: net:inside\n"
    "  comment: capacity:1 usage:4 congestion:3\n"
    "  bbox = (683.1, 1007.4) - (690.0, 1014.3) on Layer -\n"
)
NETLIST = r"""module soc_top(clk_i);
  input clk_i;
  wire clk_i;
  u_fabric u_fabric (
    .clk_i(clk_i)
  );
endmodule
module u_fabric(clk_i);
  input clk_i;
  wire clk_i;
  wire [0:0] isd_rdata;
  wire readback;
  wire x;
  wire y;
  sram_wrapper \g_isram_1rw1r.u_isram (
    .clk_i(clk_i),
    .data_o(isd_rdata),
    .copy_o(readback)
  );
  sky130_fd_sc_hd__inv_1 \u_rom/_01_ (
    .A(readback),
    .Y(y)
  );
  sky130_fd_sc_hd__inv_1 \u_xbar/_240_ (
    .A(isd_rdata[0]),
    .Y(x)
  );
endmodule
module sram_wrapper(clk_i, data_o, copy_o);
  input clk_i;
  output [0:0] data_o;
  output copy_o;
  wire q;
  sky130_fd_sc_hd__buf_1 _049_ (
    .A(clk_i),
    .X(q)
  );
  assign data_o[0] = q;
  assign copy_o = q;
endmodule
"""


class GapOverflow(unittest.TestCase):
    def run_report(self, netlist):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            request, lef, report = (root / n for n in ("request.json", "macro.lef", "cong.rpt"))
            request.write_text(json.dumps(REQUEST))
            lef.write_text(LEF)
            report.write_text(REPORT)
            cmd = [sys.executable, "-I", SCRIPT, request, lef, report, "--gap-above=0"]
            if netlist:
                (root / "soc_top.v").write_text(NETLIST)
                cmd.append(root / "soc_top.v")
            return subprocess.check_output([str(c) for c in cmd], text=True)

    def test_gap_bounds_and_edge_classes(self):
        out = self.run_report(False)
        self.assertIn("gcell 6.9 um; gap above u_fabric/g_isram_1rw1r.u_isram/g_bank\\[1\\].u_macro "
                      "(y 927.14 .. 1007.40 um, 80.26 um), column x 20.7 .. 703.8 um, keep-out 6.9 um, "
                      "placeable strip 66.46 um", out)
        self.assertIn("violations with centre in the gap or its keep-out bands: 2 edges, 5 overflow units", out)
        self.assertIn("horizontal gap            positive capacity:   1 edges,   4 units, capacity 25..25, "
                      "usage 29..29", out)
        self.assertIn("positive-capacity edges: 1 edges, 4 units; zero-capacity markers: 1 edges, 1 units", out)
        self.assertNotIn("elsewhere", out)
        self.assertNotIn("net:inside", out)

    def test_pins_facing_the_gap_follow_the_orientations(self):
        out = self.run_report(False)
        # Both banks present their LEF north side (dout1[0]) to the gap; din0[0] faces away.
        self.assertIn("pins facing the gap: 2 ({'dout1[*]': 2}) at x 560.2 .. 560.2 um", out)

    def test_net_kinds(self):
        out = self.run_report(True)
        self.assertIn("synthesized     1 nets,    1 incidences", out)
        self.assertIn("resizer         1 nets,    1 incidences", out)
        self.assertIn("CTS             1 nets,    1 incidences", out)
        self.assertIn("    1 u_fabric/g_isram_1rw1r.u_isram", out)

    def test_aliased_child_outputs_retain_driver_and_both_loads(self):
        out = self.run_report(True)
        self.assertIn("    1 instruction SRAM wrapper -> ROM+crossbar", out)
        self.assertIn("    (0 not found in the netlist)", out)


if __name__ == "__main__":
    unittest.main()
