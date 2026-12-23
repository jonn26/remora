"""Remora A0. Build the stack STEP and the nominal station mesh from local sources.
Run packages.py first if the STEP libraries have changed and re-export the KiCad boards.
Uses CadQuery, trimesh, numpy and python-fcl. All calculation lengths are mm.
"""

import base64
import csv
import io
from pathlib import Path

import numpy as np
import trimesh as tri
from packages import GOLD, ROOT, body, color, cq, cyl
from trimesh.collision import CollisionManager

HERE = Path(__file__).parent
station = tri.load(
    io.BytesIO(
        base64.b64decode(
            (ROOT / "mechanical/Explore.html")
            .read_text()
            .split("window.station='")[1]
            .split("'")[0]
        )
    ),
    file_type="glb",
)
scene = tri.Scene()
stack = cq.Assembly(name="Remora_A0")
groups = {}
log = []


def save(k, m):
    groups[k] = m
    copy = m.copy().apply_scale(0.001)
    scene.add_geometry(copy, node_name=k, geom_name=k)


for key, model in station.geometry.items():
    if key.startswith(("base.", "rx.", "P1.", "stack.lugs")) and key != "rx.posts_1":
        assert np.allclose(station.graph.get(key)[0], np.eye(4))
        save(key, model.copy().apply_scale(1000))


def add(n, part, shade):
    stack.add(part, name=n, color=color(shade))
    v, f = part.tessellate(0.02, 0.16)
    m = tri.Trimesh(np.array([(p.x, p.z, -p.y) for p in v]), f)
    m.visual = tri.visual.TextureVisuals(
        material=tri.visual.material.PBRMaterial(
            baseColorFactor=[*bytes.fromhex(shade), 255],
            roughnessFactor=0.55,
            metallicFactor=0.12,
        )
    )
    save(n, m)


for i, (dx, dy, z, mask) in enumerate(
    [(-50, 27, 121, "1b6560"), (-49, 26, 133.64, "204974"), (6, 26, 133.64, "9b4434")],
    1,
):
    name = f"RB0{i}"
    folder = ROOT / "hardware" / name.lower()
    original = cq.importers.importStep(str(folder / (name + ".step"))).val()
    if not original.isValid():
        raise ValueError(name + " invalid STEP")
    solids = original.Solids()
    substrate = max(solids, key=lambda s: s.Volume())
    log.append(f"{name} STEP import valid, {len(solids)} solids")
    # Keep the KiCad drill cuts. Show copper lands as thin, unmasked solids.
    add(name + "_board", substrate.translate((dx, dy, z)), mask)
    pads = [
        s.translate((dx, dy, z))
        for s in solids
        if s.BoundingBox().zlen < 0.06 and -0.06 < s.Center().z < 1.60
    ]
    if pads:
        add(name + "_lands", cq.Compound.makeCompound(pads), GOLD)
    with (folder / "Connections.csv").open() as src:
        bom = {r["Ref"]: r for r in csv.DictReader(src)}
    with (folder / "Placement.csv").open() as src:
        for row in csv.DictReader(src):
            ref = row["Ref"]
            if bom[ref]["Population"] != "Fit":
                continue
            xyz = (dx + float(row["X mm"]), dy - float(row["Y mm"]), z + 1.6)
            bycolor = {}
            for shape, c in body(row["Library footprint"]):
                bycolor.setdefault(c, []).append(shape.translate(xyz))
            for j, (c, items) in enumerate(bycolor.items()):
                add(name + "_" + ref + "_" + str(j), cq.Compound.makeCompound(items), c)
for i, (x, y) in enumerate([(x, y) for x in (-42, 42) for y in (20, -45)]):
    add(
        "Spacer_" + str(i),
        cyl(x, y, 122.6, 3.2, 11.04).cut(cyl(x, y, 122.6, 1.75, 11.04)),
        "e5e4d8",
    )
    add(
        "Screw_" + str(i),
        cyl(x, y, 100.24, 1.5, 35),
        "faf2db",
    )
    add(
        "Head_" + str(i),
        cyl(x, y, 135.24, 3, 2.6),
        "faf2db",
    )
# Single-piece print master, bottom z=0. Print four after measuring actual header stack height.
master = cyl(0, 0, 0, 3.2, 11.04).cut(cyl(0, 0, 0, 1.75, 11.04))
master.exportStl(str(HERE / "Spacer_11p04.stl"), tolerance=0.005, angularTolerance=0.08)


def manager(prefixes):
    manager = CollisionManager()
    names = [k for k in groups if k.startswith(prefixes)]
    if not names:
        raise ValueError(prefixes)
    for k in names:
        manager.add_object(k, groups[k])
    return manager


def check(note, p, q):
    distance, pair = manager(p).min_distance_other(manager(q), return_names=True)
    log.append(f"{note}     {distance:.3f} mm    {pair[0]} / {pair[1]}")
    if distance < 0.005:
        raise ValueError(log[-1])


def components(names):
    return tuple(
        k
        for k in groups
        if k.startswith(names) and not k.endswith(("_board", "_lands"))
    )


check(
    "Sockets to nonmating card parts",
    "RB01_J",
    tuple(
        k
        for k in components(("RB02", "RB03"))
        if not k.startswith(("RB02_J1", "RB02_J2", "RB03_J1", "RB03_J2"))
    ),
)
check("Carrier to card spacers", components("RB01"), "Spacer")
check("Card to card", "RB02", "RB03")
check("Cards to terminal hardware", ("RB02", "RB03"), "stack.lugs")
check(
    "Card parts to post hardware",
    components(("RB02", "RB03")),
    ("Spacer", "Screw", "Head"),
)
check("Carrier parts to terminal hardware", components("RB01"), "stack.lugs")
check("Carrier parts to top ring", components("RB01"), "rx.top")
check("Carrier parts to straps", components("RB01"), ("rx.hot", "rx.return"))
check("Stack to P1", ("RB0", "Spacer", "Screw"), "P1.")
check(
    "Board drills to screw shafts", ("RB01_board", "RB02_board", "RB03_board"), "Screw"
)
check(
    "Card leads to lower components",
    ("RB02", "RB03"),
    tuple(k for k in components("RB01") if not k.startswith("RB01_J")),
)
for k in ("RB01", "RB02", "RB03"):
    m = manager(components(k))
    hits = m.in_collision_internal(return_names=True)[1]
    conflicts = [(a, b) for a, b in hits if a.rsplit("_", 1)[0] != b.rsplit("_", 1)[0]]
    if conflicts:
        raise ValueError(conflicts)
    log.append(k + " component-to-component collisions excluding the same package = 0")
log.append(
    "Nominal CAD distances only. Mated contacts, seating faces, cables to the headers, physical tolerances, RF isolation and powered behavior require separate checks."
)
print("\n".join(log), flush=True)
(HERE / "fit.txt").write_text("\n".join(log) + "\n")
stack.export(str(HERE / "Stack.step"))
scene.export(file_obj=str(HERE / "Twin.glb"), file_type="glb", include_normals=False)
