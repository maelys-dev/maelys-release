# SPDX-License-Identifier: MPL-2.0
"""`[cut] by-hand` and `[cut] require`: what a product says of the checks `cut` waits on.

Any single check satisfied the wait: a lint that starts by itself and ends
in a minute let a tag be signed on a commit whose matrix, started by hand,
had not begun. A product names the checks a tag needs, and the workflow a
hand starts; `cut` says the command when the commit exists, waits for those
checks by name, and starts nothing itself.
"""
from __future__ import annotations

import io
import json
import pathlib
import shutil
import unittest
from contextlib import redirect_stderr, redirect_stdout

import test_cut_host as cut_host
from test_maelys_release import APART, MODULE, PACKAGE, FakeHost, Product, using_host
import maelys_cli  # noqa: E402  -- on the path once the suite loaded the socle

MATRIX = "extended (macos-arm64, normal)"
CONF = f"[cut]\nby-hand ci.yml\nrequire {MATRIX}\n"
CI = ("name: ci\non:\n  pull_request:\n    branches: [main]\n  workflow_dispatch:\njobs:\n  extended:\n"
      "    runs-on: ubuntu-26.04\n    steps:\n      - run: make check\n")


def ran(name: str, conclusion: str = "success", status: str = "completed") -> dict:
    return {"name": name, "status": status, "conclusion": conclusion}


class GrammarTest(unittest.TestCase):
    def test_a_check_keeps_the_name_github_shows(self) -> None:
        self.assertEqual(PACKAGE.declarations.cut_checks(CONF + "require check / check (macos)\n"),
                         ("ci.yml", [MATRIX, "check / check (macos)"]))
        self.assertEqual(PACKAGE.declarations.cut_checks("[cut]\nrequire build\n"), ("", ["build"]))
        self.assertEqual(PACKAGE.declarations.cut_checks("[cut]\nafter-version make x\n[gate]\nnone\n"), ("", []))

    def test_the_section_may_hold_them_alone_or_beside_after_version(self) -> None:
        PACKAGE.declarations.parse_release(CONF)
        self.assertEqual(PACKAGE.declarations.parse_release(CONF + "after-version make header\n")[10], "make header")

    def test_what_cannot_be_honoured_is_refused(self) -> None:
        for text, said in (("[cut]\nby-hand ci.yml\n", "names no check to wait for"),
                           ("[cut]\nrequire\n", "require names no check"),
                           ("[cut]\nrequire a\nrequire a\n", "requires a twice"),
                           (CONF + "by-hand other.yml\n", "holds one by-hand"),
                           ("[cut]\nby-hand .github/workflows/ci.yml\nrequire a\n", "names one file of"),
                           ("[cut]\nby-hand ci\nrequire a\n", "names one file of"),
                           ("[cut]\nrequires a\n", "knows after-version, by-hand and require, not requires")):
            with self.subTest(text), self.assertRaisesRegex(ValueError, said):
                PACKAGE.declarations.parse_release(text)


class CheckReadsItTest(unittest.TestCase):
    def test_check_refuses_a_workflow_no_hand_can_start(self) -> None:
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        product.write("maelys-release.conf", CONF.replace("ci.yml", "matrix.yml") + APART)
        messages = product.json("check", str(product.dir), expect=2)["data"]["conventions"]["violations"]
        self.assertTrue(any("by-hand names matrix.yml, which is not a workflow a hand can start" in message
                            for message in messages), messages)
        product.write(".github/workflows/matrix.yml", CI)
        checks = [check["message"] for check in product.json("check", str(product.dir))["data"]["checks"]]
        self.assertTrue(any("[cut] by-hand: matrix.yml" in message for message in checks), checks)
        self.assertTrue(any(f"[cut] requires: {MATRIX}" in message for message in checks), checks)
        data = product.json("declarations", str(product.dir))["data"]
        self.assertEqual((data["byHand"], data["requiredChecks"]), ("matrix.yml", [MATRIX]))


