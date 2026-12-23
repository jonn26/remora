"""Checks that also run on the Pages builder without KiCad or OpenCascade."""

import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARDS = ("rb01", "rb02", "rb03")


def rows(folder, name):
    with (ROOT / "hardware" / folder / name).open(newline="") as f:
        return {row["Ref"]: row for row in csv.DictReader(f)}


class Twin(unittest.TestCase):
    def test_mating_headers(self):
        base = rows("rb01", "Connections.csv")
        positions = rows("rb01", "Placement.csv")
        for card, dx, first in [("rb02", 1, 1), ("rb03", 56, 3)]:
            bom = rows(card, "Connections.csv")
            parts = rows(card, "Placement.csv")
            for i, count in enumerate((8, 5)):
                socket, header = f"J{first + i}", f"J{1 + i}"
                pins = bom[header]["Pins"]
                self.assertEqual(len(pins.split(" | ")), count)
                self.assertEqual(pins, base[socket]["Pins"])
                self.assertEqual(parts[header]["Body side"], "Back")
                for axis, offset in [("X mm", dx), ("Y mm", 1)]:
                    self.assertAlmostEqual(
                        float(positions[socket][axis]),
                        offset + float(parts[header][axis]),
                    )

    def test_default_breaks(self):
        for board, refs in [("rb01", ("R21", "R22", "C26")), ("rb02", ("R10",))]:
            parts = rows(board, "Connections.csv")
            for ref in refs:
                self.assertEqual(parts[ref]["Population"], "DNP", (board, ref))

    def test_download_manifest(self):
        public = set((ROOT / "tools/downloads.txt").read_text().splitlines())
        for board in BOARDS:
            folder = ROOT / "hardware" / board
            for suffix in ("pcb", "sch", "pro"):
                name = f"hardware/{board}/Remora_{board.upper()}.kicad_{suffix}"
                self.assertIn(name, public)
            for path in folder.rglob("*"):
                if path.suffix in {".kicad_mod", ".kicad_sym", ".step", ".pdf", ".csv"}:
                    self.assertIn(path.relative_to(ROOT).as_posix(), public)
        for name in ("Twin.html", "Twin.glb", "Stack.step", "Spacer_11p04.stl"):
            self.assertIn("mechanical/twin/" + name, public)
        for name in public:
            self.assertFalse(name.endswith(".kicad_prl") or "/.ruff_cache/" in name)
