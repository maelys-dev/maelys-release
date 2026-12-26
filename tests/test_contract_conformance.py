# SPDX-License-Identifier: MPL-2.0
"""Conformance of bin/maelys-release to agent-cli/v2.

The contract lives in maelys-dev/agent-cli-spec; dependencies/agent-cli-spec.pin
names the tag and commit this program is held to. The kit of that
repository drives the program from the outside; every one of its checks
must pass. AGENT_CLI_SPEC_DIR names a checkout to use; otherwise
$MAELYS_DEPENDENCIES_DIR/agent-cli-spec when it is at the pinned commit,
otherwise a clone at the pin. Never ../agent-cli-spec: the socle declares
[dependencies] apart, as it asks every product to, and a working copy next
door is whatever its developer left there.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLI = ROOT / "bin" / "maelys-release"
PIN = ROOT / "dependencies" / "agent-cli-spec.pin"


def spec_checkout() -> pathlib.Path:
    tag, commit = PIN.read_text(encoding="utf-8").split()[:2]
    named = os.environ.get("AGENT_CLI_SPEC_DIR")
    if named:
        return pathlib.Path(named)
    root = os.environ.get("MAELYS_DEPENDENCIES_DIR")
    sibling = pathlib.Path(root) / "agent-cli-spec" if root else None
    if sibling and (sibling / "conformance" / "run.py").is_file():
        head = subprocess.run(["git", "-C", str(sibling), "rev-parse", "HEAD"], check=False, text=True,
                              stdout=subprocess.PIPE).stdout.strip()
        if head == commit:
            return sibling
    clone = pathlib.Path(tempfile.gettempdir()) / f"agent-cli-spec-{commit[:12]}"
    if not (clone / "conformance" / "run.py").is_file():
        subprocess.run(["git", "init", "-q", str(clone)], check=True)
        subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--depth", "1",
                        "https://github.com/maelys-dev/agent-cli-spec.git", commit], check=True)
        subprocess.run(["git", "-C", str(clone), "checkout", "-q", "FETCH_HEAD"], check=True)
    del tag
    return clone


class ConformanceTest(unittest.TestCase):
    def test_every_check_of_the_kit_passes(self) -> None:
        spec = spec_checkout()
        env = {**os.environ}
        env.pop("MAELYS_CLI_FORMAT", None)
        completed = subprocess.run([sys.executable, str(spec / "conformance" / "run.py"), str(CLI), "--json"],
                                   env=env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertIn(completed.returncode, (0, 1), completed.stderr)
        report = json.loads(completed.stdout)
        # Three verdicts since the kit of 2.7.0, not two: a check it could
        # not run says `passed: null`. Read as "not passed", a shell absent
        # from this machine was a failure of the program -- fish, here.
        failed = [f"{check['name']} ({check['detail']})" for check in report["checks"] if check["passed"] is False]
        self.assertEqual(failed, [], "\n".join(failed))
        # And a skip is only ever a tool this machine lacks, or one of these
        # four, read here once. Kit of 2.17.0: the socle has no family of
        # commands and declares no example, both optional in the contract.
        # Kit of 2.23.0: it adds no global option of its own, and the kit
        # does not run a product's commands to provoke the refusals no
        # built-in can; maelys-cli proves those codes itself.
        # Anything else the kit declines to judge is something to read, not
        # to wave through.
        absent = {"help of a family (no command of several segments has a prefix that is not itself a command)",
                  "help COMMAND_ID shows the examples (no command declares examples)",
                  "a global option of the program's own then --help (globalOptions has none beyond the trunk to write"
                  " without a value)",
                  "REQUIRED_OPTION, ALL_OR_NONE, AT_MOST_ONE, EXACTLY_ONE, VALUE_RANGE (no built-in command declares"
                  " what would refuse them; a product's own commands are not run)"}
        skipped = [f"{check['name']} ({check['detail']})" for check in report["checks"] if check["passed"] is None]
        self.assertEqual([entry for entry in skipped if "is not installed" not in entry and entry not in absent], [],
                         "\n".join(skipped))
        self.assertGreater(report["counts"]["passed"], 500)


if __name__ == "__main__":
    unittest.main()
