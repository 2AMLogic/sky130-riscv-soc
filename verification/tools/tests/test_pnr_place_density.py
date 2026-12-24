"""Per-bin standard-cell fill of a placed DEF: available area, clipping, kinds and modules."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "pnr_place_density.py"
LEF = ("SITE unithd\n  SIZE 0.46 BY 2.72 ;\nEND unithd\n"
       "MACRO sky130_fd_sc_hd__inv_1\n  SIZE 1.38 BY 2.72 ;\nEND sky130_fd_sc_hd__inv_1\n"
       "MACRO sky130_fd_sc_hd__buf_1\n  SIZE 1.84 BY 2.72 ;\nEND sky130_fd_sc_hd__buf_1\n"
       "MACRO sky130_fd_sc_hd__tapvpwrvgnd_1\n  SIZE 0.46 BY 2.72 ;\nEND sky130_fd_sc_hd__tapvpwrvgnd_1\n")
NETLIST = r"""module soc_top(clk_i);
  input clk_i;
  wire clk_i;
  u_a u_a (
    .clk_i(clk_i)
  );
  sky130_fd_sc_hd__inv_1 \_9_ (
    .A(clk_i),
    .Y(clk_i)
  );
endmodule
module u_a(clk_i);
  input clk_i;
  sky130_fd_sc_hd__inv_1 \_1_ (
    .A(clk_i),
    .Y(clk_i)
  );
  sky130_fd_sc_hd__inv_1 \_5_ (
    .A(clk_i),
    .Y(clk_i)
  );
  sky130_fd_sc_hd__inv_1 \_7_ (
    .A(clk_i),
    .Y(clk_i)
  );
  sky130_fd_sc_hd__inv_1 \_8_ (
    .A(clk_i),
    .Y(clk_i)
  );
endmodule
"""
# Two 27.6 um rows inside one GCell row; a placement blockage over x 6.9-13.8 of the lower one.
# Lower row (y 0): _1_ synthesized at x 0, wire1 inserted at x 15, TAP_1 at x 25, TAP_2 at x 8
# (inside the blockage).  Upper row (y 2.72): _5_ synthesized across the GCell edge at x 6.5,
# _3_ of an unknown module at x 20, _8_ synthesized across the strip/corridor edge at x 13.
DEF_HEAD = ("VERSION 5.8 ;\nDESIGN soc_top ;\nUNITS DISTANCE MICRONS 1000 ;\n"
            "DIEAREA ( 0 0 ) ( 27600 27600 ) ;\n"
            "ROW ROW_1 unithd 0 0 N DO 60 BY 1 STEP 460 0 ;\n"
            "ROW ROW_2 unithd 0 2720 FS DO 60 BY 1 STEP 460 0 ;\nTRACKS X 0 DO 1 STEP 460 LAYER li1 ;\n")
DEF_COMPONENTS = """COMPONENTS 8 ;
    - u_a/_1_ sky130_fd_sc_hd__inv_1 + PLACED ( 0 0 ) N ;
    - u_a/wire1 sky130_fd_sc_hd__buf_1 + SOURCE TIMING + PLACED ( 15000 0 ) N ;
    - TAP_1 sky130_fd_sc_hd__tapvpwrvgnd_1 + SOURCE DIST + FIXED ( 25000 0 ) N ;
    - TAP_2 sky130_fd_sc_hd__tapvpwrvgnd_1 + SOURCE DIST + FIXED ( 8000 0 ) N ;
    - u_a/_5_ sky130_fd_sc_hd__inv_1 + PLACED ( 6500 2720 ) FS ;
    - u_zzz/_3_ sky130_fd_sc_hd__inv_1 + SOURCE TIMING + PLACED ( 20000 2720 ) N ;
    - u_a/_8_ sky130_fd_sc_hd__inv_1 + PLACED ( 13000 2720 ) FS ;
    - u_m/u_macro sky130_sram_2kbyte_1rw1r_32x512_8 + FIXED ( 0 10000 ) N ;
