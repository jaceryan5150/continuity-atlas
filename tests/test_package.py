"""Exercise the release archive without using the operator's journal."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from ci import package


class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in package.FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(package.ROOT / name, target)

    def test_only_reviewed_paths_and_one_native_launcher(self):
        for name in ("lanes.json", ".git/config", ".state/private.db", ".github/hooks",
                     "corpus/d99.eml", "corpus/other.pdf", "examples/private.json",
                     "build/debug.log", "web/personal.js", "tests/__pycache__/secret.pyc"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"private")
        for target, launcher in package.LAUNCHERS.items():
            with self.subTest(target=target):
                output = io.BytesIO()
                package.build(target, output, self.root)
                with ZipFile(output) as archive:
                    prefix = package.FOLDER + "/"
                    expected = [*package.FILES, "lanes.json", launcher]
                    self.assertCountEqual(archive.namelist(), [prefix + name for name in expected])
                    self.assertEqual(archive.read(prefix + "lanes.json"), b"[]\n")
                    script = archive.read(prefix + launcher)
                    if target == "windows":
                        self.assertIn(b'"%~dp0start.py" %*', script)
                        self.assertNotIn(b"\n", script.replace(b"\r\n", b""))
                    else:
                        self.assertTrue(script.startswith(b"#!/bin/sh\n"))
                        self.assertTrue(archive.getinfo(prefix + launcher).external_attr >> 16 & 0o111)

    def test_packaged_documents_match_the_reviewed_index(self):
        entries = json.loads((self.root / "corpus/index.json").read_text(encoding="utf-8"))
        reviewed = ["corpus/index.json"]
        for entry in entries:
            reviewed.append("corpus/" + entry["file"])
            if "transcript" in entry:
                reviewed.append("corpus/" + entry["transcript"])
        self.assertCountEqual([name for name in package.FILES if name.startswith("corpus/")], reviewed)

    def test_browser_only_bundle_has_just_the_eight_examples_and_license(self):
        with redirect_stdout(io.StringIO()), patch.object(package, "smoke") as smoke:
            package.main(["--target", "office"], self.root)
            smoke.assert_not_called()
        with ZipFile(self.root / "build/continuity-atlas-office.zip") as archive:
            names = ("START HERE.html", "demo/index.html", "demo/judgment.html", "demo/questions.html",
                     "demo/discovery.html", "demo/comparison.html", "demo/trial.html", "demo/sample.html", "LICENSE")
            self.assertCountEqual(archive.namelist(), ["continuity-atlas/" + name for name in names])
            for name in names:
                self.assertEqual(archive.read("continuity-atlas/" + name), (self.root / name).read_bytes())

    def test_linked_source_is_refused(self):
        source = self.root / "start.py"
        source.rename(self.root / "elsewhere")
        try:
            source.symlink_to(self.root / "elsewhere")
        except OSError as error:
            self.skipTest(f"Symlinks unavailable on this host ({error})")
        with self.assertRaisesRegex(ValueError, "linked source"):
            package.build("linux", io.BytesIO(), self.root)

    def test_cross_build_never_runs_a_foreign_launcher(self):
        foreign = next(name for name in package.LAUNCHERS if name != package.HOST)
        with redirect_stdout(io.StringIO()), patch.object(package, "smoke") as smoke:
            package.main(["--target", foreign], self.root)
            smoke.assert_not_called()
        self.assertTrue((self.root / "build" / f"continuity-atlas-{foreign}.zip").is_file())

    @unittest.skipUnless(package.HOST, "No native launcher on this host")
    def test_native_tour_restart_demos_and_replay(self):
        output = self.root / "native.zip"
        package.build(package.HOST, output, self.root)
        package.smoke(output)
