"""Read actual pad positions and nets with KiCad 9 pcbnew. No files modified."""

import math
from pathlib import Path

import pcbnew as pcb

root = Path(__file__).resolve().parents[2] / "hardware"
items = {}
for name in ["receiver", "rb01", "rb02", "rb03"]:
    board = pcb.LoadBoard(str(next((root / name).glob("*.kicad_pcb"))))
    # Use outline centerlines, not the thickness of Edge.Cuts.
    points = [
        pt
        for obj in board.GetDrawings()
        if obj.GetLayer() == pcb.Edge_Cuts
        for pt in (obj.GetStart(), obj.GetEnd())
    ]
    left, top = min(p.x for p in points), min(p.y for p in points)
    extent = (
        pcb.ToMM(max(p.x for p in points) - left),
        pcb.ToMM(max(p.y for p in points) - top),
    )
    assert extent == ((100, 80) if name in ("receiver", "rb01") else (43, 78)), extent
    items[name] = {}
    for fp in board.GetFootprints():
        pads = {}
        for p in fp.Pads():
            xy = p.GetPosition()
            pads[p.GetNumber()] = (
                pcb.ToMM(xy.x - left),
                pcb.ToMM(xy.y - top),
                pcb.ToMM(p.GetDrillSize().x),
                p.GetNetname().lstrip("/"),
            )
        items[name][fp.GetReference()] = pads
    print(name, extent, "mm")


def holes(key):
    return {
        tuple(next(iter(pads.values()))[:3])
        for ref, pads in items[key].items()
        if ref.startswith("H")
    }


assert (
    holes("receiver")
    == holes("rb01")
    == {(x, y, 3.6) for x in (8, 92) for y in (7, 72)}
)
for ref in ("TP11", "TP13"):
    assert items["receiver"][ref] == items["rb01"][ref], items["receiver"][ref]
    print(ref, items["rb01"][ref]["1"])
mated = set()
for card, x0, j0 in [("rb02", 1, 1), ("rb03", 56, 3)]:
    mated.update((x + x0, y + 1, d) for x, y, d in holes(card))
    for i, n in enumerate([8, 5]):
        a = items["rb01"][f"J{j0 + i}"]
        b = items[card][f"J{1 + i}"]
        assert len(a) == len(b) == n and a.keys() == b.keys()
        for key, (x, y, d, sig) in b.items():
            X, Y, D, net = a[key]
            assert math.dist((x + x0, y + 1), (X, Y)) < 0.0001
            assert d == D == 1.05 and net == sig and net
        print(
            card,
            "J" + str(i + 1),
            "matches RB01 J" + str(i + j0),
            n,
            "positions and nets",
        )
assert mated == holes("rb01")
print("All post positions and lug holes match. Check the real stack before committing.")