class AwaitTest(unittest.TestCase):
    """The wait itself, on what GitHub answers one reading after the other."""

    def wait(self, *readings: list, required: tuple = (MATRIX,), hand: str = "", timeout: int = 60):
        left = list(readings)
        log = io.StringIO()

        def read(path: str):
            runs = left.pop(0) if len(left) > 1 else left[0]
            return "ok", {"total_count": len(runs), "check_runs": runs}

        with using_host(FakeHost(read=read)):
            try:
                return PACKAGE.cut.await_checks("o/r", "a" * 40, timeout, 0, log, list(required), hand), log.getvalue()
            except maelys_cli.Failure as failure:
                return failure, log.getvalue()

    def test_another_check_that_passed_does_not_end_the_wait(self) -> None:
        both = [ran("lint"), ran(MATRIX)]
        runs, log = self.wait([ran("lint")], [ran("lint"), ran(MATRIX, "", "queued")], both)
        self.assertEqual(runs, both)
        self.assertIn(f"waiting for {MATRIX}, which [cut] requires", log)
        self.assertEqual(self.wait([ran("lint")], both, required=())[0], [ran("lint")])

    def test_a_required_check_that_was_skipped_has_not_passed(self) -> None:
        # A pull request run skips the job that only a hand starts, under the same name.
        by_hand = [ran(MATRIX, "skipped"), ran(MATRIX)]
        self.assertEqual(self.wait([ran(MATRIX, "skipped")], by_hand)[0], by_hand)

    def test_a_refused_check_ends_the_wait_at_once(self) -> None:
        self.assertEqual(self.wait([ran("lint", "failure")], [])[0], [ran("lint", "failure")])
        self.assertEqual(self.wait([ran(MATRIX, "failure")], [])[0], [ran(MATRIX, "failure")])

    def test_the_deadline_names_what_did_not_come_and_what_did(self) -> None:
        failure, _ = self.wait([ran("lint")], timeout=0)
        self.assertEqual(failure.code, "PRECONDITION_FAILED")
        self.assertIn(f"{MATRIX}, which [cut] requires, did not succeed on aaaaaaa", str(failure))
        self.assertIn("the checks of that commit: lint success", str(failure))

    def test_the_command_is_said_once_and_only_while_the_checks_are_absent(self) -> None:
        _, log = self.wait([], [ran("lint")], [ran(MATRIX)], hand="gh workflow run ci.yml")
        self.assertEqual(log.count("start it by hand now: gh workflow run ci.yml"), 1)
        _, log = self.wait([ran(MATRIX, "", "queued")], [ran(MATRIX)], hand="gh workflow run ci.yml")
        self.assertNotIn("by hand now", log)
        # The pull request skipped the job, and left its name on the commit.
        _, log = self.wait([ran(MATRIX, "skipped")], [ran(MATRIX, "skipped"), ran(MATRIX)], hand="gh workflow run ci.yml")
        self.assertEqual(log.count("start it by hand now"), 1)


class Host(cut_host.CutHost):
    """GitHub answers the matrix a hand started, once `late` readings have not found it."""

    def __init__(self, product) -> None:
        super().__init__(product)
        self.matrix, self.late, self.readings = "", 0, 0

    def read(self, path):
        state, body = super().read(path)
        if "/check-runs?" in path:
            self.readings += 1
            if self.matrix and self.readings > self.late:
                body["check_runs"].append(ran(MATRIX, self.matrix))
                body["total_count"] += 1
        return state, body


@unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen is needed to sign the release fixture")
class CutFixture(unittest.TestCase):
    workflow = CI

    def setUp(self) -> None:
        self.cut = cut_host.CutHostTest()
        self.addCleanup(self.cut.doCleanups)
        self.cut.setUp()
        self.dir: pathlib.Path = self.cut.dir
        self.product = self.cut.product
        self.publish({"maelys-release.conf": CONF + APART, ".github/workflows/ci.yml": self.workflow})
        self.host = self.cut.host = Host(self.product)

    def publish(self, files: dict) -> None:
        for name, text in files.items():
            self.product.write(name, text)
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-qm", "declare the checks")
        self.product.git(self.dir, "push", "-q", "origin", "main")

    def run_cut(self, *options: str, late: int = 0) -> tuple[int, dict, str]:
        """(exit, envelope, what the run said while it waited)."""
        self.host.late, self.host.readings = late, 0
        out, err = io.StringIO(), io.StringIO()
        with using_host(self.host), redirect_stdout(out), redirect_stderr(err):
            code = MODULE.APP.main(["cut", str(self.dir), "1.3.0", "--mechanism", "custom", "--format", "json",
                                    "--compact", "--poll", "5", "--timeout", "1", *options])
        said = err.getvalue()
        return code, json.loads(said.splitlines()[-1] if code == 1 else out.getvalue()), said

    def merged(self) -> str:
        """The release opened, checked and merged; the matrix has not run on the merge commit."""
        self.host.matrix = "success"
        merge = self.cut.open_and_merge()
        self.host.matrix = ""
        return merge

    def assert_refused(self, merge: str) -> str:
        """A tag asked for with only `check` green on the merge commit; what the refusal says."""
        code, planned, _ = self.run_cut("--tag")
        self.assertEqual(code, 2, planned)
        self.assertFalse(planned["data"]["ready"])
        self.cut.assert_no_tag()
        said = planned["data"]["gate"][-1]["message"]
        self.assertIn(f"{MATRIX}, which [cut] requires, has not succeeded on {merge[:7]}", said)
        return said


