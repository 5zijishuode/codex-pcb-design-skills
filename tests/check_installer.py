"""Offline regression tests. Never register skills in the user's real home."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
from packages import ASSETS, WHEELS, Cache, checked_name, installed, stage, unzip
from runtime import SKILLS


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="pcb-test-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def test_manifest(self):
        self.assertEqual(set(SKILLS), {d.parent.name for d in (ROOT / "skills").glob("*/SKILL.md")})
        self.assertEqual(set(ASSETS), {"7zip", "bootstrap", "kicad", "node", "mcp", "temurin",
                         "freerouting", "fastroute", "ngspice", "ngspice-exe", "fds", "openems", "noto-sc", "noto-license", "codex"})
        seen = {}
        for item in [*ASSETS.values(), *(i for group in WHEELS.values() for i in group)]:
            for url in [item["url"], *item.get("mirrors", [])]:
                parts = urlsplit(url)
                self.assertEqual(parts.scheme, "https")
                self.assertIn(parts.hostname, {"www.python.org", "github.com", "codeload.github.com",
                    "downloads.kicad.org", "nodejs.org", "registry.npmjs.org", "raw.githubusercontent.com", "conda.anaconda.org", "files.pythonhosted.org"})
            self.assertRegex(item["sha256"], "^[a-f0-9]{64}$")
            self.assertGreater(item["size"], 0)
            name = item.get("filename") or item["url"].split("/")[-1]
            self.assertEqual(str(checked_name(name)), name)
            self.assertEqual(seen.setdefault(name, item["sha256"]), item["sha256"])
            if item.get("version"):
                self.assertTrue(name.endswith(".whl"))
                self.assertFalse(re.search("linux|macosx|win32|win_arm64", name))
        for group, version in (("core", "2.4.6"), ("openEMS/py", "1.26.4")):
            self.assertEqual([r["version"] for r in WHEELS[group] if r["name"] == "numpy"], [version])

    def test_offline_cache_never_fetches_or_trusts_wrong_bytes(self):
        data = b"expected"
        item = dict(url="https://example.invalid/p.zip", size=len(data), sha256=hashlib.sha256(data).hexdigest())
        c = Cache(self.base, offline=True)
        with patch("urllib.request.urlopen") as network:
            with self.assertRaises(FileNotFoundError):
                c.fetch(item)
            path = self.base / "p.zip"
            path.write_bytes(b"xmpected")
            with self.assertRaises(ValueError):
                c.fetch(item)
            path.write_bytes(data)
            self.assertEqual(c.fetch(item), path)
            network.assert_not_called()

    def test_archive_names_and_traversal(self):
        for name in ["../../escape", "/abs", "C:/file", r"a\..\b", "//host/file", "NUL.txt", "a:b", "a./b"]:
            with self.assertRaises(ValueError, msg=name):
                checked_name(name)
        z = self.base / "bad.zip"
        with ZipFile(z, "w") as f:
            f.writestr("../unwanted", b"x")
        with self.assertRaises(ValueError):
            unzip(z, self.base / "dst")
        self.assertFalse((self.base / "unwanted").exists())

    def test_staging_and_recovery(self):
        target = self.base / "tools"
        with stage(target, "v1") as work:
            (work / "test").write_bytes(b"before")
        self.assertTrue(installed(target, "v1", ["test"]))
        self.assertFalse(installed(target, "v2", ["test"]))
        with self.assertRaises(RuntimeError):
            with stage(target, "v2") as work:
                (work / "test").write_bytes(b"bad")
                raise RuntimeError("interrupted")
        self.assertEqual((target / "test").read_bytes(), b"before")
        with stage(target, "v2") as work:
            (work / "test").write_bytes(b"after")
        self.assertTrue(installed(target, "v2", ["test"]))
        self.assertEqual(next(self.base.glob("tools.previous-*/test")).read_bytes(), b"before")

    def test_unmanaged_folder_is_never_replaced(self):
        user = self.base / "existing"
        user.mkdir()
        (user / "original").write_bytes(b"keep")
        with self.assertRaises(RuntimeError):
            with stage(user, "v1"):
                self.fail("must refuse before staging")
        self.assertEqual((user / "original").read_bytes(), b"keep")

    @unittest.skipUnless(sys.platform == "win32", "Windows PowerShell and NTFS required")
    def test_registration_dry_run_repeat_conflict_and_uninstall(self):
        dest = self.base / "中文 project/.agents/skills"
        ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        def call(*args, ok=True):
            p = subprocess.run([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ROOT / "install.ps1",
                                "-SkillsDir", dest, *args], capture_output=True, timeout=45)
            self.assertEqual(p.returncode == 0, ok, p.stderr[-750:])
        call("-WhatIf")
        self.assertFalse(dest.exists())
        conflict = dest / "pcb-routing"
        conflict.mkdir(parents=True)
        (conflict / "keep").write_bytes(b"keep")
        call("-SkillsOnly", ok=False)
        self.assertEqual(list(dest.iterdir()), [conflict])
        call("-Uninstall")
        self.assertEqual((conflict / "keep").read_bytes(), b"keep")
        conflict.rename(dest / "unrelated")
        call("-SkillsOnly")
        call("-SkillsOnly")
        for name in SKILLS:
            self.assertTrue((dest / name).samefile(ROOT / "skills" / name))
        call("-Uninstall", "-WhatIf")
        self.assertTrue((dest / SKILLS[0] / "SKILL.md").exists())
        call("-Uninstall")
        call("-Uninstall")
        self.assertEqual(list(dest.iterdir()), [dest / "unrelated"])
        self.assertEqual((dest / "unrelated/keep").read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main(verbosity=2)
