# Contributing to Remora

[Open an issue](https://github.com/jonn26/remora/issues) to share a reproducible observation, a proposed change or a question. Mention the revision, configuration and what you expected to see. A failed start or a result that disagrees with the model is useful.

## Evidence to include

* For a simulation, give the command, solver version, assumptions and a small input or CSV that reproduces the result.
* For a bench observation, identify the fixture, calibration, uncertainty and loading. Include the loop position and termination when relevant. Distinguish measured values, estimates and interpretations.
* For a board change, include the editable KiCad sources, the reason for the change and results of ERC, DRC and schematic parity checks. Note any effect on assembly, clearances and the drawing or parts list.
* For a notebook correction, point to the dated entry and describe the change. The [notebook guide](NOTEBOOK.md) covers articles, studies and automatic readings.

Keep public contributions free of raw session folders, hostnames, keys, private logs, order documents and identifying photo metadata. Share only material you have permission to contribute under the [applicable license](LICENSE.md). Retain third-party notices.

## Checking a pull request

Start from current main. Keep each change focused and report which [local checks](README.md#check-the-work) you ran. Build the static site with `python3 -B tools/remora.py public --base-url https://jonn26.github.io/remora/` and inspect the affected pages. This command writes local files. Contributors do not need deployment credentials or a connected instrument.

The prototype has no established power rating. Participation requires no powered test.