class PlanTest(CutFixture):
    def gate(self, planned: dict) -> dict:
        return {item["message"]: item["status"] for item in planned["data"]["gate"]}

    def test_the_plan_says_the_command_for_the_commit_that_needs_a_hand(self) -> None:
        code, planned, _ = self.run_cut()
        self.assertEqual(code, 0, planned)
        gate = self.gate(planned)
        self.assertEqual(gate["ci.yml starts on the release commit (a pull request into main or a push of"
                              " release/v1.3.0)"], "ok")
        self.assertEqual(gate["ci.yml is started by hand on the merge commit, as [cut] by-hand declares:"
                              " 'gh workflow run ci.yml -R o/r --ref main' once the pull request is merged."
                              " cut --tag says it again then, and waits --timeout for its checks"], "note")
        self.assertEqual(gate[f"a tag needs these checks to have succeeded, as [cut] requires: {MATRIX}"], "ok")

    def test_a_workflow_no_hand_can_start_refuses_the_plan(self) -> None:
        self.publish({".github/workflows/ci.yml": CI.replace("  workflow_dispatch:\n", "")})
        code, refused, _ = self.run_cut()
        self.assertEqual(code, 2, refused)
        self.assertIn("[cut] by-hand names ci.yml, which is not a workflow a hand can start",
                      " ".join(message for message, status in self.gate(refused).items() if status == "fail"))

    def test_a_declaration_that_cannot_be_read_stops_the_release(self) -> None:
        """Read as declaring nothing, it let a tag be signed with the matrix never run."""
        for text, said in ((CONF + f"require {MATRIX}\n", "twice"), (CONF + "[targets]\nwasm32\n", "names no runner")):
            self.publish({"maelys-release.conf": text + APART})
            code, failed, _ = self.run_cut("--apply")
            self.assertNotEqual(code, 0, failed)
            self.assertIn("maelys-release.conf cannot be read as HEAD carries it", failed["error"]["message"])
            self.assertIn(said, failed["error"]["message"])
            self.assertIsNone(self.host.pull)

    def test_a_section_this_socle_does_not_know_is_said(self) -> None:
        self.publish({"maelys-release.conf": APART + "[cuts]\nrequire build\n"})
        self.assertTrue(any("section [cuts]" in message and status == "note"
                            for message, status in self.gate(self.run_cut()[1]).items()))


class TagTest(CutFixture):
    def test_the_requirement_is_the_one_the_merge_commit_carries(self) -> None:
        merge = self.merged()
        said = self.assert_refused(merge)
        # main has moved: a run on main would check another commit.
        self.assertIn(f"push origin {merge}:refs/heads/ci/v1.3.0 && gh workflow run ci.yml -R o/r --ref ci/v1.3.0",
                      said)
        # Edited here, then gone from the later main: the commit still says it.
        self.product.write("maelys-release.conf", APART)
        self.assert_refused(merge)
        self.publish({"maelys-release.conf": APART})
        self.assert_refused(merge)

    def test_a_refused_check_says_to_run_the_same_one_again(self) -> None:
        self.merged()
        self.host.matrix = "failure"
        code, refused, _ = self.run_cut("--tag")
        self.assertEqual(code, 2, refused)
        self.assertIn("gh run rerun RUN --failed", refused["data"]["gate"][-1]["message"])


class EveryWaitTest(CutFixture):
    """A CI that only a hand starts: each of the three waits says so, and does not end before it."""

    workflow = CI.replace("  pull_request:\n    branches: [main]\n", "")

    def assert_waited(self, options: tuple, ref: str) -> dict:
        code, envelope, said = self.run_cut(*options, late=1)
        self.assertEqual(code, 0, envelope)
        self.assertEqual(self.host.readings, 2, said)
        self.assertEqual(said.count("start it by hand now"), 1, said)
        self.assertIn(f"gh workflow run ci.yml -R o/r --ref {ref}\n", said)
        return envelope["data"]

    def test_open_resume_and_tag(self) -> None:
        self.host.matrix = "success"
        self.assert_waited(("--apply",), "release/v1.3.0")      # cut_open
        self.assert_waited(("--apply",), "release/v1.3.0")      # cut_resume
        git = self.product.git
        git(self.dir, "switch", "-q", "main")
        git(self.dir, "-c", "commit.gpgsign=false", "merge", "-q", "--no-ff", "release/v1.3.0", "-m", "merge release")
        merge = git(self.dir, "rev-parse", "HEAD")
        git(self.dir, "push", "-q", "origin", "main")
        self.host.pull.update(state="MERGED", mergeCommit={"oid": merge})
        # What the operator pushes when main has moved is said to be spent.
        git(self.dir, "push", "-q", "origin", f"{merge}:refs/heads/ci/v1.3.0")
        tagged = self.assert_waited(("--tag", "--apply"), "main")
        self.assertEqual(git(self.cut.fixture.origin, "rev-parse", "v1.3.0^{}"), merge)
        self.assertIn("push origin --delete ci/v1.3.0", tagged["next"])


if __name__ == "__main__":
    unittest.main()
