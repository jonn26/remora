# Replaying the three circuit studies

From the top of the research archive run `python3 -B simulations/replay.py`. Python 3.10+ and ngspice on PATH are sufficient. The script compares all six Link rows, seven storage cases and 52 tuning points to the three CSVs and fails on any mismatch. It uses temporary directories and has no instrument interface.

* **REM-SIM-001** uses the N1-B topology model, middle parasitic assumptions, the P1 coupling row for a 76 mm winding, 70 µm copper and 37.5 mm height, and the optional I1 pump model. The ideal source and adapter have the same source setting. Each case uses twice its own small-signal peak. The six amplitude columns are half the peak-to-peak voltage in millivolts in 3 µs windows beginning at the named time in µs. The fixture model comes from a topology study and is not an extracted PCB netlist. Raw inputs are in [link/inputs](link/inputs). The transient and AC calculations are in [link/link.py](link/link.py).
* **REM-SIM-002** uses [seven independent netlists](charge). Values are predictions for a known rectifier output. The dark run starts precharged. The last row is a hypothetical clamp fault. The comparison allows rounding to the precision of the CSV. It does not measure RF conversion efficiency.

* **REM-SIM-003** sweeps four C5/C8 combinations in the same small-signal receiver model. Reference and Passive have no held bias. Frozen steps through 11 bias settings for each combination. Run `python3 -B simulations/tuning.py` to write the whole CSV to standard output. Peak frequency and half-power bandwidth are in Hz. A zero C8 value means the part is omitted.

The [exploratory warning study](warning/README.md) has its own replay with NumPy and SciPy. It uses an earlier receiver model.

Developed against ngspice 42. Replay checks numerical consistency with shared model assumptions. Independent circuit measurements remain pending. No model input constitutes an operating instruction.

See the [second helix study](twin/README.md) for the starting-tone comparison and the inputs to the interactive spacing model.
