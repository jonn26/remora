"""Replay the short seed comparison with ngspice. Write CSV to stdout."""

import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile

TEMPLATE = Path(__file__).with_name("pair.cir").read_text()
START, STOP = 300e-6, 350e-6


def measure(path):
    """Mean cycle rate on the source and peak magnitudes on both resonators."""
    crossings = []
    peak_a = peak_b = 0.0
    prev = None
    with path.open() as wave:
        for line in wave:
            t, a, b = map(float, line.split())
            if prev and prev[1] < 0 <= a:
                last, low = prev
                zero = last - low * (t - last) / (a - low)
                if START <= zero < STOP:
                    crossings.append(zero)
            if START <= t < STOP:
                peak_a = max(peak_a, abs(a))
                peak_b = max(peak_b, abs(b))
            prev = t, a
    if prev is None or prev[0] < STOP:
        raise ValueError("Incomplete transient")
    # Suppress frequency readout for decayed signals in this model.
    hz = None
    if peak_a > 1e-3 and len(crossings) > 1:
        hz = (len(crossings) - 1) / (crossings[-1] - crossings[0])
    return hz, peak_a, peak_b


def simulate(seed, gain, step):
    circuit = TEMPLATE.replace(
        "seed_hz=6735000 scale=1", f"seed_hz={seed} scale={gain / 2.65}"
    ).replace("0.35n", f"{step}n")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "case.cir").write_text(circuit)
        subprocess.run(
            ["ngspice", "-b", "case.cir"],
            cwd=folder,
            check=True,
            stdout=subprocess.DEVNULL,
            timeout=150,
        )
        return measure(folder / "traces.dat")


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["seed_Hz", "gain", "step_ns", "source_Hz", "peak_A_V", "peak_B_V"])
    for step in (0.35, 0.7):
        for gain in (2.65, 2.0):
            for seed in (6735000, 6825000):
                hz, a, b = simulate(seed, gain, step)
                if not all(map(math.isfinite, (a, b))):
                    raise ValueError("Nonfinite amplitude")
                out.writerow(
                    [
                        seed,
                        gain,
                        step,
                        round(hz, 1) if hz else "",
                        f"{a:.6g}",
                        f"{b:.6g}",
                    ]
                )
                sys.stdout.flush()


if __name__ == "__main__":
    main()
