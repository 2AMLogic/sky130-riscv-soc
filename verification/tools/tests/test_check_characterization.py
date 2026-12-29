"""Test for check_characterization.py: the committed report passes, each defect fails.

    python3 -I verification/tools/tests/test_check_characterization.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK = HERE.parent / "check_characterization.py"
ROOT = HERE.parents[2]


def run(*args):
    return subprocess.run([sys.executable, "-I", str(CHECK), *map(str, args)],
                          capture_output=True, text=True)


class CheckCharacterization(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "characterization", self.root / "characterization")
        (self.root / "spec").mkdir()
        shutil.copy(ROOT / "spec" / "soc.rows.json", self.root / "spec")
        self.data = json.loads((self.root / "characterization" / "rows.json").read_text())
        # Only the provenance files of the cited records are read.
        for row in self.data["rows"]:
            for record in row.get("records", []):
                d = self.root / record["path"]
                d.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / record["path"] / "provenance.json", d)

    def row(self, rid):
        return next(r for r in self.data["rows"] if r["id"] == rid)

    def fails(self, message):
        (self.root / "characterization" / "rows.json").write_text(json.dumps(self.data))
        # --write must not paper over a defect in rows.json.
        for args in ((self.root,), ("--write", self.root)):
            r = run(*args)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn(message, r.stderr)

    def test_committed_report_passes(self):
        for root in (ROOT, self.root):
            r = run(root)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_row(self):
        self.data["rows"].remove(self.row("8a"))
        self.fails("row 8a: missing")

    def test_extra_row(self):
        self.data["rows"].append(dict(self.row("14"), id="15"))
        self.fails("row 15: not in spec/soc.rows.json")

    def test_duplicated_row(self):
        self.data["rows"].append(dict(self.row("14")))
        self.fails("row 14: duplicated")

    def test_cited_path_missing(self):
        self.row("1")["records"][0]["path"] = "verification/records/archtest/nope"
        self.fails("does not exist")

    def test_cited_path_outside_records(self):
        self.row("1")["records"][0]["path"] = "verification/records/../../spec"
        self.fails("not a verification/records/<kind>/<record> directory")

    def test_wrong_commit(self):
        self.row("1")["records"][0]["commit"] = "0" * 40
        self.fails("differs from")

    def test_gap_without_reason(self):
        self.row("11")["reason"] = " "
        self.fails("without a reason")

    def test_missing_corner(self):
        del self.data["figures"]["power"]["ff_n40C_1v95"]
        self.fails("need exactly the corners")

    def test_figure_from_interrupted_route(self):
        # Row 8's place-and-route record stopped in detailed routing: its die
        # size must not become a routed area, whatever layout_state claims.
        source = self.row("8")
        self.data["figures"]["area"]["tt_025C_1v80"] = {
            "status": "cited", "records": source["records"], "scope": "x",
            "value": 3.8025, "unit": "mm2", "layout_state": "post-route"}
        self.fails("figures area tt_025C_1v80: must stay not_measured")

    def test_stale_report(self):
        with (self.root / "characterization" / "report.md").open("a") as f:
            f.write("edited\n")
        r = run(self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("report.md differs", r.stderr)


if __name__ == "__main__":
    unittest.main()
