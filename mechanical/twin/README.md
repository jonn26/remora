# Twin station A0 · mechanical integration

[Open the offline viewer](Twin.html) · [Station GLB](Twin.glb) · [Board stack STEP](Stack.step) · [Measured geometry](fit.txt) · [Circuit and qualification review](../../hardware/Twin.md)

Twin.glb uses metres and Y up. Stack.step uses mm and Z up. The stack STEP includes the three boards, simplified package envelopes, screws and sleeves. The GLB adds the current frame, winding, P1, guide rods and lug hardware from the existing station viewer. The STEP files are intended for fit studies. Surface details, component internals, solder, insulation and harnesses are simplified or omitted.

## Fit to the current frame

Use a second copy of the five-turn 122.5 mm centerline helix, 6.35 mm tube, 15 mm pitch and the [existing supports and P1](../README.md). The RB01 underside is at Z = 121 mm measured from the lower ring datum. RB01 replaces the receiver mechanically. The original board, controller, top saddle, cell and pickup remain on the other station. The new board set does not fit between the old boards.

Viewed from the top with pin 1 toward the upper edge, measure x rightward and y downward. Dimensions below are nominal.

| Part | Position relative to RB01 upper left | Underside above datum | Thickness |
|---|---|---|---|
| RB01 | (0, 0) mm, 100 × 80 mm | 121.00 mm | 1.60 mm |
| RB02 | (1, 1) mm, 43 × 78 mm | 133.64 mm | 1.60 mm |
| RB03 | (56, 1) mm, 43 × 78 mm | 133.64 mm | 1.60 mm |

The four Ø3.6 mm holes are at x = 8 and 92, y = 7 and 72 mm. The Ø3.4 mm lug holes are at (50, 27) and (50, 74) mm for COLD and HOT. RB02 shares the two left posts and RB03 shares the two right posts. This keeps a 12 mm access lane between the cards. Use an insulated tool and check the outer diameter of the actual nut driver. Remove the cards to work on the straps.

| Additional mechanical items | Quantity | Nominal specification |
|---|---:|---|
| Upper insulating sleeves | 4 | [11.04 mm high, Ø6.4 mm, Ø3.5 bore](Spacer_11p04.stl) |
| Full stack screws | 4 | M3 × 35 nylon, head envelope Ø6 × 2.6 mm. Check thread and nut seating. Use the original lower spacers and nuts |
| Female straight strips on RB01 | 2 each | 1 × 8 and 1 × 5, 2.54 mm pitch, 8.50 mm body, 1.05 mm PCB drill |
| Male strips under cards | 2 each | Same counts and pitch, 2.54 mm insulator, nominal square 0.62 mm posts, 6.00 mm mating projection |
| External strips on RB03 | 2 + 1 | Two 1 × 3 and one 1 × 9. Fit shrouds or a keyed harness before use |

The gap assumes 8.50 + 2.54 mm full seating. The CAD pin projects 6.00 mm into the modeled socket with 8.15 mm available above the tail. Contact geometry, wipe, connector manufacturer tolerances, retention and the 1.05 mm drill still need real part drawings and a mating trial. The pads and header models do not enforce keying. Match the measured separation before making four spacers. Never draw a misaligned connector home with the screws.

With excitation absent and all storage discharged, print each fit sheet at 100% and verify the 84 mm carrier post span or 65 mm card post span. Check the lower stack with a blank, then the socket and one card at a time. Inspect both undersides, solder protrusions, the full width of each 8 mm strap, wire bends, head clearance and connectors. The fit model checks P1 at nominal height only. Recheck its complete travel and wiring on the real fixture. The mechanical check does not establish electrical insulation or the safe operating envelope.

## Reproduction

Use the full repository for regeneration. The station mesh comes from [Explore.html](../Explore.html). The viewer itself works separately from disk. From the project root use KiCad 9.0.9 with its matching pcbnew Python module for the contact check. The modeling scripts use CadQuery 2.6.1, trimesh, numpy and python-fcl in a separate environment. Re-export the boards after model or layout changes. The coordinate offsets below apply to A0.

```sh
python3 mechanical/twin/check_fit.py
python3 mechanical/twin/packages.py
for board in RB01 RB02 RB03; do
  dir=hardware/$(printf '%s' "$board" | tr '[:upper:]' '[:lower:]')
  kicad-cli sch erc --exit-code-violations -o "$dir/checks/ERC.txt" "$dir/Remora_$board.kicad_sch"
  kicad-cli pcb drc --schematic-parity --exit-code-violations -o "$dir/checks/DRC.txt" "$dir/Remora_$board.kicad_pcb"
  kicad-cli pcb export step --user-origin 92x60mm --no-dnp --include-pads -f -o "$dir/$board.step" "$dir/Remora_$board.kicad_pcb"
done
python3 mechanical/twin/assemble.py
NODE_PATH=/path/to/node_modules python3 mechanical/twin/viewer.py
```

Use Three.js 0.161.0 and esbuild in the indicated node_modules folder. Keep the [Three.js notice](../../LICENSES/Three-license.txt). The assembly script imports the board solids and lands, then places the fitted package models using Placement.csv. Update both the CSV and package definitions after any placement or orientation change. All A0 package rotations are zero. CAD distance checks exclude intentionally mated faces and compare the surface meshes at nominal dimensions.
