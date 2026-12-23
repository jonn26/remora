# Remora twin · Starting tones and coil spacing

[Read the illustrated study](https://jonn26.github.io/remora/twin.html) · [Review the A0 design](https://github.com/jonn26/remora/blob/main/hardware/Twin.md)

Two separate models ask which experiments are worth trying. All data here are simulations. No board has been qualified. Model inputs do not specify operating limits or settings for physical hardware.

## Replay

Run these commands from the extracted model archive or repository root in a scratch directory. Use Python 3 with NumPy and ngspice 42 on the path. The sweep writes two CSVs into the current directory. The seed comparison writes to standard output. The recorded results are in this folder.

```sh
python3 -B simulations/twin/sweep.py
python3 -B simulations/twin/seed.py > replay.csv
```

## A starting tone and two possible outcomes

[Pair circuit](pair.cir) · [Replay script](seed.py) · [Eight runs](seed.csv)

The starting model uses two parallel tanks tuned near 6.78 MHz with 2.860154375 µH windings, series loss of 0.40614 Ω each and extra damping for nominal source Q of 250 and receiver Q of 100. Mutual coupling is −0.016737 at 200 mm in this winding convention. A 0.5 µA peak sinusoidal current with a tapered envelope seeds the source and ends at 20 µs. Feedback stays on until an ideal mute at 360 µs.

The simulation measures source frequency from the first to the last positive-going zero crossing in the 300–350 µs window. Peak A and B are maximum absolute voltages in that window. Frequency is left blank below 1 mV source peak, an analysis cutoff. The baseline control weights approximate a drive-to-tank voltage ratio of 2.65 at centre frequency. The weaker control multiplies both weights by 2.00/2.65.

| Seed | Later source frequency | Receiver peak |
|---|---:|---:|
| 6.735 MHz | 6.735 MHz | 271 mV |
| 6.825 MHz | 6.826 MHz | 260 mV |

Both weaker controls fall below 1 µV. The table uses a 0.35 ns step ceiling. Repeating at 0.7 ns shifts each frequency by under 0.4 kHz. The early tone selects different responses in this finite window. The test cannot establish indefinite stability, efficiency or PT symmetry.

This behavioral circuit predates the layouts. It uses one divider with effective capacitance absorbed in the tuning budget, 101 pF phase filters, ideal multipliers, approximate bandwidth and compression, a 12.1 kΩ injection resistor, and a simplified receiver. A0 has two dividers and 100 pF phase filters. There is no trip model, PCB extraction, detector-driven tuning or startup noise. A muted driver can still load the tank.

## Spacing and receiver loss

[Rebuild inputs](sweep.py) · [Geometry](spacing.csv) · [Receiver load cases](loads.csv)

The graph uses a separate matched two-mode approximation. A midpoint Neumann sum estimates |k| = |M|/L for two identical, side-by-side five-turn paths. Each has a 122.5 mm centreline diameter and 15 mm pitch with ideal end connections and an axial return. Sampled centre separations run from 150 to 360 mm at 5 mm intervals. The display interpolates |k| between samples.

The load table uses the [N1-B circuit model](../link/compare.py) in Reference with K4–K6 off, the middle parasitic case and a local resistor terminating P1 MATCH (990 pF, 37.5 mm). The calculation extracts the isolated HOT and PB impedance matrix, includes the reflected P1 load and solves for a fresh shunt trim at PB at each resistance. The loaded Q estimate is f₀ times the slope of input susceptance divided by twice the input conductance. The derivative uses samples 5 Hz above and below f₀.

For matched angular frequency ω₀, write the weak coupling rate as κ ≈ ω₀|k|/2 and the receiver amplitude loss as γ = ω₀/(2Q). In the [saturating two-mode model of Assawaworrarit, Yu and Fan](https://web.stanford.edu/group/fan/publication/Assawarorrarit_Nature_546_387_2017.pdf), strong coupling permits saturated net source gain equal to γ. The angular frequency offsets are ±√(κ² − γ²). For κ below γ, the central solution requires net gain κ²/γ. This assumes adequate gain and a suitable saturation law. The plot shows candidate steady frequencies. It does not determine which states are stable or whether the physical circuit can reach them.

For a 330 Ω load the isolated receiver has Q ≈ 100.94. The product |k|Q changes from 1.69 at 200 mm to 0.62 at 275 mm. With 50 Ω the model gives Q ≈ 22.52 and even the nearest position falls below unity. The computed crossing is a planning estimate. The windings, cables, stray coupling, effective loads, delay and actual mode shapes need measurement.
