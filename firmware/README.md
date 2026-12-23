# Controller development

The sequence header is a host-tested relay state machine with a mock interface. It has no Nordic GPIO bindings, BLE stack or hardware interlock implementation. The storage analysis utility operates on recorded CSVs.

Run `bash firmware/control/test.sh` with GCC and `python3 -B firmware/control/test_energy.py` with Python 3 from the archive root. Neither test controls hardware.
