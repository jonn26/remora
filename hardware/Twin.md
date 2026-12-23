# Remora twin · A0 engineering review

23 December 2026 · KiCad 9.0.9 · Small-signal research hardware · **Unbuilt and unqualified**

The original N1-B remains the receiver on station B. Build station A around the same winding and lower mechanics. RB01 substitutes for the N1-B on A. RB02 and RB03 plug into RB01, never into N1-B or N2. Leave the N2, saddle, battery and A5 off A. This arrangement preserves the original receiver as a control.

[Mechanical integration](../mechanical/twin/README.md) · [Measured CAD gaps](../mechanical/twin/fit.txt) · [Stack STEP](../mechanical/twin/Stack.step) · [Offline model](../mechanical/twin/Twin.html)

| PCB | Open in KiCad | Inspection | Parts and contacts | Populated model |
|---|---|---|---|---|
| Carrier | [RB01](rb01/Remora_RB01.kicad_pro) | [Schematic](rb01/Schematic.pdf) · [1:1](rb01/Fit_1to1.pdf) | [BOM](rb01/Connections.csv) · [Map](rb01/Placement.csv) | [STEP](rb01/RB01.step) |
| Vector feedback | [RB02](rb02/Remora_RB02.kicad_pro) | [Schematic](rb02/Schematic.pdf) · [1:1](rb02/Fit_1to1.pdf) | [BOM](rb02/Connections.csv) · [Map](rb02/Placement.csv) | [STEP](rb02/RB02.step) |
| Independent inhibit | [RB03](rb03/Remora_RB03.kicad_pro) | [Schematic](rb03/Schematic.pdf) · [1:1](rb03/Fit_1to1.pdf) | [BOM](rb03/Connections.csv) · [Map](rb03/Placement.csv) | [STEP](rb03/RB03.step) |

## Release boundary

These are routed evaluation layouts. No hardware has passed RF, thermal, voltage, isolation, mechanical or protective testing. No fabrication order, Gerber release or change to v0.1 is implied. Keep the bench PA disconnected. Keep all energy sources inhibited, discharge and verify before fitting, moving or changing hardware. Retain N2's independent cold proofs. Never bridge station returns or defeat protective earth. Use appropriately rated isolated or differential instrumentation and review the [floating measurement guidance](https://www.tek.com/en/datasheet/floating-measurements-selection-guide).

Review the exact proposed parts against the local footprints, drill and mask allowances, manufacturer stackup, lead dress and actual placements. Connections.csv is the engineering BOM. It includes optional sites, pad numbers, nets and specification or candidate part. Generic values require part selection, RF loss and tolerance review. Placement.csv gives centers in mm from the upper left viewed from above. Header coordinates refer to pin 1. It is a placement guide, not a machine assembly file.

KiCad ERC, DRC and schematic parity check the exported connectivity and layout constraints. The project symbols use passive pin types for the analog network and IC blocks. ERC cannot check signal direction, supply sequencing, drive contention or device ratings. This is an explicit manual review item. Do not infer RF stability or protective performance from a clean report.

## Shared interface

Both active cards have conventional top-side circuitry. **Fit J1 and J2 pin strips on the back**, solder from the front. The footprint retains top-view numbering. Do not mirror the pin order. Socket contacts are on top of RB01. Both card pin-1 ends face the top edge. These are unshrouded 2.54 mm parts. Use the mounting posts for registration, mark pin 1 and check continuity before connection. They do not provide a positive mechanical key.

| Carrier | Mate | Functions in pin order |
|---|---|---|
| J1 | RB02 J1 | P5, COLD, N5, RUN, VP, VN, COLD, ID |
| J2 | RB02 J2 | COLD, TAP, COLD, DRV, COLD |
| J3 | RB03 J1 | P5, COLD, N5, RUN, VP, VN, COLD, ID |
| J4 | RB03 J2 | COLD, GUARD, COLD, SEED, COLD |

P5 and N5 are the fused, unswitched local rails. VP and VN are switched copies. RUN selects the driver and seed paths. ID is returned to COLD through RB02 R1. This checks one contact, not correct seating of every contact. GUARD has a separate pickup and comparator chain. The trip and gain boards share rails and COLD. Independence from N2 and the gain detector does not provide galvanic or safety isolation.

