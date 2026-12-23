"""Recreate the small-signal frequency sweep, printing the CSV to stdout."""

import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "link"))
from compare import build
import st


def sweep():
    for c5, c8 in ((6.8, 0), (6.8, 6.8), (10, 4), (15.6, 0)):
        for mode in ("reference", "passive", "frozen"):
            for bias in (
                [0, 1, 2.47, 3.73, 5, 7, 10, 20, 30, 40, 50]
                if mode == "frozen"
                else [0]
            ):
                result = st.run(build(c=c5, trim=c8, mode=mode, bias=bias))
                yield (
                    c5,
                    c8,
                    mode,
                    bias if mode == "frozen" else "",
                    result["peak_Hz"],
                    result["BW_Hz"],
                    result["Q"],
                )


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["C5_pF", "C8_pF", "mode", "bias_V", "peak_Hz", "BW_Hz", "Q"])
    out.writerows(sweep())
