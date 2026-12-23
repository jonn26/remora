# Remora v0.1 fabrication notes

[Download the five Gerber and Excellon archives](https://github.com/jonn26/remora/releases/tag/v0.1) · [Editable source at v0.1](https://github.com/jonn26/remora/tree/v0.1/hardware)

These are small-signal prototype designs. Physical fit, RF performance, insulation and power limits remain unverified. I1 is a separate study and has no fabrication archive in this release.

Each ZIP is one bare board on 1.6 mm FR-4 with green solder mask and white silkscreen. The Gerbers include the outline, copper, mask and legends. Separate Excellon files describe plated and unplated holes. There are no assembly, paste or stencil files in these archives. Check the supplier preview against the corresponding KiCad layout before fabrication.

| Archive | Outline | Copper | Finish |
|---|---|---|---|
| N2_Controller_RU1_100x80.zip | 100 × 80 mm | 4 layers, 1 oz outer and 0.5 oz inner | ENIG |
| N1B_RX_100x80.zip | 100 × 80 mm | 2 layers, 1 oz | Lead-free HASL |
| A5_Pickup_D88.zip | Ø88 mm | 2 layers, 1 oz | Lead-free HASL |
| Link_P1_D86_2oz.zip | Ø86 mm | 2 layers, **2 oz finished on both faces** | Lead-free HASL |
| Link_W1_42x22.zip | 42 × 22 mm | 2 layers, 1 oz | Lead-free HASL |

* N2 layer order is front, In1, In2, back. Look for the three RU1 plated holes of 1.00 mm diameter on 1.65 mm centres.
* N1-B has two strap lugs and the 16-way J6 connector. Preserve the mask around TP13.
* A5 and P1 have continuous printed inductors. The DC continuity is intentional. Preserve the winding path, gaps, plating, cutouts and mask. P1 has a 16 mm square opening, two 5.70 mm guides and nine 0.50 mm plated winding holes.
* The A5 variants share one layout. P1 Probe and Match share a second layout. Check the population tables before fitting parts. W1 uses a separate wire loop.

## Verification

Run `sha256sum --check SHA256SUMS` in a directory containing all release assets. The sums cover the five board ZIPs, this guide and the hardware license. They exclude GitHub's automatically generated source bundles.

For comparison, export Gerbers with KiCad 9.0.9 using F.Cu, B.Cu, F.Mask, B.Mask, F.Silkscreen, B.Silkscreen and Edge.Cuts. Include In1.Cu and In2.Cu for N2. For P1, export the two copper layers with `--disable-aperture-macros` to represent the custom winding as a region. Export metric Excellon drills with `--excellon-separate-th`. Generated timestamps and ZIP metadata vary. All 47 individual files matched these exports after excluding creation timestamps.

Copyright © 2026 jonn26 and Remora contributors. Original hardware is licensed under CERN-OHL-P-2.0. [Source and notices](https://github.com/jonn26/remora/blob/v0.1/LICENSE.md).