## RB01 · Establish the passive reference

The two-layer 100 × 80 mm board carries the original HOT and COLD terminals and four mounting axes. Back-copper keep-outs protect the two strap regions. Check insulation, washers, solder fillets and screw projection on a cold mock-up. The four-layer cards use In1 as local COLD reference. Their conductors can change the field and losses. Measure bare, blank, unpowered and powered broken-loop configurations separately.

| Sites | First configuration | Purpose |
|---|---|---|
| C1–C3 | 47 pF each | 141 pF parallel base |
| C4–C7 | Omit | Four 15 pF increments |
| C8–C12 | Omit | 8.2, 4.3, 2.2, 1 and 0.5 pF increments |
| C13, C14 | Omit | Selected fixed fine trim, no moving trimmer on this layout |
| C20/C21 and C24/C25 | 10 pF over 27 pF per divider | Feedback and independent trip pickup |
| C22, R24 | Omit for active card | Optional input-capacitance dummy and output termination, respectively |
| R21, R22 | Both omitted | Physical return break. Only one may ever be fitted |
| C26 | Omit | Optional 0.5 pF seed feed from RB03 |

For the estimated 2.860154375 µH, 6.78 MHz requires about 192.66 pF. **Count both dividers.** With 30 pF effective lower legs they consume 15 pF together, leaving 36.66 pF for trim and all other loading. For 4–15 pF other capacitance and ±3% inductance, the additional bank requirement spans about 16.05–38.62 pF. These are scenarios. Recalculate from the installed sweep. A 0.05 pF residual near target represents roughly 880 Hz. Match both sensor loads when comparing states.

For passive coupling work use two independently centered tanks. The modeled station-B P1 MATCH plus a local 330 Ω plug at 37.5 mm, K4–K6 off in Reference, gives a starting Q near 101. Broad comparison positions are 200 and 275 mm. Verify actual coupling, leakage, losses and tuning in separate cold configurations. No second powered source is necessary to fit the passive poles.

## RB02 · Removable vector source

U1 senses TAP at nominal gain 4.01. R4/C3 and C4/R5 form the low-pass and high-pass basis around 6.86 MHz before input parasitics. U2 and U3 multiply each by a signed control. U4 sums via R6–R8. R9 isolates the output. **R10 stays open** for characterization between TP2 TEST and TP3 LINK. U6 selects local COLD while RUN is low with valid rails. Unpowered switch behavior requires separate testing.

| Control | Positive contribution through the inverting summer | Opposite sign |
|---|---|---|
| RV1, low-pass | R20 + R21 | R22 + R23 |
| RV2, high-pass | R24 + R25 | R26 + R27 |

Fit exactly one pair per row. Make changes only cold. Confirm each wiper starts at COLD. The opposite pair swaps Y1 and Y2. With z = jω·232 Ω·100 pF and signed normalized wiper values u and v, the ideal driver ratio is approximately 6.06 × (u + vz)/(1 + z) for a unity effective buffer and closed return. Use measured complex basis vectors. The summer noise gain is about 13.1 before parasitics. Its finite bandwidth, multiplier offsets, phase drift, interconnect and clipping need measurement.

U5 squares BUF. R12/C15, U7A and the R14/C16 feedback pole smooth the control. With VP = 5 V the approximate U7B target is 0.865 V − 2.32 × mean(BUF²)/(1 V), limited by actual output swing. This is a compression hypothesis. Measure the pedestal, lower saturation, response and recovery. The limiter cannot serve as a protective trip.

For A = VDRV/VHOT the injected admittance is (A−1)/(R + 1/jωC23). With source Q 250 and receiver Q 100 the ideal split-branch target is about 115 µS. The 12.1 kΩ path requires |A| near 2.39 before parasitics. Measure the total series impedance including R9 and the switch, and distinguish muted loss from a removed link. Hold R22 in reserve. The low-resistance setting is considerably more sensitive to phase error.

