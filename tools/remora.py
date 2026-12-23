#!/usr/bin/env python3
"""Local-only notebook commands. A public build only creates files, never deploys."""

import argparse
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path

from labnotes import digests, scan
from sitebuild import ROOT, build, records

STATE = ROOT / ".private"


def fingerprint(source):
    h = hashlib.sha256()
    for folder in [
        "website",
        "experiments",
        "bench",
        "datasets",
        "hardware",
        "mechanical",
        "simulations",
        "firmware",
        "tools",
        "LICENSES",
    ]:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and not any(
                p.startswith((".", "~", "__")) for p in path.relative_to(ROOT).parts
            ):
                st = path.stat()
                h.update(
                    f"{path.relative_to(ROOT)}:{st.st_size}:{st.st_mtime_ns}".encode()
                )
    h.update((ROOT / "LICENSE.md").read_bytes())
    h.update(json.dumps(source, sort_keys=True).encode())
    return h.hexdigest()


def review(runs, force=False):
    meta, studies = records()
    approved = {r["id"] for r in studies}
    extra = scan(runs, STATE / "queue", approved)
    stamp = STATE / "last-build"
    version = fingerprint(extra)
    if (
        not force
        and stamp.is_file()
        and stamp.read_text() == version
        and (ROOT / "review/index.html").is_file()
    ):
        return
    build(extra)
    digests(STATE, meta["notes"] + studies + extra)
    stamp.write_text(version)
    print(f"{len(extra)} private bench drafts. No publication.")


def promote(sid):
    if not re.fullmatch("REM-LAB-[0-9]{8}-[0-9A-F]{10}", sid):
        raise ValueError("Use a draft identifier from the local queue.")
    automatic = ROOT / "bench" / (sid + ".json")
    if automatic.is_file():
        from labnotes import public_record

        draft = public_record(sid, json.loads(automatic.read_text()))
        draft.pop("automatic")
        draft["draft"] = True
        draft["summary"] = f"{draft['outcome']}. See the reviewed session notes."
    else:
        draft = json.loads((STATE / "queue" / (sid + ".json")).read_text())
    if draft["id"] != sid or not draft.pop("draft", False):
        raise ValueError("Invalid private record")
    folder = ROOT / "experiments"
    detail = folder / (sid + ".qmd")
    if not detail.exists() or not detail.read_text().strip():
        raise ValueError(
            "Add reviewed methods, uncertainty and interpretation in experiments/"
            + sid
            + ".qmd first."
        )
    with (folder / (sid + ".json")).open("x") as f:
        json.dump(draft, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")
    print("Added a reviewed source record locally. No Git operation performed.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["review", "refresh", "public", "promote"])
    p.add_argument("--runs", type=Path, default=ROOT.parent.parent / "lab_runs")
    p.add_argument("--id")
    p.add_argument("--base-url")
    args = p.parse_args()
    if args.command == "public":
        if not args.base_url:
            p.error("Supply the Pages HTTPS base URL")
        build(public_url=args.base_url)
        return
    os.umask(0o077)
    STATE.mkdir(exist_ok=True)
    with (STATE / "refresh.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.command == "promote":
            promote(args.id or "")
        review(args.runs, args.command != "refresh")


if __name__ == "__main__":
    main()
