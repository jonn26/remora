#!/bin/bash
# Install only reviewed code, never a link back to the working checkout.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
test -s "$HOME/.config/remora-publisher/key"
test -s "$HOME/.config/remora-publisher/known_hosts"
python3 - "${1:-../../lab_runs}" <<'PY'
from datetime import date
from pathlib import Path
import sys

runs = Path(sys.argv[1]).absolute()
if runs.is_symlink() or not runs.is_dir():
    raise SystemExit("Provide a real lab_runs directory")
runs = runs.resolve()
if any(ch in str(runs) for ch in ('"', '\n', '\\', '$')):
    raise SystemExit("Unsupported characters in run archive path")
units = Path.home() / ".config/systemd/user"
dest = Path.home() / ".local/share/remora-publisher"
for folder in units, dest:
    folder.mkdir(parents=True, exist_ok=True)
service = Path("tools/remora-publish.service.in").read_text().replace("@RUNS@", str(runs).replace("%","%%")).replace("@SINCE@", date.today().isoformat())
files = {units/"remora-publish.service": service, units/"remora-publish.timer": Path("tools/remora-publish.timer").read_text()}
for name in "labnotes.py", "publish.py":
    files[dest/name] = (Path("tools")/name).read_text()
for path, content in files.items():
    if path.is_symlink() or (path.exists() and path.read_text() != content):
        raise SystemExit("Existing file differs. Review before replacing " + str(path))
for path, content in files.items():
    if not path.exists():
        path.write_text(content)
PY
systemctl --user daemon-reload
systemctl --user start remora-publish.service
systemctl --user enable --now remora-publish.timer