[AD8065](https://www.analog.com/media/en/technical-documentation/data-sheets/AD8065_8066.pdf) · [AD835](https://www.analog.com/media/en/technical-documentation/data-sheets/AD835.pdf) · [TLV9062](https://www.ti.com/product/TLV9062) · [ADG619](https://www.analog.com/media/en/technical-documentation/data-sheets/ADG619_620.pdf)

## RB03 · Independent, finite-window inhibit

| Connector | Pin order | Design intent |
|---|---|---|
| J3 | RAW5, COLD, RAWN | Nominal floating +5 V, local return, −5 V for analysis. External current limits and separate hard disconnect required. No reverse-polarity protection |
| J4 | COLD, ARM, FIRE, COLD, CLEAR, FEED, PERMIT, COLD, RUN | Local clean logic edges. CLEAR is an active-low wired veto. Use only a dry loop between FEED and PERMIT. RUN is an output |
| J5 | COLD, BURST, COLD | Locally referenced seed input with 49.9 Ω termination. No power pump connection |

1. U4 monitors P5. U2 compares divided N5, the dry permit, ID and the timing capacitor. All can pull CLEAR low. With ideal P5 = 5 V, NEGCHK = 0.375 P5 + 0.25 N5 and NREF ≈ 0.710 V. The negative rail must be more negative than about −4.66 V. This is a ratio test. It does not catch all overvoltage or tracking faults.
2. U1 compares GUARD against nominal 2.4 and 2.6 V references. D1 and D2 assert the veto outside the window. Include the 1 MΩ carrier return, input bias, hysteresis, startup, parasitics and pulse width. The nominal GUARD center with R23 is 2.488 V. **No trip level is qualified.** The comparator cannot detect every open-pickup fault.
3. A valid ARM edge sets U3A and starts R19/C5. The nominal timeout is −RC ln(1−4.99/14.99) ≈ 405 µs from ARM. A later FIRE edge sets U3B only while LIVE is high. A veto clears LIVE asynchronously and then RUN. Release alone supplies no new clock. Check slow edges, reset release, partial rail collapse, residual timer charge and repeated triggers on a dummy.
4. IDLE turns Q1 off and removes Q2 gate drive via Q3 on disarm. RUN low requests COLD at both ADG619 switches. Stored charge and switch feedthrough can remain. F1/F2 are secondary fuses. The design lacks redundant independent shutdown channels, an electronic overcurrent trip and a certified external pump inhibit. Use a separate external hard stop. Do not attach a pump or PA.

[TLV3502](https://www.ti.com/lit/ds/symlink/tlv3502.pdf) · [LM339B](https://www.ti.com/lit/ds/symlink/lm339.pdf) · [SN74AHC74](https://www.ti.com/lit/ds/symlink/sn74ahc74.pdf) · [MCP120](https://www.microchip.com/en-us/product/mcp120) · [AO3401A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf) · [AO3400A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf)

## Qualification record to collect

| Review | Evidence required | Stop condition |
|---|---|---|
| Mechanical | Full-scale drill overlay, connector insertion and withdrawal, all pin identities, insulation, support load and headroom | Forced seating, visible strap risk or out-of-tolerance hardware |
| Passive baseline | L, bare and installed f and Q, both divider gains, direct pickup and repeatability against a strapped bank | Missing trim margin, excess loss or unexplained mode shifts |
| Protection on a representative dummy | Independently limited source. Record startup, permit removal, both rails, GUARD overdrive of either sign, missing DUT, stuck inputs, brownout, short fault pulses, residual output and re-arm behavior | Any unintended drive, missed trip or failure to stay within verified energy and delay limits |
| Open loop on dummy | Both signs, 6.4–7.15 MHz complex calibration and wider stability search, load, supply, temperature and compression dependence | Uncontrolled oscillation, wrong sign, clipping or unexplained phase error |
| Active pair | Separate design review after all earlier tests. Compare fitted poles, ring-down, relative phase, seed histories and total input power | No gain closure until limits have independent evidence. Two peaks alone do not establish PT symmetry |

The earlier reduced model gave an order-of-1 µs amplitude growth time with a missing partner at the more aggressive setting. Bound the allowed latency from measured growth and the smallest verified headroom. The ARM timer limits the burst length and cannot by itself prevent a fast fault.
