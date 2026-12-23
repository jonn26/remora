"""Package only the reviewed paths. New downloadable source files require a list entry."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools/downloads.txt"


def allowed():
    paths = set(MANIFEST.read_text().splitlines())
    for relative in paths:
        file = ROOT / relative
        if (
            not file.is_file()
            or file.resolve() != file
            or not file.is_relative_to(ROOT)
        ):
            raise ValueError("Invalid release path " + relative)
    return paths
