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

    def test_spacing_and_load_examples(self):
        folder = ROOT / "simulations" / "twin"
        with (folder / "spacing.csv").open() as src:
            k = {int(r["centres_mm"]): float(r["abs_k"]) for r in csv.DictReader(src)}
        with (folder / "loads.csv").open() as src:
            q = {int(r["P1_ohm"]): float(r["Q"]) for r in csv.DictReader(src)}
        self.assertEqual(list(k), list(range(150, 361, 5)))
        self.assertTrue(all(k[d] > k[d + 5] > 0 for d in range(150, 360, 5)))
        self.assertLess(max(k.values()) * q[50], 1)
        crossing = 235 + 5 * (k[235] - 1 / q[330]) / (k[235] - k[240])
        self.assertEqual(round(crossing), 236)

    def test_seed_comparison_and_weak_controls(self):
        with (ROOT / "simulations/twin/seed.csv").open() as src:
            runs = {
                (int(r["seed_Hz"]), float(r["gain"]), float(r["step_ns"])): r
                for r in csv.DictReader(src)
            }
        for seed, mhz in [(6735000, 6.735), (6825000, 6.826)]:
            fine = float(runs[seed, 2.65, 0.35]["source_Hz"])
            coarse = float(runs[seed, 2.65, 0.7]["source_Hz"])
            self.assertEqual(round(fine / 1e6, 3), mhz)
            self.assertLess(abs(fine - coarse), 400)
            for step in (0.35, 0.7):
                control = runs[seed, 2.0, step]
                self.assertEqual(control["source_Hz"], "")
                self.assertLess(float(control["peak_B_V"]), 1e-6)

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
