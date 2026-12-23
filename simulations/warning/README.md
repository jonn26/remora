# Forecasting a jump in an earlier receiver model

This is the 22 December 2026 exploratory simulation. The reduced model describes an earlier receiver. Its parameters differ from the 6.78 MHz N1-B study. The later blind follow-up ended without an accepted verdict and is outside this dataset.

Use Python 3.12 with NumPy 2.5.5 and SciPy 1.18.1 to reproduce the archived CSVs. In a scratch copy of this directory run the following command. It rewrites both CSVs. The script checks the SHA-256 of the shared model before solving.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B forecast.py
```

Each of nine parameter sets has two drive directions (+1 rising, −1 falling) and two grid offsets. Each station starts independently at equilibrium. Opposite perturbations of 50 mV give a pair of recovery trajectories. The solver uses the known fold to construct the branch and score the forecast. The predictor sees the latest three rates on a 5 mV grid. It signals when a linear extrapolation reaches zero within the next 10 mV. There is no measured lead time.

* [Station readings](stations.csv) include 1,260 pairs, each fitted from 0.5 ms to three possible endpoints. Rates are per ms. The bounds include ±10 µs timing and ±0.2 mV reading uncertainty.
* [First forecasts](forecasts.csv) use power 2 for squared rates and power 1 for the direct fit. Filter to power 2 and end_ms 2 for the 36 sequences in the article. The largest absolute error is 1.56313 mV in drive. Only six first alerts passed all uncertainty corners. Blank forecasts indicate no alert. An earlier_possible flag identifies a witness, with no guarantee that all earlier alerts are excluded when it is false.
* The script also constructs a smooth control with a positive decay rate at every setting. The same rule forecasts a jump at about 1000.26 mV even though the control has only one stable state.

The code is MIT licensed. The numerical tables are CC0 1.0.
