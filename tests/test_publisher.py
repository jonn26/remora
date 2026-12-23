"""Test publication against a throwaway local remote, with no GitHub or lab access."""

import datetime
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import publish


class Publisher(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.state = root / "state"
        self.remote = root / "origin.git"
        self.folder = root / "runs" / "2026-12-23_1622_remora-example"
        self.folder.mkdir(parents=True)
        self.file = self.folder / "run.json"
        self.run = dict(
            id=self.folder.name,
            slug="remora-example",
            title="private title",
            status="failed",
            changed_during_run=True,
            ended="2026-12-23T16:43:50-05:00",
            metrics={
                "Q": {"value": 80},
                "bias_V": {"value": 3, "unit": "wrong"},
                "cap_V": {"value": 1.25, "unit": "V"},
                "notes": {"value": "private"},
            },
        )
        self.file.write_text(json.dumps(self.run))

    def git(self, *args, data=None):
        return subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            cwd=self.remote,
            env=publish.git_environment(),
            check=True,
            text=True,
            input=data,
            capture_output=True,
        ).stdout.strip()

    def send(self, day=23):
        return publish.publish(
            self.folder.parent,
            self.state,
            datetime.date(2026, 12, day),
            str(self.remote),
        )

    def test_selective_and_idempotent(self):
        self.remote.mkdir()
        self.git("init", "--bare", "--initial-branch=main")
        tree = self.git("mktree", data="")
        parent = self.git("commit-tree", tree, "-m", "Base")
        self.git("update-ref", "refs/heads/main", parent)
        self.assertEqual(self.send(24), 0)
        self.assertEqual(self.send(), 1)
        path = self.git("ls-tree", "-r", "--name-only", "main")
        self.assertRegex(path, r"^bench/REM-LAB-20261223-[0-9A-F]{10}\.json$")
        self.assertEqual(
            json.loads(self.git("show", "main:" + path)),
            {
                "outcome": "Failed",
                "date": "2026-12-23",
                "metrics": [["Loaded Q", 80, ""], ["Storage voltage", 1.25, "V"]],
            },
        )
        self.run["metrics"]["Q"]["value"] = 99
        self.file.write_text(json.dumps(self.run))
        self.assertEqual(self.send(), 0)
        (self.state / "sent").unlink()
        self.assertEqual(self.send(), 0)
        self.assertEqual(self.git("rev-parse", "main^"), parent)

    def test_reject_invalid_entries(self):
        for bad in (
            {"status": "running"},
            {"slug": "remora-other"},
            {"ended": None},
            {"id": "other"},
        ):
            self.file.write_text(json.dumps(self.run | bad))
            self.assertEqual(self.send(), 0)
        for bad in (
            {"summary": "private"},
            {"metrics": [["Loaded Q", "secret", ""]]},
            {"metrics": [["Loaded Q", 2, "private"]]},
            {"metrics": [["Loaded Q", True, ""]]},
        ):
            with self.assertRaises(ValueError):
                publish.public_record(
                    "REM-LAB-20261223-ABCD123456",
                    dict(date="2026-12-23", outcome="Completed", metrics=[]) | bad,
                )
