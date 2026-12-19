"""The one-line installer, run against a local copy of this checkout with an empty home folder."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NEEDED = ("bin", "eye", "tools", "plugins", "install.sh", "viewer/start.html")


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   check=True, capture_output=True)


class InstallTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.source = Path(temporary.name) / "source"
        cls.source.mkdir()
        for name in NEEDED:
            origin = ROOT / name
            if origin.is_dir():
                shutil.copytree(origin, cls.source / name, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                (cls.source / name).parent.mkdir(exist_ok=True)
                shutil.copy2(origin, cls.source / name)
        (cls.source / ".gitignore").write_text("__pycache__/\n")
        git(cls.source, "init", "-q", "-b", "main")
        git(cls.source, "add", ".")
        git(cls.source, "commit", "-qm", "one")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name) / "it's a home"
        self.home.mkdir()
        self.command = self.home / ".local/bin/eye"
        self.program = self.home / ".local/share/divergence-eye"

    def install(self, **extra):
        env = dict(HOME=str(self.home), PATH=os.environ["PATH"], SHELL="/bin/bash",
                   EYE_SOURCE=self.source.as_uri(), PYTHONDONTWRITEBYTECODE="1") | extra
        # Read from standard input, as `curl ... | sh` does.
        return subprocess.run(["sh"], input=(ROOT / "install.sh").read_text(), env=env, cwd=self.home,
                              capture_output=True, text=True, timeout=120)

    def test_installs_runs_from_any_folder_and_updates(self):
        first = self.install()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("eye open", first.stdout)
        self.assertIn("eye demo start", first.stdout)
        replay = subprocess.check_output([self.command, "demo", "start", "--no-open"], cwd="/", text=True)
        self.assertEqual(replay.strip(), (self.program / "viewer/start.html").resolve().as_uri())
        self.assertIn("export PATH=", first.stdout, "the folder is not on PATH yet, so it says how to add it")
        setup = next(line for line in first.stdout.splitlines() if "export PATH=" in line)
        found = subprocess.check_output(["sh", "-c", setup + " && command -v eye"], cwd=self.home,
                                        env=dict(HOME=str(self.home), PATH=os.defpath), text=True)
        self.assertEqual(found.strip(), str(self.command))
        helped = subprocess.run([str(self.command), "open", "--help"], cwd="/", capture_output=True, text=True)
        self.assertEqual(helped.returncode, 0, helped.stderr)
        (self.source / "NEW").write_text("2")
        git(self.source, "add", "NEW")
        git(self.source, "commit", "-qm", "two")
        second = self.install(PATH=f"{self.command.parent}{os.pathsep}{os.environ['PATH']}")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertTrue((self.program / "NEW").exists())
        self.assertNotIn("export PATH=", second.stdout)

    def test_leaves_other_files_alone(self):
        self.command.parent.mkdir(parents=True)
        self.command.write_text("someone else's eye\n")
        refused = self.install()
        self.assertEqual(refused.returncode, 1)
        self.assertIn("belongs to something else", refused.stderr)
        self.assertEqual(self.command.read_text(), "someone else's eye\n")
        self.command.unlink()
        self.program.mkdir(parents=True)
        (self.program / "mine").write_text("1")
        refused = self.install()
        self.assertIn("not a Divergence-Eye install", refused.stderr)
        self.assertEqual([path.name for path in self.program.iterdir()], ["mine"])

    def test_an_edited_install_is_not_overwritten(self):
        self.assertEqual(self.install().returncode, 0)
        (self.program / "bin/eye").write_text("edited\n")
        refused = self.install()
        self.assertEqual(refused.returncode, 1)
        self.assertIn("local changes", refused.stderr)

    def test_a_failed_download_leaves_nothing_behind(self):
        failed = self.install(EYE_SOURCE=(self.home / "missing").as_uri())
        self.assertEqual(failed.returncode, 1)
        self.assertIn("could not download", failed.stderr)
        self.assertEqual(list((self.home / ".local/share").iterdir()), [])
        self.assertFalse(self.command.exists())

    def test_an_old_python_is_named_before_anything_is_written(self):
        tools = self.home / "tools"
        tools.mkdir()
        for name in ("git", "uname", "sh", "sed", "grep"):
            (tools / name).symlink_to(shutil.which(name))
        (tools / "python3").write_text("#!/bin/sh\nexit 1\n")
        (tools / "python3").chmod(0o755)
        failed = self.install(PATH=str(tools))
        self.assertEqual(failed.returncode, 1)
        self.assertIn("Python 3.12", failed.stderr)
        self.assertFalse((self.home / ".local").exists())


if __name__ == "__main__":
    unittest.main()
