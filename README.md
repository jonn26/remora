# Remora

[Project website](https://jonn26.github.io/remora/) · [Lab notebook](https://jonn26.github.io/remora/notebook.html) · [Experimental results](https://jonn26.github.io/remora/experiments.html)

**Can a receiver tune itself?** Remora is an experimental 6.78 MHz receiver for studying passive tuning, magnetic coupling and nonlinear resonance. A five-turn copper helix stays in place while the receiver switches among five circuit configurations.

<img src="website/assets/Charged_station.png" alt="CAD view of the N2 stack, A5 pickup, copper helix and printed link" width="480">

**Prototype status** · Design review, simulation and software tests. No physical performance, power rating, unattended operation or protective isolation has been established. The controller code uses a mock interface. The Nordic firmware and radio link remain open.

## Start here

* [Hardware](hardware/README.md) includes six editable KiCad projects, the revised N2 supervisor footprint and the separate I1 adapter.
* [Mechanics](mechanical/README.md) includes printable models and an offline 3D viewer. Open the downloaded viewer in a WebGL browser.
* [Studies and replay instructions](simulations/README.md) cover loading by a measurement loop and storage capacitor charging. The [CSV datasets](datasets) include the comparison cases omitted from the plots.
* [Controller development](firmware/README.md) covers the relay mock and energy utility.
* [Lab notebook sources](website/records.json), [journal articles](website/journal) and [experiment reports](experiments) feed one Quarto site.
* [Notebook workflow](NOTEBOOK.md) explains the local drafts, timer and publication boundary.

## Open the site locally

Use Python 3.10+ on Linux and Quarto CLI 1.11.10. Set the QUARTO environment variable to the executable path if needed. No extra Python packages are required.

```sh
python3 -B tools/remora.py review
```

Open `review/index.html` in a browser. The built site includes offline search, local plots, the assembly viewer, article pages and design downloads. No web server is required. The review output is private and ignored by Git. To include runs from a different archive, supply `--runs /path/to/lab_runs` to the review command.

## Check the work

```sh
python3 -B -m unittest discover -s tests
bash firmware/control/test.sh
python3 -B firmware/control/test_energy.py
python3 -B simulations/replay.py
```

The relay test needs GCC. Simulation replay needs ngspice, tested with 42. KiCad 9.0.9 was used to check the six layouts. The tests do not operate instruments.

## Reuse

Original hardware is available under CERN-OHL-P-2.0, original code under MIT, writing and illustrations under CC BY 4.0 and numerical research datasets under CC0 1.0. See [licenses and third-party notices](LICENSE.md). Development includes AI-assisted design, analysis and writing. Reproduced simulations are distinct from measured outcomes.
