"""Rebuild the two independent inputs to the website's ideal two-mode plot."""

import csv
from math import pi
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "link"))
from compare import base, build

F = 6.78e6
L = 2.860154375e-6


def geometry():
    # 5 turns plus idealized connections and central return. All lengths in mm.
    turn = np.linspace(0, 5, 3601)
    angle = -pi / 2 - 2 * pi * turn
    points = np.c_[61.25 * np.cos(angle), 61.25 * np.sin(angle), 15 * turn]
    path = np.vstack(
        [points, [0, -61.25, 100], [0, 0, 100], [0, 0, -8], [0, -61.25, -8], points[0]]
    )
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    samples = np.linspace(0, arc[-1], int(np.ceil(arc[-1] / 1.3)) + 1)
    p = np.stack([np.interp(samples, arc, x) for x in path.T], axis=1)
    dl = np.diff(p, axis=0)
    x, y, z = ((p[1:] + p[:-1]) / 2).T
    ax = x[:, None] - x
    yz = (y[:, None] - y) ** 2 + (z[:, None] - z) ** 2
    dot = dl @ dl.T
    for spacing in range(150, 361, 5):
        # Midpoint approximation to the Neumann integral, mm to m.
        mutual = 1e-10 * np.sum(dot / np.sqrt((ax - spacing) ** 2 + yz))
        yield spacing, f"{abs(mutual) / L:.9f}"


def impedance(port):
    # Inject 1 A at each port of the isolated N1-B board to recover its Z matrix.
    parts = [
        line
        for line in build(mode="reference")
        if not line.startswith(("Iin ", "Lcoil ", "Rwire "))
    ]
    parts += [
        f"Iin 0 {port} AC 1",
        ".control",
        "set numdgt=13",
        "set wr_singlescale",
        f"ac lin 3 {F - 5} {F + 5}",
        "wrdata out v(hot) v(pb)",
        "quit",
        ".endc",
        ".end",
    ]
    with tempfile.TemporaryDirectory() as folder:
        net = Path(folder) / "board.cir"
        net.write_text("\n".join(parts) + "\n")
        subprocess.run(
            ["ngspice", "-b", net.name],
            cwd=folder,
            check=True,
            stdout=subprocess.DEVNULL,
            timeout=60,
        )
        f, a, b, c, d = np.loadtxt(Path(folder) / "out").T
        if not np.allclose(f, [F - 5, F, F + 5], rtol=0):
            raise ValueError("Unexpected AC sweep")
        return a + 1j * b, c + 1j * d


def loads():
    with (base / "Coupling.csv").open() as src:
        row = next(
            r
            for r in csv.DictReader(src)
            if r["model"] == "P1"
            and tuple(float(r[k]) for k in ("D_mm", "foil_um", "z_mm"))
            == (76, 70, 37.5)
        )
    lp = float(row["L_nH"]) * 1e-9
    m = float(row["Mcorr_nH"]) * 1e-9
    rp = float(row["R_mOhm"]) * 1e-3
    cover = float(row["overlap_pF"]) * 0.25e-12
    w = 2 * pi * np.array([F - 5, F, F + 5])
    coil = (
        0.40614
        + float(row["main_open_mOhm"]) * 1e-3
        + 1j * w * (L + float(row["dL_main_nH"]) * 1e-9)
    )
    z11, z21 = impedance("HOT")
    z12, z22 = impedance("PB")
    for ohm in (50, 75, 100, 150, 249, 330, 470, 680, 1000, 2000):
        zport = 1 / (
            1 / (ohm + 1 / (1j * w * 990e-12)) + cover * (1j * w + 0.02 * 2 * pi * F)
        )
        winding = coil + (w * m) ** 2 / (rp + 1j * w * lp + zport)

        def admittance(pf):
            load = 1j * w * pf * 1e-12
            board = z11 - z21 * z12 * load / (1 + z22 * load)
            return 1 / winding + 1 / board

        lo, hi = 0, 20
        if not admittance(lo)[1].imag < 0 < admittance(hi)[1].imag:
            raise ValueError("Trim range exhausted")
        for _ in range(45):
            trim = (lo + hi) / 2
            if admittance(trim)[1].imag < 0:
                lo = trim
            else:
                hi = trim
        y = admittance(trim)
        q = F * (y[2] - y[0]).imag / (20 * y[1].real)
        yield ohm, f"{q:.4f}", f"{trim:.4f}"


if __name__ == "__main__":
    for name, header, data in [
        ("spacing", ["centres_mm", "abs_k"], geometry()),
        ("loads", ["P1_ohm", "Q", "PB_trim_pF"], loads()),
    ]:
        with Path(name + ".csv").open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(data)