END COMPONENTS
"""
DEF_TAIL = ("PINS 0 ;\nEND PINS\nBLOCKAGES 1 ;\n    - PLACEMENT RECT ( 6900 0 ) ( 13800 2720 ) ;\n"
            "END BLOCKAGES\nSPECIALNETS 0 ;\nEND SPECIALNETS\nEND DESIGN\n")
STRIP_CORRIDOR = ("--strip", "0", "0", "13.8", "5.44", "--corridor", "13.8", "0", "27.6", "5.44")
CSV_HEADER = ("col,row,available_um2,synthesized_um2,inserted_um2,tapcell_um2,"
              "n_synthesized,n_inserted,n_tapcell\n")


class PlaceDensity(unittest.TestCase):
    def run_density(self, *args, def_text=DEF_HEAD + DEF_COMPONENTS + DEF_TAIL, out_dir=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cells.lef").write_text(LEF)
            (root / "soc_top.v").write_text(NETLIST)
            (root / "soc_top.place.def").write_text(def_text)
            cmd = [sys.executable, "-I", SCRIPT, str(root / "soc_top.place.def"), str(root / "soc_top.v"),
                   str(root / "cells.lef"), *STRIP_CORRIDOR, *args]
            if out_dir:
                cmd += ["--out-dir", str(root / "out")]
            run = subprocess.run(cmd, check=False, capture_output=True, text=True)
            files = {p.name: p.read_text() for p in (root / "out").iterdir()} if out_dir else {}
            return run, files

    def check_density(self, *args, **kwargs):
        run, files = self.run_density(*args, **kwargs)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout, files

    def test_blockage_removes_the_whole_row_span_and_clips_per_bin(self):
        out, files = self.check_density(out_dir=True)
        self.assertIn("rows      2 on site unithd (0.46 x 2.72 um); 2 y positions from 0.0 to 5.44 um; "
                      "row area 150 um2 before the blockages", out)
        self.assertIn("placement blockages  1 PLACEMENT RECT\n    (6.9, 0.0) - (13.8, 2.72) um", out)
        # Lower row: 6.9 um left of the blockage and 13.8 um right of it; upper row untouched.
        self.assertRegex(out, r"\n  strip\s+2/2\s+56\s+10\s+0\s+0\s+17\.2%\s+17\.2%\s+17\.2%\s+3 / 0 / 0\n")
        self.assertRegex(out, r"\n  corridor\s+2/2\s+75\s+2\s+9\s+1\s+2\.1%\s+13\.8%\s+15\.4%\s+0 / 2 / 1\n")
        self.assertRegex(out, r"whole die\s+4/16\s+131\s+11\s+9\s+1\s+8\.6%\s+15\.2%\s+16\.2%\s+3 / 2 / 1\n")
        self.assertEqual(files["strip_bins.csv"], CSV_HEADER + "0,0,3754,484,0,0,2,0,0\n1,0,1877,484,0,0,1,0,0\n")
        self.assertEqual(files["corridor_bins.csv"], CSV_HEADER + "2,0,3754,158,691,0,0,2,0\n3,0,3754,0,185,125,0,0,1\n")
        self.assertIn("corridor: cells straddling the boundary (area counted, instance not): synthesized 1", out)
        self.assertEqual(files["modules.csv"], "module,module_instance,module_type\n0,(top),soc_top\n1,u_a,u_a\n"
                         "2,u_zzz,unresolved\n")
        self.assertEqual(files["strip_cells.csv"], "col,row,kind,module\n0,0,synthesized,1\n0,0,synthesized,1\n"
                         "1,0,synthesized,1\n")
        self.assertEqual(files["corridor_cells.csv"], "col,row,kind,module\n2,0,inserted,1\n2,0,inserted,2\n")
        record = json.loads(files["place_density.json"])
        self.assertAlmostEqual(record["regions"]["strip"]["available_um2"], 56.304, places=5)
        self.assertAlmostEqual(record["regions"]["strip"]["synthesized_um2"], 9.6832, places=5)
        self.assertAlmostEqual(record["regions"]["corridor"]["inserted_um2"], 8.7584, places=5)
        self.assertAlmostEqual(record["regions"]["strip"]["fill_synthesized_inserted"], 9.6832 / 56.304)
        self.assertEqual(record["regions"]["strip"]["bounds_um"], [0.0, 0.0, 13.8, 5.44])
        self.assertEqual(record["bin_um"], 6.9)
        self.assertEqual(record["regions"]["strip"]["by_module"],
                         [{"module_instance": "u_a", "module_type": "u_a", "n_synthesized": 3, "n_inserted": 0,
                           "n_tapcell": 0, "um2_synthesized": 9.6832, "um2_inserted": 0.0, "um2_tapcell": 0.0}])

    def test_kinds_follow_the_netlist_and_the_def_flags(self):
        out, _ = self.check_density()
        self.assertIn("components in the DEF  8: synthesized 3, inserted 2, tapcell 2, macro 1", out)
        self.assertIn("masters without a LEF size, counted as macros: sky130_sram_2kbyte_1rw1r_32x512_8 1", out)
        self.assertIn("DEF source flags      DIST 2, TIMING 2, none 3", out)
        self.assertIn("kind against source flag  inserted/TIMING 2, synthesized/none 3, tapcell/DIST 2", out)
        self.assertIn("netlist cell instances  5 standard cells and 0 macros; "
                      "standard cells not in the DEF (removed by repair) 2", out)
        self.assertIn("module unresolved (parent path is not a netlist module instance): inserted 1", out)

    def test_cells_inside_a_blockage_are_listed_and_left_out(self):
        out, _ = self.check_density()
        self.assertIn("cells outside the available placement area (left out of every area): tapcell 1", out)
        self.assertIn("strip: cells outside the available area inside this region: tapcell 1 (1 um2)", out)
        self.assertRegex(out, r"whole die: cells outside the available area inside this region: tapcell 1 \(1 um2\)")

    def test_modules_and_labels(self):
        out, _ = self.check_density()
        self.assertRegex(out, r"instances by module in the strip \(placement point inside\)\n"
                              r"  module instance\s+module type")
        self.assertRegex(out, r"\n  u_a\s+u_a\s+3\s+0\s+0\s+9\.7\s+0\.0\n")
        self.assertRegex(out, r"\(top\)\s+soc_top\s+0\s+0\s+1\s+0\.0\s+0\.0\n"
                              r"\s+u_a\s+u_a\s+0\s+1\s+0\s+1\.6\s+5\.0\n"
                              r"\s+u_zzz\s+unresolved\s+0\s+1\s+0\s+0\.0\s+3\.8\n")
        self.assertRegex(out, r"\n  top\s+3/0/0\s+0/2/1\s+0/2/1\s+3/2/1\n")

    def test_also_region_and_coarser_bins(self):
        out, _ = self.check_density("--also", "east", "6.9", "0", "13.8", "5.44")
        self.assertIn("east: x 6.9-13.8, y 0.0-5.44 um; 1 bins, 1 with available area", out)
        self.assertRegex(out, r"\n  east\s+1/1\s+19\s+5\s+0\s+0\s+25\.8%\s+25\.8%\s+25\.8%\s+1 / 0 / 0\n")
        self.assertIn("east: cells straddling the boundary (area counted, instance not): synthesized 1", out)
        out, _ = self.check_density("--bin-um", "13.8")
        self.assertRegex(out, r"\n  strip\s+1/1\s+56\s+10\s+0\s+0\s+17\.2%\s+17\.2%\s+17\.2%\s+3 / 0 / 0\n")
        self.assertIn("bin       13.8 x 13.8 um, grid origin (0, 0), clipped to the region", out)

    def test_unparsed_component_or_missing_site_fails(self):
        broken = DEF_COMPONENTS.replace("+ PLACED ( 0 0 ) N ;", "+ PLACED ;", 1)
        run, _ = self.run_density(def_text=DEF_HEAD + broken + DEF_TAIL)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("unparsed COMPONENTS line", run.stderr)
        self.assertEqual(run.stdout, "")
        run, _ = self.run_density(def_text=DEF_HEAD.replace("unithd", "othersite") + DEF_COMPONENTS + DEF_TAIL)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("no SITE size in the LEF files for row site(s) ['othersite']", run.stderr)
        self.assertEqual(run.stdout, "")


if __name__ == "__main__":
    unittest.main()
