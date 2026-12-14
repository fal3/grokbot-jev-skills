"""Install and run the same decision workflows without borrowing an existing CLI."""
import subprocess
import sys
import unittest

import test_install


class PortableSkills(test_install.PinnedInstallCase):
    def test_custom_launcher_is_used_by_every_skill_and_verifier(self):
        other = self.home / ".local/bin/jev"
        other.parent.mkdir(parents=True)
        other.write_text("#!/bin/sh\nexit 65\n")
        other.chmod(0o755)
        folder = self.home / "Jev tools' $HOME (test)"
        args = ["--bin-dir", str(folder), "--skills-dir", str(self.skills)]
        self.run_install(*args)
        subprocess.run([str(folder / "jev"), "--version"], check=True, capture_output=True, env=self.env)
        for path in self.skills.glob("*/SKILL.md"):
            self.assertNotIn('"$HOME/.local/bin/jev"', path.read_text(), path)
        self.assertEqual(len(list(self.skills.glob("*/SKILL.md"))), 10)
        self.verify(*args[:2], "--skills", str(self.skills))
        self.verify(*args[:2], "--skills", str(self.skills), "--mock")
        result = subprocess.run([sys.executable, str(test_install.REPO / "tools/quiet_replay.py"),
                                 "--verify-cli", str(folder / "jev")], env=self.env,
                                text=True, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Verified 9 CLI wakes offline", result.stdout)
        # Exercise a pre-existing ignored cache, even with PYTHONDONTWRITEBYTECODE set.
        checkout = self.home / ".local/share/hermes-jev-skills"
        cache = checkout / "jevkit/__pycache__"
        self.assertFalse(cache.exists())
        cache.mkdir()
        (cache / "fixture.pyc").write_bytes(b"synthetic cache")
        subprocess.run([sys.executable, "-B", "-c",
                        "from benchmark import TypeSafe, Path, sys; "
                        "assert TypeSafe(Path(sys.argv[1]), sys.argv[2]).drift_action == 'wake'; "
                        "assert 'isolated' in sys.modules['jevkit'].__file__",
                        str(checkout), str(self.home / "isolated")],
                       cwd=test_install.REPO / "tools", env=self.env, check=True, timeout=15)
        self.assertEqual(self.run_install(*args).stdout.count("(unchanged)"), 10)
        edited = self.skills / "jev-watch-run/SKILL.md"
        edited.write_text("my edits")
        self.run_install(*args, "--uninstall")
        self.assertEqual(edited.read_text(), "my edits")
        self.assertTrue(other.is_file())
        self.assertFalse((folder / "jev").exists())

    def test_portable_host_roots_and_removal(self):
        for name, root in [("codex", ".agents"), ("cursor", ".agents"),
                           ("claude-code", ".claude"), ("openclaw", ".openclaw")]:
            with self.subTest(host=name):
                expected = self.home / root / "skills"
                check = self.run_install("--check", "--host", name)
                self.assertIn(str(expected), check.stdout)
                self.run_install("--host", name)
                self.assertEqual(len(list(expected.glob("*/SKILL.md"))), 10)
        self.run_install("--uninstall", "--host", "claude-code")
        self.assertFalse(list((self.home / ".claude/skills").glob("*/SKILL.md")))
        self.assertTrue((self.home / ".local/bin/jev").is_file())
        self.assertEqual(len(list((self.home / ".agents/skills").glob("*/SKILL.md"))), 10)
        self.run_install("--uninstall")
        self.assertFalse(list(self.home.glob(".*/skills/*/SKILL.md")))

    def test_unclear_destinations_are_refused_before_writes(self):
        for args in [["--host", "other"], ["--host", "codex", "--skills-dir", str(self.skills)],
                     ["--no-skills", "--host", "codex"], ["--host", "claude-code", "--host", "cursor"]]:
            with self.subTest(args=args):
                self.assertNotEqual(self.run_install(*args, check=False).returncode, 0)
                self.assertEqual(self.files_under_home(), [])


if __name__ == "__main__":
    unittest.main()
