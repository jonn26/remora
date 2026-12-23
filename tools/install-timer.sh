#!/bin/bash
# Install the local, read-only labrun importer for the current Linux user.
set -euo pipefail
cd "$(dirname "$0")/.."
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p "$units"
python3 - "$units" <<'PY'
from pathlib import Path
import sys
root=Path.cwd()
units=Path(sys.argv[1])
service=Path('tools/remora-review.service.in').read_text().replace('@ROOT@',str(root).replace('%','%%'))
timer=Path('tools/remora-review.timer').read_text()
pairs=[(units/'remora-review.service',service),(units/'remora-review.timer',timer)]
for f,value in pairs:
    if f.is_symlink() or (f.exists() and f.read_text()!=value):
        sys.exit('Existing user unit differs. Check '+f.name)
for f,value in pairs:
    if not f.exists():
        f.write_text(value)
PY
systemctl --user daemon-reload
systemctl --user start remora-review.service
systemctl --user enable --now remora-review.timer
