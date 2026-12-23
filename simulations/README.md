# Replaying the two numerical studies

From the top of the research archive run `python3 -B simulations/replay.py`. Python 3.10+ and ngspice on PATH are sufficient. The script compares all six Link rows and all seven storage cases to the two CSVs and fails on any mismatch. It uses temporary directories and has no instrument interface.

* **REM-SIM-001** uses the N1-B topology model, middle parasitic assumptions, the P1 coupling row for a 76 mm winding, 70 µm copper and 37.5 mm height, and the optional I1 pump model. The ideal source and adapter have the same source setting. Each case uses twice its own small-signal peak. The six amplitude columns are half the peak-to-peak voltage in millivolts in 3 µs windows beginning at the named time in µs. The fixture model comes from a topology study and is not an extracted PCB netlist. Raw inputs are in [link/inputs](link/inputs). The transient and AC calculations are in [link/link.py](link/link.py).
* **REM-SIM-002** uses [seven independent netlists](charge). Values are predictions for a known rectifier output. The dark run starts precharged. The last row is a hypothetical clamp fault. The comparison allows rounding to the precision of the CSV. It does not measure RF conversion efficiency.

Developed against ngspice 42. Replay checks numerical consistency with shared model assumptions. Independent circuit measurements remain pending. No model input constitutes an operating instruction.
