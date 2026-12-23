# Prototype design set

[Gerbers, drills and fabrication settings for v0.1](https://github.com/jonn26/remora/releases/tag/v0.1)

Open each board's project in KiCad 9. The projects include project-relative library tables, symbol and footprint definitions, and the local 3D models used by the layouts. Some optional stock package previews use external KiCad 3D paths. A missing 3D model does not change copper. Refer to the schematic and actual-size fit PDF for each board.

| Directory | Revision | Role |
|---|---|---|
| receiver | N1-B | RF board, switches and detector |
| controller | N2 with RU1 revision | Logger and relay supply |
| link | P1 | Two-layer printed loop, 2 oz finished copper per side |
| pickup | A5 | Upper disk, three population choices |
| wire | W1 | Separate wire reference |
| pump | I1 | Optional adapter study, outside the station BOM |

### Separate A0 twin prototypes

[RB01 carrier, RB02 vector feedback and RB03 inhibit](Twin.md) have editable projects, 3D models and check reports. They share a [second copy of the frame](../mechanical/twin/README.md). These experimental designs have no fabrication release. The ordered station remains unchanged.

### Original station

[Assembly](Assembly.csv) records the station population from the RU1 design package. [Links](Links.csv) and [pickup variants](A5_Population.csv) distinguish boards sharing the same copper. The [I1 assembly list](pump/Assembly.csv) is separate. The [RU1 drawing](RU1_fit.pdf) shows lead forming. Refer to the revised PCB for hole locations. The station render predates that footprint change.

These files describe a supervised, small-signal prototype. No power rating, protective isolation or unattended control has been demonstrated. Keep excitation disconnected for inspection and fit checks. Never move the assembly or change relays with energy applied or stored. The [return strap drawing](TP13_detail.svg) shows a specific underside clearance concern.

Original designs are covered by CERN-OHL-P-2.0. See the included [licensing map](../LICENSE.md) for notices and library terms.
