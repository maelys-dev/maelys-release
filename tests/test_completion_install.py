# SPDX-License-Identifier: MPL-2.0
"""Exercise the installer through the CLI in a disposable shell home."""
from __future__ import annotations

import json
import os
import pathlib
import shlex
import shutil
import subprocess
import tempfile
import unittest


CLI = pathlib.Path(__file__).resolve().parents[1] / "bin" / "maelys-release"


class CompletionInstallTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="maelys-completion-")
        self.addCleanup(temporary.cleanup)
        self.home = pathlib.Path(temporary.name).resolve()
        self.config = self.home / "config with spaces and 'quote'"
        self.zdot = self.home / "zsh config"
        self.env = {**os.environ, "HOME": str(self.home), "ZDOTDIR": str(self.zdot),
                    "XDG_CONFIG_HOME": str(self.config)}

    def run_cli(self, *args: str, status: int = 0) -> subprocess.CompletedProcess:
        result = subprocess.run([str(CLI), "--non-interactive", *args], env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def install(self, shell: str, *args: str) -> dict:
        result = self.run_cli("completion", "install", shell, *args, "--format", "json")
        return json.loads(result.stdout)["data"]

    def test_bash_and_zsh_plan_activate_and_reapply(self) -> None:
        self.zdot.mkdir()
        bash_profile = self.home / ".bash_login"
        bash_profile.write_bytes(b"# preserve the login profile\r\n")
        for shell, profile in (("bash", bash_profile), ("zsh", self.zdot / ".zshrc")):
            with self.subTest(shell=shell):
                if not profile.exists():
                    profile.write_bytes(b"# preserve the shell settings")
                profile.chmod(0o640)
                before = profile.read_bytes()
                plan = self.install(shell)
                script = pathlib.Path(plan["files"][0]["path"])
                self.assertEqual(plan["mode"], "plan")
                self.assertFalse(script.exists())
                self.assertEqual(profile.read_bytes(), before)
                self.assertEqual(self.install(shell), plan)
                applied = self.install(shell, "--apply", "--expect", plan["fingerprint"])
                self.assertEqual(applied, {**plan, "mode": "apply"})
                self.assertTrue(profile.read_bytes().startswith(before))
                self.assertEqual(profile.stat().st_mode & 0o777, 0o640)
                self.assertEqual(applied["activate"], f"source {shlex.quote(str(script))}")
                self.assertFalse((self.home / ".bash_profile").exists())
                shell_exe = shutil.which(shell)
                if shell_exe:
                    syntax = subprocess.run([shell_exe, "-n", str(profile)], env=self.env,
                                            capture_output=True, text=True, timeout=10)
                    self.assertEqual(syntax.returncode, 0, syntax.stderr)
                    function = {"bash": "COMP_WORDS=(maelys-release completion install z); COMP_CWORD=3; "
                                        "_maelys_release_complete; [[ ${COMPREPLY[*]} == zsh ]]",
                                "zsh": "(( $+functions[_maelys_release_complete] ))"}[shell]
                    command = applied["activate"] + "\n" + function
                    flag = "-f" if shell == "zsh" else "--noprofile"
                    activated = subprocess.run([shell_exe, flag, "-c", command], env=self.env,
                                               capture_output=True, text=True, timeout=10)
                    self.assertEqual(activated.returncode, 0, activated.stderr)
                repeated = self.install(shell, "--apply")
                self.assertTrue(all(file["action"] == "unchanged" for file in repeated["files"]))
                output = self.run_cli("completion", "install", shell, "--apply", "--format", "text")
                self.assertEqual(output.stdout.splitlines()[-1], applied["activate"])

    def test_fish_installs_one_startup_script(self) -> None:
        plan = self.install("fish")
        self.assertFalse(self.config.exists())
        script = self.config / "fish/conf.d/maelys-release.fish"
        self.assertEqual(plan["files"], [{"kind": "script", "action": "create", "path": str(script)}])
        applied = self.install("fish", "--apply")
        self.assertEqual(script.read_text(), self.run_cli("completion", "fish", "--format", "text").stdout)
        if fish := shutil.which("fish"):
            activated = subprocess.run([fish, "--no-config", "-c", applied["activate"]], env=self.env,
                                       capture_output=True, text=True, timeout=10)
            self.assertEqual(activated.returncode, 0, activated.stderr)
        self.assertEqual(self.install("fish", "--apply")["files"][0]["action"], "unchanged")

    def test_install_is_offered_after_the_callable_completion_command(self) -> None:
        result = self.run_cli("__complete", "--format", "text", "--", "completion", "")
        self.assertEqual(set(result.stdout.splitlines()), {"install", "bash", "zsh", "fish"})
        if bash := shutil.which("bash"):
            applied = self.install("bash", "--apply")
            command = applied["activate"] + "\n" + (
                "COMP_WORDS=(maelys-release completion i); COMP_CWORD=2; "
                "_maelys_release_complete; [[ ${COMPREPLY[*]} == install ]]"
            )
            completed = subprocess.run([bash, "--noprofile", "-c", command], env=self.env,
                                       capture_output=True, text=True, timeout=10)
            self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_stale_plan_and_broken_markers_leave_files_intact(self) -> None:
        self.zdot.mkdir()
        profile = self.zdot / ".zshrc"
        target = self.zdot / "shell-settings"
        profile.symlink_to(target)
        plan = self.install("zsh")
        target.write_bytes(b"# added since plan\n")
        result = self.run_cli("completion", "install", "zsh", "--apply", "--expect", plan["fingerprint"],
                              "--format", "json", status=1)
        self.assertEqual(json.loads(result.stderr)["error"]["code"], "PRECONDITION_FAILED")
        self.assertFalse(self.config.exists())
        self.install("zsh", "--apply")
        self.assertTrue(profile.is_symlink())
        self.assertTrue(target.read_bytes().startswith(b"# added since plan\n"))
        broken = b"# >>> maelys-release completion >>>\n"
        target.write_bytes(broken)
        result = self.run_cli("completion", "install", "zsh", "--apply", "--format", "json", status=1)
        self.assertEqual(json.loads(result.stderr)["error"]["code"], "VALIDATION_FAILED")
        self.assertEqual(target.read_bytes(), broken)
