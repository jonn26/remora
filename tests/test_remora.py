import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import labnotes
import remora
import sitebuild


class Pipeline(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.runs = self.tmp / "runs"
        self.queue = self.tmp / "private/queue"
        self.run = self.runs / "2026-12-23_1400_remora-test"
        self.run.mkdir(parents=True)
        self.source = {
            "id": self.run.name,
            "slug": "remora-test",
            "status": "done",
            "ended": "2026-12-23T14:04:30-05:00",
            "title": "should stay private",
            "host": "private station",
            "metrics": {
                "Q": {"value": 101},
                "bias_V": {"value": 1.2, "unit": "V"},
                "unknown": {"value": 123},
                "f0_Hz": {"value": 10, "unit": "wrong"},
                "hold_V": {"value": "123"},
                "net_storage_uW": {"value": float("nan")},
            },
        }
        self.save()

    def save(self):
        (self.run / "run.json").write_text(json.dumps(self.source))

    def test_allowlist_and_dedup(self):
        first = labnotes.scan(self.runs, self.queue, set())
        self.assertEqual(
            first[0]["metrics"], [["Loaded Q", 101, ""], ["Bias", 1.2, "V"]]
        )
        self.assertNotIn("private", json.dumps(first))
        self.assertEqual(labnotes.scan(self.runs, self.queue, set()), first)
        self.assertEqual(labnotes.scan(self.runs, self.queue, {first[0]["id"]}), [])

    def test_outcomes(self):
        for status in (
            "running",
            "starting",
            "waiting",
            "unknown",
            "aborted",
            "failed",
            "refused",
        ):
            self.source["status"] = status
            self.save()
            item = labnotes.extract(self.run)
            if status in labnotes.OUTCOMES:
                self.assertEqual(item["outcome"], labnotes.OUTCOMES[status])
            else:
                self.assertIsNone(item)
        self.source["ended"] = None
        self.save()
        self.assertIsNone(labnotes.extract(self.run))

    def test_skip_other_projects_and_symlinks(self):
        self.source["slug"] = "another-project"
        self.save()
        self.assertIsNone(labnotes.extract(self.run))
        self.assertIsNone(labnotes.extract(self.tmp / "2026-12-23_1400_other"))
        obj = self.run / "run.json"
        obj.rename(self.tmp / "target")
        obj.symlink_to(self.tmp / "target")
        self.assertIsNone(labnotes.extract(self.run))

    def test_public_excludes_draft(self):
        draft = labnotes.scan(self.runs, self.queue, set())
        key = draft[0]["id"]
        for include in [False, True]:
            work = self.tmp / str(include)
            work.mkdir()
            studies, feed, search = sitebuild.generate(work, draft if include else [])
            self.assertEqual((work / (key + ".qmd")).exists(), include)
            self.assertEqual(key in json.dumps(feed), include)
            self.assertEqual(key in json.dumps(search), include)
            self.assertNotIn(self.source["title"], json.dumps(search))
            sitebuild.exports(work, studies)
            with zipfile.ZipFile(work / "files/twin-model.zip") as z:
                for name in (
                    "pair.cir",
                    "seed.py",
                    "seed.csv",
                    "loads.csv",
                    "spacing.csv",
                    "sweep.py",
                ):
                    self.assertIn("simulations/twin/" + name, z.namelist())
                self.assertIn("simulations/link/inputs/Coupling.csv", z.namelist())
                self.assertNotIn(key, str(z.namelist()))
            self.assertEqual((work / "files" / (key + ".csv")).exists(), include)
            with zipfile.ZipFile(work / "files/research.zip") as z:
                self.assertNotIn(key, str(z.namelist()))
        with self.assertRaises(ValueError):
            sitebuild.build(draft, "https://example.invalid/remora/")

    def test_local_promotion_requires_notes_and_does_not_overwrite(self):
        draft = labnotes.scan(self.runs, self.queue, set())[0]
        folder = self.tmp / "experiments"
        folder.mkdir()
        with (
            patch.object(remora, "ROOT", self.tmp),
            patch.object(remora, "STATE", self.queue.parent),
        ):
            with self.assertRaises(ValueError):
                remora.promote(draft["id"])
            (folder / (draft["id"] + ".qmd")).write_text("Example methods")
            remora.promote(draft["id"])
            with self.assertRaises(FileExistsError):
                remora.promote(draft["id"])

    def test_digests(self):
        draft = labnotes.scan(self.runs, self.queue, set())
        labnotes.digests(self.tmp, draft)
        self.assertTrue((self.tmp / "daily/2026-12-23.md").exists())
        self.assertIn("Journal outline", (self.tmp / "weekly/2026-W52.md").read_text())

    def test_routine_log_and_reviewed_override(self):
        draft = labnotes.extract(self.run)
        sid = draft["id"]
        auto = self.tmp / "bench"
        auto.mkdir()
        fields = {key: draft[key] for key in ("date", "outcome", "metrics")}
        (auto / f"{sid}.json").write_text(json.dumps(fields))
        (self.tmp / "experiments").mkdir()
        (self.tmp / "mechanical").mkdir()
        (self.tmp / "mechanical/Explore.html").touch()
        inputs = self.tmp / "simulations/twin"
        inputs.mkdir(parents=True)
        for name in ("spacing.csv", "loads.csv", "seed.csv"):
            shutil.copyfile(sitebuild.ROOT / "simulations/twin" / name, inputs / name)
        notes = self.tmp / "experiments" / f"{sid}.qmd"
        notes.write_text("Unreviewed conclusion")
        with patch.object(sitebuild, "ROOT", self.tmp):
            work = self.tmp / "work"
            work.mkdir()
            studies, feed, search = sitebuild.generate(work, [])
            self.assertTrue(studies[0]["automatic"])
            self.assertIn(sid, json.dumps(feed))
            self.assertIn(sid, json.dumps(search))
            page = (work / f"{sid}.qmd").read_text()
            self.assertNotIn("Unreviewed conclusion", page)
            self.assertNotIn("14:04", page)
            self.assertIn("Awaiting review", page)
            with patch.object(remora, "ROOT", self.tmp):
                remora.promote(sid)
            _, studies = sitebuild.records()
            self.assertEqual(len(studies), 1)
            self.assertNotIn("automatic", studies[0])

    def test_download_list(self):
        names = sitebuild.allowed()
        projects = [row[0] for row in sitebuild.BOARDS + sitebuild.TWIN]
        self.assertCountEqual(
            [Path(n).parent.name for n in names if n.endswith(".kicad_pcb")],
            projects,
        )
        self.assertFalse(
            any(s in n for n in names for s in [".private", "/orders/", ".kicad_prl"])
        )
        self.assertIn("hardware/controller/Remora_N2.kicad_pcb", names)
