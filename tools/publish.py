"""Append routine bench readings to the notebook from an isolated bare repository."""

import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

from labnotes import extract, public_record

CONFIG = Path.home() / ".config/remora-publisher"
REMOTE = "git@github.com:jonn26/remora.git"


def snapshot(folder):
    entry = extract(folder)
    if not entry:
        return None
    sid = entry["id"]
    data = {key: entry[key] for key in ("date", "outcome", "metrics")}
    public_record(sid, data)
    return sid, json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def git_environment():
    # No agent, global URL rewrites, hooks, source checkout, or inherited Git index.
    ssh = [
        "ssh",
        "-F",
        "/dev/null",
        "-i",
        str(CONFIG / "key"),
        "-o",
        "BatchMode=yes",
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "IdentityAgent=none",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "UserKnownHostsFile=" + str(CONFIG / "known_hosts"),
    ]
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(Path.home()),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_SSH_COMMAND": shlex.join(ssh),
    }


def append(state, records, remote):
    repo = state / "cache.git"
    env = git_environment()

    def git(*args, data=None):
        return subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", *args],
            cwd=repo,
            env=env,
            input=data,
            text=True,
            stdout=subprocess.PIPE,
            check=True,
        ).stdout.strip()

    repo.mkdir(exist_ok=True)
    if not (repo / "HEAD").exists():
        git("init", "--bare", "--quiet", "--initial-branch=main")
    git("fetch", "--quiet", "--no-tags", remote, "refs/heads/main")
    parent = git("rev-parse", "FETCH_HEAD")
    known = set(
        git(
            "ls-tree", "-r", "--name-only", parent, "--", "bench", "experiments"
        ).splitlines()
    )
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        env["GIT_INDEX_FILE"] = str(Path(tmp) / "index")
        git("read-tree", parent)
        count = 0
        for sid, content in sorted(records.items()):
            public_record(sid, json.loads(content))
            path = f"bench/{sid}.json"
            if path in known or f"experiments/{sid}.json" in known:
                continue
            blob = git("hash-object", "-w", "--stdin", data=content)
            git("update-index", "--add", "--cacheinfo", "100644", blob, path)
            count += 1
        if count:
            tip = git(
                "-c",
                "user.name=jonn26",
                "-c",
                "user.email=6508018+jonn26@users.noreply.github.com",
                "commit-tree",
                git("write-tree"),
                "-p",
                parent,
                "-m",
                f"Log {count} routine Remora bench session"
                + ("s" if count != 1 else ""),
            )
            # A concurrent change to main rejects the push. Retry from its new tip next time.
            git("push", "--quiet", remote, tip + ":refs/heads/main")
        return count


def publish(runs, state, since, remote=REMOTE):
    if not runs.is_dir() or runs.is_symlink():
        raise ValueError("Missing or indirect run archive")
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        sent = state / "sent"
        seen = set(sent.read_text().splitlines()) if sent.is_file() else set()
        records = {}
        for folder in sorted(runs.iterdir()):
            try:
                item = snapshot(folder)
            except (ValueError, TypeError, AttributeError, OSError, OverflowError):
                print("Skipped unreadable run summary")
                continue
            if item and item[0] not in seen and folder.name[:10] >= since.isoformat():
                records[item[0]] = item[1]
        if not records:
            return 0
        count = append(state, records, remote)
        with sent.open("a") as handle:
            handle.writelines(s + "\n" for s in sorted(records))
        return count


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--since", type=datetime.date.fromisoformat, required=True)
    args = parser.parse_args()
    print(
        "New routine entries published:",
        publish(args.runs, Path.home() / ".local/state/remora-publisher", args.since),
    )
