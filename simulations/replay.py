"""Check published CSV results with ngspice. No hardware or network access."""

import csv
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulations/link"))
from link import ring
from tuning import sweep


def check(label, actual, expected, atol):
    if not math.isclose(float(actual), float(expected), rel_tol=1e-5, abs_tol=atol):
        raise ValueError(f"{label}: got {actual}, expected {expected}")


def replay():
    with (ROOT / "datasets/REM-SIM-001.csv").open() as f:
        for row in csv.DictReader(f):
            args = (
                float(row["bias_V"]),
                5,
                row["port"],
                row["pump_path"] == "I1",
                0.5,
                0.12,
            )
            _, freq, q, pump, amps, _ = ring(args)
            for field, result in zip(
                list(row)[3:], [freq, q, pump, *amps], strict=True
            ):
                check(f"{args} {field}", result, row[field], 1e-6)
            print("Probe OK", *args[:4])
    with (
        (ROOT / "datasets/REM-SIM-002.csv").open() as f,
        tempfile.TemporaryDirectory() as tmp,
    ):
        for row in list(csv.reader(f))[1:]:
            deck = ROOT / "simulations/charge" / ("charge_" + row[0] + ".cir")
            log = subprocess.run(
                ["ngspice", "-b", str(deck)],
                cwd=tmp,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            for key, ref in zip(
                ["cap10", "cap30", "cap60", "cap120", "peak", "imax"],
                row[4:],
                strict=True,
            ):
                val = float(
                    re.search(rf"^{key}\s*=\s*([-+.0-9eE]+)", log, re.MULTILINE)[1]
                )
                check(
                    f"{row[0]} {key}",
                    val * (1000 if key == "imax" else 1),
                    ref,
                    0.000051,
                )
            print("Storage OK", row[0])
    with (ROOT / "datasets/REM-SIM-003.csv").open() as f:
        rows = csv.reader(f)
        next(rows)
        for expected, actual in zip(rows, sweep(), strict=True):
            if expected[:4] != list(map(str, actual[:4])):
                raise ValueError("Tuning sweep parameters changed")
            for field, value, ref in zip(
                ("peak_Hz", "BW_Hz", "Q"), actual[4:], expected[4:], strict=True
            ):
                check(f"{expected[:4]} {field}", value, ref, 0.005)
        print("Tuning sweep OK")


if __name__ == "__main__":
    replay()
