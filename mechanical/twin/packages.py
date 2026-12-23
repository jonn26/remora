"""Generate the original A0 KiCad STEP envelopes with CadQuery 2.6.1.

Dimensions in mm. Z zero is front laminate. Reverse pins reference a 1.6 mm board.
Run in a copy. Changes the .step files in the three project libraries.
"""

import csv
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
METAL, GOLD, BLACK = "b8c7ce", "e1ac46", "27323b"


def box(x, y, z, w, h, t):
    return cq.Solid.makeBox(w, h, t, (x - w / 2, y - h / 2, z))


def cyl(x, y, z, r, h):
    return cq.Solid.makeCylinder(r, h, (x, y, z))


def body(f):
    if f == "M3Lug":
        # Bare landing. The installed screw belongs to the assembly.
        yield cyl(0, 0, 0, 4.25, 0.035).cut(cyl(0, 0, 0, 1.7, 0.035)), GOLD
    elif f in ("R0805", "C0805", "R1206", "C1206", "SOD323"):
        l, w, h = (
            (3.2, 1.6, 1.6 if f[0] == "C" else 0.65)
            if f.endswith("1206")
            else (2, 1.25, 1.25 if f[0] == "C" else 0.65)
        )
        if f == "SOD323":
            l, w, h = 2.6, 1.3, 1.1
        yield (
            box(0, 0, 0.05, l - 0.6, w, h - 0.05),
            "b29069" if f.startswith("C") else BLACK,
        )
        for s in (-1, 1):
            yield box(s * (l - 0.3) / 2, 0, 0, 0.3, w, h), METAL
        if f == "SOD323":
            yield box(-0.7, 0, h, 0.15, w, 0.01), METAL
    elif f.startswith(("SO", "MS")) or f == "S23":
        n = 14 if f == "SO14" else 8
        a, b, h, p, w, reach = (3.9, 8.7 if n == 14 else 4.9, 1.75, 1.27, 0.42, 3.05)
        if f == "MS8":
            a, b, h, p, w, reach = 3, 3, 1.1, 0.65, 0.28, 2.5
        if f == "S23":
            a, b, h, p, w, reach = 1.45, 2.95, 1.15, 0.95, 0.4, 1.4
        yield box(0, 0, 0.12, a, b, h - 0.12), BLACK
        yield cyl(-a / 2 + 0.4, b / 2 - 0.48, h, 0.17, 0.015), "e1e7ec"
        for s in (-1, 1):
            ys = [(i - (n / 2 - 1) / 2) * p for i in range(n // 2)]
            if f == "S23":
                ys = [-0.95, 0.95] if s < 0 else [0]
            for y in ys:
                x = a / 2 + 0.18
                yield box(s * (x + a / 2) / 2, y, 0, x - a / 2, w, h / 2), METAL
                yield box(s * (reach + x) / 2, y, 0, reach - x, w, 0.14), METAL
    elif f == "TO92":
        yield (
            cyl(0, 0.85, 0.75, 2.55, 5.2).intersect(box(0, 0.85, 0.75, 5.1, 4.2, 5.2)),
            BLACK,
        )
        for x in (-1.65, 0, 1.65):
            yield box(x, 0, -3, 0.42, 0.42, 3.75), METAL
    elif f == "Trim":
        yield box(0, 0, 0, 9.53, 4.83, 10.03), "2373ac"
        yield cyl(3, 0, 10.03, 1.15, 1), GOLD
        for x in (-2.54, 0, 2.54):
            yield box(x, 0, -3, 0.4, 0.4, 3), METAL
    elif f.startswith(("Socket", "Reverse", "Pin")):
        n = int(f[-1])
        socket = f.startswith("Socket")
        z, h = (
            (-4.14, 2.54) if f.startswith("Reverse") else (0, 8.5 if socket else 2.54)
        )
        block = box(0, -(n - 1) * 1.27, z, 2.54, n * 2.54, h)
        for i in range(n):
            y = -2.54 * i
            block = block.cut(box(0, y, z, 0.82, 0.82, h))
            pinbase, pinlen = (
                (-10.14, 11.54) if z < 0 else (-3, 3.35 if socket else 11.54)
            )
            yield box(0, y, pinbase, 0.62, 0.62, pinlen), GOLD
        yield block, BLACK
    else:
        raise ValueError(f)


def color(c):
    return cq.Color(*(k / 255 for k in bytes.fromhex(c)))


if __name__ == "__main__":
    for folder in ("rb01", "rb02", "rb03"):
        base = ROOT / "hardware" / folder
        with (base / "Placement.csv").open() as file:
            names = {row["Library footprint"] for row in csv.DictReader(file)}
        for f in sorted(names - {"Pad"}):
            a = cq.Assembly(name=f)
            for i, (s, c) in enumerate(body(f)):
                a.add(s, name=f"{f}_{i}", color=color(c))
            a.export(str(base / "Twin.3dshapes" / (f + ".step")))
