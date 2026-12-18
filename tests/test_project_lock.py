from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from eye import project_lock

BWRAP = shutil.which("bwrap") and subprocess.run(
    ["bwrap", "--dev-bind", "/", "/", "true"], capture_output=True).returncode == 0


class ProjectLockTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "project"
        (self.root / "locked").mkdir(parents=True)
        (self.root / ".eye").mkdir()
        for name in ("settings.json", "locked/a.txt", "free.txt", ".eye/journal"):
            (self.root / name).write_text("old\n")

    def inside(self, script, protected):
        command, notes = project_lock.wrap(["bash", "-c", script], self.root, protected)
        return subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=20), notes

    def test_names_what_it_cannot_hold(self):
        (self.root / "link.json").symlink_to("settings.json")
        (self.root / "twin.txt").hardlink_to(self.root / "free.txt")
        held, loose = project_lock.plan(self.root, ["settings.json", "locked/", "link.json", "later.txt", "twin.txt"])
        self.assertEqual(held, [self.root / "settings.json", self.root / "locked"])
        self.assertEqual(set(loose), {"link.json", "later.txt", "twin.txt"})

    def test_nothing_protected_leaves_the_command_alone(self):
        self.assertEqual(project_lock.wrap(["claude"], self.root, []), (["claude"], []))

    def test_without_bubblewrap_the_client_still_starts_and_the_owner_is_told(self):
        with patch.object(project_lock.shutil, "which", return_value=None):
            command, notes = project_lock.wrap(["claude"], self.root, ["settings.json"])
        self.assertEqual(command, ["claude"])
        self.assertIn("not locked", notes[0])

    @unittest.skipUnless(BWRAP, "bubblewrap is unavailable")
    def test_shell_commands_cannot_change_a_held_path(self):
        for script in ("echo x > settings.json", "sed -i s/old/x/ settings.json", "rm -f settings.json",
                       "mv settings.json b", "echo x > n && mv -f n settings.json", "echo x > locked/new",
                       "rm -rf locked", "mv locked b", "chmod 777 settings.json", "umount settings.json",
                       "unshare -Urm umount settings.json", "ln settings.json b && echo x > b",
                       f"{sys.executable} -c \"open('settings.json','a').write('x')\""):
            with self.subTest(script=script):
                result, _ = self.inside(script, ["settings.json", "locked/"])
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertEqual((self.root / "settings.json").read_text(), "old\n")
                self.assertEqual([path.name for path in (self.root / "locked").iterdir()], ["a.txt"])

    @unittest.skipUnless(BWRAP, "bubblewrap is unavailable")
    def test_other_work_goes_on(self):
        result, notes = self.inside("cat settings.json && echo new > free.txt && echo x > made && echo x >> .eye/journal",
                                    ["settings.json"])
        self.assertEqual((result.returncode, result.stdout), (0, "old\n"), result.stderr)
        self.assertEqual((self.root / "free.txt").read_text(), "new\n")
        self.assertIn("settings.json", notes[0])
        result, _ = self.inside("echo x >> .eye/journal; echo y > made", ["*"])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root / ".eye/journal").read_text(), "old\nx\nx\n")


if __name__ == "__main__":
    unittest.main()
