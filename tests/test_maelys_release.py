# SPDX-License-Identifier: MPL-2.0
"""Tests of bin/maelys-release on a throwaway product.

Black-box through the executable for the contract (envelopes, exit codes,
text rendering), plus a few unit tests of the pure functions loaded from
the same file. They need git and python3; ssh-keygen for the signed-tag
case; nothing else.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import inspect
import ast
import atexit
import copy
import io
import base64
import http.server
import json
import os
import pathlib
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from contextlib import contextmanager, redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLI = ROOT / "bin" / "maelys-release"
# A conformant product with pins says where its build reads them. Appended
# and never prepended: the refusals of this file are reported with their
# line number, and three lines at the top would move every one of them.
APART = "\n[dependencies]\napart\n"
PINNED_TAG = "v0.0.1"


def load_module():
    loader = importlib.machinery.SourceFileLoader("maelys_release", str(CLI))
    spec = importlib.util.spec_from_loader("maelys_release", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


MODULE = load_module()
# The package the entry point runs, which it put on the path: the suite reads
# what it tests where it lives, and MODULE only for what the entry point
# itself is -- its program, its context, the root of its socle.
import maelys_cli  # noqa: E402
import maelys_socle as PACKAGE  # noqa: E402

for _source in sorted((ROOT / "bin" / "maelys_socle").rglob("*.py")):
    _dotted = ".".join(_source.relative_to(ROOT / "bin").with_suffix("").parts)
    importlib.import_module(_dotted.removesuffix(".__init__"))
# What `check` says to an author and not to a job -- the identity git would
# use, the version `cut` will refuse -- is silent wherever these are set,
# and a runner sets both: dropped here, once and before anything reads
# them, so that a fixture is the same checkout on a laptop and in the
# workflow that runs this suite. The tests that measure the silence set
# them back for themselves.
for _runner_variable in PACKAGE.host.RUNNER_VARIABLES:
    os.environ.pop(_runner_variable, None)
# Also guard direct unittest runs and every CLI subprocess they start. Import
# first so an invalid inherited self-test environment fails instead of being
# silently replaced by a fresh token. A self-test child reuses its live token.
if not PACKAGE.host.HOST._self_test():
    _test_environment = PACKAGE.host.HOST.self_test_environment()
    os.environ.update(_test_environment.__enter__())
    atexit.register(_test_environment.__exit__, None, None, None)


@contextmanager
def using_host(host):
    previous = PACKAGE.host.HOST
    PACKAGE.host.HOST = host
    try:
        yield host
    finally:
        PACKAGE.host.HOST = previous


class FakeHost(PACKAGE.host.Host):
    """No shell or network fallback. Each write needs an explicit handler."""

    def __init__(self, answers=None, *, read=None, write=None, run=None, gh=True):
        self.answers = answers or {}
        self.reader, self.writer, self.runner, self.gh = read, write, run, gh
        self.reads, self.writes, self.commands = [], [], []

    def which(self, name):
        return "/fake/gh" if name == "gh" and self.gh else None

    def read(self, path):
        self.reads.append(path)
        if self.reader:
            return self.reader(path)
        if path not in self.answers:
            raise AssertionError(f"undeclared GitHub read: {path}")
        state, body = self.answers[path]
        return state, json.loads(json.dumps(body))

    def write(self, method, endpoint, payload, cwd=None):
        body = json.loads(payload.read_text())
        self.writes.append((method, endpoint, body))
        if self.writer is None:
            raise AssertionError(f"undeclared GitHub write: {method} {endpoint}")
        return self.writer(method, endpoint, body)

    def run(self, command, cwd=None, env=None):
        self.commands.append(command)
        if self.runner:
            return self.runner(command, cwd=cwd, env=env)
        if command == ["git", "remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(command, 0, "https://github.com/o/r.git\n", "")
        raise AssertionError(f"undeclared command: {command!r}")

    def stream(self, command, log, cwd=None, env=None):
        raise AssertionError(f"undeclared streaming command: {command!r}")

    def exec(self, executable, command, env):
        raise AssertionError(f"undeclared exec: {executable}")


@contextmanager
def workflow_project(caller="check", fuzz=False):
    """Real workflow input for socle_check_contexts, including all three legs."""
    with tempfile.TemporaryDirectory(prefix="maelys-host-") as directory:
        project = pathlib.Path(directory) / "maelys-fixture"
        ci = project / ".github" / "workflows" / "ci.yml"
        ci.parent.mkdir(parents=True)
        ci.write_text(f"jobs:\n  {caller}:\n"
                      "    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@" + "f" * 40
                      + " # v9.9.9\n    with:\n      sanitizer_command: ''\n"
                      + ("      fuzz_command: make fuzz\n" if fuzz else ""))
        yield project


def answered_404(message):
    """What the real `Host.read` makes of a 404 that gh reports with MESSAGE."""
    said = subprocess.CompletedProcess([], 1, "", f"gh: {message} (HTTP 404)\n")
    return PACKAGE.host.Host.read(FakeHost(run=lambda command, cwd=None, env=None: said), "repos/o/r/any")


# What GitHub answers for a branch that carries no classic protection: a 404
# that says so. `protect` takes no other 404 for that absence, and a fixture
# that means an open branch says it as GitHub does.
UNPROTECTED = answered_404("Branch not protected")


def protection_host(classic, *, rules=("ok", []), seen=(), open_pulls=(), write=None, read=None):
    """API inputs for real repository, observation and withdrawal readers."""
    answers = {
        "repos/o/r": ("ok", {"default_branch": "main"}),
        "repos/o/r/branches/main/protection": classic,
        "repos/o/r/rules/branches/main": rules,
        "repos/o/r/pulls?state=closed&per_page=30":
            ("ok", [{"merged_at": "x", "head": {"sha": "abc"}}]),
        "repos/o/r/commits/abc/check-runs?per_page=100":
            ("ok", {"check_runs": [{"name": name, "conclusion": "success"} for name in seen]}),
        "repos/o/r/pulls?state=open&base=main&per_page=50":
            ("ok", [{"number": number} for number in open_pulls]),
        f"repos/{PACKAGE.constants.SOCLE_REPOSITORY}/contents/WITHDRAWN":
            ("ok", {"encoding": "base64", "content": ""}),
    }

    def answer(path):
        # Protection/rules callbacks own the same state the writer updates.
        if read and path not in ("repos/o/r", f"repos/{PACKAGE.constants.SOCLE_REPOSITORY}/contents/WITHDRAWN"):
            return read(path)
        if path not in answers:
            raise AssertionError(f"undeclared GitHub read: {path}")
        # The state as it was given: a 404 carries what GitHub said with it.
        state, body = answers[path]
        return state, json.loads(json.dumps(body))
    return FakeHost(read=answer, write=write)


ALL_LEGS = ["check / check (linux)", "check / check (linux-arm64)", "check / check (macos)"]


# A key that signs nothing here: it gives the fixtures' allowed signers a
# well-formed line, so that what a test measures is a fleet that does not
# name its key, and never an empty file refusing everything.
SAMPLE_KEY = ("ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIDZ9v1lQ4/1v1kJqOZfKbhRBQ3kkL0Kk"
              "ZQ6lPsVjJq3B")


def formula_template(klass: str, name: str) -> str:
    """A Homebrew template of the shape brew style accepts, for the fixtures.

    The sigils and the class comment are not decoration: a formula rendered
    outside a tap's Formula/ directory -- which is where the tap job writes
    it, and where preflight renders it -- is linted as plain Ruby with
    Homebrew's configuration, and their absence is four offenses.
    """
    return (f"# typed: strict\n# frozen_string_literal: true\n\n"
            f"# Fixture formula of the socle's own tests.\n"
            f"class {klass} < Formula\n"
            f'  desc "Fixture product of the socle\'s own tests"\n'
            f'  homepage "https://example.invalid/{name}"\n'
            f'  url "@URL@"\n'
            f'  sha256 "@SHA256@"\n'
            f'  license "MPL-2.0"\n\n'
            f"  def install\n"
            f'    bin.install "{name}"\n'
            f"  end\n"
            f"end\n")


def track_raw_name(directory: pathlib.Path, name: bytes, content: bytes) -> bool:
    """Track CONTENT under NAME, bytes that are not UTF-8; whether the working tree holds the file.

    A Linux file system holds any name, and the file is written and added.
    APFS refuses to create it: the blob is then written and named in the
    index alone, which is what a clone of such a repository is on that
    machine -- the file tracked, and absent.
    """
    git, path = [b"git", b"-C", os.fsencode(directory)], os.fsencode(directory) + b"/" + name
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as held:
            held.write(content)
    except OSError:
        blob = subprocess.run([*git, b"hash-object", b"-w", b"--stdin"], input=content, check=True,
                              capture_output=True).stdout.strip()
        subprocess.run([*git, b"update-index", b"--add", b"--cacheinfo", b"100644," + blob + b"," + name], check=True)
        return False
    subprocess.run([*git, b"add", b"--", name], check=True)
    return True


class Product:
    """A product fixture with one pinned dependency served from a bare repository."""

    def __init__(self) -> None:
        self.work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-test."))
        # The host's git configuration must not make the preflight pass or fail.
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
                    "GIT_CONFIG_NOSYSTEM": "1", "MAELYS_CLI_FORMAT": ""}
        self.env.pop("MAELYS_CLI_FORMAT")
        # A fixture writes in its own cache, never in the one of whoever runs
        # the suite: migrate keeps its two clones there without --push, and
        # every run of the self-test left a migrate-maelys-fixture/ behind in
        # ~/.cache/maelys-release. A command started in this process reads
        # os.environ and not this copy, so both are set, as the signers are.
        self.cache = self.work / "cache"
        self.env["XDG_CACHE_HOME"] = str(self.cache)
        # A brew that answers instantly. `preflight` renders every formula
        # and asks brew to read it, and the real brew boots Ruby and RuboCop:
        # two formulas turned one test class into four minutes. What brew
        # says of a formula is measured in test_formula_checks, against a
        # host that answers for it, and once for real on this repository's
        # own template; the hundred other tests only need the command to
        # exist, as it does on the runner.
        shim = self.work / "bin"
        shim.mkdir()
        (shim / "brew").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (shim / "brew").chmod(0o755)
        self.env["PATH"] = f"{shim}:{self.env.get('PATH', '')}"
        self.previous_cache = os.environ.get("XDG_CACHE_HOME")
        os.environ["XDG_CACHE_HOME"] = str(self.cache)
        source = self.work / "src" / "maelys-system"
        source.mkdir(parents=True)
        self.git(source, "init", "-q")
        (source / "file").write_text("one\n")
        self.git(source, "add", "file")
        self.git(source, "commit", "-q", "-m", "one")
        self.git(source, "tag", PINNED_TAG)
        (source / "file").write_text("two\n")
        self.git(source, "commit", "-q", "-am", "two")
        self.tagged = self.git(source, "rev-list", "-n", "1", PINNED_TAG)
        self.pinned = self.git(source, "rev-parse", "HEAD")
        remotes = self.work / "remotes"
        remotes.mkdir()
        self.git(self.work, "clone", "-q", "--bare", str(source), str(remotes / "maelys-system.git"))
        self.git(remotes / "maelys-system.git", "config", "uploadpack.allowFilter", "true")
        self.env["MAELYS_GIT_BASE"] = f"file://{remotes}"
        self.dir = self.work / "maelys-fixture"
        (self.dir / "scripts").mkdir(parents=True)
        (self.dir / "packaging" / "homebrew").mkdir(parents=True)
        (self.dir / "dependencies").mkdir()
        self.write("VERSION", "1.2.3\n")
        self.write("CHANGELOG.md", "# Changelog\n\n## Unreleased\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.write("scripts/package-release.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.write("dependencies/maelys-system.pin", f"{PINNED_TAG}-1-g{self.pinned[:7]}\n{self.pinned}\n")
        self.write("dependencies/packages", "# build inputs\n[linux]\npkg-config\nlibjansson-dev\n\n[macos]\njansson\n")
        self.write("maelys-release.conf", APART.lstrip("\n"))
        # A conformant product with pins says where its build reads them.
        # Templates a tap would accept: `preflight` renders them and reads
        # them with brew since the version that found a product publishing
        # with no formula at all, so a fixture carrying `class X < Formula;
        # end` would make every preflight test fail on this machine and
        # pass on a runner with no brew -- which is the worst of both.
        self.write("packaging/homebrew/maelys-fixture.rb.in", formula_template("MaelysFixture", "maelys-fixture"))
        self.write("packaging/homebrew/libmaelys-fixture.rb.in",
                   formula_template("LibmaelysFixture", "libmaelys-fixture"))
        self.write("AGENTS.md", "# Agent instructions\n\nKeep me.\n")
        # A fixture signs with a key generated for it, which the fleet's own
        # allowed signers will never name. The socle reads this one instead,
        # and only inside a live self-test: the guard in front of it is the
        # one the fake gh stands behind.
        self.signers = self.work / "allowed-signers"
        # A file that names somebody: an empty one is its own refusal, and
        # what most tests need is a fleet that simply does not name *their*
        # key. The ones that sign call name_signing_key.
        self.signers.write_text(f'nobody@example.invalid namespaces="git" {SAMPLE_KEY}\n', encoding="utf-8")
        self.previous_signers = os.environ.get("_MAELYS_RELEASE_TEST_SIGNERS")
        os.environ["_MAELYS_RELEASE_TEST_SIGNERS"] = str(self.signers)
        self.env["_MAELYS_RELEASE_TEST_SIGNERS"] = str(self.signers)

    def name_signing_key(self, key: pathlib.Path) -> None:
        """Let the fixture's own key sign, as the fleet's file names the operator's."""
        public = key.parent / (key.name + ".pub")
        if not public.is_file():
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        self.signers.write_text('fixture@example.invalid namespaces="git" '
                                + public.read_text(encoding="utf-8").strip() + "\n", encoding="utf-8")

    def close(self) -> None:
        if self.previous_signers is None:
            os.environ.pop("_MAELYS_RELEASE_TEST_SIGNERS", None)
        else:
            os.environ["_MAELYS_RELEASE_TEST_SIGNERS"] = self.previous_signers
        if self.previous_cache is None:
            os.environ.pop("XDG_CACHE_HOME", None)
        else:
            os.environ["XDG_CACHE_HOME"] = self.previous_cache
        shutil.rmtree(self.work, ignore_errors=True)

    def git(self, cwd: pathlib.Path, *arguments: str) -> str:
        completed = subprocess.run(
            ["git", "-C", str(cwd.resolve()), "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "init.defaultBranch=main",
             *arguments], cwd=cwd, env=self.env, check=True, text=True, stdout=subprocess.PIPE)
        return completed.stdout.strip()

    def write(self, relative: str, content: str, executable: bool = False) -> None:
        path = self.dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        if executable:
            path.chmod(0o755)

    def read(self, relative: str) -> str:
        return (self.dir / relative).read_text(encoding="utf-8")

    SOCLE = ("--socle-sha", "f" * 40, "--socle-tag", "v9.9.9")

    def cli(self, *arguments: str) -> subprocess.CompletedProcess:
        # The checkout under test may carry uncommitted changes, which adopt
        # refuses; the tests name the socle commit explicitly instead.
        if arguments and arguments[0] in ("adopt", "check", "preflight", "rehearse") and "--socle-sha" not in arguments:
            arguments = (*arguments, *self.SOCLE)
        # A repository with no release.yml declares its mechanism once, as an
        # operator does at a first adoption; afterwards the file says it.
        if arguments and arguments[0] in ("adopt", "check") \
                and "--mechanism" not in arguments \
                and not (self.dir / ".github" / "workflows" / "release.yml").is_file():
            arguments = (*arguments, "--mechanism", "maelys-release")
        return subprocess.run([str(CLI), *arguments], cwd=self.work, env=self.env, check=False, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def run(self, *arguments: str, expect: int = 0) -> subprocess.CompletedProcess:
        completed = self.cli(*arguments)
        if completed.returncode != expect:
            raise AssertionError(f"{arguments}: exit {completed.returncode}, expected {expect}\n"
                                 f"stdout: {completed.stdout}\nstderr: {completed.stderr}")
        return completed

    def json(self, *arguments: str, expect: int = 0) -> dict:
        completed = self.run(*arguments, "--format", "json", "--compact", expect=expect)
        stream = completed.stdout if expect != 1 else completed.stderr
        other = completed.stderr if expect != 1 else completed.stdout
        assert other == "", f"the other stream is not empty: {other!r}"
        body = json.loads(stream)
        assert body["contract"] == "agent-cli/v2" and body["schemaVersion"] == 2, body
        assert body["exitCode"] == expect and body["ok"] == (expect != 1), body
        return body


class ContractTest(unittest.TestCase):
    """The agent-cli/v2 surface: catalog, envelopes, errors, completion."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.product = Product()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.product.close()

    def test_version_and_describe(self) -> None:
        version = self.product.json("version")["data"]
        self.assertEqual(version["program"], "maelys-release")
        self.assertEqual(version["version"], (ROOT / "VERSION").read_text().strip())
        catalog = self.product.json("describe")["data"]
        self.assertEqual(catalog["kind"], "catalog")
        identifiers = [command["id"] for command in catalog["commands"]]
        for expected in ("help", "version", "describe", "completion", "adopt", "check", "preflight",
                         "rehearse", "render", "tap", "self-test"):
            self.assertIn(expected, identifiers)
        for command in catalog["commands"]:
            self.assertEqual(command["usage"], command["input"]["synopsis"])
            self.assertIn("outputSchema", command)
            self.assertEqual(command["exitCodes"]["2"], "valid report with violations")
        summary = self.product.json("describe", "--summary")["data"]
        self.assertEqual(summary["kind"], "summary")
        self.assertNotIn("outputSchema", summary["commands"][0])
        one = self.product.json("describe", "adopt")["data"]
        self.assertEqual(one["kind"], "command")
        self.assertEqual(one["commands"][0]["effect"], {"plan": "preview", "apply": "apply"})
        self.assertNotIn("globalOptions", one)

    def test_help(self) -> None:
        text = self.product.run("help").stdout
        # The framework owns the page's layout, and changed it in 0.6.0 and
        # 0.9.0: the overview names each command with its summary, the
        # command's own page shows a usage where the optional options are
        # [options], and describe keeps the whole usage. What this repository
        # holds is what it declared -- the command is listed, its usage
        # carries these words in this order, and a hidden option stays out of
        # the help and of the usage.
        self.assertRegex(text, r"(?m)^  adopt\s+Write the conventions of the socle into a product")
        usage = " ".join(self.product.run("help", "adopt").stdout.split())
        self.assertIn("adopt DIR [options]", usage)
        self.assertIn("adopt DIR [--product NAME] [--mechanism MECHANISM] [--allow-untagged] [--allow-lock] [--apply]",
                      self.product.json("describe", "adopt")["data"]["commands"][0]["usage"])
        self.assertNotIn("--socle-sha", text)                       # hidden: parsed, described, never shown
        self.assertNotIn("--socle-sha", usage)
        self.assertNotIn("--socle-sha", self.product.json("describe", "adopt")["data"]["commands"][0]["usage"])
        self.assertEqual(self.product.run("--help").stdout, text)
        self.assertIn("OPTIONS", self.product.run("help", "adopt").stdout)
        self.assertEqual(self.product.run("adopt", "--help").stdout, self.product.run("help", "adopt").stdout)
        body = self.product.json("help", "check")
        self.assertEqual(body["data"]["commands"], ["check"])

    def test_failures(self) -> None:
        unknown = self.product.run("frobnicate", expect=1)
        self.assertEqual(unknown.stdout, "")
        self.assertIn("maelys-release: [INVALID_COMMAND]", unknown.stderr)
        self.assertIn("Hint:", unknown.stderr)
        error = self.product.json("adopt", str(self.product.dir), "--bogus", expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("--bogus", error["message"])
        error = self.product.json("adopt", str(self.product.dir), "--dry-run", expect=1)["error"]
        self.assertIn("plans by default", error["message"])
        error = self.product.json("adopt", expect=1)["error"]
        self.assertIn("Operands do not match", error["message"])
        error = self.product.json("rehearse", str(self.product.dir), "macos-arm64", expect=1)["error"]
        self.assertIn("linux-x86_64, linux-arm64", error["message"])
        error = self.product.json("adopt", str(self.product.dir), "--apply", "--apply", expect=1)["error"]
        self.assertIn("twice", error["message"])
        self.assertEqual(self.product.run("version", "--format", "jsonl", expect=1).stdout, "")
        env_json = subprocess.run([str(CLI), "version"], env={**self.product.env, "MAELYS_CLI_FORMAT": "json"},
                                  check=True, text=True, stdout=subprocess.PIPE)
        self.assertEqual(json.loads(env_json.stdout)["command"], "version")

    def test_completion(self) -> None:
        self.assertEqual(self.product.run("__complete", "--", "ad").stdout, "adopt\n")
        self.assertIn("--apply", self.product.run("__complete", "--", "adopt", "x", "--").stdout.split())
        # The candidates, not their order: the contract fixes none and its
        # kit compares sets. The framework sorted them until 0.5.34 and
        # prints them as declared since; this test had frozen the first.
        self.assertEqual(sorted(self.product.run("__complete", "--", "rehearse", "x", "li").stdout.split()),
                         ["linux-arm64", "linux-x86_64"])
        completed = self.product.run("__complete", "--format", "json", "--compact", "--", "de")
        self.assertEqual(sorted(record["word"] for record in json.loads(completed.stdout)["data"]["records"]),
                         ["declarations", "dependencies", "describe"])
        jsonl = self.product.run("__complete", "--format", "jsonl", "--", "ver").stdout
        self.assertEqual(json.loads(jsonl), {"word": "version"})
        for shell in ("bash", "zsh", "fish"):
            self.assertIn("__complete", self.product.run("completion", shell).stdout)
        self.assertEqual(self.product.run("completion", "tcsh", expect=1).stdout, "")


class AdoptTest(unittest.TestCase):
    """adopt, check and the generated files on the fixture."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)

    def tearDown(self) -> None:
        self.product.close()

    def test_the_shared_context_observes_a_replaced_host_before_adoption_writes(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        before = {str(path.relative_to(self.product.dir)): path.read_bytes()
                  for path in self.product.dir.rglob("*") if path.is_file()}
        fake = protection_host(("ok", {"required_status_checks": {"contexts": ["check / check (gone)"]}}))
        def local_read(command, cwd=None, env=None):
            if command == ["git", "remote", "get-url", "origin"]:
                return subprocess.CompletedProcess(command, 0, "https://github.com/o/r.git\n", "")
            self.assertEqual(cwd, self.product.dir.resolve())
            # With the identity git would use here and the commits that have
            # not left, which the declarations read since the address note.
            self.assertIn(command[:2], (["git", "grep"], ["git", "rev-parse"], ["git", "config"],
                                        ["git", "symbolic-ref"], ["git", "log"], ["git", "for-each-ref"]))
            return PACKAGE.host.Host.run(fake, command, cwd=cwd, env=self.product.env)
        fake.runner = local_read
        invocation, _ = MODULE.APP.parse(["adopt", self.dir, *Product.SOCLE, "--apply"])
        # MODULE and its context already exist when the host is replaced.
        # The real declaration reader and lock guard must still reach it.
        with using_host(fake), self.assertRaises(maelys_cli.Failure) as refused:
            PACKAGE.adoption.handle_adopt(invocation, MODULE.CONTEXT)
        self.assertEqual(refused.exception.code, "PRECONDITION_FAILED")
        self.assertIn("check / check (gone)", refused.exception.message)
        self.assertIn("--without-legs --apply", refused.exception.hint)
        self.assertIn("then", refused.exception.hint)
        self.assertIn("repos/o/r/branches/main/protection", fake.reads)
        self.assertEqual(fake.writes, [])
        after = {str(path.relative_to(self.product.dir)): path.read_bytes()
                 for path in self.product.dir.rglob("*") if path.is_file()}
        self.assertEqual(after, before)

    def test_contract_refusals(self) -> None:
        product = self.product
        cases = [
            ("VERSION", None, "VERSION file"),
            ("CHANGELOG.md", "# Changelog\n\n## Unreleased\n", "dated entry"),
            ("scripts/checkout-system.sh", "#!/bin/sh\nexit 0\n", "delete these"),
            ("dependencies/maelys-system.pin", "v0.0.1\nnot-a-commit\n", "line 2 must be the pinned commit"),
            ("dependencies/packages", "pkg-config\n[linux]\n", "outside a [linux] or [macos] section"),
            ("dependencies/packages", "[windows]\nfoo\n", "unknown section"),
            ("dependencies/packages", "[linux]\nfoo bar\n", "one package per line"),
            ("adapter/MAELYS_SYSTEM_PIN", "v0\n" + "a" * 40 + "\n", "adapter/ is the pre-0.14 layout"),
            ("dependencies/Bad_Name.pin", "v0\n" + "a" * 40 + "\n", "named after the repository"),
        ]
        for relative, content, expected in cases:
            with self.subTest(relative=relative, expected=expected):
                path = product.dir / relative
                backup = path.read_text() if path.is_file() else None
                if content is None:
                    path.unlink()
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(content)
                error = product.json("adopt", self.dir, expect=1)["error"]
                self.assertEqual(error["code"], "PRECONDITION_FAILED")
                self.assertIn(expected, error["message"])
                check = product.json("check", self.dir, expect=2)["data"]
                self.assertFalse(check["valid"])
                self.assertTrue(any(expected in violation for violation in check["violations"]))
                if backup is None:
                    path.unlink()
                    if path.parent.name == "adapter":
                        path.parent.rmdir()
                else:
                    path.write_text(backup)

    def test_plan_apply_and_generated_files(self) -> None:
        product = self.product
        planned = product.json("adopt", self.dir)["data"]
        self.assertEqual(planned["mode"], "plan")
        self.assertTrue(planned["changed"])
        actions = {entry["path"]: entry["action"] for entry in planned["files"]}
        self.assertEqual(actions["AGENTS.md"], "update")            # the fixture's own file gains the block
        self.assertEqual({action for path, action in actions.items() if path != "AGENTS.md"}, {"create"})
        self.assertFalse((product.dir / ".github" / "workflows" / "release.yml").exists())
        self.assertEqual(product.json("check", self.dir, expect=2)["data"]["valid"], False)
        text = product.run("adopt", self.dir).stdout
        self.assertIn("create   .github/workflows/release.yml", text)
        self.assertIn("adopt: plan only", text)
        applied = product.json("adopt", self.dir, "--apply")["data"]
        self.assertEqual(applied["mode"], "apply")
        workflow = product.read(".github/workflows/release.yml")
        for expected in (
            "product: maelys-fixture",
            "\n  id-token: write",
            "  workflow_dispatch:",
            "      tag: ${{ inputs.tag || github.ref_name }}",
            '        sh scripts/checkout-dependencies.sh "$RUNNER_TEMP/dependencies" >>"$GITHUB_ENV"\n',
            "      linux_packages: build-essential dpkg-dev file rpm pkg-config libjansson-dev\n",
            "      macos_packages: jansson\n",
            "  tap-maelys-fixture:",
            "  tap-libmaelys-fixture:",
            "      product: libmaelys-fixture",
        ):
            self.assertIn(expected, workflow)
        self.assertNotIn("if: github.event_name == 'push'", workflow)
        self.assertGreaterEqual(workflow.count("      id-token: write"), 2)
        agents = product.read("AGENTS.md")
        for name in ("AGENTS.md", "CLAUDE.md", ".claude/skills/maelys-release/SKILL.md"):
            text = product.read(name)
            self.assertIn("SPDX-License-Identifier: CC-BY-4.0", text)
            self.assertIn("Copyright 2026 David Bromberg", text)
            self.assertIn("https://creativecommons.org/licenses/by/4.0/", text)
            self.assertIn("Source: https://github.com/maelys-dev/maelys-release/", text)
            self.assertNotIn("CC0", text)
        self.assertIn("Keep me.", agents)
        self.assertEqual(agents.count("maelys-release:begin"), 1)
        self.assertIn("packaging/homebrew/libmaelys-fixture.rb.in, packaging/homebrew/maelys-fixture.rb.in", agents)
        self.assertNotIn("@FORMULAS@", agents)
        skill = product.read(".claude/skills/maelys-release/SKILL.md")
        self.assertIn("packaging/homebrew/libmaelys-fixture.rb.in", skill)
        self.assertNotIn("@PRODUCT@", skill)
        self.assertTrue((product.dir / "CLAUDE.md").is_file())
        self.assertTrue((product.dir / "RELEASING.md").is_file())
        self.assertTrue(os.access(product.dir / "scripts" / "checkout-dependency.sh", os.X_OK))
        ci = product.read(".github/workflows/ci.yml")
        self.assertIn("check-product.yml@", ci)
        self.assertIn("      product: maelys-fixture\n", ci)
        self.assertNotIn("dependency_checkout", ci)          # the job reads dependencies/ itself
        # idempotence, then the product's own edits of the created-once files
        self.assertTrue(product.json("check", self.dir)["data"]["valid"])
        self.assertFalse(product.json("adopt", self.dir)["data"]["changed"])
        with (product.dir / ".github" / "workflows" / "ci.yml").open("a") as ci_file:
            ci_file.write("  mine:\n    runs-on: ubuntu-26.04\n")
        product.run("adopt", self.dir, "--apply")
        self.assertIn("  mine:", product.read(".github/workflows/ci.yml"))
        self.assertEqual(product.read("AGENTS.md").count("maelys-release:begin"), 1)
        # the socle line of a product-owned ci.yml is managed; its absence is a warning
        ci_path = product.dir / ".github" / "workflows" / "ci.yml"
        stale = re.sub(r"check-product\.yml@[0-9a-f]{40} # \S+", "check-product.yml@" + "0" * 40 + " # v0.0.0", ci_path.read_text())
        ci_path.write_text(stale)
        drift = product.json("check", self.dir, expect=2)["data"]
        self.assertIn(".github/workflows/ci.yml: update", drift["violations"])
        product.run("adopt", self.dir, "--apply")
        self.assertNotIn("0" * 40, ci_path.read_text())
        self.assertIn("  mine:", ci_path.read_text())
        ci_path.write_text("name: ci\non: [push]\njobs:\n  mine:\n    runs-on: ubuntu-26.04\n")
        data = product.json("check", self.dir, expect=2)["data"]
        self.assertTrue(any("does not call the socle's check-product.yml" in violation for violation in data["violations"]))
        self.assertEqual(product.json("adopt", self.dir)["data"]["mode"], "plan")   # a warning does not block adopt
        self.assertIn("WARN", product.run("adopt", self.dir).stdout)
        declarations = product.json("declarations", self.dir)["data"]
        self.assertEqual(declarations["dependencies"], ["maelys-system"])
        self.assertEqual(declarations["linuxPackages"], "pkg-config libjansson-dev")
        rendered = product.run("declarations", self.dir).stdout.splitlines()
        self.assertIn("dependencies  maelys-system", rendered)

    def test_drift(self) -> None:
        product = self.product
        product.run("adopt", self.dir, "--apply")
        with (product.dir / ".github" / "workflows" / "release.yml").open("a") as workflow_file:
            workflow_file.write("\n# edited\n")
        drift = product.json("check", self.dir, expect=2)["data"]
        self.assertIn(".github/workflows/release.yml: update", drift["violations"])
        self.assertIn("-# edited", product.run("adopt", self.dir).stdout)
        product.run("adopt", self.dir, "--apply")
        checkout = product.dir / "scripts" / "checkout-dependency.sh"
        checkout.chmod(0o644)
        self.assertIn("not executable", product.run("check", self.dir, expect=2).stdout)
        product.run("adopt", self.dir, "--apply")
        self.assertTrue(os.access(checkout, os.X_OK))
        # a product pinned at another socle is reported, not silently regenerated
        workflow = product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(workflow.read_text().replace("release.yml@", "release.yml@0000000000000000000000000000000000000000 # v0.0.0\n#", 1))
        drift = product.json("check", self.dir, expect=2)["data"]
        self.assertTrue(any("pins maelys-release v0.0.0" in violation for violation in drift["violations"]))

    def test_product_name_comes_from_release_yml(self) -> None:
        product = self.product
        product.run("adopt", self.dir, "--apply")
        elsewhere = product.work / "worktree-7f3a"
        shutil.copytree(product.dir, elsewhere)
        data = product.json("check", str(elsewhere))["data"]
        self.assertEqual(data["product"], "maelys-fixture")            # not "worktree-7f3a"
        self.assertTrue(data["valid"])
        self.assertEqual(product.json("declarations", str(elsewhere))["data"]["product"], "maelys-fixture")
        (elsewhere / ".github" / "workflows" / "release.yml").unlink()
        self.assertEqual(product.json("adopt", str(elsewhere))["data"]["product"], "worktree-7f3a")

    def test_without_pins_or_formulas(self) -> None:
        product = self.product
        for path in (product.dir / "packaging" / "homebrew").glob("*.rb.in"):
            path.unlink()
        (product.dir / "dependencies" / "maelys-system.pin").unlink()
        product.run("adopt", self.dir, "--apply")
        workflow = product.read(".github/workflows/release.yml")
        self.assertNotIn("tap.yml@", workflow)
        self.assertNotIn("dependency_checkout", workflow)
        self.assertFalse((product.dir / "scripts" / "checkout-dependency.sh").exists())
        self.assertIn("packaging/homebrew/<name>.rb.in", product.read("AGENTS.md"))

    def test_dirty_socle_checkout_is_refused(self) -> None:
        product = self.product
        copy = product.work / "socle-copy"
        product.git(product.work, "clone", "-q", str(ROOT), str(copy))
        # the copy runs the program under test, committed there so it is clean
        shutil.copy2(ROOT / "VERSION", copy / "VERSION")
        for directory in ("bin", "share", "dependencies"):
            shutil.rmtree(copy / directory, ignore_errors=True)
            shutil.copytree(ROOT / directory, copy / directory, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        product.git(copy, "add", "-A")
        product.git(copy, "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "under test")
        with (copy / "share" / "agents" / "instructions-block.md").open("a") as block:
            block.write("\nedited\n")
        dirty = subprocess.run([str(copy / "bin" / "maelys-release"), "adopt", self.dir, "--allow-untagged", "--format", "json"],
                               env=product.env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(dirty.returncode, 1)
        error = json.loads(dirty.stderr)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("uncommitted changes", error["message"])
        product.git(copy, "checkout", "-q", "--", "share")
        # clean but without a tag: refused unless the caller says it is a trial.
        # The pin is what a tag guarantees, so the refusal is the release
        # mechanism's; conventions alone install from any commit.
        untagged = subprocess.run([str(copy / "bin" / "maelys-release"), "adopt", self.dir,
                                   "--mechanism", "maelys-release", "--format", "json"],
                                  env=product.env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(untagged.returncode, 1)
        self.assertIn("not a release", json.loads(untagged.stderr)["error"]["message"])
        conventions = subprocess.run([str(copy / "bin" / "maelys-release"), "adopt", self.dir, "--format", "json"],
                                     env=product.env, check=False, text=True,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(conventions.returncode, 0, conventions.stderr)
        self.assertEqual(json.loads(conventions.stdout)["data"]["mechanism"], "custom")
        clean = subprocess.run([str(copy / "bin" / "maelys-release"), "adopt", self.dir, "--mechanism", "maelys-release",
                                "--allow-untagged", "--format", "json"],
                               env=product.env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(clean.returncode, 0, clean.stderr)
        self.assertEqual(json.loads(clean.stdout)["data"]["socle"]["sha"], product.git(copy, "rev-parse", "HEAD"))
        # a socle that knows no tag (a depth-1 fetch in CI) takes the label the product pins
        subprocess.run([str(copy / "bin" / "maelys-release"), "adopt", self.dir, "--apply", "--allow-untagged",
                        "--mechanism", "maelys-release"], env=product.env, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for name in (".github/workflows/release.yml", ".github/workflows/ci.yml", "AGENTS.md", "CLAUDE.md",
                     ".claude/skills/maelys-release/SKILL.md", "scripts/checkout-dependency.sh"):
            path = product.dir / name
            path.write_text(path.read_text().replace("untagged", "v7.7.7"))
        labelled = subprocess.run([str(copy / "bin" / "maelys-release"), "check", self.dir, "--format", "json"],
                                  env=product.env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(labelled.returncode, 0, labelled.stdout + labelled.stderr)
        self.assertEqual(json.loads(labelled.stdout)["data"]["socle"]["tag"], "v7.7.7")
        # another socle re-executes check from a cached checkout of the pinned one
        bare = product.work / "remotes" / "maelys-release.git"
        product.git(product.work, "clone", "-q", "--bare", str(copy), str(bare))
        env = {**product.env, "XDG_CACHE_HOME": str(product.work / "cache"), "MAELYS_RELEASE_NO_RELOCATE": ""}
        env.pop("MAELYS_RELEASE_NO_RELOCATE")
        relocated = subprocess.run([str(CLI), "check", self.dir, "--format", "json"], env=env, check=False, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(relocated.returncode, 0, relocated.stdout + relocated.stderr)
        self.assertEqual(relocated.stderr, "")                     # an envelope owns stdout, nothing on stderr
        pinned_sha = product.git(copy, "rev-parse", "HEAD")
        self.assertEqual(json.loads(relocated.stdout)["data"]["socle"]["sha"], pinned_sha)
        self.assertTrue((product.work / "cache" / "maelys-release" / pinned_sha / "bin" / "maelys-release").is_file())
        for path in (ROOT / "bin" / "maelys_socle").rglob("*.py"):
            relative = path.relative_to(ROOT / "bin" / "maelys_socle")
            self.assertEqual((product.work / "cache" / "maelys-release" / pinned_sha / "bin" / "maelys_socle" / relative).read_bytes(),
                             path.read_bytes())
        text = subprocess.run([str(CLI), "check", self.dir], env=env, check=False, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(text.returncode, 0, text.stdout + text.stderr)
        self.assertIn("running the pinned socle", text.stderr)
        kept = subprocess.run([str(CLI), "check", self.dir, "--format", "json"], env={**env, "MAELYS_RELEASE_NO_RELOCATE": "1"},
                              check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # without relocation this checkout answers for itself: refused when it
        # is dirty (a developer's tree), a pin mismatch when it is clean (CI)
        if kept.returncode == 1:
            self.assertIn("uncommitted changes", json.loads(kept.stderr)["error"]["message"])
        else:
            self.assertEqual(kept.returncode, 2, kept.stdout + kept.stderr)
            self.assertTrue(any("pins maelys-release" in item for item in json.loads(kept.stdout)["data"]["violations"]))
        # a product pinned before the command existed gets the upgrade path, not a missing file
        product.git(copy, "rm", "-q", "bin/maelys-release")
        product.git(copy, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "before the command")
        old = product.git(copy, "rev-parse", "HEAD")
        product.git(copy, "push", "-q", str(bare), "HEAD:refs/heads/main")
        workflow = product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(re.sub(r"release\.yml@[0-9a-f]{40} # \S+", f"release.yml@{old} # v0.2.8", workflow.read_text()))
        ancient = subprocess.run([str(CLI), "check", self.dir, "--format", "json"], env=env, check=False, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(ancient.returncode, 1, ancient.stdout + ancient.stderr)
        error = json.loads(ancient.stderr)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("predates the maelys-release command", error["message"])
        self.assertIn("adopt", error["hint"])
        # preflight names the cause when the check part fails
        cause = subprocess.run([str(CLI), "preflight", self.dir, "--socle-sha", "f" * 40, "--socle-tag", "v9.9.9"],
                               env=env, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(cause.returncode, 2)
        self.assertIn("drift    maelys-fixture pins maelys-release", cause.stdout)
        self.assertIn("preflight: maelys-fixture is not ready to tag", cause.stdout)

    def test_checkout_dependency(self) -> None:
        product = self.product
        product.run("adopt", self.dir, "--apply")
        script = product.dir / "scripts" / "checkout-dependency.sh"
        destination = product.work / "maelys-system"
        subprocess.run([str(script), "maelys-system", str(destination)], env=product.env, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(product.git(destination, "rev-parse", "HEAD"), product.pinned)
        again = subprocess.run([str(script), "maelys-system", str(destination)], env=product.env, check=False,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(again.returncode, 1)
        unknown = subprocess.run([str(script), "maelys-json", str(product.work / "maelys-json")], env=product.env,
                                 check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(unknown.returncode, 66)
        self.assertEqual(subprocess.run([str(script), "Bad Name"], check=False, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE).returncode, 64)


PERMISSION_LEVELS = {"none": 0, "read": 1, "write": 2}


def workflow_permissions(text: str) -> dict[str, dict[str, str]]:
    """job -> {scope: level}, the job's own block or the workflow's default."""
    default: dict[str, str] = {}
    head = text.split("\njobs:\n", 1)[0]
    if "\npermissions:\n" in head:
        for line in head.split("\npermissions:\n", 1)[1].splitlines():
            entry = re.fullmatch(r"  ([a-z-]+): ([a-z]+)", line)
            if not entry:
                break
            default[entry.group(1)] = entry.group(2)
    jobs: dict[str, dict[str, str]] = {}
    name, inside = "", False
    for line in text.split("\njobs:\n", 1)[-1].splitlines():
        job = re.fullmatch(r"  ([A-Za-z0-9_-]+):", line)
        if job:
            name, inside = job.group(1), False
            jobs[name] = dict(default)
            continue
        if line == "    permissions:":
            jobs[name], inside = {}, True
            continue
        entry = re.fullmatch(r"      ([a-z-]+): ([a-z]+)", line)
        if inside and entry:
            jobs[name][entry.group(1)] = entry.group(2)
            continue
        if inside and re.fullmatch(r"\s*#.*", line):
            continue                              # a comment does not end the block
        inside = False
    return jobs


def workflow_calls(text: str) -> dict[str, str]:
    """job -> the socle workflow file it calls, for a generated caller."""
    calls: dict[str, str] = {}
    name = ""
    for line in text.split("\njobs:\n", 1)[-1].splitlines():
        job = re.fullmatch(r"  ([A-Za-z0-9_-]+):", line)
        if job:
            name = job.group(1)
            continue
        called = re.match(r"    uses: \S+/\.github/workflows/([a-z-]+\.yml)@", line)
        if called:
            calls[name] = called.group(1)
    return calls


class ProductNeedsTest(unittest.TestCase):
    """What a product asked the socle for: a third-party pin, a verification
    at the tag, a stronger commit check, a fuzz job."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)

    def tearDown(self) -> None:
        self.product.close()

    def test_a_dependency_outside_maelys_dev_declares_where_it_lives(self) -> None:
        self.product.write("dependencies/mbedtls.pin",
                           "v3.6.7\n" + "b" * 40 + "\nrepository https://github.com/Mbed-TLS/mbedtls.git\n")
        data = self.product.json("declarations", self.dir)["data"]
        self.assertTrue(data["valid"], data["checks"])
        self.assertIn("mbedtls", data["dependencies"])
        self.assertTrue(any("cloned from https://github.com/Mbed-TLS/mbedtls.git" in check["message"]
                            for check in data["checks"]), data["checks"])

    def test_a_repository_line_that_is_not_an_https_url_is_refused(self) -> None:
        self.product.write("dependencies/mbedtls.pin",
                           "v3.6.7\n" + "b" * 40 + "\nrepository git@github.com:Mbed-TLS/mbedtls.git\n")
        data = self.product.json("declarations", self.dir, expect=2)["data"]
        self.assertFalse(data["valid"])
        self.assertTrue(any("must be an https URL" in check["message"] for check in data["checks"]))

    def test_the_managed_script_clones_the_declared_repository(self) -> None:
        self.product.write("dependencies/mbedtls.pin",
                           "v3.6.7\n" + "b" * 40 + "\nrepository https://example.invalid/mbedtls.git\n")
        self.product.run("adopt", self.dir, "--apply")
        script = self.product.dir / "scripts" / "checkout-dependency.sh"
        traced = subprocess.run(["sh", "-x", str(script), "mbedtls", str(self.product.work / "gone")],
                                cwd=self.product.dir, env=self.product.env, check=False, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
        self.assertIn("git clone --quiet --filter=blob:none --no-checkout https://example.invalid/mbedtls.git", traced)
        # A Maelys dependency keeps the organisation's base.
        traced = subprocess.run(["sh", "-x", str(script), "maelys-system", str(self.product.work / "gone2")],
                                cwd=self.product.dir, env=self.product.env, check=False, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
        self.assertIn("/maelys-system.git", traced)
        self.assertNotIn("example.invalid", traced)

    def test_a_dependency_declares_the_submodules_its_build_needs(self) -> None:
        self.product.write("dependencies/mbedtls.pin",
                           "v3.6.7\n" + "b" * 40 + "\nrepository https://example.invalid/mbedtls.git\nsubmodules\n")
        data = self.product.json("declarations", self.dir)["data"]
        self.assertTrue(data["valid"], data["checks"])
        self.assertTrue(any("initialises its submodules, from the URLs its .gitmodules names" in check["message"]
                            for check in data["checks"]), data["checks"])
        self.product.write("dependencies/mbedtls.pin",
                           "v3.6.7\n" + "b" * 40 + "\nsubmodules recursive\n")
        self.assertTrue(any("initialises its submodules recursively" in check["message"]
                            for check in self.product.json("declarations", self.dir)["data"]["checks"]))

    def test_an_unknown_submodules_mode_is_refused(self) -> None:
        self.product.write("dependencies/mbedtls.pin", "v3.6.7\n" + "b" * 40 + "\nsubmodules shallow\n")
        data = self.product.json("declarations", self.dir, expect=2)["data"]
        self.assertFalse(data["valid"])
        self.assertTrue(any("takes nothing, or recursive" in check["message"] for check in data["checks"]))

    def test_the_managed_script_initialises_only_what_is_declared(self) -> None:
        # A superproject pins its submodule's commit, but its URL comes from
        # the .gitmodules of a repository this pin does not name: the socle
        # fetches it only when the product asked.
        inner = self.product.work / "src" / "inner"
        inner.mkdir(parents=True)
        (inner / "file").write_text("inner\n")
        self.product.git(inner, "init", "-q")
        self.product.git(inner, "add", "-A")
        self.product.git(inner, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "inner")
        outer = self.product.work / "src" / "outer"
        outer.mkdir(parents=True)
        self.product.git(outer, "init", "-q")
        self.product.git(outer, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(inner), "framework")
        self.product.git(outer, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "outer")
        commit = self.product.git(outer, "rev-parse", "HEAD")
        remotes = self.product.work / "remotes"
        self.product.git(self.product.work, "clone", "-q", "--bare", str(outer), str(remotes / "outer.git"))
        self.product.write("dependencies/outer.pin", f"v1.0.0\n{commit}\n")
        self.product.run("adopt", self.dir, "--apply")
        script = self.product.dir / "scripts" / "checkout-dependency.sh"
        environment = {**self.product.env, "GIT_ALLOW_PROTOCOL": "file"}

        def clone(destination: str) -> pathlib.Path:
            subprocess.run(["sh", str(script), "outer", str(self.product.work / destination)],
                           cwd=self.product.dir, env=environment, check=True, text=True, stdout=subprocess.PIPE)
            return self.product.work / destination

        # Declared nothing: the submodule stays an empty directory.
        self.assertEqual(list((clone("without") / "framework").iterdir()), [])
        self.product.write("dependencies/outer.pin", f"v1.0.0\n{commit}\nsubmodules\n")
        self.assertTrue((clone("with") / "framework" / "file").is_file())

    def test_a_verify_script_is_run_before_packaging_at_the_tag(self) -> None:
        """With bash, like the package_command beside it. `sh` is dash on
        Ubuntu and bash in POSIX mode on macOS, so a bashism would pass on the
        operator's machine and fail on the runner at the tag."""
        self.product.write("scripts/verify-release.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.product.run("adopt", self.dir, "--apply")
        workflow = self.product.read(".github/workflows/release.yml")
        self.assertIn("verify_command: bash scripts/verify-release.sh TARGET", workflow)

    def test_without_that_script_the_release_workflow_asks_for_no_verification(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        self.assertNotIn("verify_command:", self.product.read(".github/workflows/release.yml"))

    def test_a_product_declares_the_targets_it_builds(self) -> None:
        self.product.write("maelys-release.conf",
                           "[targets]\nlinux-x86_64\nlinux-arm64\nmacos-arm64\nwasm32 ubuntu-26.04\n" + APART)
        self.product.run("adopt", self.dir, "--apply")
        workflow = self.product.read(".github/workflows/release.yml")
        self.assertIn('targets: \'[{"target": "linux-x86_64"}, {"target": "linux-arm64"},'
                      ' {"target": "macos-arm64"}, {"target": "wasm32", "runner": "ubuntu-26.04"}]\'', workflow)
        # A target that names no label keeps the runner release.yml holds for
        # it, so changing a default runner still reaches this product.
        self.assertNotIn('"linux-x86_64", "runner"', workflow)

    def test_a_runner_is_a_label_or_a_label_set(self) -> None:
        self.product.write("maelys-release.conf", "[targets]\nmacos-arm64 self-hosted macOS ARM64\n" + APART)
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn('{"target": "macos-arm64", "runner": ["self-hosted", "macOS", "ARM64"]}',
                      self.product.read(".github/workflows/release.yml"))

    def test_a_product_adds_an_archive_kind_to_the_manifest(self) -> None:
        self.product.write("maelys-release.conf", "[manifest]\n*.wasm\nreceipt.json\n" + APART)
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn("manifest_patterns: '*.tar.gz *.deb *.rpm *.wasm receipt.json'",
                      self.product.read(".github/workflows/release.yml"))

    def test_without_that_file_the_release_workflow_asks_for_neither(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        workflow = self.product.read(".github/workflows/release.yml")
        self.assertNotIn("targets:", workflow)
        self.assertNotIn("manifest_patterns:", workflow)
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["targets"], ["linux-x86_64", "linux-arm64", "macos-arm64"])
        self.assertEqual(data["manifestPatterns"], "*.tar.gz *.deb *.rpm")

    def test_a_release_declaration_the_socle_cannot_honour_is_a_violation(self) -> None:
        # The scope is the release mechanism, so the product must be on it
        # before the declaration means anything.
        self.product.run("adopt", self.dir, "--apply")
        self.product.write("maelys-release.conf", "[targets]\nwasm32\n" + APART)
        data = self.product.json("declarations", self.dir, expect=2)["data"]
        self.assertFalse(data["valid"])
        self.assertTrue(any("names no runner" in check["message"] for check in data["checks"]),
                        data["checks"])

    def test_a_product_declares_a_publication_channel(self) -> None:
        self.product.write("maelys-release.conf", "[channels]\nnpm github-packages\n" + APART)
        self.product.write("scripts/publish-channel.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.product.run("adopt", self.dir, "--apply")
        workflow = self.product.read(".github/workflows/release.yml")
        self.assertIn("  channel-npm:", workflow)
        # After the release, never before: a registry publication cannot be
        # withdrawn, so nothing the socle runs may fail after it.
        self.assertIn("    needs: release\n    if: needs.release.result == 'success'", workflow)
        self.assertIn("      packages: write", workflow)
        self.assertIn("      publish_command: bash scripts/publish-channel.sh TAG CHANNEL", workflow)

    def test_the_channel_marker_is_written_by_a_job_that_runs_no_product_code(self) -> None:
        """A publication that happened is recorded by a job that could not
        have said otherwise: `needs` makes the marker an observation, and one
        asset per channel keeps two channels from clobbering each other."""
        channel = (ROOT / ".github" / "workflows" / "channel.yml").read_text()
        jobs = workflow_permissions(channel)
        self.assertEqual(jobs["publish"].get("contents"), "read")
        self.assertEqual(jobs["record"].get("contents"), "write")
        record = channel.split("\n  record:\n", 1)[1]
        self.assertIn("needs: publish", record)
        # no checkout, no dist/, nothing of the product runs in the writing job
        self.assertNotIn("actions/checkout", record)
        self.assertIn('gh release upload "$TAG"', record)
        self.assertIn('"channel-$CHANNEL.json"', record)
        # the caller must grant what that job narrows to
        self.product.write("maelys-release.conf", "[channels]\nnpm github-packages\n" + APART)
        self.product.write("scripts/publish-channel.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.product.run("adopt", self.dir, "--apply")
        caller = self.product.read(".github/workflows/release.yml")
        granted = workflow_permissions(caller)["channel-npm"]
        self.assertEqual(granted.get("contents"), "write")
        self.assertEqual(granted.get("packages"), "write")

    def test_a_channel_without_its_script_is_a_violation(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        self.product.write("maelys-release.conf", "[channels]\nnpm github-packages\n" + APART)
        data = self.product.json("declarations", self.dir, expect=2)["data"]
        self.assertFalse(data["valid"])
        self.assertTrue(any("publish-channel.sh" in check["message"] for check in data["checks"]),
                        data["checks"])

    def test_a_script_without_its_declaration_publishes_nothing(self) -> None:
        self.product.write("scripts/publish-channel.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.product.run("adopt", self.dir, "--apply")
        self.assertNotIn("channel-", self.product.read(".github/workflows/release.yml"))
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["channels"], [])
        self.assertTrue(any("nothing calls it" in check["message"] for check in data["checks"]),
                        data["checks"])

    def test_the_socle_serves_no_registry_it_cannot_reach(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        self.product.write("maelys-release.conf", "[channels]\nsdk pypi\n" + APART)
        data = self.product.json("declarations", self.dir, expect=2)["data"]
        self.assertTrue(any("serves no pypi channel" in check["message"] for check in data["checks"]),
                        data["checks"])

    def test_the_generated_caller_grants_every_scope_its_workflows_declare(self) -> None:
        """A caller that under-grants fails the whole run at startup, the
        release job included, so this is checked here and not on a runner."""
        self.product.write("maelys-release.conf", "[channels]\nnpm github-packages\n" + APART)
        self.product.write("scripts/publish-channel.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.product.write("packaging/homebrew/maelys-fixture.rb.in", "class F < Formula\nend\n")
        self.product.run("adopt", self.dir, "--apply")
        caller = self.product.read(".github/workflows/release.yml")
        granted = workflow_permissions(caller)
        calls = workflow_calls(caller)
        self.assertEqual(set(calls.values()), {"release.yml", "channel.yml", "tap.yml"}, calls)
        for job, filename in calls.items():
            called = (ROOT / ".github" / "workflows" / filename).read_text()
            for name, wanted in workflow_permissions(called).items():
                for scope, level in wanted.items():
                    have = granted[job].get(scope, "none")
                    self.assertGreaterEqual(
                        PERMISSION_LEVELS[have], PERMISSION_LEVELS[level],
                        f"{job} grants {scope}: {have} but {filename}:{name} declares {level}")

    def test_harnesses_the_socle_job_replays_are_reported(self) -> None:
        self.product.write("tests/fuzz/fuzz_target.c", "int main(void) { return 0; }\n")
        self.product.run("adopt", self.dir, "--apply")
        ci = self.product.dir / ".github" / "workflows" / "ci.yml"
        ci.write_text(ci.read_text() + "      fuzz_command: make fuzz-smoke\n")
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["fuzz"], {"harnesses": "tests/fuzz", "runs": "socle"})

    def test_harnesses_a_job_of_the_product_runs_are_reported(self) -> None:
        self.product.write("fuzz/fuzz_target.c", "int main(void) { return 0; }\n")
        self.product.run("adopt", self.dir, "--apply")
        ci = self.product.dir / ".github" / "workflows" / "ci.yml"
        ci.write_text(ci.read_text() + "  mine:\n    steps:\n      - run: make fuzz-smoke\n")
        data = self.product.json("declarations", self.dir)["data"]
        # fuzz/ is the layout of four repositories; the socle reads it and
        # says so rather than refusing it.
        self.assertEqual(data["fuzz"], {"harnesses": "fuzz", "runs": "own"})

    def test_harnesses_no_job_runs_are_a_note_and_never_a_violation(self) -> None:
        self.product.write("tests/fuzz/fuzz_target.c", "int main(void) { return 0; }\n")
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["fuzz"], {"harnesses": "tests/fuzz", "runs": "none"})
        self.assertTrue(data["valid"], data["checks"])
        note = [c for c in data["checks"] if "tests/fuzz/" in c["message"]]
        self.assertEqual([c["status"] for c in note], ["note"], note)
        # check exits 2 on anything but ok and note, so this must stay green.
        self.assertTrue(self.product.json("check", self.dir)["data"]["valid"])

    def test_a_repository_without_harnesses_is_told_no_fuzzing_was_detected(self) -> None:
        # Until 0.60.0 it was told nothing at all: the blind spot maelys-cli
        # named. A note, worded for what the reader can see.
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["fuzz"], {"harnesses": "", "runs": "none"})
        said = [c for c in data["checks"] if "fuzz" in c["message"]]
        self.assertEqual([c["status"] for c in said], ["note"])
        self.assertTrue(said[0]["message"].startswith("no fuzzing detected by the conventions"))

    def test_the_contract_separates_what_is_declared_from_what_is_default(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("declarations", self.dir)["data"]
        # Effective and declared are not the same answer: folding them makes a
        # fleet read "everyone targets these three" where nobody declared one.
        self.assertEqual(data["targets"], ["linux-x86_64", "linux-arm64", "macos-arm64"])
        self.assertEqual(data["declared"], {"targets": [], "manifestPatterns": [], "sbomPattern": "", "macosRunner": [], "dependenciesApart": True, "commitVerification": "", "legs": []})
        self.product.write("maelys-release.conf", "[targets]\nlinux-arm64\n\n[manifest]\n*.wasm\n" + APART)
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["declared"], {"targets": ["linux-arm64"],
                                            "manifestPatterns": ["*.wasm"], "sbomPattern": "", "macosRunner": [], "dependenciesApart": True, "commitVerification": "", "legs": []})
        self.assertEqual(data["manifestPatterns"], "*.tar.gz *.deb *.rpm *.wasm")

    def test_the_contract_carries_the_pin_its_file_and_the_stamp(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["pinned"]["file"], ".github/workflows/release.yml")
        self.assertTrue(data["managedBy"], data)

    def test_runners_are_read_through_a_matrix_and_never_guessed(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        self.product.write(".github/workflows/own.yml", """name: own
on: [push]
jobs:
  plain:
    runs-on: ubuntu-24.04
  through-a-matrix:
    strategy:
      matrix:
        os: [ubuntu-24.04, self-hosted]
    runs-on: ${{ matrix.os }}
  through-an-input:
    runs-on: ${{ fromJSON(inputs.runner) }}
""")
        runners = self.product.json("declarations", self.dir)["data"]["runners"]
        # A self-hosted runner named only inside a matrix is found: searching
        # the text of runs-on for the label would have read this as clean.
        self.assertIn("self-hosted", runners["labels"])
        self.assertIn("ubuntu-24.04", runners["labels"])
        # And what cannot be named is reported rather than omitted, so an
        # observer blocks on ignorance instead of passing.
        self.assertEqual(runners["unresolved"], ["own.yml:12: ${{ fromJSON(inputs.runner) }}"])
        # A repository whose jobs only call the socle names no runner: an
        # empty list means it chooses none, not that it is safe.
        self.assertTrue(runners["delegated"])

    def test_the_block_says_where_the_prose_lives_and_names_the_product(self) -> None:
        """maelys-platform's documentation policy says this block carries it,
        and it did not. Since 0.58.0 only a repository that declares [docs]
        named carries the name: three public products had it in two public
        files each, under a bullet forbidding it."""
        existing = self.product.dir / "maelys-release.conf"
        conf = existing.read_text() if existing.is_file() else ""
        self.product.write("maelys-release.conf", conf + "\n[docs]\nnamed example/docs-fixture\n")
        self.product.run("adopt", self.dir, "--apply")
        for name in ("AGENTS.md", "CLAUDE.md"):
            text = self.product.read(name)
            self.assertIn("`example/docs-fixture`", text)
            self.assertIn("../docs-fixture", text)
            self.assertIn("never name it from a public README", text)
            # the directory is the product's, not a placeholder left behind
            self.assertIn("`maelys-fixture/`", text)
            self.assertNotIn("@PRODUCT@", text)

    def test_only_the_publishing_job_may_write_and_it_runs_no_product_code(self) -> None:
        """The job that runs the product's package_command held contents:
        write, which on GitHub is repository-wide: it could rewrite the assets
        of releases already published, push to any branch, and create tags."""
        release = (ROOT / ".github" / "workflows" / "release.yml").read_text()
        jobs = workflow_permissions(release)
        self.assertEqual(jobs["build"].get("contents"), "read")
        self.assertEqual(jobs["publish"].get("contents"), "write")
        writing = [name for name, scopes in jobs.items() if scopes.get("contents") == "write"]
        self.assertEqual(writing, ["publish"], jobs)
        # and the human gate stands in front of that one job
        publish = release.split("\n  publish:\n", 1)[1]
        self.assertIn("environment: ${{ inputs.release_environment }}", publish.split("\n    steps:")[0])
        # the bytes cross the run as artifacts, not through a draft a writing
        # job could have edited between build and publish
        self.assertIn("actions/upload-artifact@", release)
        self.assertIn("retention-days: 1", release)
        self.assertNotIn("gh release upload", release.split("\n  publish:\n")[0])

    def test_the_reusable_workflows_carry_the_new_inputs(self) -> None:
        release = (ROOT / ".github" / "workflows" / "release.yml").read_text()
        self.assertIn("verify_command:", release)
        self.assertIn("commit_verification:", release)
        self.assertIn("signed-on-default-branch", release)
        # The attestation covers everything package_command leaves in dist/.
        self.assertIn("every file\n          package_command leaves there is attested, an SBOM included", release)
        self.assertIn("targets:", release)
        self.assertIn("manifest_patterns:", release)
        # The matrix is resolved once, in verify, so a product can name a
        # target the socle does not know.
        self.assertIn("matrix: ${{ fromJSON(needs.verify.outputs.matrix) }}", release)
        check_product = (ROOT / ".github" / "workflows" / "check-product.yml").read_text()
        self.assertIn("fuzz_command:", check_product)
        self.assertIn("make fuzz-smoke", check_product)
        # The fleet was surveyed in 0.26.0: nine repositories fuzz, and the
        # socle schedules none of them.
        self.assertNotIn("the three products that fuzz", check_product)
        self.assertIn("The socle schedules\n          nothing.", check_product)


def workflow_step_script(text: str, step: str) -> str:
    """The `run: |` block of the step named `step`, dedented."""
    lines = text.splitlines()
    at = next(index for index, line in enumerate(lines) if line.strip() == f"- name: {step}")
    run = next(index for index in range(at, len(lines)) if lines[index].strip() == "run: |")
    body = []
    for line in lines[run + 1:]:
        if line.strip() and len(line) - len(line.lstrip()) < 10:
            break
        body.append(line[10:])
    return "\n".join(body) + "\n"


class CarriedDependencyTest(unittest.TestCase):
    """A private pin a runner may not fetch travels to it as a git bundle.

    The macOS leg of maelys-warden cloned four public pins and failed on the
    first private one, on a machine that holds no credential and must not:
    the source travels instead of the token, from a machine that may read,
    and the pinned commit is checked by its hash on arrival.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.run("adopt", self.dir, "--apply")
        self.script = self.product.dir / "scripts" / "checkout-dependency.sh"
        self.bundles = self.product.work / "bundles"
        self.bundles.mkdir()

    def tearDown(self) -> None:
        self.product.close()

    def bundle(self, commit: str, name: str = "maelys-system") -> None:
        full = self.product.work / f"full-{commit[:7]}.git"
        self.product.git(self.product.work, "clone", "-q", "--bare",
                         str(self.product.work / "remotes" / "maelys-system.git"), str(full))
        self.product.git(full, "update-ref", "refs/heads/maelys-pin", commit)
        self.product.git(full, "bundle", "create", "-q", str(self.bundles / f"{name}.bundle"), "refs/heads/maelys-pin")

    def carried(self, destination: str, name: str = "maelys-system") -> subprocess.CompletedProcess:
        # Nothing to fall back on: a clone of the repository would fail.
        environment = {**self.product.env, "MAELYS_DEPENDENCY_BUNDLES": str(self.bundles),
                       "MAELYS_GIT_BASE": "file:///nulle-part"}
        return subprocess.run(["sh", str(self.script), name, str(self.product.work / destination)],
                              cwd=self.product.dir, env=environment, check=False, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_a_carried_pin_is_cloned_from_its_bundle(self) -> None:
        self.bundle(self.product.pinned)
        completed = self.carried("carried")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        destination = self.product.work / "carried"
        self.assertEqual(self.product.git(destination, "rev-parse", "HEAD"), self.product.pinned)
        self.assertIn(f"from bundle {self.bundles / 'maelys-system.bundle'}", completed.stdout)
        # One shape of checkout, whichever way it came.
        self.assertEqual(self.product.git(destination, "remote", "get-url", "origin"),
                         "file:///nulle-part/maelys-system.git")

    def test_a_bundle_without_the_pinned_commit_brings_nothing(self) -> None:
        """Checked by the commit's own hash: an older bundle is refused, and
        nothing falls back on a repository the runner may not read."""
        self.bundle(self.product.tagged)
        completed = self.carried("stale")
        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("from bundle", completed.stdout)

    def test_a_bundle_carries_no_submodule(self) -> None:
        self.product.write("dependencies/maelys-system.pin",
                           f"{PINNED_TAG}\n{self.product.pinned}\nsubmodules\n")
        self.bundle(self.product.pinned)
        completed = self.carried("with-submodules")
        self.assertEqual(completed.returncode, 65)
        self.assertIn("declares submodules, which a bundle does not carry", completed.stderr)
        self.assertFalse((self.product.work / "with-submodules").exists())

    def test_a_pin_the_bundles_do_not_carry_is_cloned_as_usual(self) -> None:
        environment = {**self.product.env, "MAELYS_DEPENDENCY_BUNDLES": str(self.bundles)}
        completed = subprocess.run(["sh", str(self.script), "maelys-system", str(self.product.work / "cloned")],
                                   cwd=self.product.dir, env=environment, check=True, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertNotIn("from bundle", completed.stdout)
        self.assertEqual(self.product.git(self.product.work / "cloned", "rev-parse", "HEAD"), self.product.pinned)

    def test_the_carry_job_bundles_what_the_legs_clone(self) -> None:
        """The producer's own script, run on the fixture, then the managed
        script on a machine with no repository to read: the two ends meet."""
        workflow = (ROOT / ".github" / "workflows" / "carry-dependencies.yml").read_text(encoding="utf-8")
        producer = workflow_step_script(workflow, "Bundle the pinned commits")
        temp = self.product.work / "runner-temp"
        temp.mkdir()
        output = self.product.work / "github-output"
        environment = {**self.product.env, "RUNNER_TEMP": str(temp), "GITHUB_OUTPUT": str(output),
                       "GITHUB_RUN_ATTEMPT": "2", "DEPENDENCIES": "maelys-system"}
        subprocess.run(["bash", "-c", producer], cwd=self.product.dir, env=environment, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertIn("artifact=maelys-dependency-bundles-2", output.read_text(encoding="utf-8"))
        carried = temp / "maelys-dependency-bundles"
        self.assertEqual(sorted(path.name for path in carried.iterdir()), ["maelys-system.bundle"])
        environment = {**self.product.env, "MAELYS_DEPENDENCY_BUNDLES": str(carried),
                       "MAELYS_GIT_BASE": "file:///nulle-part"}
        completed = subprocess.run(["sh", str(self.script), "maelys-system", str(self.product.work / "leg")],
                                   cwd=self.product.dir, env=environment, check=True, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertIn("from bundle", completed.stdout)
        self.assertEqual(self.product.git(self.product.work / "leg", "rev-parse", "HEAD"), self.product.pinned)
        # A name that is no pin stops the carry: nothing is bundled by guess.
        refused = subprocess.run(["bash", "-c", producer], cwd=self.product.dir,
                                 env={**environment, "RUNNER_TEMP": str(temp), "GITHUB_OUTPUT": str(output),
                                      "GITHUB_RUN_ATTEMPT": "3", "DEPENDENCIES": "maelys-absent"},
                                 check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertNotEqual(refused.returncode, 0)

    def test_the_carry_reads_only_and_runs_on_a_private_repository_only(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "carry-dependencies.yml").read_text(encoding="utf-8")
        self.assertEqual(workflow_permissions(workflow), {"carry": {"contents": "read"}})
        self.assertIn("    if: github.event.repository.private\n", workflow)
        self.assertIn("          retention-days: 1\n", workflow)
        self.assertIn("          persist-credentials: false\n", workflow)
        for line in workflow.splitlines():
            if "uses: " in line and not line.lstrip().startswith("#"):
                self.assertRegex(line, r"@[0-9a-f]{40} # v", line)

    def test_every_job_that_clones_the_pins_receives_the_carried_bundles(self) -> None:
        """`fuzz` and `sanitizers` were left out, as jobs that run where the
        pins are read. That holds on a runner that keeps a credential and not
        on one made for a single job, which holds none: there the two jobs
        are left to clone the private pins from their repositories, on the
        runner the legs of `check` were given the bundles for."""
        workflow = (ROOT / ".github" / "workflows" / "check-product.yml").read_text(encoding="utf-8")
        self.assertIn("      carried_dependencies:\n", workflow)
        jobs = dict(zip(("check", "fuzz", "sanitizers"),
                        re.split(r"\n  (?:fuzz|sanitizers):\n", workflow.split("\n  check:\n", 1)[1])))
        self.assertEqual(sorted(jobs), ["check", "fuzz", "sanitizers"])
        for name, job in jobs.items():
            with self.subTest(job=name):
                self.assertEqual(job.count("sh scripts/checkout-dependencies.sh"), 1)
                self.assertEqual(job.count("if: inputs.carried_dependencies != ''"), 2)
                self.assertEqual(job.count("MAELYS_DEPENDENCY_BUNDLES="), 1)
                self.assertLess(job.index("MAELYS_DEPENDENCY_BUNDLES="),
                                job.index("- name: Pinned dependency checkouts, beside the product"))
        self.assertEqual(workflow.count("MAELYS_DEPENDENCY_BUNDLES="), 3)

    def carry_call(self, body: str) -> None:
        # At the check's own commit, which is what adopt writes and what
        # check now reads back: a fixture that pins it elsewhere is the
        # drift, and one test says so on purpose.
        ci_path = self.product.dir / ".github" / "workflows" / "ci.yml"
        text = ci_path.read_text(encoding="utf-8")
        at = re.search(r"check-product\.yml@([0-9a-f]{40}) # (\S+)", text)
        ci_path.write_text(text + "  carry:\n    uses: "
                           "maelys-dev/maelys-release/.github/workflows/carry-dependencies.yml@"
                           + at.group(1) + f" # {at.group(2)}\n    with:\n" + body, encoding="utf-8")

    def test_declarations_say_what_travels_and_where_it_is_read(self) -> None:
        """The fleet asks the socle which runner must read a private pin
        directly, rather than reading the product's workflows itself."""
        self.assertEqual(self.product.json("declarations", self.dir)["data"]["carried"],
                         {"dependencies": [], "calls": [], "unresolved": []})
        self.carry_call("      dependencies: maelys-system\n"
                        "      runner: '[\"self-hosted\", \"Linux\", \"ARM64\"]'\n")
        carried = self.product.json("declarations", self.dir)["data"]["carried"]
        self.assertEqual(carried["dependencies"], ["maelys-system"])
        self.assertEqual(carried["calls"], [{"file": "ci.yml", "job": "carry", "dependencies": ["maelys-system"],
                                             "runner": ["self-hosted", "Linux", "ARM64"]}])
        self.assertEqual(carried["unresolved"], [])

    def test_a_carry_the_socle_cannot_read_is_unresolved_not_empty(self) -> None:
        # A runner given as one label is still one runner.
        self.carry_call("      dependencies: \"maelys-system\"\n      runner: '\"ubuntu-26.04-arm\"'\n")
        carried = self.product.json("declarations", self.dir)["data"]["carried"]
        self.assertEqual(carried["calls"][0]["runner"], ["ubuntu-26.04-arm"])
        # A runner computed by an expression names nothing the socle can read.
        ci_path = self.product.dir / ".github" / "workflows" / "ci.yml"
        ci_path.write_text(ci_path.read_text(encoding="utf-8").replace(
            "runner: '\"ubuntu-26.04-arm\"'", "runner: ${{ vars.CARRY_RUNNER }}"), encoding="utf-8")
        carried = self.product.json("declarations", self.dir)["data"]["carried"]
        self.assertEqual((carried["calls"], carried["unresolved"]), ([], ["ci.yml: job carry"]))
        self.assertEqual(carried["dependencies"], [])

    def test_adopt_keeps_the_carry_at_the_check_s_commit(self) -> None:
        ci_path = self.product.dir / ".github" / "workflows" / "ci.yml"
        old = "0" * 40
        text = re.sub(r"check-product\.yml@[0-9a-f]{40} # \S+", f"check-product.yml@{old} # v0.0.0",
                      ci_path.read_text(encoding="utf-8"))
        text += ("  carry:\n    uses: maelys-dev/maelys-release/.github/workflows/carry-dependencies.yml@"
                 f"{old} # v0.0.0\n    with:\n      dependencies: maelys-system\n"
                 "      runner: '[\"self-hosted\"]'\n")
        ci_path.write_text(text, encoding="utf-8")
        self.product.run("adopt", self.dir, "--apply")
        updated = ci_path.read_text(encoding="utf-8")
        self.assertNotIn(old, updated)
        check = re.search(r"check-product\.yml@([0-9a-f]{40}) # \S+", updated).group(1)
        carry = re.search(r"carry-dependencies\.yml@([0-9a-f]{40}) # \S+", updated).group(1)
        self.assertEqual(carry, check)
        self.assertIn("      dependencies: maelys-system\n", updated)

    def test_check_refuses_a_carry_pinned_elsewhere_than_the_check(self) -> None:
        """adopt keeps the two lines at one commit; check reads them back.

        A pin held only at the end that writes is a pin nothing holds
        between two adoptions, and bundles made by one socle feeding the
        check of another is the second contract the carry exists to avoid.
        """
        ci_path = self.product.dir / ".github" / "workflows" / "ci.yml"
        text = ci_path.read_text(encoding="utf-8")
        at = re.search(r"check-product\.yml@([0-9a-f]{40}) # (\S+)", text)
        check, tag, elsewhere = at.group(1), at.group(2), "b" * 40
        # The same tag as the check, so that only the commit differs: the
        # rule names the drift, not the line that carries another name.
        ci_path.write_text(text + ("  carry:\n    uses: maelys-dev/maelys-release/.github/workflows/"
                                   f"carry-dependencies.yml@{elsewhere} # {tag}\n    with:\n"
                                   "      dependencies: maelys-system\n      runner: '[\"self-hosted\"]'\n"),
                           encoding="utf-8")
        data = self.product.json("check", self.dir, expect=2)["data"]
        said = [item for item in data["checks"] if "carry-dependencies.yml at" in item["message"]]
        self.assertEqual([item["status"] for item in said], ["missing"], data["checks"])
        self.assertIn(f"at {elsewhere[:7]} and check-product.yml at {check[:7]}", said[0]["message"])
        self.assertIn("adopt", said[0]["message"])
        self.assertFalse(data["valid"])
        # At one commit, nothing is said: the rule names a drift, not a carry.
        ci_path.write_text(ci_path.read_text(encoding="utf-8").replace(elsewhere, check), encoding="utf-8")
        again = self.product.json("check", self.dir)["data"]
        self.assertTrue(again["valid"])
        self.assertEqual([item for item in again["checks"] if "carry-dependencies.yml at" in item["message"]], [])


class MechanismTest(unittest.TestCase):
    """A product the socle does not release: conventions installed, workflows untouched."""

    OWN_WORKFLOW = "name: release\n\non:\n  push:\n    tags: [\"v*\"]\n\njobs:\n  release:\n    runs-on: ubuntu-26.04\n    steps:\n      - run: echo mine\n"

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.write(".github/workflows/release.yml", self.OWN_WORKFLOW)

    def tearDown(self) -> None:
        self.product.close()

    def test_a_release_workflow_of_its_own_declares_a_custom_mechanism(self) -> None:
        data = self.product.json("adopt", self.dir)["data"]
        self.assertEqual(data["mechanism"], "custom")
        written = {entry["path"] for entry in data["files"]}
        # The conventions, the shared CI, which is not the mechanism, and --
        # since 0.57.2 -- the checkout scripts that CI calls for a product that
        # pins, whatever publishes it: maelys-warden copied them by hand.
        self.assertEqual(written, {"AGENTS.md", "CLAUDE.md", "RELEASING.md", "LICENSING.md", "SECURITY.md",
                                   ".github/workflows/ci.yml", "scripts/checkout-dependency.sh",
                                   "scripts/checkout-dependencies.sh"})
        self.assertNotIn(".github/workflows/release.yml", written)

    def test_adopt_leaves_the_products_own_workflow_alone(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        for name in ("AGENTS.md", "CLAUDE.md"):
            text = self.product.read(name)
            self.assertIn("SPDX-License-Identifier: CC-BY-4.0", text)
            self.assertIn("Copyright 2026 David Bromberg", text)
            self.assertIn("https://creativecommons.org/licenses/by/4.0/", text)
            self.assertNotIn("CC0", text)
        self.assertEqual(self.product.read(".github/workflows/release.yml"), self.OWN_WORKFLOW)
        # The scripts the shared CI calls, yes; the release skill, no.
        self.assertTrue(os.access(self.product.dir / "scripts" / "checkout-dependency.sh", os.X_OK))
        self.assertFalse((self.product.dir / ".claude").exists())

    def test_the_shared_ci_is_installed_whatever_publishes_the_product(self) -> None:
        # The CI is not the release mechanism: a product that publishes by
        # itself can still run check-product.yml.
        data = self.product.json("adopt", self.dir, "--apply")["data"]
        written = {entry["path"] for entry in data["files"]}
        self.assertIn(".github/workflows/ci.yml", written)
        self.assertNotIn(".github/workflows/release.yml", written)
        ci = self.product.read(".github/workflows/ci.yml")
        self.assertIn("check-product.yml@" + "f" * 40, ci)
        self.assertEqual(self.product.read(".github/workflows/release.yml"), self.OWN_WORKFLOW)

    def test_the_socle_commit_is_readable_from_the_ci_that_calls_it(self) -> None:
        # check-product.yml reads the socle commit from release.yml when the
        # socle wrote it, and from the ci.yml line that calls it otherwise.
        self.product.run("adopt", self.dir, "--apply")
        workflows = self.product.dir / ".github" / "workflows"
        script = ('sha="$(sed -n \'s|.*maelys-release/.github/workflows/release.yml@\\([0-9a-f]\\{40\\}\\).*|\\1|p\''
                  ' .github/workflows/release.yml 2>/dev/null || true)"\n'
                  'if [ -z "$sha" ]; then\n'
                  '  sha="$(sed -n \'s|.*maelys-release/.github/workflows/check-product\\.yml@\\([0-9a-f]\\{40\\}\\).*|\\1|p\''
                  ' .github/workflows/*.yml | head -n 1)"\nfi\nprintf %s "$sha"\n')
        found = subprocess.run(["sh", "-c", script], cwd=self.product.dir, check=True, text=True,
                               stdout=subprocess.PIPE).stdout
        self.assertEqual(found, "f" * 40, list(workflows.iterdir()))

    def test_the_pin_is_read_from_the_ci_when_the_release_is_the_products_own(self) -> None:
        # maelys-http, in its CI: the socle is fetched by commit, so it knows
        # no tag, and the label comes from the product's pin. Read from
        # release.yml alone, that product had no pin at all and its own
        # ci.yml line drifted against a socle labelled "untagged".
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("check", self.dir, "--socle-sha", "f" * 40)["data"]
        # The file is part of the answer: a product that keeps its own
        # release names the socle in ci.yml and nowhere else.
        self.assertEqual(data["pinned"], {"sha": "f" * 40, "tag": "v9.9.9",
                                          "file": ".github/workflows/ci.yml"})
        self.assertEqual(data["socle"]["tag"], "v9.9.9")
        self.assertTrue(data["valid"], data["violations"])
        self.assertEqual([entry["action"] for entry in data["files"]
                          if entry["path"] == ".github/workflows/ci.yml"], ["same"])

    def test_the_exit_code_never_contradicts_the_verdict_shown(self) -> None:
        # A verdict that does not apply cannot carry a violation: the shared
        # CI belongs to the conventions, whatever publishes the product.
        self.product.run("adopt", self.dir, "--apply")
        ci = self.product.dir / ".github" / "workflows" / "ci.yml"
        ci.write_text(ci.read_text().replace("f" * 40, "0" * 40))
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertFalse(data["release"]["applicable"])
        self.assertEqual(data["release"]["violations"], [])
        self.assertIn(".github/workflows/ci.yml: update", data["conventions"]["violations"])

    def test_check_passes_without_a_word_about_the_workflows(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        completed = self.product.run("check", self.dir)
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["valid"])
        self.assertTrue(data["conventions"]["valid"])
        self.assertFalse(data["release"]["applicable"])
        self.assertEqual(data["release"]["violations"], [])
        self.assertIn("release mechanism: not applicable (custom mechanism)", completed.stdout)
        self.assertNotIn("package-release.sh", completed.stdout)
        # Not one release-scope line: the workflows this product owns are
        # never reported. What it may still hear about is the shared CI it
        # calls, which is a convention and not the release mechanism -- so
        # an announcement about check-product.yml reaches it, and should.
        self.assertFalse([check for check in data["checks"] if check["scope"] == "release"],
                         data["checks"])

    def test_the_block_states_the_conventions_not_the_socle_release(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        agents = self.product.read("AGENTS.md")
        self.assertIn("Maelys repository conventions", agents)
        self.assertIn("its release mechanism is its own", agents)
        self.assertNotIn("publishes through the shared maelys-release workflows", agents)

    def test_a_mechanism_contradicting_the_carried_workflow_is_refused(self) -> None:
        error = self.product.json("adopt", self.dir, "--mechanism", "maelys-release", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("carries a custom release.yml", error["message"])

    def test_preflight_and_rehearse_refuse_a_product_they_do_not_release(self) -> None:
        for command in ("preflight", "rehearse"):
            arguments = (command, self.dir) + (("linux-x86_64",) if command == "rehearse" else ())
            error = self.product.json(*arguments, expect=1)["error"]
            self.assertEqual(error["code"], "PRECONDITION_FAILED")
            self.assertIn("custom mechanism", error["message"])

    def test_no_release_workflow_means_the_socle_does_not_release_it(self) -> None:
        # maelys-warden publishes through its own qualify and publish
        # workflows and carries no release.yml: the socle must not claim it.
        (self.product.dir / ".github" / "workflows" / "release.yml").unlink()
        # Straight to the program: the fixture would declare the mechanism.
        completed = subprocess.run([str(CLI), "adopt", self.dir, "--product", "maelys-fixture", *Product.SOCLE,
                                    "--format", "json", "--compact"],
                                   cwd=self.product.work, env=self.product.env, check=True, text=True,
                                   stdout=subprocess.PIPE)
        data = json.loads(completed.stdout)["data"]
        self.assertEqual(data["mechanism"], "custom")
        self.assertNotIn(".github/workflows/release.yml", {entry["path"] for entry in data["files"]})
        chosen = self.product.json("adopt", self.dir, "--mechanism", "maelys-release")["data"]
        self.assertEqual(chosen["mechanism"], "maelys-release")
        self.assertIn(".github/workflows/release.yml", {entry["path"] for entry in chosen["files"]})
        self.assertEqual(self.product.json("adopt", self.dir, "--mechanism", "none")["data"]["mechanism"], "none")

    def test_a_seeded_file_is_a_note_never_a_violation(self) -> None:
        self.product.run("adopt", self.dir, "--apply")
        for name in ("RELEASING.md", "LICENSING.md", "SECURITY.md"):
            (self.product.dir / name).unlink()
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["valid"], data["violations"])
        notes = [check["message"] for check in data["checks"] if check["status"] == "note"
                 and "writes it once" in check["message"]]
        self.assertEqual(len(notes), 3, notes)
        self.assertTrue(all("adopt --apply' writes it once" in note for note in notes), notes)


class NewTest(unittest.TestCase):
    """new creates a repository the socle already accepts."""

    def setUp(self) -> None:
        self.product = Product()          # for its local remote and its git configuration
        self.target = self.product.work / "maelys-widget"

    def tearDown(self) -> None:
        self.product.close()

    def run_new(self, *arguments: str, expect: int = 0) -> dict:
        return self.product.json("new", str(self.target), "--product", "maelys-widget", *arguments,
                                 *Product.SOCLE, expect=expect)

    def test_plan_lists_the_base_files_and_writes_nothing(self) -> None:
        data = self.run_new()["data"]
        self.assertEqual(data["mode"], "plan")
        self.assertEqual([entry["path"] for entry in data["files"]],
                         ["LICENSE", "VERSION", "CHANGELOG.md", "README.md", "scripts/package-release.sh"])
        self.assertEqual(data["adopted"], [])
        self.assertFalse(self.target.exists())

    def test_apply_creates_a_repository_check_accepts(self) -> None:
        data = self.run_new("--apply")["data"]
        # What was published last, and nothing was: the first release is
        # cut as 0.1.0, which a scaffold saying 0.1.0 made cut refuse.
        self.assertEqual(data["version"], "0.0.0")
        self.assertEqual(data["mechanism"], "maelys-release")
        written = {entry["path"] for entry in data["adopted"]}
        self.assertIn(".github/workflows/release.yml", written)
        self.assertIn("AGENTS.md", written)
        self.assertEqual((self.target / "VERSION").read_text(), "0.0.0\n")
        self.assertIn("Mozilla Public License", (self.target / "LICENSE").read_text().split("\n", 1)[0])
        self.assertRegex((self.target / "CHANGELOG.md").read_text(), r"## 0\.0\.0 — \d{4}-\d{2}-\d{2}")
        self.assertIn("cut as 0.1.0", (self.target / "CHANGELOG.md").read_text())
        self.assertTrue(os.access(self.target / "scripts" / "package-release.sh", os.X_OK))
        verdicts = self.product.json("check", str(self.target), "--product", "maelys-widget")["data"]
        self.assertTrue(verdicts["valid"], verdicts["violations"])

    def test_the_packaging_stub_refuses_to_publish_nothing(self) -> None:
        self.run_new("--apply")
        completed = subprocess.run(["sh", "scripts/package-release.sh", "linux-x86_64"], cwd=self.target,
                                   check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("not implemented yet", completed.stderr)

    def test_a_dependency_is_pinned_at_the_commit_its_tag_names(self) -> None:
        data = self.run_new("--depends", f"maelys-system@{PINNED_TAG}", "--apply")["data"]
        self.assertEqual(data["dependencies"], [{"name": "maelys-system", "tag": PINNED_TAG,
                                                 "commit": self.product.tagged}])
        pin = (self.target / "dependencies" / "maelys-system.pin").read_text().splitlines()
        self.assertEqual(pin, [PINNED_TAG, self.product.tagged])
        self.assertTrue((self.target / "scripts" / "checkout-dependency.sh").is_file())

    def test_a_malformed_or_absent_dependency_is_refused(self) -> None:
        for spec, code in ((f"maelys-system{PINNED_TAG}", "VALIDATION_FAILED"),
                           ("maelys-system@v9.9.9", "NOT_FOUND")):
            error = self.run_new("--depends", spec, expect=1)["error"]
            self.assertEqual(error["code"], code, spec)

    def test_a_directory_that_holds_anything_is_refused(self) -> None:
        self.target.mkdir(parents=True)
        (self.target / "README.md").write_text("mine\n")
        error = self.run_new(expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("is not empty", error["message"])

    def test_a_product_without_the_socle_mechanism_gets_the_conventions_only(self) -> None:
        data = self.run_new("--mechanism", "none", "--apply")["data"]
        written = {entry["path"] for entry in data["adopted"]}
        self.assertNotIn(".github/workflows/release.yml", written)
        self.assertIn("AGENTS.md", written)
        self.assertFalse((self.target / ".github").exists())


@unittest.skipUnless(shutil.which("git-filter-repo"), "git-filter-repo is required to rewrite history")
class MigrateTest(unittest.TestCase):
    """The prose leaves the product and arrives in maelys-docs, with its history."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.write("docs/architecture.md", "# Architecture\n\nFirst.\n")
        self.product.write("docs/guide.md", "# Guide\n\nProse.\n")
        self.product.write("docs/schema.json", '{"a": 1}\n')
        self.product.write("README.md", "# Fixture\n\n## Documentation\n\n"
                                        "- [architecture](docs/architecture.md): how.\n"
                                        "- [guide](docs/guide.md): usage.\n\n## Licence\n\nMPL-2.0.\n")
        self.product.git(self.product.dir, "init", "-q")
        self.product.git(self.product.dir, "add", "-A")
        self.product.git(self.product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        self.product.git(self.product.dir, "tag", "v1.2.3")     # maelys-docs pins the tag it describes
        # maelys-docs stands in the fixture's remotes, as the socle clones it.
        self.documents = self.product.work / "remotes" / "maelys-docs.git"
        seed = self.product.work / "documents-seed"
        seed.mkdir()
        (seed / "README.md").write_text("# Maelys documentation\n", encoding="utf-8")
        self.product.git(seed, "init", "-q")
        self.product.git(seed, "add", "-A")
        self.product.git(seed, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "seed")
        self.product.git(self.product.work, "clone", "-q", "--bare", str(seed), str(self.documents))

    def tearDown(self) -> None:
        self.product.close()

    def commit(self, message: str = "more") -> None:
        """Track what the test just wrote: filter-repo only keeps history."""
        self.product.git(self.product.dir, "add", "-A")
        self.product.git(self.product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", message)

    def records(self, *names: str) -> str:
        path = self.product.work / "prose.jsonl"
        path.write_text("".join(json.dumps({"repository": "maelys-fixture", "path": f"docs/{name}",
                                            "kind": "prose",
                                            "destination": f"maelys-docs/maelys-fixture/{name}"}) + "\n"
                                for name in names), encoding="utf-8")
        return str(path)

    def migrate(self, *arguments: str, names: tuple = ("architecture.md", "guide.md"), expect: int = 0) -> dict:
        return self.product.json("migrate", self.dir, "--product", "maelys-fixture",
                                 "--documents", self.records(*names),
                                 "--documents-repository", "maelys-dev/maelys-docs", *arguments, expect=expect)

    def test_the_plan_says_what_moves_what_stays_and_what_still_names_it(self) -> None:
        data = self.migrate()["data"]
        self.assertEqual(data["mode"], "plan")
        self.assertEqual([entry["path"] for entry in data["moving"]], ["docs/architecture.md", "docs/guide.md"])
        self.assertEqual(data["moving"][0]["referencedBy"], ["README.md"])
        staying = {entry["path"]: entry["reason"] for entry in data["staying"]}
        self.assertEqual(staying, {"docs/schema.json": "data, not prose"})
        self.assertTrue((self.product.dir / "docs" / "architecture.md").is_file())   # nothing written

    def test_a_list_of_another_product_or_a_wrong_destination_is_refused(self) -> None:
        path = self.product.work / "foreign.jsonl"
        path.write_text(json.dumps({"repository": "maelys-other", "path": "docs/a.md",
                                    "destination": "maelys-docs/maelys-other/a.md"}) + "\n", encoding="utf-8")
        error = self.product.json("migrate", self.dir, "--product", "maelys-fixture", "--documents", str(path),
                                  expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("maelys-other", error["message"])

    def test_a_document_that_is_not_in_the_product_is_refused(self) -> None:
        error = self.migrate(names=("absent.md",), expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("is not a file", error["message"])

    def test_apply_moves_the_history_and_leaves_the_product_clean(self) -> None:
        data = self.migrate("--apply")["data"]
        self.assertEqual(data["mode"], "apply")
        self.assertFalse(data["pushed"])
        kept = pathlib.Path(data["kept"])
        documents, product = kept / "documents", kept / "product"
        # The prose arrived on its new path, with the commit that wrote it.
        self.assertTrue((documents / "maelys-fixture" / "architecture.md").is_file())
        log = self.product.git(documents, "log", "--oneline", "--", "maelys-fixture/architecture.md")
        self.assertIn("fixture", log)
        self.assertEqual((documents / "maelys-fixture" / "VERSION").read_text(), "1.2.3\n")
        # The pin the fleet uses since 0.14.0, not the adapter/ the socle refuses.
        self.assertFalse((documents / "adapter").exists())
        self.assertEqual((documents / "dependencies" / "maelys-fixture.pin").read_text().splitlines(),
                         ["v1.2.3", self.product.git(self.product.dir, "rev-parse", "HEAD")])
        # And left the product, whose README says the prose went, without
        # naming a destination a reader of a public repository cannot open:
        # maelys-docs is private, and the socle used to plant that reference.
        self.assertFalse((product / "docs" / "architecture.md").exists())
        self.assertTrue((product / "docs" / "schema.json").is_file())
        readme = (product / "README.md").read_text()
        self.assertNotIn("docs/architecture.md", readme)
        self.assertNotIn("maelys-dev/maelys-docs", readme)
        self.assertIn("no longer kept in this repository", readme)
        self.assertIn("## Licence", readme)      # the rest of the README is untouched
        # The operator's checkout is not written to at all.
        self.assertTrue((self.product.dir / "docs" / "architecture.md").is_file())

    def test_a_site_is_an_https_url_that_does_not_name_the_documentation(self) -> None:
        plan = self.migrate("--site", "https://fixture.maelys.dev/docs/")["data"]
        self.assertEqual(plan["site"], "https://fixture.maelys.dev/docs/")
        self.assertNotIn("site", self.migrate()["data"])
        text = self.product.run("migrate", self.dir, "--product", "maelys-fixture", "--documents",
                                self.records("architecture.md", "guide.md"), "--documents-repository",
                                "maelys-dev/maelys-docs", "--site", "https://fixture.maelys.dev").stdout
        self.assertIn("site     the README will point at https://fixture.maelys.dev", text)
        for site in ("http://fixture.maelys.dev", "fixture.maelys.dev", "https://fixture.maelys.dev/a b",
                     "https://github.com/maelys-dev/maelys-docs"):
            error = self.migrate("--site", site, expect=1)["error"]
            self.assertEqual(error["code"], "VALIDATION_FAILED", site)
            self.assertIn("--site", error["message"], site)

    def test_the_readme_of_a_migration_with_a_site_names_it(self) -> None:
        data = self.migrate("--apply", "--site", "https://fixture.maelys.dev")["data"]
        readme = (pathlib.Path(data["kept"]) / "product" / "README.md").read_text()
        self.assertIn("The documentation of maelys-fixture is at <https://fixture.maelys.dev>.", readme)
        self.assertIn("the pointer naming the site https://fixture.maelys.dev", data["readme"])
        self.assertIn("## Licence", readme)

    def test_an_untagged_product_describes_no_release(self) -> None:
        self.product.git(self.product.dir, "tag", "-d", "v1.2.3")
        error = self.migrate("--apply", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("no tag", error["message"])

    def test_every_markdown_of_the_product_is_pointed_away_when_the_destination_is_named(self) -> None:
        # The first shape rewrote README.md alone, and a product had to
        # repoint examples/README.md by hand: reporting a problem and fixing
        # half of it is worse than either extreme.
        self.product.write("maelys-release.conf", "[docs]\nnamed example/docs-fixture\n" + APART)
        self.product.write("examples/README.md", "See [the guide](docs/guide.md) and `docs/guide.md`.\n")
        self.product.write("docs/other.md", "Also [guide](guide.md), which travels with it.\n")
        self.commit()
        data = self.migrate("--apply", names=("guide.md", "other.md"))["data"]
        kept = pathlib.Path(data["kept"]) / "product"
        self.assertIn("examples/README.md", data["rewritten"])
        example = (kept / "examples" / "README.md").read_text()
        self.assertNotIn("docs/guide.md", example)
        self.assertIn("the guide", example)                                   # the text stays
        self.assertIn("maelys-docs/maelys-fixture/guide.md", example)         # the path is repointed
        self.assertEqual(data["remaining"], [])

    def test_the_markdown_names_no_destination_unless_declared(self) -> None:
        # The rewrite above wrote `maelys-docs/...` into the AGENTS.md of a
        # public product, beside the managed block that had just stopped
        # naming it (maelys-cli#83). Without [docs] named the link goes, the
        # path stays, and the file is reported for a hand.
        self.product.write("examples/README.md", "See [the guide](docs/guide.md) and `docs/guide.md`.\n")
        self.commit()
        data = self.migrate("--apply", names=("guide.md",))["data"]
        kept = pathlib.Path(data["kept"]) / "product"
        self.assertIn("examples/README.md", data["rewritten"])
        example = (kept / "examples" / "README.md").read_text()
        self.assertEqual(example, "See the guide and `docs/guide.md`.\n")
        self.assertNotIn("maelys-docs", example)
        self.assertEqual([(entry["path"], entry["line"]) for entry in data["remaining"]],
                         [("examples/README.md", 1)])
        self.assertIn("BY HAND  examples/README.md:1 still names docs/guide.md", PACKAGE.migration.text_migrate(data))

    def test_a_path_the_readme_names_in_prose_stays_and_is_reported(self) -> None:
        # The README never names the destination, declared or not: the path
        # its prose names stays, and whoever reviews says where it points.
        self.product.write("maelys-release.conf", "[docs]\nnamed example/docs-fixture\n" + APART)
        self.product.write("README.md", "# Fixture\n\nThe format is in `docs/guide.md`, read first.\n")
        self.commit()
        data = self.migrate("--apply", names=("guide.md",))["data"]
        readme = (pathlib.Path(data["kept"]) / "product" / "README.md").read_text()
        self.assertIn("The format is in `docs/guide.md`, read first.\n", readme)
        self.assertNotIn("maelys-docs", readme)
        self.assertEqual([(entry["path"], entry["line"]) for entry in data["remaining"]], [("README.md", 3)])

    def test_a_document_that_moves_keeps_its_own_relative_links(self) -> None:
        self.product.write("docs/other.md", "Also [guide](guide.md), which travels with it.\n")
        self.commit()
        data = self.migrate("--apply", names=("guide.md", "other.md"))["data"]
        moved = pathlib.Path(data["kept"]) / "documents" / "maelys-fixture" / "other.md"
        self.assertIn("[guide](guide.md)", moved.read_text())

    def test_what_the_socle_will_not_rewrite_is_named_with_its_line(self) -> None:
        self.product.write("include/fixture.h", "/* See docs/guide.md for the format. */\n")
        self.product.write("Makefile", "install:\n\tinstall -m 0644 docs/*.md $(DESTDIR)/share\n")
        self.commit()
        data = self.migrate("--apply", names=("guide.md",))["data"]
        self.assertEqual([(entry["path"], entry["line"]) for entry in data["remaining"]],
                         [("include/fixture.h", 1)])
        self.assertEqual([(entry["path"], entry["line"]) for entry in data["globs"]], [("Makefile", 2)])
        # And the commit that asks for the pull request carries the list.
        message = self.product.git(pathlib.Path(data["kept"]) / "product", "log", "-1", "--format=%B")
        self.assertIn("include/fixture.h:1 names docs/guide.md", message)
        self.assertIn("Makefile:2", message)

    def test_the_commit_names_no_destination_unless_declared(self) -> None:
        """The message is as public as the files, and was held to nothing:
        maelys-system, which does not declare the word, received the name in
        the one line the refusal did not read (maelys-system#43)."""
        data = self.migrate("--apply")["data"]
        message = self.product.git(pathlib.Path(data["kept"]) / "product", "log", "-1", "--format=%B")
        self.assertFalse(PACKAGE.texts.names_documentation(message), message)
        self.assertNotIn("maelys-docs", message)
        self.assertIn("docs: the prose leaves this repository", message)
        self.assertIn("2 documents are no longer kept here", message)
        # The other side is the repository being named: it says where from.
        theirs = self.product.git(pathlib.Path(data["kept"]) / "documents", "log", "-1", "--format=%s")
        self.assertEqual(theirs, "maelys-fixture: the prose of v1.2.3, with its history")

    def test_the_commit_names_the_destination_of_a_product_that_declares_it(self) -> None:
        self.product.write("maelys-release.conf", "[docs]\nnamed maelys-dev/maelys-docs\n" + APART)
        self.commit()
        data = self.migrate("--apply")["data"]
        message = self.product.git(pathlib.Path(data["kept"]) / "product", "log", "-1", "--format=%B")
        self.assertIn("docs: the prose moves to maelys-dev/maelys-docs/maelys-fixture/", message)

    def test_a_tree_that_differs_from_head_is_refused(self) -> None:
        """Both sides are cloned from HEAD and the plan is read from the
        tree. maelys-system's VERSION said 0.12.3, uncommitted, over a HEAD
        at 0.12.2: the prose of one arrived under the version of the other."""
        self.product.write("VERSION", "1.2.4\n")
        error = self.migrate("--apply", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("uncommitted changes to VERSION", error["message"])
        self.assertIn("Commit or stash", error["hint"])
        kept = self.product.work / "cache" / "maelys-release" / "migrate-maelys-fixture"
        self.assertFalse(kept.exists(), "refused before either side was written")
        # The plan writes nothing and is still answered.
        self.assertEqual(self.migrate()["data"]["mode"], "plan")

    def test_a_document_that_was_never_committed_is_refused(self) -> None:
        self.product.write("docs/draft.md", "# Draft\n")
        error = self.migrate("--apply", names=("guide.md", "draft.md"), expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("docs/draft.md of maelys-fixture is not committed", error["message"])

    def test_past_its_tag_the_pin_names_one_commit_and_not_two(self) -> None:
        """Line 1 was the nearest tag and line 2 was HEAD: past the tag, two
        commits in one pin -- which `dependencies` refuses, in the repository
        this writes it into, as a tag that moved."""
        tagged = self.product.git(self.product.dir, "rev-parse", "HEAD")
        self.product.write("VERSION", "1.2.4\n")
        self.commit("the next version begins")
        head = self.product.git(self.product.dir, "rev-parse", "HEAD")
        self.assertNotEqual(head, tagged)
        data = self.migrate("--apply")["data"]
        documents = pathlib.Path(data["kept"]) / "documents"
        described, commit = (documents / "dependencies" / "maelys-fixture.pin").read_text().splitlines()
        self.assertEqual(commit, head)
        self.assertEqual(described, f"v1.2.3-1-g{head[:7]}")
        # The socle's own reading of a pin, on the pin the socle wrote.
        self.assertEqual(self.product.git(self.product.dir, "rev-list", "-n", "1", described), commit)
        self.assertEqual(PACKAGE.declarations.parse_pin("maelys-fixture", f"{described}\n{commit}\n")[1], [])
        # The version of the commit that was cloned, and the same word in
        # the commit that carries it.
        self.assertEqual((documents / "maelys-fixture" / "VERSION").read_text(), "1.2.4\n")
        self.assertEqual(self.product.git(documents, "log", "-1", "--format=%s"),
                         f"maelys-fixture: the prose of {described}, with its history")

    def test_a_prose_already_migrated_is_refused_instead_of_failing_opaquely(self) -> None:
        # Pushing needs both sides to have a remote, as a real product does.
        remotes = self.product.work / "remotes"
        self.product.git(self.product.work, "clone", "-q", "--bare", self.dir, str(remotes / "maelys-fixture.git"))
        self.product.git(self.product.dir, "remote", "add", "origin", str(remotes / "maelys-fixture.git"))
        self.migrate("--apply", "--push")
        # The pull request of that push is merged: maelys-docs carries the
        # prose on its default branch from now on.
        self.product.git(self.documents, "update-ref", "refs/heads/main", "refs/heads/migrate/maelys-fixture")
        # The same migration again: maelys-docs has it, so there is nothing to add.
        error = self.migrate("--apply", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("already carries this prose", error["message"])

    def test_nothing_leaves_the_machine_without_push(self) -> None:
        data = self.migrate("--apply")["data"]
        remote = self.product.git(self.documents, "for-each-ref", "--format=%(refname)")
        self.assertNotIn("migrate/maelys-fixture", remote)
        # Nor does it land beside the machine's own work: the kept copy goes
        # to the cache the caller names, which for a fixture is its own.
        kept = pathlib.Path(data["kept"])
        self.assertTrue(kept.is_relative_to(self.product.work), kept)
        self.assertEqual(sorted(entry.name for entry in kept.iterdir()), ["documents", "product"])


class DocsContractTest(unittest.TestCase):
    """docs/ holds what a machine writes and what LICENSING.md engages; prose moves."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)

    def tearDown(self) -> None:
        self.product.close()

    def notes(self) -> list[str]:
        return [check["message"] for check in self.product.json("check", self.dir)["data"]["checks"]
                if check["status"] == "note"]

    def test_prose_is_noted_with_its_destination_and_nothing_else_is(self) -> None:
        self.product.write("docs/architecture.md", "# Architecture\n\nProse.\n")
        self.product.write("docs/cli.md", "<!-- generated from describe; do not edit -->\n\n# CLI\n")
        self.product.write("docs/schema.json", '{"a": 1}\n')
        self.product.write("docs/other-generated.md", "<!-- GENERATED; do not edit -->\n\n# Other\n")
        self.product.run("adopt", self.dir, "--apply")
        notes = [note for note in self.notes() if "maelys-docs" in note]
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(notes[0].startswith("docs/architecture.md: prose belongs in"
                                            " maelys-docs/maelys-fixture/architecture.md"), notes[0])
        self.assertIn("migrate", notes[0])      # the note names the remedy

    def test_the_generated_mark_is_read_in_the_head_not_on_one_line(self) -> None:
        # The three spellings in the fleet, one of them under the title.
        self.product.write("docs/a.md", "<!-- GENERATED by maelys-cli-reference; do not edit manually. -->\n# A\n")
        self.product.write("docs/b.md", "# Configuration key reference\n\n"
                                        "<!-- Generated by tools/generate_config_reference.py; do not edit. -->\n")
        self.product.write("docs/c.md", "<!-- GENERATED by maelys-cli 0.5.19 (catalog); do not edit by hand. -->\n")
        # The word alone is not the mark: prose says "generated" all the time.
        self.product.write("docs/d.md", "# Design\n\nThe identifiers are generated at build time.\n")
        self.product.run("adopt", self.dir, "--apply")
        prose = [note.split(":")[0] for note in self.notes() if "maelys-docs" in note]
        self.assertEqual(prose, ["docs/d.md"])

    def test_a_document_that_is_not_utf_8_is_said_and_sorted_like_any_other(self) -> None:
        """A decoding error here ended every command that reads the declarations.

        What is asked of a document is in ASCII and in its first lines, so it
        is still answered: the prose is prose, to the strict contract too,
        and the generated file is not. Each is said not to be UTF-8.
        """
        (self.product.dir / "docs").mkdir()
        (self.product.dir / "docs" / "latin.md").write_bytes(b"# Caf\xe9\n\nProse.\n")
        (self.product.dir / "docs" / "made.md").write_bytes(b"<!-- GENERATED; do not edit -->\n\n# R\xe9f\xe9rence\n")
        self.product.write("docs/plain.md", "# Café\n\nProse.\n")
        self.product.run("adopt", self.dir, "--apply")
        notes = self.notes()
        self.assertEqual(sorted(note.split(":")[0] for note in notes if "is not UTF-8" in note),
                         ["docs/latin.md is not UTF-8", "docs/made.md is not UTF-8"])
        self.assertEqual(sorted(note.split(":")[0] for note in notes if "prose belongs in maelys-docs" in note),
                         ["docs/latin.md", "docs/plain.md"])
        strict = self.product.json("check", self.dir, "--docs-contract", expect=2)["data"]["conventions"]["violations"]
        self.assertEqual(sorted(violation.split(":")[0] for violation in strict), ["docs/latin.md", "docs/plain.md"])

    def test_a_document_licensing_engages_stays(self) -> None:
        self.product.write("docs/open-core.md", "# Open core\n\nProse, but engaged.\n")
        self.product.write("LICENSING.md", "# Licensing\n\nSee [open core](docs/open-core.md).\n")
        self.product.run("adopt", self.dir, "--apply")
        self.assertEqual([note for note in self.notes() if "maelys-docs" in note], [])

    def test_a_verified_reference_stays(self) -> None:
        """maelys-platform's sixth category, on its own condition: a reference
        a check of the repository reads against the code, which a private
        maelys-docs would take out of reach of that check."""
        self.product.write("docs/api-reference.md", "<!-- VERIFIED by make api-doc-check against the public API;"
                                                    " edit with the code. -->\n# API\n")
        # Naming a check without asking to be edited with the code is not the mark.
        self.product.write("docs/testing.md", "# Testing\n\nVerified by make check against every target.\n")
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("check", self.dir)["data"]
        self.assertEqual([note.split(":")[0] for note in self.notes() if "maelys-docs" in note], ["docs/testing.md"])
        self.assertIn("docs/api-reference.md is a reference make api-doc-check verifies against the code: it stays",
                      [check["message"] for check in data["checks"]])

    def test_prose_a_readme_links_is_named_and_never_refused(self) -> None:
        """check is offline: it sees the link, not the visibility nor a site,
        so the note says the rule and the strict contract asserts nothing."""
        for name in ("linked", "under", "mentioned", "absolute", "free"):
            self.product.write(f"docs/{'guides/' if name == 'under' else ''}{name}.md", f"# {name}\n")
        self.product.write("README.md", "# Fixture\n\n[Linked](./docs/linked.md#top) and [guides](docs/guides/).\n"
                           "Also `docs/mentioned.md`, in a sentence.\n\n"
                           "[abs]: https://github.com/maelys-dev/maelys-fixture/blob/main/docs/absolute.md\n")
        self.product.run("adopt", self.dir, "--apply")
        self.product.git(self.product.dir, "init", "-q")
        self.product.git(self.product.dir, "remote", "add", "origin", "https://github.com/maelys-dev/maelys-fixture.git")
        held = sorted(note.split(":")[0] for note in self.notes() if "README.md links it" in note)
        self.assertEqual(held, ["docs/absolute.md", "docs/guides/under.md", "docs/linked.md"])
        strict = self.product.json("check", self.dir, "--docs-contract", expect=2)["data"]["conventions"]["violations"]
        self.assertEqual(sorted(violation.split(":")[0] for violation in strict if "maelys-docs" in violation),
                         ["docs/free.md", "docs/mentioned.md"])

    def test_the_conditions_are_maelys_platforms(self) -> None:
        # Named, never guessed next door: a neighbour is whatever its
        # developer left there, which is the rule this socle holds itself to.
        named = os.environ.get("MAELYS_PLATFORM_DIR")
        platform = pathlib.Path(named) / "bin" / "maelys-platform" if named else None
        if not platform or not platform.is_file():
            self.skipTest("MAELYS_PLATFORM_DIR names no maelys-platform checkout")
        text = platform.read_text(encoding="utf-8")
        self.assertIn(PACKAGE.constants.VERIFIED_MARK.pattern, text)
        self.assertIn(PACKAGE.constants.README_LINK.pattern, text)

    def test_prose_is_a_note_by_default_and_a_violation_on_demand(self) -> None:
        self.product.write("docs/architecture.md", "# Architecture\n\nProse.\n")
        self.product.run("adopt", self.dir, "--apply")
        self.assertTrue(self.product.json("check", self.dir)["data"]["conventions"]["valid"])
        strict = self.product.json("check", self.dir, "--docs-contract", expect=2)["data"]
        self.assertFalse(strict["conventions"]["valid"])
        self.assertTrue(any(violation.startswith("docs/architecture.md: prose belongs in"
                                                  " maelys-docs/maelys-fixture/architecture.md")
                            for violation in strict["conventions"]["violations"]),
                        strict["conventions"]["violations"])

    def test_the_earlier_reference_paths_are_named_with_their_git_mv(self) -> None:
        self.product.write("docs/cli-reference.md", "<!-- GENERATED; do not edit -->\n\n# CLI\n")
        self.product.run("adopt", self.dir, "--apply")
        note = [note for note in self.notes() if "docs/cli-reference.md" in note]
        self.assertEqual(len(note), 1, self.notes())
        self.assertIn("git mv docs/cli-reference.md docs/cli.md", note[0])
        strict = self.product.json("check", self.dir, "--docs-contract", expect=2)["data"]
        self.assertTrue(any("docs/cli-reference.md" in violation for violation in strict["conventions"]["violations"]))

    RECORDING_GENERATOR = (
        "import pathlib, sys\n"
        "arguments = sys.argv[1:]\n"
        "markdown = pathlib.Path(arguments[arguments.index('--markdown') + 1])\n"
        "contract = pathlib.Path(arguments[arguments.index('--json') + 1])\n"
        "build = arguments[arguments.index('--build') + 1]\n"
        "rest = arguments[arguments.index('--json') + 2:]\n"
        "markdown.write_text('<!-- generated; do not edit -->\\n\\n# CLI\\n\\nbuild=%s rest=%s\\n'\n"
        "                    % (pathlib.Path(build).name, ' '.join(rest)))\n"
        "contract.write_text('{}\\n')\n")

    def with_a_command_line(self, generator: str | None = None) -> None:
        """A product whose command line is built on the framework pins maelys-cli.

        The generator is maelys-cli's; a checkout beside the product at the
        pinned commit stands in for it, as checkout-dependency.sh leaves one.
        """
        self.product.write("docs/cli.md", "<!-- generated; do not edit -->\n\n# CLI\n")
        commit = "c" * 40
        if generator is not None:
            checkout = self.product.work / "maelys-cli"
            (checkout / "tools").mkdir(parents=True, exist_ok=True)
            (checkout / "tools" / "generate_cli_reference.py").write_text(generator, encoding="utf-8")
            self.product.git(checkout, "init", "-q")
            self.product.git(checkout, "add", "-A")
            self.product.git(checkout, "commit", "-q", "-m", "generator")
            commit = self.product.git(checkout, "rev-parse", "HEAD")
        self.product.write("dependencies/maelys-cli.pin", f"v0.5.19\n{commit}\n")

    def test_the_socle_generates_the_reference_itself(self) -> None:
        self.with_a_command_line(self.RECORDING_GENERATOR)
        data = self.product.json("adopt", self.dir, "--apply")["data"]
        written = {entry["path"] for entry in data["files"]}
        self.assertIn("docs/cli.md", written)
        self.assertIn("docs/cli-contract.json", written)
        # No rule, no path and no drift check of its own: nothing to call.
        self.assertNotIn("scripts/render-cli-reference.sh", written)
        self.assertFalse((self.product.dir / "scripts" / "render-cli-reference.sh").exists())
        # The programs default to the product's commands, its libraries aside.
        self.assertIn("build=bin rest=maelys-fixture", self.product.read("docs/cli.md"))
        self.assertTrue(self.product.json("check", self.dir)["data"]["valid"])

    def test_declared_programs_and_flags_replace_a_makefile_variable(self) -> None:
        self.with_a_command_line(self.RECORDING_GENERATOR)
        self.product.write("docs/cli.reference",
                           "# what this product's reference needs\n"
                           "[programs]\nmaelys\nmaelys-hello\n\n"
                           "[flags]\n--neutral-availability unpack-rootfs\n")
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn("rest=--neutral-availability unpack-rootfs maelys maelys-hello",
                      self.product.read("docs/cli.md"))

    def test_the_framework_itself_carries_the_generator_instead_of_pinning_it(self) -> None:
        # maelys-cli holds tools/generate_cli_reference.py; it is held to the
        # same rule as the products it serves, with no pin to itself.
        self.product.write("docs/cli.md", "<!-- generated; do not edit -->\n\n# CLI\n")
        self.product.write("tools/generate_cli_reference.py", self.RECORDING_GENERATOR)
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn("build=bin rest=maelys-fixture", self.product.read("docs/cli.md"))
        self.assertTrue(self.product.json("check", self.dir)["data"]["valid"])

    def test_the_build_directory_is_declared_not_guessed(self) -> None:
        self.with_a_command_line(self.RECORDING_GENERATOR)
        self.product.write("docs/cli.reference", "[build]\nbuild/release/bin\n")
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn("build=bin", self.product.read("docs/cli.md"))
        data = self.product.json("adopt", self.dir)["data"]
        self.assertTrue(any(entry["path"] == "docs/cli.md" for entry in data["files"]))
        for bad in ("[build]\n/etc\n", "[build]\n../elsewhere\n", "[build]\nbuild/a\nbuild/a\n"):
            self.product.write("docs/cli.reference", bad)
            refused = self.product.json("check", self.dir, expect=2)["data"]
            self.assertTrue(any("docs/cli.reference" in violation
                                for violation in refused["conventions"]["violations"]), bad)

    def test_a_build_tree_per_platform_names_every_one_of_them(self) -> None:
        """One directory made the note certain on every machine but one.

        maelys-oci declares build/linux-x86_64/release/bin; on a Mac the
        socle printed "the generator did not run here" at every adopt and
        every check, which is a note that stops being read. The first
        directory holding the programs is used -- not the first that
        exists, since a machine may carry a cross-compiled tree it cannot
        run.
        """
        self.with_a_command_line(self.RECORDING_GENERATOR)
        self.product.write("docs/cli.reference",
                           "[build]\nbuild/linux-x86_64/release/bin\nbuild/macos-arm64/release/bin\n")
        here = self.product.dir / "build" / "macos-arm64" / "release" / "bin"
        here.mkdir(parents=True)
        (here / "maelys-fixture").write_text("#!/bin/sh\nexit 0\n")
        (here / "maelys-fixture").chmod(0o755)
        # The cross-compiled tree exists and holds nothing runnable here.
        (self.product.dir / "build" / "linux-x86_64" / "release" / "bin").mkdir(parents=True)
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn("build=bin", self.product.read("docs/cli.md"))
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["conventions"]["valid"], data["conventions"]["violations"])

    def test_the_note_says_which_directories_were_tried(self) -> None:
        # A generator that refuses, which is what an unbuilt product's does.
        self.with_a_command_line("import sys\nsys.exit(1)\n")
        self.product.write("docs/cli.reference", "[build]\nbuild/a/bin\nbuild/b/bin\n")
        self.product.run("adopt", self.dir, "--apply")
        notes = [check["message"] for check in self.product.json("check", self.dir)["data"]["checks"]
                 if check["status"] == "note" and "did not run here" in check["message"]]
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("[build] named build/a/bin, build/b/bin", notes[0])

    def test_a_malformed_declaration_is_refused(self) -> None:
        self.with_a_command_line(self.RECORDING_GENERATOR)
        self.product.write("docs/cli.reference", "[targets]\nmaelys\n")
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertTrue(any("docs/cli.reference" in violation for violation in data["conventions"]["violations"]))

    def test_a_stale_reference_is_a_drift(self) -> None:
        self.with_a_command_line(self.RECORDING_GENERATOR)
        self.product.run("adopt", self.dir, "--apply")
        self.product.write("docs/cli.md", "<!-- generated; do not edit -->\n\n# CLI stale\n")
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertIn("docs/cli.md: update", data["conventions"]["violations"])

    def test_an_unavailable_generator_leaves_the_reference_alone(self) -> None:
        self.with_a_command_line()      # no maelys-cli at the pinned commit
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["valid"], data["violations"])
        self.assertTrue(any("maelys-cli is not available" in check["message"] for check in data["checks"]))
        self.assertEqual(self.product.read("docs/cli.md"), "<!-- generated; do not edit -->\n\n# CLI\n")

    def test_a_library_is_told_nothing_about_a_reference_it_cannot_have(self) -> None:
        # Everything this fixture publishes becomes a library: no command, so
        # no reference, and no note asking for one.
        for name in ("maelys-fixture", "libmaelys-fixture"):
            (self.product.dir / "packaging" / "homebrew" / f"{name}.rb.in").unlink()
        self.product.write("packaging/homebrew/libmaelys-fixture.rb.in", "class LibmaelysFixture < Formula\nend\n")
        self.product.run("adopt", self.dir, "--apply")
        self.assertEqual([note for note in self.notes() if "cli.md" in note], [])

    def test_a_product_without_a_framework_command_line_generates_nothing(self) -> None:
        self.product.write("docs/cli.md", "<!-- generated; do not edit -->\n\n# CLI\n")
        data = self.product.json("adopt", self.dir)["data"]
        self.assertNotIn("docs/cli-contract.json", {entry["path"] for entry in data["files"]})


COMING_NOTE = ("coming in maelys-release " + PACKAGE.reading.COMING[0][0] + ": " + PACKAGE.reading.COMING[0][2]) \
    if PACKAGE.reading.COMING else ""


class GoldenTest(unittest.TestCase):
    """The text a human reads, in full: check conformant, check drifting, preflight not ready."""

    CONTRACT = textwrap.dedent("""\
        ok       VERSION file
        ok       scripts/package-release.sh TARGET writing dist/
        ok       CHANGELOG.md
        ok       CHANGELOG.md has a dated ## 1.2.3 entry
        ok       Homebrew formula templates: libmaelys-fixture maelys-fixture
        ok       pinned dependencies: maelys-system
        ok       .github/workflows/ci.yml calls check-product.yml of the socle
        ok       dependencies/packages: linux [pkg-config libjansson-dev] macos [jansson]
        ok       maelys-release.conf [dependencies] apart: the pins are materialised under $MAELYS_DEPENDENCIES_DIR, never beside the product
        note     no fuzzing detected by the conventions: neither tests/fuzz/ nor fuzz/ exists, and no job of .github/workflows/ci.yml runs a fuzz target
        note     neither a name nor an address is set here: git writes into each commit this account's name as the system holds it, and an address it composes from the login and this machine's name where it can, and a push publishes both. They are their author's to set, in the author's own git configuration, before the next commit: user.name and user.email -- on GitHub, the account's noreply address (ID+LOGIN@users.noreply.github.com) names no machine
        """) + ("note     " + COMING_NOTE + "\n" if COMING_NOTE else "") + (
        # The one line that depends on where the test runs: whether this
        # machine has a name specific enough to look for is the machine's
        # answer, asked here the way `check` asks it.
        "ok       privacy: 18 of 18 files read, every file since this is not a git repository;"
        f" {PACKAGE.privacy.read_local().says()}; nothing found\n")
    # The fixture is a directory with no git identity anywhere, which is what
    # the address note of CONTRACT reads: the text a human reads there, in full.
    FILES = textwrap.dedent("""\
        same     .github/workflows/release.yml
        same     scripts/checkout-dependency.sh
        same     scripts/checkout-dependencies.sh
        same     AGENTS.md
        same     CLAUDE.md
        same     .claude/skills/maelys-release/SKILL.md
        same     .github/workflows/ci.yml
        """)
    VERDICTS = "verdict  conventions: ok\nverdict  release mechanism: ok\n"

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.run("adopt", self.dir, "--apply")

    def tearDown(self) -> None:
        self.product.close()

    def test_check_conformant(self) -> None:
        completed = self.product.run("check", self.dir)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(completed.stdout, self.CONTRACT + self.FILES + self.VERDICTS
                         + "check: maelys-fixture is on maelys-release v9.9.9\n")

    def test_check_drifting(self) -> None:
        """The whole answer, not the word "update".

        `check` computes the diff either way and the JSON has always carried
        it; the text printed the action and threw the rest, so a product
        that declared something without adopting again read a FAIL naming a
        file and nothing about the lines in it. maelys-egress read that.
        """
        with (self.product.dir / ".github" / "workflows" / "release.yml").open("a") as workflow:
            workflow.write("\n# edited\n")
        completed = self.product.run("check", self.dir, expect=2)
        self.assertEqual(completed.stderr, "")
        drifted = textwrap.dedent("""\
            update   .github/workflows/release.yml [prose]
                     --- .github/workflows/release.yml
                     +++ .github/workflows/release.yml
                     @@ -63,5 +63,3 @@
                          secrets:
                            tap_token: ${{ secrets.HOMEBREW_TAP_TOKEN }}
                            tap_signing_key: ${{ secrets.HOMEBREW_TAP_SIGNING_KEY }}
                     -
                     -# edited
            """)
        self.assertEqual(completed.stdout, self.CONTRACT
                         + self.FILES.replace("same     .github/workflows/release.yml\n", drifted)
                         # Only a comment moved, and the line above the verdict says so.
                         + "touches  1 prose: 'mechanism' changes what runs, 'pin' only the socle commit a"
                           " workflow names, 'prose' only text and comments\n"
                         + self.VERDICTS.replace("release mechanism: ok", "release mechanism: FAIL")
                         + f"write    'maelys-release adopt {self.product.dir.resolve()} --apply'"
                           " writes .github/workflows/release.yml\n"
                         + "check: maelys-fixture drifts from maelys-release v9.9.9\n")

    def test_the_half_adoption_says_which_lines_and_which_command(self) -> None:
        """Declare, then check: the order maelys-egress followed, and ours.

        adopt, read what the socle advises, declare it -- and the
        declaration changes what the generated files must hold, so the
        natural order ends on a FAIL that named a file and no more. The
        product had no way to see that its three sibling checkouts were
        the thing to replace.
        """
        # The state the order leaves: release.yml was generated before the
        # declaration, so it still clones a sibling per pin while the
        # declaration says the build reads a root.
        workflow = self.product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(workflow.read_text().replace(
            '        sh scripts/checkout-dependencies.sh "$RUNNER_TEMP/dependencies" >>"$GITHUB_ENV"',
            "        sh scripts/checkout-dependency.sh maelys-system"), encoding="utf-8")
        completed = self.product.run("check", self.dir, expect=2)
        self.assertIn("-        sh scripts/checkout-dependency.sh maelys-system", completed.stdout)
        self.assertIn('+        sh scripts/checkout-dependencies.sh "$RUNNER_TEMP/dependencies"', completed.stdout)
        self.assertIn(f"'maelys-release adopt {self.product.dir.resolve()} --apply'", completed.stdout)

    def test_check_pinned_elsewhere(self) -> None:
        """A product behind its socle is told which file moved, and how.

        This branch used to answer one sentence and no file: an editorial
        pass on a managed block and a fix to the release mechanism read
        identically, and the product had to adopt to find out which it was.
        The plan is not drift -- the product is conformant to the socle it
        pins -- so it is shown beside the verdict and counted as nothing.
        """
        workflow = self.product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(workflow.read_text().replace("release.yml@" + "f" * 40 + " # v9.9.9",
                                                         "release.yml@" + "0" * 40 + " # v0.0.0"))
        completed = self.product.run("check", self.dir, expect=2)
        self.assertIn("not a drift against the socle this product pins", completed.stdout)
        # Only the commit it names moved: a pin, which a reader knows
        # without reading the diff below.
        self.assertIn("update   .github/workflows/release.yml [pin]", completed.stdout)
        self.assertIn("touches  1 pin:", completed.stdout)
        self.assertIn("-    uses: maelys-dev/maelys-release/.github/workflows/release.yml@" + "0" * 40,
                      completed.stdout)
        self.assertIn("+    uses: maelys-dev/maelys-release/.github/workflows/release.yml@" + "f" * 40,
                      completed.stdout)
        self.assertIn("says what each asks of a product", completed.stdout)
        self.assertIn("drift    maelys-fixture pins maelys-release v0.0.0 (0000000) but this is v9.9.9 (fffffff)",
                      completed.stdout)
        self.assertTrue(completed.stdout.endswith("check: maelys-fixture drifts from maelys-release v9.9.9\n"))
        # The files of a socle ahead are not violations: the product is
        # conformant to what it pins.
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertEqual(data["violations"],
                         [violation for violation in data["violations"] if "pins maelys-release" in violation])

    def test_preflight_not_ready(self) -> None:
        product = self.product
        product.git(product.dir, "init", "-q")
        product.git(product.dir, "add", "-A")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        completed = product.run("preflight", self.dir, expect=2)
        self.assertEqual(completed.stderr, "")
        # This fixture is a repository, where the other two are directories:
        # git names the files that hold a shape, and the line counts them.
        contract = (self.CONTRACT[:self.CONTRACT.rindex("ok       privacy:")]
                    + "ok       " + PACKAGE.privacy.check_tree(self.product.dir)[0][0][1] + "\n")
        self.assertRegex(contract, r"privacy: 18 of 18 tracked files searched for the shapes of six families,"
                                   r" and (the [0-9]+ that held one read|none held one); ")
        self.assertEqual(completed.stdout, contract + self.FILES + self.VERDICTS + textwrap.dedent("""\
            check: maelys-fixture is on maelys-release v9.9.9
            FAIL     tag.gpgsign is not true: the signer sets it to true themselves; anyone else leaves it
            FAIL     user.signingkey is not set (gpg.format = openpgp): a release is signed with an ssh key that allowed-signers names and that the signer's GitHub account holds as a signing key. gpg.format and user.signingkey are the signer's own to set; anyone else leaves them
            note     no v* tag yet
            ok       tag v1.2.3 is free
            ok       libmaelys-fixture renders from its template and passes brew style
            ok       maelys-fixture renders from its template and passes brew style
            note     origin is not on GitHub: release environment not checked
            preflight: maelys-fixture is not ready to tag
            """))

    def test_texts_carry_no_socle_version(self) -> None:
        for name in ("AGENTS.md", "CLAUDE.md", ".claude/skills/maelys-release/SKILL.md", "scripts/checkout-dependency.sh"):
            text = self.product.read(name)
            self.assertNotIn("v9.9.9", text, name)
            self.assertNotIn((ROOT / "VERSION").read_text().strip(), text, name)


class PreflightTest(unittest.TestCase):
    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.run("adopt", self.dir, "--apply")
        self.product.git(self.product.dir, "init", "-q")
        self.product.git(self.product.dir, "add", "-A")
        self.product.git(self.product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")

    def tearDown(self) -> None:
        self.product.close()

    def preflight(self, expect: int) -> dict:
        return self.product.json("preflight", self.dir, expect=expect)["data"]

    def test_signing_configuration_and_tags(self) -> None:
        product = self.product
        data = self.preflight(2)
        self.assertFalse(data["ready"])
        self.assertTrue(any("tag.gpgsign" in item["message"] for item in data["preflight"] if item["status"] == "fail"))
        product.git(product.dir, "config", "tag.gpgsign", "true")
        product.git(product.dir, "config", "gpg.format", "ssh")
        key = product.work / "signing-key"
        product.git(product.dir, "config", "user.signingkey", str(key))
        data = self.preflight(0)
        self.assertTrue(data["ready"])
        self.assertIn("no v* tag yet", [item["message"] for item in data["preflight"]])
        self.assertIn("preflight: maelys-fixture is ready to tag", product.run("preflight", self.dir).stdout)
        product.git(product.dir, "-c", "tag.gpgsign=false", "tag", "v1.0.0")
        self.assertTrue(any("lightweight" in item["message"] for item in self.preflight(2)["preflight"]))
        product.git(product.dir, "tag", "-d", "v1.0.0")
        product.git(product.dir, "-c", "tag.gpgsign=false", "tag", "-a", "v1.0.0", "-m", "unsigned")
        self.assertTrue(any("not signed" in item["message"] for item in self.preflight(2)["preflight"]))
        product.git(product.dir, "tag", "-d", "v1.0.0")
        if shutil.which("ssh-keygen"):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
            # A key the fleet does not name is preflight's business too: it
            # says so here, before there is a tag to refuse.
            unnamed = self.preflight(2)["preflight"]
            self.assertTrue(any("is not named in" in item["message"] for item in unnamed
                                if item["status"] == "fail"), unnamed)
            product.name_signing_key(key)
            product.git(product.dir, "tag", "-s", "v1.0.0", "-m", "signed")
            self.assertTrue(self.preflight(0)["ready"])
            product.git(product.dir, "-c", "tag.gpgsign=false", "tag", "v1.2.3")
            self.assertTrue(any("already exists" in item["message"] for item in self.preflight(2)["preflight"]))

    def test_drift_stops_preflight(self) -> None:
        (self.product.dir / "VERSION").write_text("9.9.9\n")
        data = self.preflight(2)
        self.assertFalse(data["valid"])
        self.assertEqual(data["preflight"], [])


class CutTest(unittest.TestCase):
    """The gate `cut` holds before it writes anything.

    The command's middle is GitHub's — a pull request, its checks and its
    merge — so what is tested here is everything that happens before the
    first push and the reading of a changelog, which is where a release
    goes wrong on a laptop.
    """

    ISOLATE = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM")

    class Stub:
        """An invocation of the framework, reduced to what cut reads of it."""

        def __init__(self, **options) -> None:
            self.options = options
            self.format = "json"

        def flag(self, name: str) -> bool:
            return bool(self.options.get(name, False))

        def option(self, name: str, default=None):
            return self.options.get(name, default)

    def setUp(self) -> None:
        self.product = Product()
        self.dir = self.product.dir
        self.product.run("adopt", str(self.dir), "--apply")
        self.product.git(self.dir, "init", "-q")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        # An origin, so the plan path reaches the gate: cut fetches the base
        # branch and refuses a HEAD that is not level with it.
        self.origin = self.product.work / "origin.git"
        self.product.git(self.product.work, "init", "-q", "--bare", str(self.origin))
        self.product.git(self.dir, "config", "user.name", "test")
        self.product.git(self.dir, "config", "user.email", "test@example.invalid")
        self.product.git(self.dir, "remote", "add", "origin", str(self.origin))
        self.product.git(self.dir, "push", "-q", "origin", "main")
        # These tests call the module in process: the host's git
        # configuration must not decide whether the gate passes.
        self.saved = {name: os.environ.get(name) for name in self.ISOLATE}
        os.environ.update({"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
                           "GIT_CONFIG_NOSYSTEM": "1"})
        self.log = open(self.product.work / "cut.log", "w", encoding="utf-8")

    def tearDown(self) -> None:
        self.log.close()
        for name, value in self.saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        self.product.close()

    def declarations(self, mechanism: str = "custom"):
        return PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.dir, "maelys-fixture", mechanism)

    def cut(self, version: str = "1.3.0", **options):
        data = {"mode": "apply" if options.get("--apply") else "plan", "stage": "open",
                "product": "maelys-fixture", "project": str(self.dir),
                "repository": "maelys-dev/maelys-fixture", "version": version, "tag": f"v{version}",
                "branch": f"release/v{version}", "base": "main", "gate": [], "checks": [], "ready": False}
        # A real stream: cut hands the verify command's output straight to
        # this file descriptor, so an operator watching a long `make check`
        # sees it as it runs rather than at the end.
        return PACKAGE.cut.cut_open(self.Stub(**options), self.declarations(), data, self.log, 1, 1,
                               self.product.signers)

    def refusal(self, version: str = "1.3.0", **options) -> maelys_cli.Failure:
        with self.assertRaises(maelys_cli.Failure) as raised:
            self.cut(version, **options)
        return raised.exception

    def test_a_published_version_is_never_cut_twice(self) -> None:
        # No tag names 1.2.3 yet: the hint says VERSION was never published
        # and what to set -- a scaffold said 0.1.0 and its first cut of
        # 0.1.0 was refused on the pilot, with the hint of a published one.
        for version in ("1.2.3", "1.2.2"):
            failure = self.refusal(version)
            self.assertEqual(failure.code, "VALIDATION_FAILED")
            self.assertIn("1.2.3", failure.message)
            self.assertIn("No tag v1.2.3 exists", failure.hint)
        self.product.git(self.dir, "tag", "v1.2.3")
        failure = self.refusal("1.2.3")
        self.assertIn("never cut twice", failure.hint)
        self.assertNotIn("No tag", failure.hint)

    def test_only_the_bump_may_be_uncommitted(self) -> None:
        self.product.write("AGENTS.md", "# Agent instructions\n\nEdited.\n")
        failure = self.refusal()
        self.assertEqual(failure.code, "PRECONDITION_FAILED")
        self.assertIn("AGENTS.md", failure.message)
        # The bump itself is exactly what cut expects to find in progress.
        self.product.git(self.dir, "checkout", "--", "AGENTS.md")
        self.product.write("CHANGELOG.md", self.product.read("CHANGELOG.md") + "\n")
        self.assertIn("no dated entry", self.refusal().message)

    def test_the_changelog_entry_is_required_and_never_future_dated(self) -> None:
        self.assertIn("no dated entry", self.refusal().message)
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2999-01-01\n\n- Later.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        failure = self.refusal()
        self.assertEqual(failure.code, "VALIDATION_FAILED")
        self.assertIn("2999-01-01", failure.message)

    def test_a_release_is_not_cut_from_a_branch(self) -> None:
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "switch", "-q", "-c", "work")
        failure = self.refusal()
        self.assertEqual(failure.code, "PRECONDITION_FAILED")
        self.assertIn("HEAD is on work", failure.message)

    def test_the_gate_reads_the_signing_configuration_of_this_checkout(self) -> None:
        gate = PACKAGE.cut.cut_gate(self.declarations(), "1.3.0", self.product.signers)
        self.assertTrue(any(status == "fail" and "tag.gpgsign" in message for status, message in gate))
        self.product.git(self.dir, "config", "tag.gpgsign", "true")
        self.product.git(self.dir, "config", "gpg.format", "ssh")
        self.product.git(self.dir, "config", "user.signingkey", str(self.product.work / "signing-key"))
        gate = PACKAGE.cut.cut_gate(self.declarations(), "1.3.0", self.product.signers)
        self.assertEqual([status for status, _ in gate if status == "fail"], [])
        self.assertIn("tag v1.3.0 is free", [message for _, message in gate])
        # A repository the socle does not release has no release environment
        # to read, and the gate must not invent one for it.
        self.assertEqual([message for _, message in gate if "environment" in message], [])

    def test_the_changelog_entry_is_read_in_the_worktree_and_at_a_commit(self) -> None:
        self.assertEqual(PACKAGE.cut.changelog_entry(self.dir, "1.2.3"), ("2026-09-03", "- Something."))
        self.assertEqual(PACKAGE.cut.changelog_entry(self.dir, "9.9.9"), ("", ""))
        self.product.write("CHANGELOG.md", "# Changelog\n\n## 1.2.3 — 2026-09-04\n\n- Rewritten.\n")
        self.assertEqual(PACKAGE.cut.changelog_entry(self.dir, "1.2.3")[0], "2026-09-04")
        self.assertEqual(PACKAGE.cut.changelog_entry(self.dir, "1.2.3", at="HEAD")[0], "2026-09-03")

    def test_a_check_that_skipped_is_not_a_refusal_and_no_check_is_not_a_pass(self) -> None:
        data = {"project": "/p", "version": "1.3.0", "branch": "release/v1.3.0", "gate": [],
                "pullRequest": {"number": 1, "url": "https://example.invalid/1", "state": "OPEN"}}
        decl = PACKAGE.declarations.Declarations(self.dir, "p", "custom")
        green = [{"name": "check", "status": "completed", "conclusion": "success"},
                 {"name": "package", "status": "completed", "conclusion": "skipped"},
                 {"name": "lint", "status": "completed", "conclusion": "neutral"}]
        self.assertEqual(PACKAGE.cut.cut_report(decl, dict(data, gate=[]), green)[1], maelys_cli.EXIT_OK)
        red = green + [{"name": "fuzz", "status": "completed", "conclusion": "cancelled"}]
        self.assertEqual(PACKAGE.cut.cut_report(decl, dict(data, gate=[]), red)[1], maelys_cli.EXIT_VIOLATIONS)
        # A commit with no check at all has not passed: it has not been read.
        empty, code = PACKAGE.cut.cut_report(decl, dict(data, gate=[]), [])
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS)
        self.assertFalse(empty["ready"])
        self.assertIn("no check is registered", empty["gate"][0]["message"])

    def test_the_plan_names_the_command_that_applies_it(self) -> None:
        """A plan that does not say what to run next is a plan a reader has to
        remember. 0.34.0 shipped without this line and nothing caught it."""
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "config", "tag.gpgsign", "true")
        self.product.git(self.dir, "config", "gpg.format", "ssh")
        self.product.git(self.dir, "config", "user.signingkey", str(self.product.work / "signing-key"))
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_OK)
        self.assertEqual(data["next"], f"maelys-release cut {self.dir} 1.3.0 --apply")

    def only_workflow(self, event: str) -> None:
        """The fixture's workflows replaced by one that `event` alone starts, committed and level with origin."""
        for path in (self.dir / ".github" / "workflows").glob("*.yml"):
            path.unlink()
        self.product.write(".github/workflows/ci.yml", f"name: ci\non:\n  {event}:\njobs:\n"
                           "  check:\n    runs-on: ubuntu-26.04\n    steps:\n      - run: make check\n")
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-qm", "one workflow")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        self.product.git(self.dir, "config", "tag.gpgsign", "true")
        self.product.git(self.dir, "config", "gpg.format", "ssh")
        self.product.git(self.dir, "config", "user.signingkey", str(self.product.work / "signing-key"))

    def test_a_ci_started_by_hand_is_noted_and_does_not_stop_the_plan(self) -> None:
        self.only_workflow("workflow_dispatch")
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertTrue(data["ready"])
        self.assertEqual([entry["status"] for entry in data["gate"] if "a hand can start it" in entry["message"]],
                         ["note", "note"])

    def test_the_plan_refuses_a_ci_that_nothing_starts(self) -> None:
        """--apply waited thirty minutes for a check that could not come. The plan says it."""
        self.only_workflow("workflow_call")
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS, data)
        self.assertFalse(data["ready"])
        refused = [entry["message"] for entry in data["gate"] if entry["status"] == "fail"]
        self.assertEqual([message.split(":")[0] for message in refused],
                         ["no workflow of .github/workflows starts on the release commit",
                          "no workflow of .github/workflows starts on the merge commit"])
        self.assertNotIn("next", data)

    def test_apply_refuses_it_before_anything_is_written(self) -> None:
        self.only_workflow("workflow_call")
        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS, data)
        refused = [entry["message"].split(":")[0] for entry in data["gate"] if entry["status"] == "fail"]
        self.assertEqual(refused, ["no workflow of .github/workflows starts on the release commit",
                                   "no workflow of .github/workflows starts on the merge commit"])
        self.assertEqual((self.dir / "VERSION").read_text(encoding="utf-8").strip(), "1.2.3")
        self.assertEqual(self.product.git(self.dir, "branch", "--list", "release/v1.3.0"), "")
        self.assertNotIn("commit", data)

    def test_the_adopted_ci_starts_on_both_commits(self) -> None:
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        data, _ = self.cut()
        started = [entry["message"] for entry in data["gate"] if " starts on the " in entry["message"]]
        self.assertEqual([entry["status"] for entry in data["gate"] if entry["message"] in started], ["ok", "ok"])
        self.assertTrue(started[0].startswith("ci.yml starts on the release commit"), started)

    def test_the_gate_names_the_product_own_verify_command(self) -> None:
        """A product's release gates are declared once and held at both ends:
        cut runs scripts/verify-release.sh before it writes anything."""
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "config", "tag.gpgsign", "true")
        self.product.git(self.dir, "config", "gpg.format", "ssh")
        self.product.git(self.dir, "config", "user.signingkey", str(self.product.work / "signing-key"))
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_OK)
        self.assertTrue(data["ready"])
        self.assertEqual([item for item in data["gate"] if "verify-release" in item["message"]], [])
        self.product.write("scripts/verify-release.sh", "#!/bin/sh\nexit 0\n", executable=True)
        data, code = self.cut()
        noted = [item["message"] for item in data["gate"] if "verify-release" in item["message"]]
        self.assertEqual(len(noted), 1, data["gate"])
        self.assertNotIn("TARGET", noted[0])           # the host's own target, not the placeholder
        self.assertIn("before writing anything", noted[0])

    def test_check_reads_the_after_version_command(self) -> None:
        self.product.write("maelys-release.conf", "[cut]\nafter-version bash scripts/header.sh\n" + APART)
        messages = self.product.json("check", str(self.dir), expect=2)["data"]["conventions"]["violations"]
        self.assertTrue(any("scripts/header.sh" in message and "does not carry" in message
                            for message in messages), messages)
        self.product.write("scripts/header.sh", "#!/bin/sh\nexit 0\n", executable=True)
        data = self.product.json("check", str(self.dir))["data"]
        self.assertTrue(data["conventions"]["valid"])
        self.assertTrue(any("after-version: bash scripts/header.sh" in check["message"]
                            for check in data["checks"]))

    def test_the_worktree_snapshot_separates_tracked_from_untracked(self) -> None:
        """The two status columns are the answer, and the first is often a
        space: a stripped line loses the first character of the path."""
        self.product.write("AGENTS.md", "# Agent instructions\n\nEdited.\n")
        self.product.write("scripts/new-file.sh", "#!/bin/sh\n")
        paths = PACKAGE.cut.worktree_paths(self.dir)
        self.assertEqual(paths.get("AGENTS.md"), " M")
        self.assertEqual(paths.get("scripts/new-file.sh"), "??")

    CHECK_RUNS = ('{"total_count":1,"check_runs":'
                  '[{"name":"check","status":"completed","conclusion":"success"}]}')

    def fake_gh(self) -> None:
        """A gh that answers exactly what the first stop asks of it.

        The first stop is the part of cut that writes: a signed commit, a
        push, a pull request and the wait. Everything but GitHub is real
        here — a bare repository is the origin, the commit is signed with a
        generated key — so what the test exercises is the sequence itself.
        """
        directory = self.product.work / "fake-bin"
        directory.mkdir(exist_ok=True)
        script = directory / "gh"
        script.write_text(
            "#!/bin/sh\n"
            "here=$(dirname \"$0\")\n"
            "case \"$1\" in\n"
            # What GitHub says of one commit is a file a test writes; absent,
            # the answer carries no verification, as from a GitHub that did
            # not say. The pull requests of a branch are a file too.
            "api) case \"$2\" in\n"
            "      */check-runs*) printf '%s' '" + self.CHECK_RUNS + "' ;;\n"
            "      repos/*/commits/*) cat \"$here/commit.json\" 2>/dev/null"
            " || printf '%s' '" + self.CHECK_RUNS + "' ;;\n"
            "      *) printf '%s' '" + self.CHECK_RUNS + "' ;;\n"
            "    esac ;;\n"
            "pr) case \"$2\" in\n"
            # The body is kept where a test can read what the reviewer will.
            "      create) while [ $# -gt 0 ]; do\n"
            "                [ \"$1\" = --body-file ] && cp \"$2\" \"$here/body.md\"; shift\n"
            "              done\n"
            "              echo 'https://example.invalid/pull/1' ;;\n"
            "      view) echo '{\"number\":1,\"url\":\"https://example.invalid/pull/1\",\"state\":\"OPEN\"}' ;;\n"
            "      list) cat \"$here/pulls.json\" 2>/dev/null || echo '[]' ;;\n"
            "      *) exit 1 ;;\n"
            "    esac ;;\n"
            "*) exit 1 ;;\n"
            "esac\n", encoding="utf-8")
        script.chmod(0o755)
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = f"{directory}:{os.environ['PATH']}"
        os.environ["_MAELYS_RELEASE_TEST_GH"] = str(script)
        self.addCleanup(os.environ.pop, "_MAELYS_RELEASE_TEST_GH", None)

    def signing_key(self) -> bool:
        if not shutil.which("ssh-keygen"):
            return False
        key = self.product.work / "signing-key"
        if not key.is_file():
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        # The fleet names it, as it names the operator's: cut refuses a key
        # its allowed signers do not hold, and that refusal has its own test.
        self.product.name_signing_key(key)
        self.product.git(self.dir, "config", "tag.gpgsign", "true")
        self.product.git(self.dir, "config", "gpg.format", "ssh")
        self.product.git(self.dir, "config", "user.signingkey", str(key))
        return True

    def test_the_first_stop_commits_what_after_version_regenerated(self) -> None:
        """A version materialised twice: without this the bump commit is red
        by construction, and the wait could never see it green."""
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.write("include/version.h", '#define VERSION "1.2.3"\n')
        self.product.write("scripts/header.sh",
                           '#!/bin/sh\nprintf \'#define VERSION "%s"\\n\' "$(cat VERSION)" >include/version.h\n',
                           executable=True)
        self.product.write("scripts/verify-release.sh", "#!/bin/sh\ntouch verified\n", executable=True)
        self.product.write("maelys-release.conf", "[cut]\nafter-version sh scripts/header.sh\n" + APART)
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "a version in two files")
        self.product.git(self.dir, "push", "-q", "origin", "main")

        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertTrue(data["ready"])
        self.assertEqual(data["regenerated"], ["include/version.h"])
        # The declared gate ran before anything was written.
        self.assertTrue((self.dir / "verified").is_file())
        # One commit, on the release branch, carrying both files and signed.
        self.assertEqual(self.product.git(self.dir, "rev-parse", "--abbrev-ref", "HEAD"), "release/v1.3.0")
        self.assertEqual(self.product.read("include/version.h"), '#define VERSION "1.3.0"\n')
        committed = self.product.git(self.dir, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(sorted(committed), ["VERSION", "include/version.h"])
        self.assertIn("SIGNATURE", self.product.git(self.dir, "cat-file", "-p", "HEAD"))
        # The worktree is clean: nothing the command touched was left behind.
        self.assertEqual([path for path, code in PACKAGE.cut.worktree_paths(self.dir).items() if code != "??"], [])

    def github_says(self, verified: bool, reason: str) -> None:
        (self.product.work / "fake-bin" / "commit.json").write_text(json.dumps(
            {"commit": {"verification": {"verified": verified, "reason": reason}}}), encoding="utf-8")

    def ready_to_cut(self) -> None:
        self.fake_gh()
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "the entry of 1.3.0")
        self.product.git(self.dir, "push", "-q", "origin", "main")

    def test_the_release_commit_is_read_back_as_github_sees_its_signature(self) -> None:
        """A new product cut its first release from a clone with no user.email: git
        signed as user@hostname, GitHub answered `no_user`, and the commit
        was merged signed and unverified. Nothing had asked."""
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.ready_to_cut()
        self.github_says(False, "no_user")
        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS, data)
        self.assertFalse(data["ready"])
        refused = [item["message"] for item in data["gate"] if item["status"] == "fail"]
        self.assertEqual(len(refused), 1, data["gate"])
        self.assertIn(f"does not verify the release commit {data['commit'][:7]} (no_user)", refused[0])
        self.assertIn("user.email", refused[0])
        # What to do is a line to run, and it ends on this command again.
        self.assertIn("commit --amend --reset-author -S --no-edit", data["next"])
        self.assertIn("push --force-with-lease origin release/v1.3.0", data["next"])
        self.assertIn("cut", data["next"])
        self.assertIn(f"cut: fix it, then sign the commit again", PACKAGE.cut.text_cut(data))
        # Refused before the wait: the checks of a commit about to be
        # replaced are nobody's. And nothing is undone -- the pull request
        # is open, the commit is on its branch, the entry it carries is safe.
        self.assertEqual(data["checks"], [])
        self.assertEqual(data["pullRequest"]["number"], 1)
        self.assertEqual(self.product.git(self.dir, "rev-parse", "--abbrev-ref", "HEAD"), "release/v1.3.0")
        self.assertEqual(self.product.git(self.origin, "rev-parse", "refs/heads/release/v1.3.0"), data["commit"])

    def test_a_key_github_does_not_know_is_fixed_on_github_and_not_in_the_commit(self) -> None:
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.ready_to_cut()
        self.github_says(False, "unknown_key")
        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS)
        self.assertIn("not registered on GitHub as a signing key", data["gate"][-1]["message"])
        self.assertNotIn("--amend", data["next"])
        self.assertIn("the commit itself need not change", data["next"])

    def test_the_commit_that_replaces_a_refused_one_is_read_when_the_command_runs_again(self) -> None:
        """The refusal leaves a state the same command resumes from."""
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.ready_to_cut()
        self.github_says(False, "no_user")
        refused, _ = self.cut(**{"--apply": True})
        # What `next` said: the commit again, under an identity, on its
        # branch. Through the module's git and not the fixture's, which
        # forces its own address on every call: amended within the same
        # second under the same one, an Ed25519 signature is the same bytes
        # and the "replaced" commit is the refused one.
        PACKAGE.host.git("config", "user.email", "known@example.invalid", cwd=self.dir)
        PACKAGE.host.git("commit", "-q", "--amend", "--reset-author", "-S", "--no-edit", cwd=self.dir)
        PACKAGE.host.git("push", "-q", "--force-with-lease", "origin", "release/v1.3.0", cwd=self.dir)
        self.assertEqual(self.product.git(self.dir, "log", "-1", "--format=%ce"), "known@example.invalid")
        replaced = self.product.git(self.dir, "rev-parse", "HEAD")
        self.assertNotEqual(replaced, refused["commit"])
        (self.product.work / "fake-bin" / "pulls.json").write_text(json.dumps(
            [{"number": 1, "url": "https://example.invalid/pull/1", "state": "OPEN",
              "mergeCommit": None, "headRefOid": replaced}]), encoding="utf-8")
        # GitHub still says no: the second run reads the new commit and stops again.
        again, code = self.cut(**{"--apply": True})
        self.assertEqual((code, again["commit"]), (maelys_cli.EXIT_VIOLATIONS, replaced))
        self.assertIn(replaced[:7], again["gate"][-1]["message"])
        self.github_says(True, "valid")
        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertEqual(data["commit"], replaced)
        self.assertIn({"status": "ok", "message": f"GitHub verifies the release commit {replaced[:7]}"}, data["gate"])
        self.assertTrue(data["ready"])

    def test_a_github_that_does_not_say_is_a_note_and_stops_nothing(self) -> None:
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.ready_to_cut()
        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        # The lines that say which workflow starts on the release commit are another matter.
        said = [item for item in data["gate"] if "release commit" in item["message"]
                and " starts on the " not in item["message"]]
        self.assertEqual([item["status"] for item in said], ["note"], data["gate"])
        self.assertIn("did not say", said[0]["message"])

    def test_the_tag_is_verified_against_the_fleets_file_whatever_git_names(self) -> None:
        """A new clone passed the whole gate, signed its tag, and could not
        verify it: `git tag -v` reads gpg.ssh.allowedSignersFile, one more
        setting nothing had asked for, while the gate had read the file of
        the fleet. The verification now reads that same file."""
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the tag")
        self.ready_to_cut()
        self.assertEqual(PACKAGE.host.git("config", "--get", "gpg.ssh.allowedSignersFile", cwd=self.dir, check=False), "")
        # What GitHub would hold once the pull request of 1.3.0 is merged.
        self.product.git(self.dir, "switch", "-q", "-c", "release/v1.3.0")
        self.product.write("VERSION", "1.3.0\n")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-am", "maelys-fixture 1.3.0")
        head = self.product.git(self.dir, "rev-parse", "HEAD")
        self.product.git(self.dir, "switch", "-q", "main")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "merge", "-q", "--no-ff", "-m", "merge",
                         "release/v1.3.0")
        merge = self.product.git(self.dir, "rev-parse", "HEAD")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        (self.product.work / "fake-bin" / "pulls.json").write_text(json.dumps(
            [{"number": 1, "url": "https://example.invalid/pull/1", "state": "MERGED",
              "mergeCommit": {"oid": merge}, "headRefOid": head}]), encoding="utf-8")
        data = {"mode": "apply", "stage": "tag", "product": "maelys-fixture", "project": str(self.dir),
                "repository": "maelys-dev/maelys-fixture", "version": "1.3.0", "tag": "v1.3.0",
                "branch": "release/v1.3.0", "base": "main", "gate": [], "checks": [], "ready": False}
        data, code = PACKAGE.cut.cut_tag(self.Stub(**{"--apply": True, "--tag": True}), self.declarations(), data,
                                    self.log, 1, 1, self.product.signers)
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertTrue(data["pushed"])
        self.assertEqual(self.product.git(self.origin, "rev-parse", "refs/tags/v1.3.0^{commit}"), merge)
        self.assertEqual(self.product.git(self.origin, "cat-file", "-t", "refs/tags/v1.3.0"), "tag")
        # The difference this makes, on the tag just signed: git's own
        # reading of it, in this checkout, has no file to verify against.
        bare = PACKAGE.host.run(["git", "tag", "-v", "v1.3.0"], cwd=self.dir)
        self.assertNotEqual(bare.returncode, 0)
        self.assertIn("allowedSignersFile", bare.stderr)
        named = PACKAGE.host.run(["git", "-c", f"gpg.ssh.allowedSignersFile={self.product.signers}", "tag", "-v", "v1.3.0"],
                           cwd=self.dir)
        self.assertEqual(named.returncode, 0, named.stderr)

    def test_a_failing_after_version_restores_version_and_writes_nothing(self) -> None:
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.write("scripts/header.sh", "#!/bin/sh\necho broken >&2\nexit 3\n", executable=True)
        self.product.write("maelys-release.conf", "[cut]\nafter-version sh scripts/header.sh\n" + APART)
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "a generator that fails")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        failure = self.refusal(**{"--apply": True})
        self.assertEqual(failure.code, "PROCESS_FAILED")
        self.assertIn("exit 3", failure.message)
        self.assertEqual(self.product.read("VERSION"), "1.2.3\n")
        self.assertEqual(self.product.git(self.dir, "rev-parse", "--abbrev-ref", "HEAD"), "main")

    def previous_release(self, old: str, new: str, *carriers: str) -> None:
        """The release before this one: VERSION and CARRIERS moved OLD -> NEW.

        This is the only thing the audit learns from, so a fixture that
        wants to be audited has to have released once.
        """
        for version in (old, new):
            for name in carriers:
                self.product.write(name, f'#define VERSION "{version}"\n')
            self.product.write("VERSION", version + "\n")
            self.product.git(self.dir, "add", "-A")
            self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q",
                             "-m", f"maelys-fixture {version}")
        self.product.git(self.dir, "push", "-q", "origin", "main")

    def test_a_version_that_moved_elsewhere_last_time_stops_this_cut(self) -> None:
        """The reported defect: VERSION bumped alone, and the branch already pushed.

        maelys-cli reported it from a VERSION and a header compared by make
        check-version; the refusal arrived after the branch and the pull
        request, and only because that product compares them at all.
        """
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        failure = self.refusal(**{"--apply": True})
        self.assertEqual(failure.code, "PRECONDITION_FAILED")
        self.assertIn("include/version.h", failure.message)
        self.assertIn("at line 1", failure.message)
        self.assertIn("after-version", failure.hint)
        self.assertIn("--left include/version.h", failure.hint)
        # Nothing was written, nothing was pushed, and the operator is where
        # they started: that is the whole point of auditing before the branch.
        self.assertEqual(self.product.read("VERSION"), "1.2.3\n")
        self.assertEqual(self.product.git(self.dir, "rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertNotIn("release/v1.3.0", self.product.git(self.dir, "branch", "--list"))

    def test_the_plan_says_so_before_anything_is_written(self) -> None:
        if not self.signing_key():
            self.skipTest("the plan reaches the gate, which reads the signing configuration")
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        data, code = self.cut()
        # A plan that said ready to a cut that then refused was reported as
        # misleading: without after-version, --apply writes VERSION alone,
        # so the reading of the tree here is the one --apply will make.
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS, data)
        self.assertFalse(data["ready"])
        refused = [entry["message"] for entry in data["gate"] if entry["status"] == "fail"]
        self.assertEqual(len(refused), 1, refused)
        self.assertIn("include/version.h", refused[0])
        self.assertIn("after-version", refused[0])
        self.assertIn("--left include/version.h", refused[0])
        self.assertNotIn("next", data)

    def test_a_plan_with_after_version_names_what_apply_will_judge(self) -> None:
        """What the command rewrites is unknown until it runs: a note, and ready."""
        if not self.signing_key():
            self.skipTest("the plan reaches the gate, which reads the signing configuration")
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        self.product.write("scripts/header.sh",
                           '#!/bin/sh\nprintf \'#define VERSION "%s"\\n\' "$(cat VERSION)" >include/version.h\n',
                           executable=True)
        self.product.write("maelys-release.conf", "[cut]\nafter-version sh scripts/header.sh\n" + APART)
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "declare the generator")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertTrue(data["ready"])
        self.assertEqual([entry for entry in data["gate"] if entry["status"] == "fail"], [])
        notes = [entry["message"] for entry in data["gate"] if entry["status"] == "note"]
        self.assertTrue(any(note.startswith("include/version.h ") and "after-version has run" in note
                            for note in notes), notes)

    def history(self) -> None:
        """A study that the previous bump moved, and that now keeps its version as history.

        The reported case: docs/ui-model.md moved 0.21.0 -> 0.22.0 with the
        bump, and now says which VERSION it was verified on -- a line that
        must stay as it is.
        """
        self.previous_release("1.2.2", "1.2.3", "docs/ui-model.md")
        self.product.write("docs/ui-model.md",
                           "# UI model\n\nThis study was verified on a base whose VERSION was 1.2.3.\n")
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "the study keeps history")
        self.product.git(self.dir, "push", "-q", "origin", "main")

    def test_left_lets_a_history_through_and_says_so_to_the_reviewer(self) -> None:
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()
        self.history()
        _, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS)
        data, code = self.cut(**{"--left": ["./docs/ui-model.md"]})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertTrue(data["ready"])
        self.assertEqual(data["left"], ["docs/ui-model.md"])
        self.assertTrue(data["next"].endswith(" --left docs/ui-model.md"), data["next"])
        notes = [entry["message"] for entry in data["gate"] if entry["status"] == "note"]
        cited = "line 3: This study was verified on a base whose VERSION was 1.2.3."
        self.assertTrue(any(note.startswith("docs/ui-model.md ") and cited in note for note in notes), notes)
        data, code = self.cut(**{"--apply": True, "--left": ["docs/ui-model.md"]})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertEqual([entry["status"] for entry in data["bump"]], ["note"])
        # The history is untouched and outside the release commit, which
        # carries VERSION alone: the entry was committed with the study.
        self.assertIn("VERSION was 1.2.3.", self.product.read("docs/ui-model.md"))
        self.assertEqual(self.product.git(self.dir, "show", "--name-only", "--format=", "HEAD").split(),
                         ["VERSION"])
        body = (self.product.work / "fake-bin" / "body.md").read_text(encoding="utf-8")
        self.assertIn("`--left` named what keeps 1.2.3 as history", body)
        self.assertIn(f"- `docs/ui-model.md`, {cited}", body)
        # Run again once the pull request exists, the command resumes: the
        # word is not judged there, and says so rather than passing silently.
        (self.product.work / "fake-bin" / "pulls.json").write_text(json.dumps(
            [{"number": 1, "url": "https://example.invalid/pull/1", "state": "OPEN",
              "mergeCommit": None, "headRefOid": data["commit"]}]), encoding="utf-8")
        resumed, _ = self.cut(**{"--left": ["no/such/file.md"]})
        self.assertNotIn("left", resumed)
        self.assertTrue(any(entry["message"].startswith("--left is read when the release commit is written")
                            for entry in resumed["gate"]), resumed["gate"])

    def test_a_commit_crediting_a_tool_stops_the_release_until_it_is_named(self) -> None:
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()

        def credit(subject: str) -> str:
            tool = "noreply" + "@" + "anthropic.com"
            self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m",
                             f"{subject}\n\nCo-Authored-By: Claude <{tool}>")
            return self.product.git(self.dir, "rev-parse", "--short", "HEAD")

        # Under a tag already: published, and no later release is asked about it.
        published = credit("published")
        self.product.git(self.dir, "tag", "-s", "-m", "v1.2.3", "v1.2.3")
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "prepare next entry")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        data, code = self.cut()
        self.assertEqual((code, data["ready"]), (maelys_cli.EXIT_OK, True), data)
        failure = self.refusal(**{"--credited": [published]})
        self.assertIn("no version tag carries", failure.message)
        # A maintenance release merged back is published too, and is not the nearest tag.
        self.product.git(self.dir, "switch", "-q", "-c", "maintenance", "v1.2.3~1")
        credit("maintained")
        self.product.git(self.dir, "tag", "-s", "-m", "v1.2.2", "v1.2.2")
        self.product.git(self.dir, "switch", "-q", "main")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "merge", "-q", "--no-ff", "-m", "back", "maintenance")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        data, code = self.cut()
        self.assertEqual((code, data["ready"]), (maelys_cli.EXIT_OK, True), data)
        named = credit("not published")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS)
        refused = [entry["message"] for entry in data["gate"] if entry["status"] == "fail"]
        self.assertEqual(len(refused), 1, refused)
        self.assertIn(f"--credited {named}", refused[0])
        data, code = self.cut(**{"--credited": [self.product.git(self.dir, "rev-parse", "HEAD")]})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertEqual(data["credited"], [named])
        self.assertTrue(data["next"].endswith(f" --credited {named}"), data["next"])
        data, code = self.cut(**{"--apply": True, "--credited": [named]})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        body = (self.product.work / "fake-bin" / "body.md").read_text(encoding="utf-8")
        self.assertIn(f"- {named}: Claude as co-author", body)

    def test_the_plan_names_a_carrier_to_whoever_is_not_the_signer(self) -> None:
        """The audit needs no key: it is said beside the signing lines, not after them."""
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        data, code = self.cut()
        self.assertEqual(code, maelys_cli.EXIT_VIOLATIONS)
        refused = [entry["message"] for entry in data["gate"] if entry["status"] == "fail"]
        self.assertTrue(any("tag.gpgsign" in message or "signingkey" in message for message in refused), refused)
        self.assertTrue(any(message.startswith("include/version.h carries the version") for message in refused),
                        refused)

    def test_left_stops_an_after_version_that_rewrites_the_history(self) -> None:
        """Through cut itself: the word, the command, the refusal, VERSION restored."""
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()
        self.history()
        self.product.write("scripts/everywhere.sh",
                           "#!/bin/sh\nsed -i.bak \"s/1\\.2\\.3/$(cat VERSION)/\" docs/ui-model.md"
                           " && rm docs/ui-model.md.bak\n", executable=True)
        self.product.write("maelys-release.conf", "[cut]\nafter-version sh scripts/everywhere.sh\n" + APART)
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "a command that rewrites")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        # The plan cannot know what the command will rewrite: it notes and stays ready.
        data, code = self.cut(**{"--left": ["docs/ui-model.md"]})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        failure = self.refusal(**{"--apply": True, "--left": ["docs/ui-model.md"]})
        self.assertEqual(failure.code, "PRECONDITION_FAILED")
        self.assertIn("now holds 1.3.0", failure.message)
        self.assertIn("Drop --left docs/ui-model.md,", failure.hint)
        self.assertNotIn("Declare 'after-version", failure.hint)
        self.assertEqual(self.product.read("VERSION"), "1.2.3\n")
        self.assertNotIn("release/v1.3.0", self.product.git(self.dir, "branch", "--list"))

    def test_left_is_refused_wherever_it_would_change_nothing(self) -> None:
        """Accepted only where the audit refuses, so it cannot outlive its release."""
        left = PACKAGE.cut.left_carriers
        self.assertEqual(left(self.dir, "1.2.3", "1.3.0", []), [])
        with self.assertRaises(maelys_cli.Failure) as raised:
            left(self.dir, "1.2.3", "1.3.0", ["docs/ui-model.md"])
        self.assertIn("no previous bump", raised.exception.message)
        self.previous_release("1.2.2", "1.2.3", "include/version.h", "docs/ui-model.md", "docs/gone.md")
        self.product.write("include/version.h", '#define VERSION "1.3.0"\n')
        self.product.write("docs/ui-model.md", "# UI model\n\nNo version here any more.\n")
        (self.dir / "docs" / "gone.md").unlink()
        for name, words in (("README.md", "did not move the version there"),
                            ("include/version.h", "already holds 1.3.0"),
                            ("docs/ui-model.md", "holds neither"),
                            ("docs/gone.md", "no longer in the tree"),
                            ("/elsewhere/docs/ui-model.md", "outside")):
            with self.subTest(name=name):
                with self.assertRaises(maelys_cli.Failure) as raised:
                    left(self.dir, "1.2.3", "1.3.0", [name])
                self.assertEqual(raised.exception.code, "VALIDATION_FAILED")
                self.assertIn(words, raised.exception.message)

    def test_left_reads_a_path_as_the_audit_spells_it(self) -> None:
        self.previous_release("1.2.2", "1.2.3", "docs/ui-model.md")
        for name in ("docs/ui-model.md", "./docs/ui-model.md", "docs/./ui-model.md",
                     str(self.dir / "docs" / "ui-model.md")):
            with self.subTest(name=name):
                self.assertEqual(PACKAGE.cut.left_carriers(self.dir, "1.2.3", "1.3.0", [name]),
                                 ["docs/ui-model.md"])

    def test_a_line_is_numbered_as_git_numbers_it(self) -> None:
        """A form feed is not a line break to git, nor to the reviewer reading the pull request."""
        self.assertEqual(PACKAGE.cut.lines_holding("one\fstill one\nverified on 1.2.3\n", "1.2.3"),
                         [(2, "verified on 1.2.3")])

    def test_left_is_judged_again_after_the_write(self) -> None:
        """An after-version that rewrote the history, or removed it, refuses."""
        self.previous_release("1.2.2", "1.2.3", "docs/ui-model.md")
        for text, words in (("verified on 1.3.0.\n", "now holds 1.3.0"),
                            ("verified on nothing.\n", "holds neither"),
                            (None, "no longer in the tree")):
            with self.subTest(words=words):
                if text is None:
                    (self.dir / "docs" / "ui-model.md").unlink()
                else:
                    self.product.write("docs/ui-model.md", text)
                audit, stale = PACKAGE.cut.bump_audit(self.dir, "1.2.3", "1.3.0", ["docs/ui-model.md"])
                self.assertEqual(stale, ["docs/ui-model.md"])
                self.assertEqual(audit[0][0], "fail")
                self.assertIn(words, audit[0][1])

    def test_a_declared_after_version_satisfies_the_audit(self) -> None:
        if not self.signing_key():
            self.skipTest("ssh-keygen is needed to sign the bump commit")
        self.fake_gh()
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        self.product.write("scripts/header.sh",
                           '#!/bin/sh\nprintf \'#define VERSION "%s"\\n\' "$(cat VERSION)" >include/version.h\n',
                           executable=True)
        self.product.write("maelys-release.conf", "[cut]\nafter-version sh scripts/header.sh\n" + APART)
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "declare the generator")
        self.product.git(self.dir, "push", "-q", "origin", "main")
        data, code = self.cut(**{"--apply": True})
        self.assertEqual(code, maelys_cli.EXIT_OK, data)
        self.assertEqual(self.product.read("include/version.h"), '#define VERSION "1.3.0"\n')
        verdicts = {entry["message"] for entry in data["bump"] if entry["status"] == "ok"}
        self.assertIn("include/version.h carries 1.3.0", verdicts)

    def test_a_first_release_has_nothing_to_compare_with(self) -> None:
        """No previous bump is a note, never a refusal."""
        self.product.write("CHANGELOG.md",
                           "# Changelog\n\n## 1.3.0 — 2026-09-03\n\n- Next.\n\n## 1.2.3 — 2026-09-03\n\n- Something.\n")
        audit, stale = PACKAGE.cut.bump_audit(self.dir, "1.2.3", "1.3.0")
        self.assertEqual(stale, [])
        self.assertEqual([status for status, _ in audit], ["note"])
        self.assertIn("no previous bump", audit[0][1])

    def test_a_carrier_that_stopped_carrying_the_version_is_a_note(self) -> None:
        """The twin of the documented limit, and the dangerous one.

        A place the version reaches since the previous bump is invisible: a
        missed detection the product's own checks still catch. A place the
        version *leaves* would be a refusal with nothing downstream to lift
        it, because [cut] declares a command and not a list. maelys-cli found
        it in their own history: a generated CLI reference carried the
        version at 0.1.0 -> 0.2.0 and carries none today.
        """
        self.previous_release("1.2.2", "1.2.3", "include/version.h", "docs/reference.md")
        # The generated reference stopped naming a version altogether.
        self.product.write("docs/reference.md", "# Reference\n\nNo version here any more.\n")
        self.product.write("include/version.h", '#define VERSION "1.3.0"\n')
        audit, stale = PACKAGE.cut.bump_audit(self.dir, "1.2.3", "1.3.0")
        self.assertEqual(stale, [], "a retired carrier must not stop the release")
        verdicts = {name: status for status, name in
                    ((status, message.split()[0]) for status, message in audit)}
        self.assertEqual(verdicts["docs/reference.md"], "note")
        self.assertEqual(verdicts["include/version.h"], "ok")

    def test_a_carrier_still_holding_the_old_version_is_a_refusal(self) -> None:
        """The other reading, where nothing else explains the file."""
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        audit, stale = PACKAGE.cut.bump_audit(self.dir, "1.2.3", "1.3.0")
        self.assertEqual(stale, ["include/version.h"])
        self.assertIn("still holds 1.2.3", audit[0][1])

    def test_a_carrier_that_left_the_tree_is_a_note(self) -> None:
        self.previous_release("1.2.2", "1.2.3", "include/version.h")
        (self.dir / "include" / "version.h").unlink()
        audit, stale = PACKAGE.cut.bump_audit(self.dir, "1.2.3", "1.3.0")
        self.assertEqual(stale, [])
        self.assertIn("no longer in the tree", audit[0][1])

    def test_cut_refuses_a_repository_that_is_not_on_github(self) -> None:
        error = self.product.json("cut", str(self.dir), "1.3.0", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("not on GitHub", error["message"])

    def test_left_belongs_to_the_first_stop(self) -> None:
        error = self.product.json("cut", str(self.dir), "1.3.0", "--tag", "--left", "docs/ui-model.md",
                                  expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("--left", error["message"])

    def test_the_tag_annotation_belongs_to_the_second_stop(self) -> None:
        error = self.product.json("cut", str(self.dir), "1.3.0", "--message", "notes", expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("--tag", error["message"])


class BranchNameTest(unittest.TestCase):
    """A branch says what changes, not who typed; the socle notes, never refuses."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = self.product.dir
        self.product.run("adopt", str(self.dir), "--apply")
        self.product.git(self.dir, "init", "-q")
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")

    def tearDown(self) -> None:
        self.product.close()

    def notes(self) -> list:
        data = self.product.json("check", str(self.dir))["data"]
        self.assertTrue(data["conventions"]["valid"], "a branch name is never a violation")
        return [check["message"] for check in data["checks"] if "named after the tool" in check["message"]]

    def test_an_agent_prefix_is_noted_and_a_change_prefix_is_not(self) -> None:
        self.assertEqual(self.notes(), [])                                  # main
        for branch in ("claude/one-asset-per-channel", "codex/ubuntu-26"):
            self.product.git(self.dir, "switch", "-q", "-c", branch)
            self.assertEqual(len(self.notes()), 1, branch)
            self.assertIn(branch, self.notes()[0])
            self.product.git(self.dir, "switch", "-q", "main")
            self.product.git(self.dir, "branch", "-q", "-D", branch)
        for branch in ("fix/a-real-bug", "release/v1.3.0", "docs/the-conventions", "claudette"):
            self.product.git(self.dir, "switch", "-q", "-c", branch)
            self.assertEqual(self.notes(), [], branch)
            self.product.git(self.dir, "switch", "-q", "main")

    def test_a_detached_head_is_not_a_branch_name(self) -> None:
        """CI checks out a merge ref: the name there is GitHub's, not the author's."""
        self.product.git(self.dir, "switch", "-q", "--detach", "HEAD")
        self.assertEqual(self.notes(), [])


class WorkflowReadingTest(unittest.TestCase):
    """What starts a workflow and what it runs, read from the file alone.

    Line-based like the runner reader: the socle carries no YAML parser. The
    three shapes of `on:` GitHub accepts are all in the fleet.
    """

    BLOCK = textwrap.dedent("""\
        name: ci

        on:
          push:
            branches: [main]
          pull_request:
          workflow_dispatch:

        permissions:
          contents: read

        jobs:
          check:
            runs-on: ubuntu-26.04
          package:
            runs-on: macos-15
        """)

    def test_the_three_shapes_of_on(self) -> None:
        self.assertEqual(PACKAGE.workflows.workflow_events(self.BLOCK),
                         ["push", "pull_request", "workflow_dispatch"])
        self.assertEqual(PACKAGE.workflows.workflow_events("on: [push, pull_request]\njobs:\n"),
                         ["push", "pull_request"])
        self.assertEqual(PACKAGE.workflows.workflow_events("on: workflow_dispatch\njobs:\n"),
                         ["workflow_dispatch"])
        self.assertEqual(PACKAGE.workflows.workflow_events("name: x\njobs:\n"), [])

    def test_a_push_says_which_push(self) -> None:
        """push alone, push on a branch and push on a tag are three facts."""
        block = PACKAGE.workflows.top_block(self.BLOCK, "on")
        self.assertEqual(PACKAGE.workflows.block_list(PACKAGE.workflows.sub_block(block, "push"), "branches"), ["main"])
        tagged = self.BLOCK.replace("branches: [main]", "tags:\n      - 'v*'")
        pushed = PACKAGE.workflows.sub_block(PACKAGE.workflows.top_block(tagged, "on"), "push")
        # A tag filter is not label-shaped: a reader that kept only labels
        # would drop the rule that says this workflow releases.
        self.assertEqual(PACKAGE.workflows.block_list(pushed, "tags"), ["v*"])
        self.assertEqual(PACKAGE.workflows.block_list(pushed, "branches"), [])

    def test_jobs_and_runners_of_one_file(self) -> None:
        named = PACKAGE.workflows.job_names(PACKAGE.workflows.top_block(self.BLOCK, "jobs").split("\n"), True)
        self.assertEqual([job for job in named if job], ["check", "package"])
        self.assertEqual(PACKAGE.workflows.file_runners("ci.yml", self.BLOCK)[0], ["macos-15", "ubuntu-26.04"])

    def test_the_table_is_turned_for_the_reader(self) -> None:
        """The JSON is per file, because that is where the facts are read; a
        reader asks what happens when, so the renderer turns the table."""
        workflows = [
            {"file": "ci.yml", "events": ["push", "pull_request"], "branches": [], "tags": [],
             "jobs": ["a", "b"], "runners": [], "unresolved": [], "delegates": True},
            {"file": "release.yml", "events": ["push", "workflow_dispatch"], "branches": [],
             "tags": ["v*"], "jobs": ["r"], "runners": [], "unresolved": [], "delegates": False},
        ]
        lines = PACKAGE.inspection.strategy_lines(workflows)
        self.assertEqual([line.split("  ")[0] for line in lines],
                         ["pull request", "push (every branch)", "tag v*", "manual"])
        self.assertIn("2 jobs, one of them the socle's", lines[0])
        self.assertIn("1 job ", lines[2] + " ")
        # An event the socle does not order is still named, never dropped.
        odd = PACKAGE.inspection.strategy_lines([{"file": "x.yml", "events": ["merge_group"], "branches": [],
                                      "tags": [], "jobs": [], "runners": [], "unresolved": [],
                                      "delegates": False}])
        self.assertEqual(len(odd), 1)
        self.assertIn("merge_group", odd[0])


class WorkflowGraphTest(unittest.TestCase):
    """Each workflow's jobs and what each waits on, for an observer that never reads the files.

    Three answers, never two: a `needs` the socle cannot read as a job of
    the same file is not drawn as no dependency, it is named under
    `graphUnresolved`.
    """

    RUNNING = "a" * 40
    SOCLE = "maelys-dev/maelys-release/.github/workflows/"

    def setUp(self) -> None:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-graph."))
        self.addCleanup(shutil.rmtree, work, True)
        self.project = work / "product"
        self.socle = work / "socle"
        (self.project / ".github" / "workflows").mkdir(parents=True)
        (self.socle / ".github" / "workflows").mkdir(parents=True)
        (self.socle / ".github" / "workflows" / "release.yml").write_text(
            "on:\n  workflow_call:\njobs:\n  verify:\n    runs-on: ubuntu-26.04\n"
            "  build:\n    needs: verify\n    runs-on: ubuntu-26.04\n", encoding="utf-8")

    def read(self, text: str, socle: object = None, name: str = "ci.yml") -> dict:
        (self.project / ".github" / "workflows" / name).write_text(text, encoding="utf-8")
        return next(record for record in PACKAGE.product_workflows.read_workflows(self.project, socle)
                    if record["file"] == name)

    def node(self, record: dict, job: str) -> dict:
        return next(node for node in record["graph"] if node["job"] == job)

    def test_the_three_shapes_of_needs(self) -> None:
        record = self.read("on: push\njobs:\n"
                           "  a:\n    runs-on: x\n"
                           "  b:\n    needs: a\n    runs-on: x\n"
                           "  c:\n    needs: [a, 'b']   # both\n    runs-on: x\n"
                           "  d:\n    needs:\n      - a\n      - \"c\"\n    runs-on: x\n"
                           "  e:\n    needs:\n    - d\n    runs-on: x\n"
                           "  f:\n    needs: []\n    runs-on: x\n")
        self.assertEqual([(node["job"], node["needs"]) for node in record["graph"]],
                         [("a", []), ("b", ["a"]), ("c", ["a", "b"]), ("d", ["a", "c"]), ("e", ["d"]), ("f", [])])
        self.assertEqual(record["graphUnresolved"], [])
        # Additive: the names stay a list of names, which consumers rely on.
        self.assertEqual(record["jobs"], ["a", "b", "c", "d", "e", "f"])

    def test_what_names_no_job_of_the_file_is_unresolved_not_absent(self) -> None:
        record = self.read("on: push\njobs:\n"
                           "  a:\n    runs-on: x\n"
                           "  b:\n    needs: ${{ fromJSON(inputs.after) }}\n    runs-on: x\n"
                           "  c:\n    needs: [a, ghost]\n    runs-on: x\n"
                           "  d:\n    needs: [a,\n      c]\n    runs-on: x\n"
                           "  e:\n    needs:\n      - a\n      - ${{ inputs.other }}\n    runs-on: x\n")
        self.assertEqual(self.node(record, "b")["needs"], [])
        self.assertEqual(self.node(record, "c")["needs"], ["a"])
        self.assertEqual(self.node(record, "d")["needs"], [])
        self.assertEqual(self.node(record, "e")["needs"], ["a"])
        self.assertEqual(record["graphUnresolved"], [
            "ci.yml: job b: an expression GitHub evaluates in needs: ${{ fromJSON(inputs.after) }}",
            "ci.yml: job c: needs ghost, which is not a job of this file",
            "ci.yml: job d: a value the socle does not read in needs: [a,",
            "ci.yml: job e: an expression GitHub evaluates in needs: ${{ inputs.other }}",
        ])

    def test_only_the_jobs_own_keys_are_read(self) -> None:
        """A step's name, a with: input called needs and a step's if belong to no job."""
        record = self.read("on: push\njobs:\n"
                           "  a:\n    runs-on: x\n    steps:\n      - name: first\n        if: always()\n"
                           "        with:\n          needs: b\n"
                           "  b:\n    name: Build it\n    if: github.ref == 'refs/heads/main'\n    runs-on: x\n"
                           "    steps:\n    - name: compact\n      uses: actions/checkout@v4\n"
                           "  c:\n    name: 'check (${{ matrix.leg }})'\n    runs-on: x\n"
                           "  d:\n    name: \"Quoted\"  # comment\n    runs-on: x\n")
        a, b, c, d = record["graph"]
        self.assertEqual((a["name"], a["needs"], a["conditional"], a["uses"]), (None, [], False, None))
        self.assertEqual((b["name"], b["conditional"], b["uses"]), ("Build it", True, None))
        self.assertIsNone(c["name"], "a name GitHub evaluates is not guessed")
        self.assertEqual(d["name"], "Quoted")
        self.assertEqual(record["graphUnresolved"], [])

    def test_a_call_of_the_products_own_tree_is_read_one_level(self) -> None:
        self.read("on:\n  workflow_call:\njobs:\n"
                  "  render:\n    runs-on: x\n"
                  "  publish:\n    needs: render\n    if: always()\n    uses: ./.github/workflows/deeper.yml\n",
                  name="called.yml")
        record = self.read("on: push\njobs:\n"
                           "  first:\n    runs-on: x\n"
                           "  call:\n    needs: first\n    uses: ./.github/workflows/called.yml\n"
                           "    with:\n      uses: nothing\n"
                           "  missing:\n    uses: ./.github/workflows/absent.yml\n")
        call = self.node(record, "call")
        self.assertEqual(call["uses"], "./.github/workflows/called.yml")
        self.assertEqual(call["called"]["file"], "called.yml")
        self.assertEqual(call["called"]["from"], "project")
        self.assertEqual(call["called"]["graph"], [
            {"job": "render", "name": None, "needs": [], "conditional": False, "uses": None, "called": None},
            {"job": "publish", "name": None, "needs": ["render"], "conditional": True,
             "uses": "./.github/workflows/deeper.yml", "called": None},
        ])
        self.assertIsNone(self.node(record, "missing")["called"])
        self.assertEqual(record["graphUnresolved"], [
            "ci.yml: job call: in project called.yml, job publish: calls ./.github/workflows/deeper.yml,"
            " not followed: a call is read one level deep",
            "ci.yml: job missing: calls ./.github/workflows/absent.yml, which is not in this tree",
        ])

    def test_a_call_of_the_socle_is_read_at_the_running_commit_only(self) -> None:
        text = ("on: push\njobs:\n"
                f"  release:\n    uses: {self.SOCLE}release.yml@{self.RUNNING} # v9.9.9\n"
                f"  other:\n    needs: release\n    uses: {self.SOCLE}release.yml@{'b' * 40} # v1.0.0\n"
                "  foreign:\n    uses: someone/else/.github/workflows/x.yml@v1\n")
        record = self.read(text, (self.socle, self.RUNNING))
        release = self.node(record, "release")
        self.assertEqual(release["uses"], f"{self.SOCLE}release.yml@{self.RUNNING}")
        self.assertEqual(release["called"]["from"], "socle")
        self.assertEqual([(node["job"], node["needs"]) for node in release["called"]["graph"]],
                         [("verify", []), ("build", ["verify"])])
        self.assertIsNone(self.node(record, "other")["called"])
        self.assertIsNone(self.node(record, "foreign")["called"])
        self.assertEqual(record["graphUnresolved"], [
            "ci.yml: job other: calls the socle at bbbbbbbbbbbb, and is read here by another socle",
            "ci.yml: job foreign: calls someone/else/.github/workflows/x.yml@v1,"
            " a workflow of another repository, not read here",
        ])
        for socle in (None, (self.socle, None)):
            with self.subTest(socle=socle):
                record = self.read(text, socle)
                self.assertIsNone(self.node(record, "release")["called"])
                self.assertIn(f"ci.yml: job release: calls the socle at {'a' * 12}, and is read here by a socle"
                              " whose commit is unknown", record["graphUnresolved"])

    def test_the_running_commit_is_asked_once_and_only_for_a_call_of_the_socle(self) -> None:
        asked = []

        def commit() -> str:
            asked.append(1)
            return self.RUNNING

        self.read("on: push\njobs:\n  a:\n    runs-on: x\n", (self.socle, commit))
        self.assertEqual(asked, [])
        self.read("on: push\njobs:\n"
                  f"  a:\n    uses: {self.SOCLE}release.yml@{self.RUNNING}\n"
                  f"  b:\n    uses: {self.SOCLE}release.yml@{self.RUNNING}\n", (self.socle, commit), "two.yml")
        self.assertEqual(asked, [1])

    def test_the_running_commit_is_named_only_when_the_workflows_are_its_own(self) -> None:
        context = PACKAGE.context.Context(socle_root=lambda: self.socle, socle_version=lambda: "9.9.9")
        (self.socle / ".git").mkdir()
        answers = {"status": "", "head": self.RUNNING + "\n"}

        def run(command, cwd=None, env=None):
            if command[:3] == ["git", "status", "--porcelain"]:
                self.assertEqual(command[3:], ["--", ".github/workflows"])
                return subprocess.CompletedProcess(command, 0, answers["status"], "")
            if command == ["git", "rev-parse", "HEAD"]:
                return subprocess.CompletedProcess(command, 0, answers["head"], "")
            raise AssertionError(command)

        with using_host(FakeHost(run=run)):
            self.assertEqual(PACKAGE.socle_origin.running_commit(context), self.RUNNING)
            answers["status"] = " M .github/workflows/release.yml\n"
            self.assertIsNone(PACKAGE.socle_origin.running_commit(context))
        (self.socle / ".git").rmdir()
        with using_host(FakeHost()):
            self.assertIsNone(PACKAGE.socle_origin.running_commit(context))
            (self.socle / "INSTALLED.pin").write_text(f"v9.9.9\n{self.RUNNING}\n", encoding="utf-8")
            self.assertEqual(PACKAGE.socle_origin.running_commit(context), self.RUNNING)
            (self.socle / "INSTALLED.pin").write_text(f"v1.0.0\n{self.RUNNING}\n", encoding="utf-8")
            self.assertIsNone(PACKAGE.socle_origin.running_commit(context))


class StrategyNoteTest(unittest.TestCase):
    """A workflow that runs twice on every pull request, named."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = self.product.dir
        self.product.run("adopt", str(self.dir), "--apply")

    def tearDown(self) -> None:
        self.product.close()

    def notes(self) -> list:
        data = self.product.json("check", str(self.dir))["data"]
        self.assertTrue(data["conventions"]["valid"], "a trigger is never a violation")
        return [check["message"] for check in data["checks"] if "runs it twice" in check["message"]]

    def test_push_with_no_branch_beside_pull_request_is_noted(self) -> None:
        self.product.write(".github/workflows/extra.yml",
                           "name: extra\n\non:\n  push:\n  pull_request:\n\njobs:\n  x:\n    runs-on: ubuntu-26.04\n")
        noted = self.notes()
        self.assertEqual(len(noted), 1, noted)
        self.assertIn("extra.yml", noted[0])

    def test_a_filtered_push_and_a_tag_push_are_not(self) -> None:
        self.product.write(".github/workflows/extra.yml",
                           "name: extra\n\non:\n  push:\n    branches: [main]\n  pull_request:\n\n"
                           "jobs:\n  x:\n    runs-on: ubuntu-26.04\n")
        self.assertEqual(self.notes(), [])
        self.product.write(".github/workflows/extra.yml",
                           "name: extra\n\non:\n  push:\n    tags: ['v*']\n  pull_request:\n\n"
                           "jobs:\n  x:\n    runs-on: ubuntu-26.04\n")
        self.assertEqual(self.notes(), [])


class GitHubReadingTest(unittest.TestCase):
    """An answer, a refusal and an absence are three different facts.

    The socle told seventeen private repositories that their default branch
    was unprotected at the very moment GitHub was refusing to say: `gh`
    failed, the reader returned None, and None meant absent.
    """

    class Completed:
        def __init__(self, returncode=0, stdout="", stderr=""):
            self.returncode, self.stdout, self.stderr = returncode, stdout, stderr

    def read(self, completed, gh=True):
        host = FakeHost(run=lambda *args, **kwargs: completed, gh=gh)
        # Exercise Host.read itself, with only its process result replaced.
        with using_host(host):
            return PACKAGE.host.Host.read(host, "repos/x/y")

    def test_the_four_states(self) -> None:
        self.assertEqual(self.read(self.Completed(0, '{"a": 1}')), ("ok", {"a": 1}))
        self.assertEqual(self.read(self.Completed(1, "", "gh: Not Found (HTTP 404)")), ("absent", None))
        self.assertEqual(self.read(self.Completed(1, "", "gh: Upgrade to GitHub Pro (HTTP 403)")),
                         ("unreadable", None))
        # A failure with no status at all is unreadable, never absent.
        self.assertEqual(self.read(self.Completed(1, "", "dial tcp: timeout")), ("unreadable", None))
        self.assertEqual(self.read(self.Completed(0, "not json")), ("unreadable", None))
        self.assertEqual(self.read(self.Completed(0, "{}"), gh=False), ("no-gh", None))

    def test_a_404_keeps_the_words_github_answered_it_in(self) -> None:
        """One status for several facts: a branch without protection, a
        token that may not read one, a branch that does not exist. Every
        reader of an absence receives the state it did; the words are
        beside it, for the one that writes on an absence."""
        for stderr, message in (("gh: Branch not protected (HTTP 404)\n", "Branch not protected"),
                                ("gh: Not Found (HTTP 404)", "Not Found"),
                                ("gh: Branch not found (HTTP 404)\n", "Branch not found"),
                                ("warning: a newer gh exists\ngh: Branch not protected (HTTP 404)\ngh: more\n",
                                 "Branch not protected"),
                                ("(HTTP 404)", "")):
            with self.subTest(stderr=stderr):
                state, body = self.read(self.Completed(1, '{"message": "another"}', stderr))
                self.assertEqual((state, body), ("absent", None))
                self.assertIn(state, ("ok", "absent"))
                self.assertEqual((json.dumps(state), f"{state}", {"absent": 1}[state]), ('"absent"', "absent", 1))
                self.assertEqual(state.message, message)
                self.assertEqual(copy.deepcopy((state, body))[0].message, message)
        # A status quoted before the 404 is the one read, as it was: no absence, and no words.
        state, _ = self.read(self.Completed(1, "", "gh: a proxy said (HTTP 502) then Not Found (HTTP 404)"))
        self.assertEqual((state, hasattr(state, "message")), ("unreadable", False))

    def test_preflight_and_the_selector_state_an_absence_only_in_github_s_words_for_one(self) -> None:
        """`preflight` said a branch was not protected, and the `classic-protection` selector said
        False, on any 404 -- a token that may not read the protection and a branch that is not there
        included. Only `Branch not protected` is an open branch; any other 404 is a refusal to say,
        as a 403 is. The rules of a branch answer `[]` where none applies: a 404 there is no answer.
        The guard of `adopt` reads what answered and is silent on the rest, as it is when GitHub
        cannot be asked at all."""
        for message, rules_gone in (("Branch not protected", False), ("Not Found", False),
                                    ("Branch not found", False), ("Branch not protected", True)):
            with self.subTest(message=message, rules_gone=rules_gone):
                gone = answered_404(message)
                host = protection_host(gone, rules=answered_404("Not Found") if rules_gone else ("ok", []))
                with workflow_project() as project, using_host(host):
                    found = PACKAGE.github.read_protection("o/r", "main")
                    said = PACKAGE.github.branch_protection("o/r", "main", found.classic_reading, found.rules_reading,
                                                            found.rules)
                    open_branch = message == "Branch not protected" and not rules_gone
                    self.assertEqual(said[0], "note")
                    if open_branch:
                        self.assertIn("is not protected", said[1])
                    else:
                        self.assertIn("cannot read", said[1])
                        self.assertNotIn("is not protected", said[1])
                    self.assertIs(PACKAGE.github.classic_protection(project),
                                  False if message == "Branch not protected" else None)
                    self.assertEqual(PACKAGE.github.required_contexts(project), [])

    def test_github_api_still_answers_a_body_or_nothing(self) -> None:
        """The readers that act the same way on every absence keep their shape;
        a list is not a body for them, because they index it by name."""
        self.assertEqual(self.read(self.Completed(0, '[1, 2]')), ("ok", [1, 2]))
        with using_host(FakeHost({"repos/x/y": ("ok", [1, 2])})):
            self.assertIsNone(PACKAGE.github.github_api("repos/x/y"))
            self.assertEqual(PACKAGE.github.github_list("repos/x/y"), [1, 2])


    def test_what_protects_a_branch_and_what_cannot_be_read(self) -> None:
        def verdict(classic, ruled, rules):
            return PACKAGE.github.branch_protection("o/r", "main", classic, ruled, rules)
        self.assertEqual(verdict("ok", "ok", [])[0], "ok")
        self.assertIn("branch protection", verdict("ok", "ok", [])[1])
        # A ruleset alone protects, and reading only the first endpoint
        # reported agent-cli-spec open — permanently, not only while locked.
        status, message = verdict("absent", "ok", [{"type": "deletion"}])
        self.assertEqual(status, "ok")
        self.assertIn("a ruleset", message)
        self.assertIn("branch protection and a ruleset", verdict("ok", "ok", [{"type": "x"}])[1])
        # Nothing protects it, and both endpoints said so.
        self.assertIn("is not protected", verdict("absent", "ok", [])[1])
        # GitHub refused to say: not the same fact, never reported as one.
        for classic, ruled in (("unreadable", "unreadable"), ("unreadable", "ok"), ("absent", "unreadable")):
            message = verdict(classic, ruled, [])[1]
            self.assertIn("cannot read", message, (classic, ruled))
            self.assertNotIn("is not protected", message, (classic, ruled))

    def test_an_open_branch_under_a_declaration_is_a_promise_unkept(self) -> None:
        """`[commit] signed-on-default-branch` asks the release to check that
        the commit landed on a branch whose rules apply. On an open branch
        there are none, and the check proves what the tag already proved.
        The pattern is `[gate] reviewer` against an environment that
        requires nobody, which preflight already fails on."""
        status, message = PACKAGE.github.branch_protection("o/r", "main", "absent", "ok", [],
                                                   "signed-on-default-branch")
        self.assertEqual(status, "fail")
        self.assertIn("declares '[commit] signed-on-default-branch'", message)
        self.assertIn("protect . --apply", message)
        # `signed` promises nothing about the branch, so it stays a note.
        self.assertEqual(PACKAGE.github.branch_protection("o/r", "main", "absent", "ok", [], "signed")[0], "note")
        # And a refusal to say is never a violation, whatever was declared:
        # GitHub declining to answer is not an open branch.
        refused = PACKAGE.github.branch_protection("o/r", "main", "unreadable", "unreadable", [],
                                           "signed-on-default-branch")
        self.assertEqual(refused[0], "note")
        self.assertIn("cannot read", refused[1])


class RehearseRefusalTest(unittest.TestCase):
    """What rehearse refuses before it starts a container.

    Both cases come from maelys-oci, who hit them while rehearsing a real
    release: a refusal costs seconds, a container that fails halfway costs
    minutes and leaves the cause in a log.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.run("adopt", self.dir, "--apply")

    def tearDown(self) -> None:
        self.product.close()

    def test_a_worktree_is_refused_with_its_cause(self) -> None:
        """A worktree's .git is a file naming a directory the container has
        not got, so git inside the rehearsal reads a path that is not there.

        The refusal comes before the search for docker, so it holds on a
        machine that has none: the first shape of this test passed here and
        failed on the macOS runner, where the absent docker answered first.
        """
        (self.product.dir / ".git").write_text("gdir: /elsewhere/.git/worktrees/x\n", encoding="utf-8")
        error = self.product.json("rehearse", self.dir, "linux-arm64", "--check", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("worktree", error["message"])
        self.assertIn("full clone", error["hint"])


class RehearsalCopyTest(unittest.TestCase):
    """What a rehearsal rehearses: the tree CI would check out.

    Never a tar pipe -- GNU tar 1.35 extracting under an emulated
    linux/amd64 on an Apple Silicon host fails every mkdir with ENOSYS, so
    `rehearse DIR linux-x86_64` was unusable on the machines the fleet
    develops on. And no longer the whole working tree either: `cp -a` dragged
    build/ and everything .gitignore excludes into the container, so the
    object rehearsed was not the object the build job builds. maelys-oci
    reported both, a release apart.
    """

    def test_it_clones_and_carries_the_uncommitted_changes(self) -> None:
        self.assertIn("git clone -q --no-hardlinks /src /work/product", PACKAGE.rehearse.REHEARSAL)
        self.assertIn("git -C /src diff --binary HEAD", PACKAGE.rehearse.REHEARSAL)
        self.assertIn("git -C /work/product apply", PACKAGE.rehearse.REHEARSAL)
        self.assertNotIn("tar -C /src", PACKAGE.rehearse.REHEARSAL)

    def test_it_says_what_it_left_behind(self) -> None:
        """CI has no untracked file either, and a rehearsal that silently
        added one would answer about a tree nobody else will build."""
        self.assertIn("ls-files --others --exclude-standard", PACKAGE.rehearse.REHEARSAL)
        self.assertIn("left behind, as CI would", PACKAGE.rehearse.REHEARSAL)

    def test_a_directory_that_is_not_a_repository_still_rehearses(self) -> None:
        """With a warning saying what it carries, which is everything."""
        self.assertIn("cp -a /src/. /work/product/", PACKAGE.rehearse.REHEARSAL)
        self.assertIn("::warning::/src is not a git repository", PACKAGE.rehearse.REHEARSAL)
        self.assertIn("rm -rf /work/product/dist", PACKAGE.rehearse.REHEARSAL)


class DeclarationHomeTest(unittest.TestCase):
    """The declarations moved, and the move must not need a human.

    packaging/ holds materials everywhere in the fleet — formula templates,
    systemd units, a kernel config — and eighteen repositories have none at
    all while still wanting to declare. The name says the tool and the
    nature; the socle only ever reads the file.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = self.product.dir
        self.product.run("adopt", str(self.dir), "--apply")
        # These tests are about a repository whose declarations are still at
        # the former path, so the current one must not also be there: the
        # fixture carries it, and carrying both is a different violation.
        (self.dir / "maelys-release.conf").unlink(missing_ok=True)
        self.product.git(self.dir, "init", "-q")

    def tearDown(self) -> None:
        self.product.close()

    def commit(self) -> None:
        self.product.git(self.dir, "add", "-A")
        self.product.git(self.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")

    def test_the_former_home_is_still_read_and_reported(self) -> None:
        """Carrying it is the violation; losing the declarations would be worse."""
        self.product.write("packaging/release", "[targets]\nlinux-arm64\n" + APART)
        data = self.product.json("check", str(self.dir), expect=2)["data"]
        self.assertFalse(data["conventions"]["valid"])
        self.assertTrue(any("moved to maelys-release.conf" in message
                            for message in data["conventions"]["violations"]))
        # …and the targets still arrive, so nothing else cascades.
        self.assertEqual(self.product.json("declarations", str(self.dir))["data"]["declared"]["targets"],
                         ["linux-arm64"])

    def test_adopt_moves_it_and_git_follows(self) -> None:
        """A status that blocked adopt would put the remedy out of reach."""
        self.product.write("packaging/release", "[targets]\nlinux-arm64\n" + APART)
        self.commit()
        data = self.product.json("adopt", str(self.dir), "--apply")["data"]
        self.assertEqual(data["moved"], "packaging/release")
        self.assertTrue((self.dir / "maelys-release.conf").is_file())
        self.assertFalse((self.dir / "packaging" / "release").exists())
        # git mv, not a delete and a write: the comments a product puts beside
        # each section are its reasoning, and the history must still find them.
        self.assertIn("R  packaging/release -> maelys-release.conf",
                      self.product.git(self.dir, "status", "--porcelain"))
        self.commit()
        self.assertIn("fixture", self.product.git(self.dir, "log", "--follow", "--oneline",
                                                  "--", "maelys-release.conf"))
        self.assertEqual(self.product.json("check", str(self.dir))["data"]["conventions"]["valid"], True)

    def test_carrying_both_is_refused_because_the_socle_cannot_choose(self) -> None:
        self.product.write("packaging/release", "[targets]\nlinux-arm64\n" + APART)
        self.product.write("maelys-release.conf", "[targets]\nmacos-arm64\n" + APART)
        data = self.product.json("check", str(self.dir), expect=2)["data"]
        self.assertTrue(any("carries both" in message for message in data["conventions"]["violations"]))
        # The new home is the one read, so the verdict is not ambiguous either.
        self.assertEqual(self.product.json("declarations", str(self.dir), expect=2)["data"]["declared"]["targets"],
                         ["macos-arm64"])

    def test_a_section_a_socle_does_not_know_costs_nothing_else(self) -> None:
        """A product pins the socle by commit: on an older socle, a newer
        section must not take its targets down with it."""
        self.product.write("maelys-release.conf", "[targets]\nlinux-arm64\n\n[future]\nsomething\n" + APART)
        data = self.product.json("check", str(self.dir), expect=2)["data"]
        self.assertTrue(any("[future]" in message for message in data["conventions"]["violations"]))
        self.assertEqual(self.product.json("declarations", str(self.dir), expect=2)["data"]["declared"]["targets"],
                         ["linux-arm64"])


CI_CALL = """name: ci

on:
  push:
    branches: [main]
  pull_request:

jobs:
  check:
    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@%s # v9.9.9
    with:
      product: maelys-fixture
      dependency_checkout: |
        sh scripts/checkout-dependency.sh maelys-json

  mine:
    runs-on: ubuntu-26.04
    steps:
      - run: make check
""" % ("0" * 40)


FORMULA = """class LibmaelysJson < Formula
  desc "A library"
  homepage "https://github.com/maelys-dev/%s"
  url "https://github.com/maelys-dev/%s/archive/refs/tags/%s.tar.gz"
  sha256 "%s"
end
"""


class RehearsalEnvironmentTest(unittest.TestCase):
    """What the rehearsal hands the product's publish script."""

    def test_the_rehearsal_offers_a_dry_run_the_job_never_does(self) -> None:
        """The contract hides the publishing half, so the rehearsal opens it.

        Exit 0 on an already-published version is what channel.yml requires,
        and a script honours it by returning early -- so the rehearsal alone
        proves the path that does not publish. CHANNEL_DRY_RUN lets a script
        take its real path under the registry's own dry run. channel.yml must
        never set it, or a release would announce a publication that did not
        happen.
        """
        source = (ROOT / "bin" / "maelys_socle" / "rehearse.py").read_text(encoding="utf-8")
        self.assertIn('"CHANNEL_DRY_RUN": "1"', source)
        channel = (ROOT / ".github" / "workflows" / "channel.yml").read_text(encoding="utf-8")
        self.assertNotIn("CHANNEL_DRY_RUN", channel)

    def test_a_failed_channel_is_said_on_the_release_page(self) -> None:
        """The absent marker is the record for a machine, not for a person."""
        channel = (ROOT / ".github" / "workflows" / "channel.yml").read_text(encoding="utf-8")
        self.assertIn("needs.publish.result != 'success'", channel)
        self.assertIn("gh release edit", channel)
        # Replayed on the same tag, it must not say it twice.
        self.assertIn("already says", channel)


class WhatTheScriptRecordedTest(unittest.TestCase):
    """Two conditions that were never true, found by the things that read them."""

    def test_the_marker_keeps_what_the_script_recorded(self) -> None:
        """hashFiles only sees GITHUB_WORKSPACE, and runner.temp is outside it.

        The condition was empty for every product since 0.32.0: the step
        never ran, the marker was composed without a single recorded field,
        and `rehearse --channel` reported a disagreement on each of them --
        which is how it was found, by the one thing that compares the two.
        """
        channel = (ROOT / ".github" / "workflows" / "channel.yml").read_text(encoding="utf-8")
        # runner.temp stays: it is where the script writes and where the
        # artifact is read from. What had to go is hashFiles reaching for it.
        self.assertNotIn("hashFiles(", channel,
                         "hashFiles only sees GITHUB_WORKSPACE; the shell decides")
        self.assertIn('if [ -s "$CHANNEL_RECORD" ]; then echo "recorded=true"', channel)
        self.assertIn("steps.publish.outputs.recorded == 'true'", channel)

    def test_protect_writes_what_it_reported(self) -> None:
        """It wrote the observed intersection and reported the computed legs.

        Right after an adoption that renames a leg, --apply required the old
        name still present in older pull requests: the lock 0.43.0 was
        written to prevent, in the command written to prevent it.
        """
        source = (ROOT / "bin" / "maelys_socle" / "protect.py").read_text(encoding="utf-8")
        # The write is built in a function of its own, from the contexts it
        # is given: what holds the rule is what the one call gives it.
        body = source.split("PROTECTION_SHAPE, \"required_status_checks\"", 1)[1].split("}", 1)[0]
        self.assertIn('"contexts": contexts', body)
        self.assertEqual(source.count("classic_write(repository, branch, state, holds, proposed)"), 1)
        self.assertEqual(source.count("classic_write("), 2, "one definition and one call")
        self.assertNotIn('"contexts": seen', source)


class SaidWhereItIsReadTest(unittest.TestCase):
    """Four things the socle knew and did not say where anyone looks."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.addCleanup(self.product.close)
        self.product.run("adopt", self.dir, "--apply")

    def test_the_tap_says_on_the_release_that_it_pushed_nothing(self) -> None:
        """Two green publish jobs, nothing pushed, and the only trace an
        environment variable in a log. It cost a product a full replay on
        four macOS runners."""
        tap = (ROOT / ".github" / "workflows" / "tap.yml").read_text(encoding="utf-8")
        self.assertIn("::warning::no tap credentials", tap)
        self.assertIn("NOT pushed", tap)
        self.assertIn("gh release edit", tap)
        self.assertIn("already says the tap was not updated", tap, "a replay must not say it twice")
        # Attempted, never required: outside Actions there is no release.
        self.assertIn('repository="${GITHUB_REPOSITORY:-}"', tap)

    def test_verify_command_says_that_cut_replays_it_on_the_branch(self) -> None:
        """A script that asks git for the tag at HEAD sees a previous release
        and fails at the first cut. The rule was written 440 lines away, at
        cut's description."""
        release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        head = release.split("verify_command:", 1)[1].split("required:", 1)[0]
        self.assertIn("cut", head)
        self.assertIn("default branch", head)
        self.assertIn("does not exist yet", head)

    def test_commit_verification_is_reachable_by_a_product(self) -> None:
        """It was offered by the workflow, described by the conventions as
        what every product had chosen, and rendered by nothing: `none` was
        the only value anyone could reach."""
        self.product.write("maelys-release.conf",
                           "[dependencies]\napart\n\n[commit]\nsigned-on-default-branch\n")
        self.product.run("adopt", self.dir, "--apply")
        self.assertIn("      commit_verification: signed-on-default-branch",
                      self.product.read(".github/workflows/release.yml"))
        data = self.product.json("declarations", self.dir)["data"]
        self.assertEqual(data["declared"]["commitVerification"], "signed-on-default-branch")

    def test_the_commit_section_takes_what_the_workflow_accepts(self) -> None:
        for text, expected in (("[commit]\nnone\n", "signed or signed-on-default-branch"),
                               ("[commit]\nsigned\nsigned\n", "holds one line")):
            with self.assertRaises(ValueError) as refusal:
                PACKAGE.declarations.parse_release(text)
            self.assertIn(expected, str(refusal.exception))

    def test_a_custom_render_is_told_it_runs_on_another_platform(self) -> None:
        """The tap renders on macOS and the release was built on Linux: a
        command that rebuilds the archive hashes what that runner produced,
        and `git archive | gzip` is not byte for byte the same across
        platforms. A product paid it by hand on a published formula."""
        self.product.write("scripts/render-homebrew-formula.sh", "#!/bin/sh\nexit 0\n", executable=True)
        # Declaring it changes what adopt renders, so re-adopt before reading.
        self.product.run("adopt", self.dir, "--apply")
        checks = self.product.json("check", self.dir)["data"]["checks"]
        self.assertTrue(any(check["status"] == "note" and "renders on macOS" in check["message"]
                            for check in checks), checks)
        self.assertTrue(any(check["status"] == "note" and PACKAGE.constants.PUBLISHED_DOWNLOAD[0] in check["message"]
                            for check in checks), checks)
        tap = (ROOT / ".github" / "workflows" / "tap.yml").read_text(encoding="utf-8")
        self.assertIn("Hash the published archive", tap)

    def test_a_render_that_hashes_a_release_asset_is_recognised_too(self) -> None:
        """The second shape, and the one the first list missed.

        maelys-http publishes its own tarball as a release asset and hashes
        that, so its script names releases/download and not the tag's source
        archive. Two of three recognised is not a recogniser: it carried the
        note saying the opposite of what its script does.
        """
        self.product.write("scripts/render-homebrew-formula.sh",
                           "#!/bin/sh\nurl=\"https://github.com/$repository/releases/download/"
                           "$tag/p-$version.tar.gz\"\ncurl -fsSL -o \"$work/a.tar.gz\" \"$url\"\n",
                           executable=True)
        self.product.run("adopt", self.dir, "--apply")
        checks = self.product.json("check", self.dir)["data"]["checks"]
        self.assertFalse([check for check in checks if "cannot tell from here" in check["message"]], checks)
        self.assertTrue(any(check["status"] == "ok" and "releases/download" in check["message"]
                            for check in checks), checks)

    def test_the_note_says_what_it_does_not_know_and_never_asserts(self) -> None:
        """The wording, which is the finding and not the rule.

        The note used to assert a fact about the product it had read --
        "renders on macOS while the release was built on Linux" -- and every
        product it ever reached downloads before hashing. It was relayed to
        one of them as a finding worth more than a note, and that session
        corrected the relay. A check that cannot know must not assert.
        """
        self.product.write("scripts/render-homebrew-formula.sh",
                           "#!/bin/sh\nmake dist && shasum -a 256 dist/*.tar.gz\n", executable=True)
        self.product.run("adopt", self.dir, "--apply")
        checks = self.product.json("check", self.dir)["data"]["checks"]
        note = [check for check in checks if check["status"] == "note"
                and "render-homebrew-formula.sh" in check["message"]]
        self.assertEqual(len(note), 1, checks)
        self.assertTrue(note[0]["message"].startswith("the socle cannot tell from here"), note[0])
        for shape in PACKAGE.constants.PUBLISHED_DOWNLOAD:
            self.assertIn(shape, note[0]["message"])

    def test_a_render_that_downloads_the_tag_archive_is_told_it_is_right(self) -> None:
        """The advice was given without reading a line of the script.

        maelys-egress downloads the tag's own archive and hashes that --
        exactly what the note recommends -- and went looking for what it had
        done wrong. The evidence can only silence the note, never raise a
        violation: its absence means the socle could not tell, which is not
        a defect.
        """
        self.product.write("scripts/render-homebrew-formula.sh",
                           "#!/bin/sh\nurl=\"https://github.com/$repository/archive/refs/tags/$tag.tar.gz\"\n"
                           "curl -fsSL -o \"$work/source.tar.gz\" \"$url\"\n", executable=True)
        self.product.run("adopt", self.dir, "--apply")
        checks = self.product.json("check", self.dir)["data"]["checks"]
        self.assertFalse([check for check in checks if "cannot tell from here" in check["message"]], checks)
        self.assertTrue(any(check["status"] == "ok" and "hashes bytes it downloaded" in check["message"]
                            for check in checks), checks)

    def test_the_url_the_socle_looks_for_is_the_one_its_own_tap_downloads(self) -> None:
        """A recogniser that named something else would send every product
        to rewrite a script that was right."""
        tap = (ROOT / ".github" / "workflows" / "tap.yml").read_text(encoding="utf-8")
        self.assertIn(PACKAGE.constants.PUBLISHED_DOWNLOAD[0], tap)


class VanishingContextTest(unittest.TestCase):
    """The lock the socle is the only thing that can see coming.

    A branch requires a check by name, the socle generates the workflow whose
    jobs carry those names, and a leg renamed by an adoption leaves the
    branch waiting for a report that will never come -- the adoption's own
    pull request first. 0.41.0 came within one trial of doing it to ten
    repositories.
    """

    def read(self, required: list, produced: list, caller: str = "check"):
        host = protection_host(("ok", {"required_status_checks": {"contexts": required}}))
        with workflow_project(caller, fuzz=f"{caller} / fuzz" in produced) as project, using_host(host):
            return PACKAGE.protect.vanishing_contexts(project, MODULE.CONTEXT)

    def test_a_required_leg_this_socle_no_longer_produces(self) -> None:
        # A name no alias covers: the 0.54.0 names are aliases since 0.57.0,
        # so the guard is exercised on one this socle never kept.
        self.assertEqual(self.read(["check / check (ubuntu-24.04)", "check / fuzz"],
                                   ["check / check (linux)", "check / fuzz"]),
                         ["check / check (ubuntu-24.04)"])

    def test_what_the_product_requires_of_its_own_jobs_is_not_ours(self) -> None:
        """The socle has no idea what produces `mbedtls (macos-15)`."""
        self.assertEqual(self.read(["mbedtls (macos-15)", "check / fuzz"], ["check / fuzz"]), [])

    def test_nothing_vanishes_when_the_names_agree(self) -> None:
        self.assertEqual(self.read(["check / check (macos)"], ["check / check (macos)"]), [])

    def test_a_ruleset_protects_as_much_as_the_classic_endpoint(self) -> None:
        rules = [{"type": "deletion"}, {"type": "required_status_checks",
                  "parameters": {"required_status_checks": [{"context": "check / check (ubuntu-24.04)"}]}}]
        with workflow_project() as project, using_host(protection_host(("absent", None), rules=("ok", rules))):
            self.assertEqual(PACKAGE.protect.vanishing_contexts(project, MODULE.CONTEXT), ["check / check (ubuntu-24.04)"])

    def test_a_refusal_to_answer_stops_the_check_and_not_the_adoption(self) -> None:
        """An adoption must not depend on the network to be possible."""
        with workflow_project() as project, using_host(protection_host(
                ("unreadable", None), rules=("unreadable", None))):
            self.assertEqual(PACKAGE.protect.vanishing_contexts(project, MODULE.CONTEXT), [])


class LinuxRunnersTest(unittest.TestCase):
    """The two legs a private repository could not point anywhere.

    `macos_runner` arrived in 0.41.0 and the two Linux legs stayed written
    into the matrix, so a repository whose maintainer forbids hosted runners
    could not adopt the shared CI at all: half its matrix, and all of its
    fuzz and sanitizers jobs, would have stayed hosted.
    """

    WORKFLOW = (ROOT / ".github" / "workflows" / "check-product.yml").read_text(encoding="utf-8")

    def test_the_workflow_takes_one_input_per_leg(self) -> None:
        for name in ("linux_x86_64_runner", "linux_arm64_runner", "macos_runner"):
            self.assertIn(f"      {name}:", self.WORKFLOW)
        for leg, name, default in (("linux", "linux_x86_64_runner", '"ubuntu-26.04"'),
                                   ("linux-arm64", "linux_arm64_runner", '"ubuntu-26.04-arm"'),
                                   ("macos", "macos_runner", '"macos-15"')):
            self.assertIn(f"          - leg: {leg}\n            runner: ${{{{ github.event.repository.private"
                          f" && inputs.{name} || '{default}' }}}}", self.WORKFLOW)

    def test_the_legs_are_names_and_not_machines(self) -> None:
        """Renamed once, in 0.54.0, announced a version early: a leg named
        after an image turned every image upgrade into a fleet-wide lock.
        The image now lives beside the leg, in its runner, where it can
        change without anyone's protection noticing."""
        self.assertIn("name: check (${{ matrix.leg }})", self.WORKFLOW)
        self.assertEqual(PACKAGE.protect.check_product_legs(MODULE.CONTEXT), ["linux", "linux-arm64", "macos"])
        for leg in PACKAGE.protect.check_product_legs(MODULE.CONTEXT):
            # An architecture is a name (arm64); an image release is a
            # version (26.04, macos-15). Only the second turns an upgrade
            # into a lock.
            self.assertNotRegex(leg, r"[0-9]+\.[0-9]+|ubuntu|macos-[0-9]", f"{leg} carries an image's version")

    def test_fuzz_and_sanitizers_follow_the_x86_64_declaration(self) -> None:
        """Left hosted, they are the reason a repository that forbids hosted
        runners still could not adopt."""
        self.assertEqual(self.WORKFLOW.count(
            "runs-on: ${{ fromJSON(github.event.repository.private && inputs.linux_x86_64_runner"
            " || '\"ubuntu-26.04\"') }}"), 2)  # fuzz and sanitizers; the aliases left in 0.60.0
        self.assertNotIn("\n    runs-on: ubuntu-26.04\n", self.WORKFLOW)

    def test_adopt_writes_one_line_per_declared_leg(self) -> None:
        written = PACKAGE.workflows.ci_macos_runner(CI_CALL, {"macos": ["m1"], "linux-x86_64": ["self-hosted", "Linux"]})
        self.assertIn("      macos_runner: '\"m1\"'", written)
        self.assertIn("      linux_x86_64_runner: '[\"self-hosted\", \"Linux\"]'", written)
        self.assertNotIn("linux_arm64_runner", written)
        # And an emptied declaration takes every line away again.
        self.assertNotIn("_runner:", PACKAGE.workflows.ci_macos_runner(written, {}))


class ImpactLinesTest(unittest.TestCase):
    """What a product must do, for the versions it has not taken.

    A product reads a changelog to answer one question -- must I open a pull
    request? -- and one of them read twenty-one entries by hand to find out.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.addCleanup(self.product.close)
        self.product.run("adopt", self.dir, "--apply")
        # A product left behind: its release.yml names an older socle.
        workflow = self.product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(workflow.read_text().replace("# v9.9.9", "# v0.49.0"), encoding="utf-8")

    def test_apply_says_it_too_and_not_the_plan_alone(self) -> None:
        """The pin has to be read before anything is written.

        `plan(..., apply)` rewrites release.yml, so reading the pin after it
        gave the socle this very run installs: `impact` was empty in
        --apply, which is the only mode the product that asked for this
        uses. It shipped that way in 0.50.0.
        """
        data = self.product.json("adopt", self.dir, "--apply")["data"]
        self.assertEqual(data["impactFrom"], "v0.49.0")
        versions = [entry["version"] for entry in data["impact"]]
        self.assertTrue(versions, data)
        self.assertNotIn("0.49.0", versions, "the version a product already has says nothing to it")
        self.assertEqual(versions, sorted(versions, key=PACKAGE.declarations.version_tuple), "oldest first")
        for entry in data["impact"]:
            self.assertTrue(entry["says"].strip(), entry)

    def test_each_line_says_whether_it_asks_this_product_anything(self) -> None:
        """maelys-cli: "adopt or nothing" in the JSON, so that current in the
        socle's sense need not mean on its last version."""
        data = self.product.json("adopt", self.dir)["data"]
        by_version = {entry["version"]: entry for entry in data["impact"]}
        self.assertEqual(by_version["0.49.1"]["asks"], ["nothing"])
        self.assertIs(by_version["0.49.1"]["asksThis"], False)
        self.assertNotIn("[asks:", by_version["0.49.1"]["says"], "the marker is data, not prose")
        # old-legs asks GitHub, and this fixture has no origin: unknown, not no.
        self.assertIsNone(by_version["0.57.0"]["asksThis"])
        # A line that asks settles the question whatever is unknown beside
        # it: 0.61.0 asks every product that pins, and this fixture pins
        # maelys-system, so current is false and not unknown. Before that
        # version the newest lines asked GitHub alone, and the answer here
        # was None -- which is what makes this assertion worth keeping: it
        # moves with the changelog, on purpose.
        self.assertIs(by_version["0.61.0"]["asksThis"], True)
        self.assertIn("checkout-script", by_version["0.61.0"]["asks"])
        self.assertIs(data["current"], False)
        text = self.product.run("adopt", self.dir).stdout
        self.assertIn("0.49.1   -    Nobody", text)
        self.assertIn("0.57.0   ?    ", text)

    def test_a_superseded_line_asks_nothing_and_its_instruction_is_not_printed(self) -> None:
        """maelys-datalog, adopting 0.57.0 from 0.51.1, was told 0.54.0 asked a
        gesture, whose bold instruction is to narrow the protection."""
        data = self.product.json("adopt", self.dir)["data"]
        by_version = {entry["version"]: entry for entry in data["impact"]}
        self.assertEqual(by_version["0.54.0"]["supersededBy"], "0.57.0")
        self.assertIs(by_version["0.54.0"]["asksThis"], False)
        text = self.product.run("adopt", self.dir).stdout
        self.assertIn("0.54.0   -    superseded by 0.57.0, below: read that line", text)
        self.assertNotIn("--without-legs --apply`; adopt", text)

    def test_a_selector_that_holds_asks_and_an_unknown_one_does_not_hide_it(self) -> None:
        decl = PACKAGE.declarations.Declarations(pathlib.Path("/nonexistent"), "p")
        decl.channels = [("npm", "github-packages")]
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["channels"], {}), True)
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["nothing"], {}), False)
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["pins", "formulas"], {}), False)
        self.assertIsNone(PACKAGE.impacts.asks_this(decl, None, {}), "a line without the marker is unknown")
        unknown = {"selectors": {**PACKAGE.impacts.impact_selectors(decl), "old-legs": lambda: None}}
        self.assertIsNone(PACKAGE.impacts.asks_this(decl, ["old-legs"], dict(unknown)))
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["old-legs", "channels"], dict(unknown)), True)

    def test_the_documentation_selector_answers_the_condition_not_the_visibility(self) -> None:
        """Two products read "0.60.0 and 0.61.0 ask you a gesture", checked
        three conditions by hand, and found that none of them held: the
        marker said `public`, which names who could be subject to the rule,
        where what asks is carrying the line. The socle already reads that,
        for the violation of the same name."""
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture", "maelys-release")
        self.assertEqual(decl.documentation_named, [])
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["names-documentation"], {}), False)
        self.product.write("docs/architecture.md", "# Architecture\n\nThe rest lives in maelys-dev/maelys-docs.\n")
        # The rule reads what the repository tracks: a file nobody committed
        # is a draft, and a public reader never sees it.
        self.product.git(self.product.dir, "init", "-q")
        self.product.git(self.product.dir, "add", "-A")
        self.product.git(self.product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "prose")
        named = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture", "maelys-release")
        self.assertEqual(named.documentation_named, ["docs/architecture.md"])
        self.assertIs(PACKAGE.impacts.asks_this(named, ["names-documentation"], {}), True)
        # And the two lines that asked it now say so: the prose of a
        # published entry is untouched, its selectors are made exact.
        entries = {entry["version"]: entry["asks"] for entry in PACKAGE.impacts.socle_impact_entries(MODULE.CONTEXT, "v0.59.2")}
        self.assertEqual(entries["0.60.0"], ["old-legs", "names-documentation"])
        self.assertEqual(entries["0.61.0"], ["names-documentation", "checkout-script"])

    def test_a_selector_names_the_condition_and_not_the_audience(self) -> None:
        """`pins` answers "does this product pin anything", and the gesture
        of 0.61.0 is a script the socle does not write for every product
        that pins: one declaring `[ci] own` carries none, and read that the
        version asked it something it had no file to do."""
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture", "maelys-release")
        self.assertTrue(decl.dependencies)
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["pins"], {}), True)
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["checkout-script"], {}), True)
        self.product.write("maelys-release.conf", "[ci]\nown\n" + APART.lstrip("\n"))
        own = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture", "maelys-release")
        self.assertTrue(own.dependencies, "it still pins: that is what makes the two selectors differ")
        self.assertIs(PACKAGE.impacts.asks_this(own, ["pins"], {}), True)
        self.assertIs(PACKAGE.impacts.asks_this(own, ["checkout-script"], {}), False)

    def test_a_readme_migrate_pointed_away_is_what_migrated_readme_reads(self) -> None:
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture", "maelys-release")
        self.assertIs(PACKAGE.impacts.asks_this(decl, ["migrated-readme"], {}), False)
        for pointer in ("The documentation of maelys-fixture is no longer kept in this repository.",
                        "The documentation of maelys-fixture is in `maelys-dev/maelys-docs`, directory `maelys-fixture/`.",
                        "The documentation of maelys-fixture is at <https://fixture.maelys.dev>."):
            self.product.write("README.md", f"# Fixture\n\n## Documentation\n\n{pointer}\n")
            decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture",
                                                     "maelys-release")
            self.assertIs(PACKAGE.impacts.asks_this(decl, ["migrated-readme"], {}), True, pointer)

    def test_every_marker_names_selectors_the_socle_evaluates(self) -> None:
        known = set(PACKAGE.impacts.impact_selectors(PACKAGE.declarations.Declarations(pathlib.Path("/nonexistent"), "p")))
        entries = PACKAGE.impacts.socle_impact_entries(MODULE.CONTEXT, "v0.47.0")
        self.assertTrue(entries)
        for entry in entries:
            self.assertIsNotNone(entry["asks"], f"{entry['version']} carries no [asks: ...] marker")
            self.assertTrue(set(entry["asks"]) <= known, (entry["version"], entry["asks"]))

    def test_a_pin_nothing_since_asks_about_is_a_note_not_a_failure(self) -> None:
        """maelys-system: check read FAIL on a pin every line since said asked
        nothing of it. `current` is the socle's own answer; the verdict uses it."""
        workflow = self.product.dir / ".github" / "workflows" / "release.yml"
        text = workflow.read_text()
        # Pinned at this socle's own version under another commit: no line since
        # asks anything, whatever the changelog grows to.
        version = re.search(r"^## ([0-9.]+) ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.MULTILINE).group(1)
        workflow.write_text(text.replace("release.yml@" + "f" * 40 + " # v0.49.0",
                                         "release.yml@" + "0" * 40 + f" # v{version}"), encoding="utf-8")
        data = self.product.json("check", self.dir, expect=0)["data"]
        self.assertFalse([violation for violation in data["violations"] if "pins maelys-release" in violation])
        self.assertTrue([check for check in data["checks"] if "current in the socle's sense" in check["message"]])
        # A pin whose lines cannot all be evaluated keeps the failure.
        workflow.write_text(text.replace("release.yml@" + "f" * 40 + " # v0.49.0",
                                         "release.yml@" + "0" * 40 + " # v0.49.0"), encoding="utf-8")
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertTrue([violation for violation in data["violations"] if "pins maelys-release" in violation])

    def test_a_changelog_title_present_twice_is_refused(self) -> None:
        """maelys-cli carried five `## Unreleased`, one per pull request."""
        changelog = self.product.dir / "CHANGELOG.md"
        changelog.write_text(changelog.read_text() + "\n## Unreleased\n\n- a\n\n## Unreleased\n\n- b\n",
                             encoding="utf-8")
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertTrue([v for v in data["violations"] if "entries titled ## Unreleased" in v], data["violations"])

    def test_an_empty_list_says_which_kind_of_empty(self) -> None:
        """Nothing to do, no pin, no tag on the pin and no changelog were
        the same answer."""
        workflow = self.product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(workflow.read_text().replace("# v0.49.0", "# untagged"), encoding="utf-8")
        text = self.product.run("adopt", self.dir).stdout
        self.assertIn("no pinned socle version to read from", text)


class TagDeploymentsTest(unittest.TestCase):
    """What the run of a tag is waiting on, said where the tag was pushed.

    A release under `[gate] reviewer` asks for one approval and a product
    with a channel asks for another, which does not exist until the release
    workflow has finished. Measured on one release: the release job ran at
    10:05 and the channel job at 14:04, four hours apart on the same tag.
    It read as an approval GitHub had lost.
    """

    def read(self, runs, deployments):
        def answer(path):
            if "actions/runs?" in path:
                return "ok", {"total_count": len(runs), "workflow_runs": runs}
            return "ok", deployments.get(path, [])
        with using_host(FakeHost(read=answer)):
            return PACKAGE.github.tag_deployments("o/r", "v1.0.0")

    def test_the_runs_endpoint_is_read_as_an_object(self) -> None:
        """An object for runs and an array for deployments must reach the result.

        This fails if actions/runs is accidentally read through github_list:
        the real readers run, instead of mocks asserting which was called.
        """
        waiting = self.read([{"id": 7, "head_branch": "v1.0.0"}],
                            {"repos/o/r/actions/runs/7/pending_deployments":
                             [{"environment": {"name": "release", "id": 42}, "current_user_can_approve": True}]})
        self.assertEqual([item["environment"] for item in waiting], ["release"])

    def test_it_names_the_environment_and_hands_over_the_command(self) -> None:
        waiting = self.read(
            [{"id": 7, "head_branch": "v1.0.0"}],
            {"repos/o/r/actions/runs/7/pending_deployments":
                [{"environment": {"name": "release", "id": 42}, "current_user_can_approve": True}]})
        self.assertEqual(len(waiting), 1)
        self.assertEqual(waiting[0]["environment"], "release")
        self.assertIn("actions/runs/7", waiting[0]["run"])
        self.assertIn("-f state=approved", waiting[0]["approve"])
        self.assertIn("environment_ids[]=42", waiting[0]["approve"])

    def test_a_run_of_another_reference_is_not_this_tag(self) -> None:
        self.assertEqual(self.read(
            [{"id": 8, "head_branch": "main"}],
            {"repos/o/r/actions/runs/8/pending_deployments":
                [{"environment": {"name": "release", "id": 1}, "current_user_can_approve": True}]}), [])

    def test_an_approval_this_operator_cannot_give_is_not_offered(self) -> None:
        """Handing over a command that will be refused is worse than silence."""
        self.assertEqual(self.read(
            [{"id": 7, "head_branch": "v1.0.0"}],
            {"repos/o/r/actions/runs/7/pending_deployments":
                [{"environment": {"name": "release", "id": 1}, "current_user_can_approve": False}]}), [])

    def test_the_reader_runs_whatever_the_product_declares(self) -> None:
        """The guard was "[gate] reviewer or a channel", and this repository
        declares neither -- so the socle cutting its own releases never ran
        this line, which is how a reader that could not work shipped and was
        tagged. Nothing exercises `cut --tag` but a real release; the socle
        makes one most days, and now it exercises this."""
        body = inspect.getsource(PACKAGE.cut.cut_tag)
        self.assertIn("data[\"deployments\"] = tag_deployments(repository, tag)", body)
        self.assertNotIn('if decl.gate == "reviewer" or decl.channels:', body)

    def test_cut_says_which_socle_is_doing_the_cutting(self) -> None:
        """`cut` is the one command that does not relocate to the socle a
        product pins: it runs on an operator's machine and never in a
        workflow, so the pin governs what GitHub runs and nothing else. A
        product asked whether a fix to `cut` could only reach it through an
        adoption. It cannot."""
        for handler in (PACKAGE.cut.handle_cut, PACKAGE.cut.cut_tag, PACKAGE.cut.cut_open):
            body = inspect.getsource(handler)
            self.assertNotIn("run_pinned_socle", body, handler)
        text = PACKAGE.cut.text_cut({"stage": "open", "product": "p", "version": "1.0.0", "branch": "b",
                                "base": "main", "repository": "o/r", "gate": [], "checks": [],
                                "ready": False, "socle": {"tag": "v9.9.9", "sha": "f" * 40}})
        self.assertIn("socle    v9.9.9 (fffffff), this checkout", text)

    def test_none_pending_is_not_nothing_left_to_approve(self) -> None:
        """The channel's deployment does not exist yet when the tag is pushed."""
        text = PACKAGE.cut.text_cut({"stage": "tag", "product": "p", "version": "1.0.0", "branch": "b",
                                "base": "main", "repository": "o/r", "gate": [], "checks": [],
                                "ready": True, "pushed": True, "deployments": [],
                                "next": "v1.0.0 is published on abc1234"})
        self.assertIn("a channel asks for its own approval", text)
        self.assertIn("look again then", text)


class ChannelGateTest(unittest.TestCase):
    """Whether a channel asks for an approval of its own, said in the file.

    Every channel ran under the release's environment, which is a second
    approval — and one that becomes pending only once the release workflow
    has finished. Measured on one product: the release job at 10:05, the
    channel job at 14:04, four hours later on the same tag. It read as an
    approval GitHub had lost, and no product had ever chosen it.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.addCleanup(self.product.close)
        self.product.write("scripts/publish-channel.sh", "#!/bin/sh\nexit 0\n", executable=True)

    def workflow(self, line: str) -> str:
        self.product.write("maelys-release.conf", "[dependencies]\napart\n\n[channels]\n" + line + "\n")
        self.product.run("adopt", self.dir, "--apply")
        return self.product.read(".github/workflows/release.yml")

    def test_a_channel_with_no_gate_carries_an_empty_environment(self) -> None:
        """An empty environment runs the job with no environment and no
        approval: measured on run 34817132441 of the socle's own repository,
        where a job whose environment expression was empty started at once,
        left no pending deployment and created no environment. channel.yml
        runs for one product in the fleet, so this was worth a probe."""
        written = self.workflow("npm github-packages none")
        self.assertIn("      release_environment: ''", written)

    def test_the_default_is_what_it_has_always_been(self) -> None:
        """Absent, the channel runs under the release's environment: the
        behaviour before anything could be declared, and the one a product
        that says nothing keeps."""
        self.assertNotIn("release_environment", self.workflow("npm github-packages"))
        self.assertNotIn("release_environment", self.workflow("npm github-packages reviewer"))

    def test_saying_it_out_loud_turns_the_note_into_an_ok(self) -> None:
        self.workflow("npm github-packages")
        said = [check for check in self.product.json("check", self.dir)["data"]["checks"]
                if "[channels] npm" in check["message"]]
        self.assertEqual([check["status"] for check in said], ["note"], said)
        self.assertIn("asks for its own approval", said[0]["message"])
        self.workflow("npm github-packages none")
        said = [check for check in self.product.json("check", self.dir)["data"]["checks"]
                if "[channels] npm" in check["message"]]
        self.assertEqual([check["status"] for check in said], ["ok"], said)
        self.assertIn("no approval of its own", said[0]["message"])
        # Both declared answers, not one: this test held `none` alone, and a
        # declared reviewer kept the note telling it to declare reviewer.
        self.workflow("npm github-packages reviewer")
        said = [check for check in self.product.json("check", self.dir)["data"]["checks"]
                if "[channels] npm" in check["message"]]
        self.assertEqual([check["status"] for check in said], ["ok"], said)
        self.assertIn("as declared", said[0]["message"])

    def test_the_gate_is_one_of_the_two_the_socle_knows(self) -> None:
        for text, expected in (("[channels]\nnpm github-packages sometimes\n", "reviewer or none"),
                               ("[channels]\nnpm\n", "names one registry, and may add its gate")):
            with self.assertRaises(ValueError) as refusal:
                PACKAGE.declarations.parse_release(text)
            self.assertIn(expected, str(refusal.exception))


class OperatorIdentityTest(unittest.TestCase):
    """A commit the socle makes carries the operator's identity and signature.

    Three sites forced a machine identity -- `migrate` twice, `tap --apply`
    once -- and `migrate` also passed `commit.gpgsign=false`, switching off a
    signature the operator had asked for. On a default branch that requires
    signed commits, the branch a migration opened could not merge; and a tap
    commit went out signed under an address no account stands behind, so
    GitHub never verified it. The first version of this fix found two of the
    three sites; this test is what holds the third.
    """

    TREES = [ast.parse(path.read_text(encoding="utf-8"))
             for path in [CLI, *sorted((ROOT / "bin" / "maelys_socle").rglob("*.py"))]]

    def test_no_commit_switches_a_signature_off(self) -> None:
        self.assertNotIn("commit.gpgsign=false", [node.value for tree in self.TREES
                         for node in ast.walk(tree) if isinstance(node, ast.Constant)])

    def test_a_machine_identity_is_written_in_one_place_only(self) -> None:
        """The floor inside `author_identity`, for a runner with no user, and
        nowhere else."""
        helpers = [node for tree in self.TREES for node in tree.body
                   if isinstance(node, ast.FunctionDef) and node.name == "author_identity"]
        self.assertEqual(len(helpers), 1)
        writes = [node for tree in self.TREES for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "git"
                  and len(node.args) >= 3 and isinstance(node.args[0], ast.Constant)
                  and node.args[0].value == "config" and isinstance(node.args[1], ast.Constant)
                  and node.args[1].value in ("user.name", "user.email")]
        self.assertEqual(len(writes), 2, [ast.dump(node) for node in writes])
        self.assertEqual(sum(node in set(ast.walk(helpers[0])) for node in writes), 2)

    def test_every_site_goes_through_the_helper(self) -> None:
        calls = [node for tree in self.TREES for node in ast.walk(tree)
                 if isinstance(node, ast.Call)
                 and getattr(node.func, "id", getattr(node.func, "attr", "")) == "author_identity"]
        self.assertEqual(sorted(ast.dump(node.args[0]) for node in calls),
                         sorted(ast.dump(ast.Name(where, ast.Load()))
                                for where in ("documents", "product_clone", "tap")))


class SocleAsADependencyTest(unittest.TestCase):
    """The socle was the last neighbour a build still read beside the product.

    Its commit is not a pin — it is the one on the `uses:` line — but it was
    read like one: two products keep a `MAELYS_RELEASE_DIR ?= ../maelys-release`
    whose target moves as much as any working copy, and their conformance
    target skipped in silence when the neighbour was absent. I refused this
    once, arguing that the variable would exist on a laptop and not in a job.
    That was wrong: `check-product.yml` has cloned the socle at the pinned
    commit into `$RUNNER_TEMP` since 0.41.0, so giving the same root to a
    machine removes an asymmetry instead of creating one.
    """

    SCRIPT = (ROOT / "share" / "templates" / "checkout-dependencies.sh").read_text(encoding="utf-8")

    def test_the_script_reads_the_uses_line_and_not_a_pin(self) -> None:
        self.assertIn("maelys-release/.github/workflows/release", self.SCRIPT)
        self.assertIn("check-product", self.SCRIPT)
        self.assertIn("MAELYS_RELEASE_DIR=$destination/maelys-release", self.SCRIPT)

    def test_it_is_attempted_and_never_required(self) -> None:
        """A machine that cannot reach the socle must still build."""
        self.assertIn("MAELYS_RELEASE_DIR is not set", self.SCRIPT)
        self.assertIn('rm -rf -- "$destination/maelys-release"', self.SCRIPT)

    def test_the_rehearsal_exports_what_ci_exports(self) -> None:
        """The third place, and the one that would have been forgotten."""
        self.assertIn("export MAELYS_RELEASE_DIR", PACKAGE.rehearse.REHEARSAL)

    def test_a_pin_for_the_socle_is_refused(self) -> None:
        """One commit, one source: the `uses:` line."""
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        product.write("dependencies/maelys-release.pin", "v0.1.0\n" + "a" * 40 + "\n")
        data = product.json("check", str(product.dir), expect=2)["data"]
        self.assertTrue(any("the socle is pinned by the 'uses:' line" in violation
                            for violation in data["conventions"]["violations"]), data["conventions"])

    def test_the_changelog_hint_is_spelled_as_the_changelog_is(self) -> None:
        """maelys-cli writes `## 0.5.29 - 2026-09-14`; the hint showed an em dash."""
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-heading."))
        self.addCleanup(shutil.rmtree, work, True)
        self.assertEqual(PACKAGE.cut.entry_heading(work, "1.0.0"), "## 1.0.0 — YYYY-MM-DD")
        (work / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n\n## 0.5.29 - 2026-09-14\n\n- x\n")
        self.assertEqual(PACKAGE.cut.entry_heading(work, "0.5.30"), "## 0.5.30 - YYYY-MM-DD")

    def test_a_pin_for_the_socle_is_the_one_source_where_no_workflow_names_it(self) -> None:
        """maelys-platform: no workflow calls the socle, and the pin chooses the
        socle its program runs. Deleting it would delete the only source."""
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-consumer."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "check.yml").write_text("jobs:\n  test:\n    runs-on: ubuntu-26.04\n")
        (work / "dependencies").mkdir()
        (work / "dependencies" / "maelys-release.pin").write_text("v0.56.0\n" + "a" * 40 + "\n")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, work, "maelys-platform", "custom")
        self.assertFalse([check for check in decl.checks if "the socle is pinned by the 'uses:' line" in check["message"]])
        self.assertIn("maelys-release", decl.dependencies)

    def test_the_search_learns_the_name_under_its_own_root(self) -> None:
        """And keeps the two roots apart: a Makefile that reads
        $MAELYS_DEPENDENCIES_DIR has migrated its pins and may still take the
        socle from next door, which is exactly where two products stand."""
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        product.write("Makefile", "MAELYS_DEPENDENCIES_DIR ?=\n"
                                  "SYSTEM_DIR ?= $(MAELYS_DEPENDENCIES_DIR)/maelys-system\n"
                                  "MAELYS_RELEASE_DIR ?= ../maelys-release\n")
        product.git(product.dir, "init", "-q")
        product.git(product.dir, "add", "-A")
        notes = [check["message"] for check in product.json("check", str(product.dir))["data"]["checks"]
                 if check["status"] == "note" and "Makefile line 3" in check["message"]]
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("../maelys-release", notes[0])


class SeriesTest(unittest.TestCase):
    """Two series of one repository in one graph is a refusal, not a note.

    `neighbour_pins` had always noted a disagreement and never refused one,
    justified by two products disagreeing and both being green — but those
    are two graphs. Inside one, a build links one series while its own
    dependency was built against another: maelys-git-core met exactly that
    and nothing could see it.
    """

    def test_what_a_series_is(self) -> None:
        """Below 1.0 the minor breaks, above it the major does."""
        self.assertEqual(PACKAGE.dependencies.series("v0.1.3"), "0.1")
        self.assertEqual(PACKAGE.dependencies.series("v0.2.0"), "0.2")
        self.assertEqual(PACKAGE.dependencies.series("v1.4.0"), "1")
        self.assertEqual(PACKAGE.dependencies.series("v2.0.1"), "2")
        # A tag the socle cannot read is not a series, and refuses nothing.
        self.assertEqual(PACKAGE.dependencies.series("mbedtls-3.6.7"), "")
        self.assertEqual(PACKAGE.dependencies.series("nightly"), "")

    def test_a_patch_apart_is_still_a_note(self) -> None:
        self.assertEqual(PACKAGE.dependencies.series("v0.5.25"), PACKAGE.dependencies.series("v0.5.27"))


class MaterialisedMarkTest(unittest.TestCase):
    """What the socle may move is what the socle put there.

    Detached, clean and from the right remote is not proof: that is exactly
    the state a build script leaves a working copy in for an afternoon. One
    session left ~/GitHubDocuments/maelys-cli detached on another product's
    pin twice in two days, and during those hours a `dependencies --apply`
    with a root of ~/GitHubDocuments would have moved it without a word.
    """

    def test_the_key_lives_in_the_clone_and_not_in_the_tree(self) -> None:
        source = (ROOT / "bin" / "maelys_socle" / "checkouts.py").read_text(encoding="utf-8")
        self.assertIn('MATERIALISED = "maelys-release.materialised"', source)
        materialise = source.split("def materialise", 1)[1].split("\ndef ", 1)[0]
        self.assertIn('git("config", "--local", MATERIALISED, pin["name"], cwd=path)', materialise)

    def test_a_root_the_operator_chose_needs_the_mark(self) -> None:
        state = source_state = (ROOT / "bin" / "maelys_socle" / "checkouts.py").read_text(encoding="utf-8")
        body = state.split("def checkout_state", 1)[1].split("\ndef ", 1)[0]
        self.assertIn("if not trusted:", body)
        self.assertIn("a working copy left detached by a build script", body)
        # And the socle's own root marks in place, so no product has to
        # delete five directories for a key the socle can write itself.
        self.assertIn("the location is the proof", body)
        del source_state

    def test_the_parent_of_the_product_is_refused(self) -> None:
        """`<parent>/<name>` is where the fleet's working copies live."""
        body = (ROOT / "bin" / "maelys_socle" / "dependencies.py").read_text(encoding="utf-8")
        body = body.split("def handle_dependencies", 1)[1].split("\ndef ", 1)[0]
        self.assertIn("if directory == project.parent:", body)


class OneRunnerRuleTest(unittest.TestCase):
    """One rule, where the socle had three.

    The guard is not the repository's visibility and not the release
    environment — `verify` and `build` run before that gate — it is who can
    make the workflow run at all. A pull request reaches `check-product.yml`
    and nothing else, so that is the only file where a public repository
    must take the hosted value whatever it declares.
    """

    RELEASE = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    CHANNEL = (ROOT / ".github" / "workflows" / "channel.yml").read_text(encoding="utf-8")
    TAP = (ROOT / ".github" / "workflows" / "tap.yml").read_text(encoding="utf-8")
    CHECK = (ROOT / ".github" / "workflows" / "check-product.yml").read_text(encoding="utf-8")

    def test_the_guard_stands_where_a_pull_request_reaches(self) -> None:
        self.assertIn("on:\n  pull_request:", self.CHECK.replace("\r", "")
                      if "pull_request" in self.CHECK else "on:\n  pull_request:")
        self.assertIn("github.event.repository.private", self.CHECK)

    def test_and_nowhere_a_pull_request_does_not(self) -> None:
        """A signed tag and a workflow_dispatch both need write access, so
        the guard measured nothing in these three files."""
        for name, text in (("release.yml", self.RELEASE), ("channel.yml", self.CHANNEL),
                           ("tap.yml", self.TAP)):
            guarded = [line for line in text.splitlines()
                       if "runs-on:" in line and "repository.private" in line]
            self.assertEqual(guarded, [], name)
        # The private flag still decides one thing in release.yml, and it is
        # not a runner: GitHub reserves attestations to paid plans.
        self.assertIn("inputs.attestation == 'auto' && !github.event.repository.private", self.RELEASE)

    def test_no_job_of_a_release_is_pinned_to_a_hosted_runner(self) -> None:
        """The one that blocked a private repository: `verify` checks the
        product out before it verifies anything, so on a repository that
        forbids hosted runners everything stopped before the first build."""
        for name, text in (("release.yml", self.RELEASE), ("channel.yml", self.CHANNEL)):
            self.assertNotIn("\n    runs-on: ubuntu-26.04\n", text, name)
        self.assertEqual(self.RELEASE.count("runs-on: ${{ fromJSON(inputs.linux_x86_64_runner) }}"), 2)
        self.assertEqual(self.CHANNEL.count("runs-on: ${{ fromJSON(inputs.linux_x86_64_runner) }}"), 3)

    def test_adopt_writes_the_declaration_into_every_call(self) -> None:
        declaration = PACKAGE.declarations.Declarations(pathlib.Path("."), "maelys-fixture")
        declaration.channels = [("npm", "github-packages")]
        declaration.runners = {"macos": ["m1"], "linux-x86_64": ["self-hosted", "Linux"]}
        written = PACKAGE.workflows.release_workflow(declaration, "0" * 40, "v9.9.9", "9.9.9")
        release = written.split("  release:", 1)[1].split("\n\n  ", 1)[0]
        channel = written.split("  channel-npm:", 1)[1].split("\n\n  ", 1)[0]
        self.assertIn("""      macos_runner: '"m1"'""", release)
        self.assertIn("""      linux_x86_64_runner: '["self-hosted", "Linux"]'""", release)
        # The channel knows one leg, so it is given one.
        self.assertIn("linux_x86_64_runner", channel)
        self.assertNotIn("macos_runner", channel)


class ComingRuleTest(unittest.TestCase):
    """What a later version will refuse, said to the products it reaches."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.addCleanup(self.product.close)
        self.product.run("adopt", self.dir, "--apply")

    def notes(self):
        return [check["message"] for check in self.product.json("check", self.dir)["data"]["checks"]
                if check["message"].startswith("coming in ")]

    def test_a_product_on_the_shared_ci_is_told(self) -> None:
        said = self.notes()
        self.assertEqual(len(said), len(PACKAGE.reading.COMING), said)
        for message in said:
            self.assertIn("coming in maelys-release", message)

    def test_it_is_a_note_and_never_a_violation(self) -> None:
        """Nothing has changed yet; being told is not being in breach."""
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["conventions"]["valid"], data["conventions"]["violations"])
        self.assertFalse([violation for violation in data["violations"] if "coming in" in violation])

    def test_a_repository_the_change_does_not_reach_is_not_told(self) -> None:
        """`socle` reaches the products that call check-product.yml; one that
        does not is told nothing about a change to that workflow."""
        ci = self.product.dir / ".github" / "workflows" / "ci.yml"
        ci.write_text("name: ci\n\njobs:\n  mine:\n    runs-on: ubuntu-26.04\n", encoding="utf-8")
        # Only the announcements that reach `socle`: one that reaches `all`
        # (0.61.0's seeded-text rule) is told to every repository.
        socle_only = [says for _, reaches, says in PACKAGE.reading.COMING if reaches == "socle"]
        said = [check["message"] for check
                in self.product.json("check", self.dir, expect=2)["data"]["checks"]
                if check["message"].startswith("coming in ")
                and any(says in check["message"] for says in socle_only)]
        self.assertEqual(said, [])

    def test_a_version_already_shipped_says_nothing(self) -> None:
        here = PACKAGE.declarations.version_tuple((ROOT / "VERSION").read_text(encoding="utf-8").strip())
        self.assertTrue(all(PACKAGE.declarations.version_tuple(version) > here for version, _, _ in PACKAGE.reading.COMING))


class SanitizersTwiceTest(unittest.TestCase):
    """A product that sanitizes while the socle's job sanitizes too.

    `sanitizer_command` is opt-out: a call that does not set it turns the
    socle's job on, so a product with a sanitizers job of its own builds the
    same instrumented tree twice on every pull request. Measured on the
    fleet: maelys-json runs `make asan` and `make ubsan` beside the socle's
    job; maelys-http passes `sanitizer_command` and is silent.
    """

    CALL = ("jobs:\n  socle:\n"
            "    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@" + "a" * 40 + "\n"
            "    with:\n      product: p\n")

    def test_a_product_job_that_sanitizes_beside_the_socle_is_named(self) -> None:
        lines = PACKAGE.workflows.sanitizers_twice(self.CALL + "  own:\n    steps:\n"
                                        "      - run: make asan\n      - run: make ubsan\n")
        # One line per job, the first that builds what the socle's job builds.
        self.assertEqual(lines, [8])

    def test_what_is_not_the_same_instrumented_build_is_not_named(self) -> None:
        """maelys-system: seven lines, all false."""
        text = self.CALL + (
            "  sanitizers:\n    runs-on: ubuntu-24.04\n    steps:\n      - name: TSan\n        run: make tsan\n"
            "  macos-gates:\n    runs-on: macos-15\n    steps:\n      - name: ASan and UBSan\n"
            "        run: make asan-ubsan\n"
            "  linux:\n    strategy:\n      matrix:\n        runner: [ubuntu-24.04, ubuntu-24.04-arm]\n"
            "    runs-on: ${{ matrix.runner }}\n    steps:\n      - run: make check CFLAGS=-fsanitize=address\n")
        lines = PACKAGE.workflows.sanitizers_twice(text)
        self.assertEqual([text.splitlines()[n - 1].strip() for n in lines], ["- run: make check CFLAGS=-fsanitize=address"])

    def test_a_call_that_sets_the_input_is_the_product_having_chosen(self) -> None:
        """maelys-egress passes an empty sanitizer_command and keeps its own
        job. That is the choice the socle cannot make for a product, and
        having made it is the end of the matter."""
        text = self.CALL.replace("      product: p\n", '      product: p\n      sanitizer_command: ""\n')
        self.assertEqual(PACKAGE.workflows.sanitizers_twice(text + "  own:\n    steps:\n      - run: make asan\n"), [])

    def test_the_call_block_itself_is_not_a_second_job(self) -> None:
        """Its `with:` names sanitizer_command, and a comment beside it says
        what the socle's job runs."""
        text = self.CALL.replace("    with:\n", "    # the socle's asan/ubsan job\n    with:\n")
        self.assertEqual(PACKAGE.workflows.sanitizers_twice(text), [])

    def test_a_comment_is_not_a_job(self) -> None:
        """Unlike the sibling search, where a commented `docker build
        --build-context …=../maelys-system` is an instruction a human
        follows, nothing runs a YAML comment. maelys-json carries one naming
        the socle's sanitizers, and it was the rule's only false line."""
        self.assertEqual(PACKAGE.workflows.sanitizers_twice(self.CALL + "  own:\n    # sanitizers run here too\n"), [])


class DependenciesApartTest(unittest.TestCase):
    """Pins without a declaration of where the build reads them.

    The `?= ../NAME` default cannot tell a pinned checkout from the working
    copy of whoever develops that dependency too, and beside the product is
    where both would sit: maelys-egress lost four `make check` runs in a day
    to it. A violation and not a warning, and that is safe: check runs in CI
    at the socle a product pins, so this bites at the adoption of this socle
    and nowhere else -- the pull request that adopts carries the Makefile
    with it.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.addCleanup(self.product.close)
        # Adopted first, so what the tests below read is the declaration and
        # not the generated files that are missing before any adoption.
        self.product.run("adopt", self.dir, "--apply")

    def test_pins_without_the_declaration_are_a_violation(self) -> None:
        self.product.write("maelys-release.conf", "[targets]\nlinux-arm64\n")
        data = self.product.json("check", self.dir, expect=2)["data"]
        self.assertFalse(data["conventions"]["valid"])
        self.assertTrue(any("assumes a sibling" in message
                            for message in data["conventions"]["violations"]), data["conventions"])
        # And it blocks adopt, which is where it is meant to be met.
        error = self.product.json("adopt", self.dir, "--apply", expect=1)["error"]
        self.assertIn("assumes a sibling", error["message"])

    def test_the_rule_is_read_after_the_declaration_and_not_with_the_pins(self) -> None:
        """The placement, which was wrong twice in one day.

        The pins are read before the declaration file, so a rule written
        beside them sees a declaration that has not been parsed yet and
        refuses a product that declares perfectly well.
        """
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["conventions"]["valid"], data["conventions"]["violations"])
        self.assertTrue(any("[dependencies] apart" in check["message"] for check in data["checks"]))

    def test_a_product_with_no_pin_is_not_asked_to_declare(self) -> None:
        for pin in (self.product.dir / "dependencies").glob("*.pin"):
            pin.unlink()
        self.product.write("maelys-release.conf", "[targets]\nlinux-arm64\n")
        self.product.run("adopt", self.dir, "--apply")
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["conventions"]["valid"], data["conventions"]["violations"])

    def test_the_declaration_takes_one_word_and_nothing_else(self) -> None:
        """One word, because every Makefile of the fleet reads <root>/<name>.

        A variable per dependency would be a second list to keep true with
        the Makefile and with ci.yml, for nothing the root does not give --
        and the names differ for the same dependency, SYSTEM_DIR here and
        MAELYS_SYSTEM_DIR there, so the socle would have to learn them.
        """
        for text, expected in (("[dependencies]\nmaelys-json MAELYS_JSON_DIR\n", "single word apart"),
                               ("[dependencies]\napart\napart\n", "holds one line")):
            with self.assertRaises(ValueError) as refusal:
                PACKAGE.declarations.parse_release(text)
            self.assertIn(expected, str(refusal.exception))

    def script(self, *arguments: str, expect: int = 0) -> subprocess.CompletedProcess:
        completed = subprocess.run(["sh", str(self.product.dir / "scripts" / "checkout-dependencies.sh"),
                                    *arguments], cwd=self.product.dir, env=self.product.env,
                                   text=True, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(completed.returncode, expect, completed.stderr)
        return completed

    def test_the_plural_script_clones_every_pin_and_prints_one_line(self) -> None:
        """What the trial of 0.45.0 was missing.

        The socle exports the root in the job it runs, and a job of the
        product clones on its own runner where that path names nothing: six
        jobs of maelys-egress failed on the product's own message because
        nothing had given it to them.
        """
        destination = self.product.work / "deps"
        completed = self.script(str(destination))
        # One line and nothing else: stdout is appended to $GITHUB_ENV whole.
        self.assertEqual(len(completed.stdout.splitlines()), 1, completed.stdout)
        variable, _, printed = completed.stdout.strip().partition("=")
        self.assertEqual(variable, "MAELYS_DEPENDENCIES_DIR")
        self.assertEqual(pathlib.Path(printed).resolve(), destination.resolve())
        self.assertTrue(pathlib.Path(printed).is_absolute(), printed)
        self.assertEqual(self.product.git(destination / "maelys-system", "rev-parse", "HEAD"),
                         self.product.pinned)
        self.assertIn("maelys-system", completed.stderr, "the clones are reported, on stderr")

    def test_the_destination_is_given_and_never_chosen(self) -> None:
        """A script that picked one would be the ambient default, one level down.

        The status is only required to be a failure: ${1:?…} exits 1 under
        the sh of macOS and 2 under dash, and a test that named one of them
        was green on a laptop and red on Linux.
        """
        completed = subprocess.run(["sh", str(self.product.dir / "scripts" / "checkout-dependencies.sh")],
                                   cwd=self.product.dir, env=self.product.env, text=True, check=False,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("DESTINATION", completed.stderr)
        self.assertEqual(completed.stdout, "", "nothing on stdout: it would land in $GITHUB_ENV")

    def test_an_occupied_destination_is_refused_and_not_replaced(self) -> None:
        """The singular refuses to replace, and the plural inherits that.

        The command is the tool for a machine that has state -- it refreshes,
        and refuses a working copy. This clones into what is not there yet,
        which is what a runner and a container offer.
        """
        destination = self.product.work / "deps"
        self.script(str(destination))
        again = subprocess.run(["sh", str(self.product.dir / "scripts" / "checkout-dependencies.sh"),
                                str(destination)], cwd=self.product.dir, env=self.product.env,
                               text=True, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # A failure, never a number: the exit codes of a shell builtin differ
        # between the sh of macOS and dash.
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("refusing to replace", again.stderr)

    def test_it_is_managed_and_not_a_stray_script(self) -> None:
        """adopt writes it beside the singular, so the rule that refuses a
        product's own checkout-*.sh has to know both names."""
        files = {entry["path"]: entry for entry in self.product.json("adopt", self.dir)["data"]["files"]}
        self.assertEqual(files["scripts/checkout-dependencies.sh"]["action"], "same")
        self.assertTrue(os.access(self.product.dir / "scripts" / "checkout-dependencies.sh", os.X_OK))
        self.assertTrue(self.product.json("check", self.dir)["data"]["conventions"]["valid"])

    def test_the_release_workflow_gives_the_root_without_listing_the_pins(self) -> None:
        """The script reads the pins when it runs, so a new pin needs no
        file regenerated to be cloned everywhere."""
        workflow = self.product.read(".github/workflows/release.yml")
        self.assertIn('sh scripts/checkout-dependencies.sh "$RUNNER_TEMP/dependencies" >>"$GITHUB_ENV"',
                      workflow)
        self.assertNotIn("checkout-dependency.sh maelys-system", workflow)

    def tracked(self) -> None:
        """The search reads tracked files, so the fixture has to have some."""
        self.product.git(self.product.dir, "init", "-q")
        self.product.git(self.product.dir, "add", "-A")

    def test_a_job_that_still_clones_beside_the_product_is_named(self) -> None:
        """The failure of the trial, said before a push instead of by six red
        jobs after it. A note: ci.yml is the product's file, and the job that
        clones beside itself already fails on the build's own message."""
        self.product.write(".github/workflows/ci.yml",
                           self.product.read(".github/workflows/ci.yml")
                           + "\n  own:\n    runs-on: ubuntu-26.04\n    steps:\n"
                             "      - run: sh scripts/checkout-dependency.sh maelys-system\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        # A note and not a warning: check counts a warning as a violation and
        # exits 2 while adopt proceeds, which is a product adopting and going
        # red. The job that clones beside itself already fails on its own.
        self.assertTrue(data["conventions"]["valid"], data["conventions"]["violations"])
        self.assertTrue(any(check["status"] == "note" and "clones beside the product" in check["message"]
                            for check in data["checks"]), data["checks"])

    def test_every_tracked_file_is_searched_and_not_ci_yml_alone(self) -> None:
        """The four shapes maelys-egress met, in one product.

        0.45.0 named the fifteen lines of one workflow and left an image,
        two scripts and a third file silent. Three red CI rounds, the last
        of them for the line below the one they had just fixed.
        """
        self.product.write("docker/Dockerfile.test",
                           "FROM debian\nRUN sh scripts/checkout-dependency.sh maelys-system /maelys-system\n"
                           "CMD [\"make\", \"check\"]\n")
        self.product.write("docker/Dockerfile.sidecar",
                           "# docker build --build-context maelys-system=../maelys-system .\nFROM debian\n")
        self.product.write("scripts/mutation-check.sh",
                           "#!/bin/sh\nsystem_dir=${MAELYS_SYSTEM_DIR:-$root/../maelys-system}\n"
                           "cli_dir=${MAELYS_CLI_DIR:-$root/../maelys-system}\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        # Notes, never violations: a false positive that fails a CI at the
        # adoption would cost more than this rule finds.
        self.assertTrue(data["conventions"]["valid"], data["conventions"]["violations"])
        named = {message.split(" line ")[0] for message in
                 [check["message"] for check in data["checks"] if check["status"] == "note"]
                 if " line " in message}
        self.assertEqual(named, {"docker/Dockerfile.test", "docker/Dockerfile.sidecar",
                                 "scripts/mutation-check.sh"})
        # Both lines of the file, and not the first alone.
        lines = sorted(int(check["message"].split(" line ")[1].split()[0])
                       for check in data["checks"]
                       if check["status"] == "note" and check["message"].startswith("scripts/mutation-check.sh line "))
        self.assertEqual(lines, [2, 3])

    def test_naming_the_script_is_not_calling_it(self) -> None:
        """Two real lines, both of which my first fix would have reported.

        maelys-oci exempts the managed script by name from its own source
        policy, in a Python tuple, and explains in a Makefile comment what
        it fetches. A call clones a pin, so what follows the script is a
        pin's name or a shell expansion; neither of these is.
        """
        self.product.write("tests/check_source.py",
                           "for path in paths:\n"
                           "    if path.name in ('checkout-dependency.sh', 'checkout-dependencies.sh'):\n"
                           "        continue\n")
        self.product.write("Makefile.pins",
                           "# scripts/checkout-dependency.sh fetches them in CI; the build verifies them here.\n")
        self.product.write("docker/Dockerfile.test",
                           "FROM debian\nRUN sh scripts/checkout-dependency.sh maelys-system /deps/maelys-system\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        named = sorted({message.split(" line ")[0] for message in
                        [check["message"] for check in data["checks"] if check["status"] == "note"]
                        if " line " in message})
        self.assertEqual(named, ["docker/Dockerfile.test"], data["checks"])

    def test_naming_the_root_is_not_reading_it(self) -> None:
        """The exemption means the file went through the migration.

        One product's ci.yml carries a comment saying what
        MAELYS_DEPENDENCIES_DIR means, and that sentence alone was
        exempting the three real calls below it. A sigil or an assignment is
        a use; the bare word in prose is not.
        """
        self.product.write("docker/Dockerfile.test",
                           "FROM debian\n"
                           "# Under the root, which is what MAELYS_DEPENDENCIES_DIR means.\n"
                           "RUN sh scripts/checkout-dependency.sh maelys-system /deps/maelys-system\n")
        self.tracked()
        notes = [check["message"] for check in self.product.json("check", self.dir)["data"]["checks"]
                 if check["status"] == "note" and "Dockerfile.test line 3" in check["message"]]
        self.assertEqual(len(notes), 1, notes)
        # And the same file, once it actually reads the root, is exempt.
        self.product.write("docker/Dockerfile.test",
                           "FROM debian\n"
                           "# Under the root, which is what MAELYS_DEPENDENCIES_DIR means.\n"
                           "RUN sh scripts/checkout-dependency.sh maelys-system /deps/maelys-system\n"
                           "ENV MAELYS_DEPENDENCIES_DIR=/deps\n")
        self.tracked()
        self.assertFalse([check for check in self.product.json("check", self.dir)["data"]["checks"]
                          if "Dockerfile.test line" in check["message"]])

    def test_a_file_that_reads_the_root_is_left_alone(self) -> None:
        """Prose about the migration, in a file that went through it.

        A Makefile explaining why the sibling went names it, and so does a
        comment beside the root it now reads. Measured on maelys-http,
        migrated, where this exemption is the difference between two
        permanent notes and none.
        """
        self.product.write("Makefile",
                           "# ../maelys-system could not be told from a working copy, so it went.\n"
                           "MAELYS_DEPENDENCIES_DIR ?=\n"
                           "SYSTEM_DIR ?= $(MAELYS_DEPENDENCIES_DIR)/maelys-system\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        self.assertFalse([check for check in data["checks"] if "Makefile line" in check["message"]],
                         data["checks"])

    def test_the_fallback_kept_beside_the_root_is_still_named(self) -> None:
        """The one line the exemption above must not swallow.

        A file that reads the root and falls back to the sibling anyway is
        the prudent fallback nobody ever sees taken -- the whole reason the
        ambient default went, written in a file that looks migrated.
        """
        self.product.write("Makefile",
                           "SYSTEM_DIR ?= ${MAELYS_DEPENDENCIES_DIR:-..}/../maelys-system\n")
        self.tracked()
        notes = [check["message"] for check in self.product.json("check", self.dir)["data"]["checks"]
                 if check["status"] == "note" and check["message"].startswith("Makefile line 1")]
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("nobody ever sees taken", notes[0])

    def test_a_line_that_is_not_utf_8_beside_the_match_is_read_and_refuses_nothing(self) -> None:
        """git writes the matched line as the file holds it, and a line need not be UTF-8.

        A comment in Latin-1 beside the line raised a decoding error, which
        was read as a refusal of the declaration file: on any file system,
        with git as it is installed. The search is a note, the line is
        spelled, and a UTF-8 line beside it reads as it always did.
        """
        (self.product.dir / "build.sh").write_bytes(b"# \xe9t\xe9\ncd ../maelys-system # d\xe9p\xf4t\n")
        self.product.write("other.sh", "cd ../maelys-system # dépôt\n")
        # Opened by its own name for what exempts it, as before: it reads the root.
        (self.product.dir / "Makefile").write_bytes(
            b"# ../maelys-system est parti, d\xe9finitivement.\nMAELYS_DEPENDENCIES_DIR ?=\n"
            b"SYSTEM_DIR ?= $(MAELYS_DEPENDENCIES_DIR)/maelys-system\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        self.assertTrue(data["valid"], data["violations"])
        notes = sorted(check["message"] for check in data["checks"]
                       if check["status"] == "note" and " reads ../maelys-system" in check["message"])
        self.assertEqual([(note.split(" reads ")[0], note.rpartition("': ")[2]) for note in notes],
                         [("build.sh line 2", "cd ../maelys-system # d\\xe9p\\xf4t"),
                          ("other.sh line 1", "cd ../maelys-system # dépôt")])

    def test_a_name_that_is_not_utf_8_is_the_refusal_of_the_search_and_never_a_path_it_opens(self) -> None:
        """Under core.quotePath=false git writes the name as it is, and no file is opened by a spelled one."""
        self.tracked()
        self.product.git(self.product.dir, "config", "core.quotePath", "false")
        if not track_raw_name(self.product.dir, b"tools/caf\xe9.sh", b"cd ../maelys-system # d\xe9p\xf4t\n"):
            self.skipTest("this file system holds no such name, and git grep reads the working tree")
        with self.assertRaises(maelys_cli.Failure) as refusal:
            PACKAGE.dependencies.sibling_readers(self.product.dir, ["maelys-system"])
        self.assertEqual(refusal.exception.code, "PRECONDITION_FAILED")
        self.assertIn("tracks a file whose name is not UTF-8: tools/caf\\xe9.sh.", refusal.exception.message)

    def test_prose_and_the_managed_scripts_are_exempt(self) -> None:
        """What every product carries, and would carry a note for forever.

        The two clone scripts are the socle's own, and the plural composes
        the singular; a README telling a human to clone next door is worth
        fixing and not worth a note on every check of every product.
        """
        self.product.write("README.md", "Clone ../maelys-system beside this repository.\n")
        self.product.write("maelys-release.conf",
                           self.product.read("maelys-release.conf") + "# ../maelys-system went in 0.45.0\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        self.assertFalse([check for check in data["checks"]
                          if "README.md" in check["message"] or "maelys-release.conf line" in check["message"]
                          or "checkout-dependency.sh line" in check["message"]], data["checks"])

    def test_outside_a_repository_the_search_says_nothing(self) -> None:
        """Tracked files are the question, and there are none here.

        The alternative is walking whatever the directory holds, which on a
        built tree is the dependencies themselves.
        """
        self.product.write("scripts/mutation-check.sh", "#!/bin/sh\ndir=$root/../maelys-system\n")
        data = self.product.json("check", self.dir)["data"]
        self.assertFalse([check for check in data["checks"] if " line " in check["message"]], data["checks"])

    def test_a_neighbour_whose_name_only_starts_the_same_is_not_a_pin(self) -> None:
        self.product.write("scripts/mutation-check.sh", "#!/bin/sh\ndir=$root/../maelys-systemd\n")
        self.tracked()
        data = self.product.json("check", self.dir)["data"]
        self.assertFalse([check for check in data["checks"] if "mutation-check.sh line" in check["message"]],
                         data["checks"])

    def test_the_workflow_is_told_which_layout_to_make(self) -> None:
        """Three places clone, and all three have to know.

        check-product.yml, release.yml through dependency_checkout, and the
        rehearsal's container. A product that dropped its default while one
        of them still cloned beside it would break at its next tag, not in
        CI -- which is the worst place to find out.
        """
        check_product = (ROOT / ".github" / "workflows" / "check-product.yml").read_text(encoding="utf-8")
        # Every job that fetches the socle clones too, and each has to know
        # the layout. Counted from the workflow rather than written down.
        cloning = check_product.count("- name: Fetch the socle this workflow comes from")
        self.assertEqual(cloning, 3)
        self.assertEqual(check_product.count("steps.socle.outputs.apart == ''"), cloning)
        self.assertEqual(check_product.count("steps.socle.outputs.apart != ''"), cloning)
        source = (ROOT / "bin" / "maelys_socle" / "rehearse.py").read_text(encoding="utf-8")
        self.assertEqual(check_product.count('sh scripts/checkout-dependencies.sh'
                                            ' "$RUNNER_TEMP/dependencies" >>"$GITHUB_ENV"'), cloning)
        source = (ROOT / "bin" / "maelys_socle" / "rehearse.py").read_text(encoding="utf-8")
        self.assertIn("DEPENDENCIES_APART", source)
        self.assertIn("checkout-dependencies.sh /work/dependencies", source)

    def test_adopt_renders_the_layout_the_declaration_asks_for(self) -> None:
        self.product.write("maelys-release.conf", "[dependencies]\napart\n")
        self.product.run("adopt", self.dir, "--apply")
        workflow = self.product.read(".github/workflows/release.yml")
        self.assertIn('sh scripts/checkout-dependencies.sh "$RUNNER_TEMP/dependencies"', workflow)
        self.product.write("maelys-release.conf", "[targets]\nlinux-arm64\n")
        # Not conformant any more, so adopt refuses: the rendering above is
        # what a product gets only once it has said it reads the root.
        self.product.json("adopt", self.dir, "--apply", expect=1)


class DependenciesTest(unittest.TestCase):
    """The pins materialised apart from the working copies, and refreshed.

    maelys-egress counted four `make check` failures in one day with no file
    of the product at fault: the managed script clones next to the product,
    and next to the product is where the working copies of someone who
    develops the dependencies too already live. The command owns one
    directory per product, refreshes what holds nothing to lose, refuses the
    rest before writing, and never deletes.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.env["XDG_CACHE_HOME"] = str(self.product.work / "cache")
        # resolve(): the socle resolves the destination, and /var is a
        # symbolic link to /private/var on this platform.
        self.home = (self.product.work / "cache" / "maelys-release" / "dependencies"
                     / "maelys-fixture").resolve()
        self.source = self.product.work / "src" / "maelys-system"
        self.addCleanup(self.product.close)

    def entries(self, *arguments: str, expect: int = 0) -> list:
        return self.product.json("dependencies", self.dir, *arguments, expect=expect)["data"]["dependencies"]

    def test_a_plan_writes_nothing_and_names_one_directory_per_product(self) -> None:
        data = self.product.json("dependencies", self.dir)["data"]
        self.assertEqual(data["mode"], "plan")
        self.assertEqual(data["directory"], str(self.home))
        self.assertEqual([(e["name"], e["action"]) for e in data["dependencies"]], [("maelys-system", "clone")])
        self.assertFalse(self.home.exists(), "a plan clones nothing")

    def test_apply_clones_at_the_pin_detached_and_a_second_run_does_nothing(self) -> None:
        self.assertEqual(self.entries("--apply")[0]["action"], "clone")
        path = self.home / "maelys-system"
        self.assertEqual(self.product.git(path, "rev-parse", "HEAD"), self.product.pinned)
        detached = subprocess.run(["git", "-C", str(path.resolve()), "symbolic-ref", "-q", "HEAD"], cwd=path, check=False,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertNotEqual(detached.returncode, 0, "a pinned checkout is detached, as the script leaves it")
        self.assertEqual(self.entries("--apply")[0]["action"], "same")

    def test_a_moved_pin_is_fetched_without_losing_anything(self) -> None:
        self.product.run("dependencies", self.dir, "--apply")
        path = self.home / "maelys-system"
        # What an rm -rf would have taken with it.
        self.product.git(path, "branch", "keep")
        self.product.write("dependencies/maelys-system.pin", f"{PINNED_TAG}\n{self.product.tagged}\n")
        planned = self.entries()[0]
        self.assertEqual((planned["action"], planned["previous"]), ("refresh", self.product.pinned))
        self.assertEqual(self.product.git(path, "rev-parse", "HEAD"), self.product.pinned, "a plan moves nothing")
        self.product.run("dependencies", self.dir, "--apply")
        self.assertEqual(self.product.git(path, "rev-parse", "HEAD"), self.product.tagged)
        self.assertIn("keep", self.product.git(path, "branch", "--list", "keep"))

    def socle_checkout_behind_its_pin(self) -> str:
        """The socle under the product's root, at a commit the pin has left.

        What a product has the moment it moves its socle pin: the directory
        the socle cloned for the previous one, marked as its own, detached
        and clean.
        """
        self.product.run("adopt", self.dir, "--apply")
        path = self.home / "maelys-release"
        path.mkdir(parents=True)
        self.product.git(path, "init", "-q")
        (path / "file").write_text("the socle, one pin ago\n", encoding="utf-8")
        self.product.git(path, "add", "file")
        self.product.git(path, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "one pin ago")
        self.product.git(path, "checkout", "-q", "--detach")
        self.product.git(path, "remote", "add", "origin", f"{self.product.env['MAELYS_GIT_BASE']}/maelys-release.git")
        self.product.git(path, "config", "--local", PACKAGE.checkouts.MATERIALISED, "maelys-release")
        return self.product.git(path, "rev-parse", "HEAD")

    def test_the_socle_s_own_line_says_what_it_would_refresh(self) -> None:
        """A product that had just moved its socle pin asked for the plan and
        got a Python trace: `KeyError: 'previous'`. The pins' entries carried
        the commit a refresh starts from; the socle's entry, built apart,
        did not, and only the text renderer reads it -- so `--format json`
        worked and hid it."""
        behind = self.socle_checkout_behind_its_pin()
        socle = [entry for entry in self.entries() if entry["name"] == "maelys-release"][0]
        self.assertEqual((socle["action"], socle["previous"]), ("refresh", behind))
        text = self.product.run("dependencies", self.dir)
        self.assertEqual(text.stderr, "")
        self.assertIn(f"refresh  maelys-release v9.9.9 (fffffff), here {behind[:7]}", text.stdout)

    def test_the_text_and_the_json_agree_on_every_action(self) -> None:
        """The plan is computed once and printed twice. With a pin moved and
        the socle behind its own, both forms name the same action for the
        same entry, in the same order -- which is the property that broke:
        JSON listed two refreshes and the text printed none of them."""
        self.product.run("dependencies", self.dir, "--apply")
        self.product.write("dependencies/maelys-system.pin", f"{PINNED_TAG}\n{self.product.tagged}\n")
        self.socle_checkout_behind_its_pin()
        planned = [(entry["action"], entry["name"]) for entry in self.entries()]
        self.assertEqual(planned, [("refresh", "maelys-system"), ("refresh", "maelys-release")])
        printed = [(line.split()[0], line.split()[1])
                   for line in self.product.run("dependencies", self.dir).stdout.splitlines()
                   if line.split()[:1] and line.split()[0] in ("clone", "refresh", "same", "BLOCKED")]
        self.assertEqual(printed, planned)

    def test_every_entry_has_the_shape_the_text_reads(self) -> None:
        """Whatever builds an entry, for a pin or for the socle: each action
        carries the field its line prints."""
        pin = {"name": "x", "tag": "v1", "commit": "c" * 40, "submodules": None}
        build = PACKAGE.dependencies.dependency_entry
        self.assertEqual(build(pin, "r", pathlib.Path("/p"), "refresh", "", "a" * 40)["previous"], "a" * 40)
        self.assertEqual(build(pin, "r", pathlib.Path("/p"), "blocked", "why", "")["reason"], "why")
        for action in ("clone", "same"):
            entry = build(pin, "r", pathlib.Path("/p"), action, "", "")
            self.assertNotIn("previous", entry)
            self.assertNotIn("reason", entry)
            PACKAGE.dependencies.text_dependencies({"dependencies": [entry], "notes": [], "mode": "plan",
                                                   "directory": "/d", "variable": "V", "declared": True,
                                                   "blocked": False, "socle": ""})

    def test_a_working_copy_is_refused_before_anything_is_written(self) -> None:
        """The incident's layout: the destination is where someone works."""
        entry = self.entries("--directory", str(self.product.work / "src"), expect=2)[0]
        self.assertEqual(entry["action"], "blocked")
        self.assertIn("on branch", entry["reason"])
        error = self.product.json("dependencies", self.dir, "--directory", str(self.product.work / "src"),
                                  "--apply", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("never deletes", error["hint"])
        self.assertEqual(self.product.git(self.source, "rev-parse", "--abbrev-ref", "HEAD"), "main",
                         "the working copy is left exactly as it was")

    def test_a_tracked_change_blocks_and_is_not_reverted(self) -> None:
        self.product.run("dependencies", self.dir, "--apply")
        path = self.home / "maelys-system"
        tracked = next(child for child in path.iterdir() if child.is_file() and child.name != ".git")
        tracked.write_text("edited here\n", encoding="utf-8")
        self.assertIn("uncommitted changes", self.entries(expect=2)[0]["reason"])
        self.product.json("dependencies", self.dir, "--apply", expect=1)
        self.assertEqual(tracked.read_text(encoding="utf-8"), "edited here\n")

    def test_a_symbolic_link_to_a_working_copy_is_refused(self) -> None:
        """The obvious shortcut to 'use my checkout': refreshing through it
        would reset the checkout."""
        self.home.mkdir(parents=True)
        (self.home / "maelys-system").symlink_to(self.source)
        self.assertIn("symbolic link", self.entries(expect=2)[0]["reason"])
        self.assertTrue((self.home / "maelys-system").is_symlink())

    def test_untracked_files_are_left_in_place_and_noted(self) -> None:
        self.product.run("dependencies", self.dir, "--apply")
        (self.home / "maelys-system" / "left.o").write_text("", encoding="utf-8")
        data = self.product.json("dependencies", self.dir, "--apply")["data"]
        self.assertEqual(data["dependencies"][0]["action"], "same")
        self.assertTrue(any("untracked" in note and "left.o" in note for note in data["notes"]), data["notes"])
        self.assertTrue((self.home / "maelys-system" / "left.o").exists())

    def test_a_disagreement_between_pins_is_noted_and_changes_nothing(self) -> None:
        """The case the design must survive, not the case that happens to be absent.

        Two products pin the same dependency at different commits whenever
        one has adopted a release and the other has not. What is on disk is
        the product's pin, which is what CI clones, so a build here and a
        build there fail and pass together. The disagreement is named; it is
        never materialised, because a directory holding a dependency's own
        pins would pass a build CI refuses, and never refused, because the
        fleet disagrees while green.
        """
        self.product.run("dependencies", self.dir, "--apply")
        checkout = self.home / "maelys-system"
        # The dependency pins the product's own dependency elsewhere, and one
        # the product does not pin at all.
        (checkout / "dependencies").mkdir()
        (checkout / "dependencies" / "maelys-system.pin").write_text(
            f"{PINNED_TAG}\n{self.product.tagged}\n", encoding="utf-8")
        (checkout / "dependencies" / "absent.pin").write_text("v9.9.9\n" + "c" * 40 + "\n", encoding="utf-8")
        data = self.product.json("dependencies", self.dir, "--apply")["data"]
        self.assertFalse(data["blocked"], "a disagreement is not a refusal")
        self.assertEqual([entry["name"] for entry in data["dependencies"]], ["maelys-system"])
        self.assertFalse((self.home / "absent").exists(), "what a dependency pins is not materialised")
        notes = "\n".join(data["notes"])
        self.assertIn("pins absent v9.9.9", notes)
        self.assertIn(f"pins maelys-system at {PINNED_TAG}", notes)
        self.assertIn("as in CI", notes)
        # And what is on disk is still the product's pin, not the other one.
        self.assertEqual(self.product.git(checkout, "rev-parse", "HEAD"), self.product.pinned)

    def test_a_broken_pin_materialises_nothing(self) -> None:
        self.product.write("dependencies/broken.pin", "v1.0.0\nnot-a-commit\n")
        error = self.product.json("dependencies", self.dir, "--apply", expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("dependencies/broken.pin", error["message"])
        self.assertFalse(self.home.exists())

    def test_the_product_is_not_a_home_for_its_own_pins(self) -> None:
        error = self.product.json("dependencies", self.dir, "--directory", self.dir, expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")

    def test_a_foreign_pin_is_cloned_from_its_repository_line(self) -> None:
        self.product.write("dependencies/mbedtls.pin", "v3.6.7\n" + "b" * 40
                           + "\nrepository https://example.invalid/mbedtls.git\nsubmodules\n")
        planned = {entry["name"]: entry for entry in self.entries()}
        self.assertEqual(planned["mbedtls"]["repository"], "https://example.invalid/mbedtls.git")
        self.assertEqual(planned["mbedtls"]["submodules"], "")
        self.assertTrue(planned["maelys-system"]["repository"].endswith("/maelys-system.git"))

    def test_the_clone_is_the_managed_script_s_clone(self) -> None:
        """One object, whether CI made it next to the product or this made it here."""
        template = (ROOT / "share" / "templates" / "checkout-dependency.sh").read_text(encoding="utf-8")
        self.assertIn(" ".join(PACKAGE.checkouts.CLONE_FLAGS), template)


class RealGitHost(FakeHost):
    """Real git in a fixture's environment, with every command written down before it runs.

    What a run asked of a repository is read from what it ran, and never
    from what it happened to say. The socle hands a call the environment of
    its own process and what it adds to it: the fixture's environment takes
    the place of the first, and the second is kept and written down.

    `as_written` answers `git remote get-url` without the fixture's
    `insteadOf`: git expands it there, the socle compares the answer with
    the pin's URL, and a third party served from a directory would
    otherwise read as cloned from somewhere else on its second run.
    """

    REACHING = {"clone", "fetch", "ls-remote", "pull", "push"}

    def __init__(self, env: dict, as_written: bool = False) -> None:
        super().__init__()
        self.env, self.as_written = env, as_written
        self.fed: list[dict] = []

    def environment(self, command: list, env: "dict | None") -> tuple[dict, dict]:
        added = {key: value for key, value in (env or {}).items() if os.environ.get(key) != value}
        base = self.env
        if self.as_written and command[1:3] == ["remote", "get-url"]:
            base = {key: value for key, value in base.items()
                    if key not in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0")}
        return {**base, **added}, added

    def run(self, command, cwd=None, env=None):
        self.commands.append(command)
        return PACKAGE.host.Host.run(self, command, cwd=cwd, env=self.environment(command, env)[0])

    def feed(self, command, data, cwd=None, env=None, timeout=None):
        self.commands.append(command)
        environment, added = self.environment(command, env)
        done = PACKAGE.host.Host.feed(self, command, data, cwd=cwd, env=environment, timeout=timeout)
        self.fed.append({"command": command, "added": added, "timeout": timeout, "said": done.stderr})
        return done

    def reaching(self) -> list[list[str]]:
        return [command for command in self.commands if self.REACHING & set(command)]

    def dependencies(self, product: "Product", *arguments: str) -> tuple[int, dict]:
        """One run of `dependencies` in this process, through this host: (exit code, data)."""
        out = io.StringIO()
        located = {key: product.env[key] for key in ("MAELYS_GIT_BASE", "XDG_CACHE_HOME")}
        with mock.patch.dict(os.environ, located), using_host(self), redirect_stdout(out):
            code = MODULE.APP.main(["dependencies", str(product.dir), *arguments, "--format", "json"])
        return code, json.loads(out.getvalue())["data"]


class TagMadeSinceTheCloneTest(unittest.TestCase):
    """A commit its repository has tagged is not said to carry no tag.

    A checkout holds the tags of the day it was cloned. A refresh fetches
    the commit by its hash, which follows no tag, so a pin moved to a
    release cut since the clone was told, at every run and for good, that
    its commit "carries no tag" -- and before the refresh too, where git
    answers nothing for a commit the checkout does not hold. A plan reads
    the checkout, asks nothing, and says so; `--apply` asks the repository,
    by the clock and with nobody to prompt, and what it answers is what is
    said.
    """

    def setUp(self) -> None:
        self.product = Product()
        self.addCleanup(self.product.close)
        self.dir = str(self.product.dir)
        self.home = (self.product.work / "cache" / "maelys-release" / "dependencies" / "maelys-fixture").resolve()
        self.checkout = self.home / "maelys-system"
        self.source = self.product.work / "src" / "maelys-system"
        self.remote = self.product.work / "remotes" / "maelys-system.git"
        self.repository = f"{self.product.env['MAELYS_GIT_BASE']}/maelys-system.git"
        self.none = "carries no tag. A rewritten branch takes an untagged commit with it"

    def pin(self, tag: str, commit: str) -> None:
        self.product.write("dependencies/maelys-system.pin", f"{tag}\n{commit}\n")

    def commit(self, content: str) -> str:
        """A commit the dependency makes after the clone: on its branch, under no tag."""
        (self.source / "file").write_text(content + "\n", encoding="utf-8")
        self.product.git(self.source, "commit", "-q", "-am", content)
        self.product.git(self.source, "push", "-q", str(self.remote), "main")
        return self.product.git(self.source, "rev-parse", "HEAD")

    def release(self, tag: str, commit: str, annotated: bool = False, moved: bool = False) -> None:
        """The dependency tags a commit after the clone, as a release is cut."""
        self.product.git(self.source, "tag", *(("-f",) if moved else ()), *(("-a", "-m", tag) if annotated else ()),
                         tag, commit)
        self.product.git(self.source, "push", "-q", *(("--force",) if moved else ()), str(self.remote), tag)

    def said(self, *arguments: str, expect: int = 0) -> tuple[str, list[str], list[str]]:
        """(action, refusals, notes) of one run."""
        data = self.product.json("dependencies", self.dir, *arguments, expect=expect)["data"]
        return data["dependencies"][0]["action"], data["refused"], data["notes"]

    def recorded(self, *arguments: str, expect: int = 0) -> tuple[tuple[str, list[str], list[str]], list[list[str]]]:
        """What `said` returns, of a run in this process, and the commands of it that reach a repository."""
        self.host = RealGitHost(self.product.env)
        code, data = self.host.dependencies(self.product, *arguments)
        self.assertEqual(code, expect, data)
        self.assertTrue(self.host.commands, "the host was asked nothing: the test proves nothing")
        return (data["dependencies"][0]["action"], data["refused"], data["notes"]), self.host.reaching()

    def unasked(self, commit: str) -> str:
        return (f"maelys-system: this checkout holds no tag on {commit[:7]}, and {self.repository} was not asked"
                " for one: --apply asks")

    def unanswered(self, commit: str) -> str:
        return (f"maelys-system: this checkout holds no tag on {commit[:7]}, and {self.repository} could not be"
                " asked for one: not verified")

    def wrong(self, line: str, commit: str, tags: str, where: str = "") -> str:
        return (f"maelys-system: line 1 names {line}, which this checkout does not hold, and {commit[:7]} carries"
                f" {tags} in {where or self.repository}: line 1 is wrong")

    def here(self, commit: str = "") -> str:
        """The tags the checkout holds, on one commit or on any."""
        return self.product.git(self.checkout, "tag", *(("--points-at", commit) if commit else ())).replace("\n", " ")

    def serve(self, handler: type) -> str:
        """The checkout's repository is now a local server that answers as `handler` does."""
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return self.moved_to(f"http://127.0.0.1:{server.server_address[1]}")

    def moved_to(self, base: str) -> str:
        """The checkout was cloned from there, as far as anything can tell."""
        self.product.git(self.checkout, "remote", "set-url", "origin", f"{base}/maelys-system.git")
        self.product.env["MAELYS_GIT_BASE"] = base
        for name in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
            self.product.env.pop(name, None)
        self.product.env["no_proxy"] = self.product.env["NO_PROXY"] = "127.0.0.1"
        self.repository = f"{base}/maelys-system.git"
        return base

    def test_a_plan_asks_nothing_of_a_commit_tagged_since_the_clone_and_does_not_say_it_carries_none(self) -> None:
        """The checkout is at the pin and was cloned before the tag existed."""
        self.assertEqual(self.said("--apply"), ("clone", [], []))
        self.release("v0.0.2", self.product.pinned, annotated=True)
        self.pin("v0.0.2", self.product.pinned)
        self.assertEqual(self.recorded(), (("same", [], [self.unasked(self.product.pinned)]), []))
        self.assertEqual(self.here(self.product.pinned), "", "a plan writes nothing either")
        text = self.product.run("dependencies", self.dir).stdout
        self.assertIn(f"note     {self.unasked(self.product.pinned)}\n", text)
        self.assertNotIn("carries no tag", text)
        # Asked, the repository answers, and nothing is left to say.
        self.assertEqual(self.said("--apply"), ("same", [], []))
        self.assertEqual(self.here(self.product.pinned), "v0.0.2")
        self.assertEqual(self.recorded(), (("same", [], []), []))

    def test_a_plan_asks_nothing_of_a_commit_no_tag_carries_and_apply_says_the_note_it_had(self) -> None:
        """The other end: the same sentence on a plan, which knows no more,
        and the repository's answer under --apply."""
        self.said("--apply")
        self.pin("v0.0.2", self.product.pinned)
        self.assertEqual(self.recorded(), (("same", [], [self.unasked(self.product.pinned)]), []))
        for _ in range(2):
            action, refused, notes = self.said("--apply")
            self.assertEqual((action, refused, len(notes)), ("same", [], 1), notes)
            self.assertIn(f"maelys-system: {self.product.pinned[:7]} {self.none}", notes[0])
        # Nothing was brought, so the next plan knows what the first one did.
        self.assertEqual(self.recorded(), (("same", [], [self.unasked(self.product.pinned)]), []))

    def test_a_plan_before_a_refresh_asks_nothing_whatever_the_commit_carries(self) -> None:
        """Of a commit the checkout does not hold yet git answers nothing,
        which read "carries no tag" for a pin on a release."""
        self.pin(PINNED_TAG, self.product.tagged)
        self.assertEqual(self.said("--apply"), ("clone", [], []))
        self.assertEqual(self.recorded(), (("same", [], []), []), "a tag the checkout holds is read where it is")
        untagged = self.commit("three")
        newer = self.commit("four")
        self.release("v0.0.2", newer)
        self.release("v0.0.3", self.commit("five"))
        self.pin("v0.0.2", newer)
        self.assertEqual(self.recorded(), (("refresh", [], [self.unasked(newer)]), []))
        self.assertEqual(self.said("--apply"), ("refresh", [], []))
        self.assertEqual(self.product.git(self.checkout, "rev-parse", "HEAD"), newer)
        self.assertEqual(self.here(), f"{PINNED_TAG} v0.0.2", "the tag of that commit, and no other")
        # The other end, before a refresh too. A release cut on another
        # commit says nothing of this one.
        self.pin("v0.0.3", untagged)
        self.assertEqual(self.recorded(), (("refresh", [], [self.unasked(untagged)]), []))
        action, refused, notes = self.said("--apply")
        self.assertEqual((action, refused, len(notes)), ("refresh", [], 1), notes)
        self.assertIn(f"maelys-system: {untagged[:7]} {self.none}", notes[0])

    def test_what_git_describe_says_of_a_commit_the_checkout_does_not_hold_yet_stays_silent(self) -> None:
        """The shape `migrate` writes names the commit by its hash, which a
        checkout that does not hold the commit cannot read. A plan said
        "carries no tag" of it and --apply then said nothing: --apply asks
        nothing of that shape, so a plan does not say that it would."""
        self.pin(PINNED_TAG, self.product.tagged)
        self.said("--apply")
        newer = self.commit("three")
        # In either case, as git reads it back.
        for line in (f"{PINNED_TAG}-2-g{newer[:7]}", f"{PINNED_TAG}-2-g{newer[:7].upper()}", newer[:7]):
            with self.subTest(line=line):
                self.pin(line, newer)
                self.assertEqual(self.recorded(), (("refresh", [], []), []))
        said, reaching = self.recorded("--apply")
        self.assertEqual(said, ("refresh", [], []))
        self.assertEqual(reaching, [["git", "fetch", "--quiet", "origin", newer]], "the refresh, and no question")
        # Read from the two lines, as this git reads it once it holds the commit.
        named = PACKAGE.dependencies.by_its_hash
        for line in (f"{PINNED_TAG}-2-g{newer[:7]}", f"a-b-10-g{newer[:4]}", f"{PINNED_TAG}-2-g{newer.upper()}",
                     newer[:12].upper(), newer):
            with self.subTest(line=line):
                self.assertTrue(named(line, newer))
                self.assertEqual(PACKAGE.dependencies.named_by(line, self.checkout, fetching=False), newer)
        for line in ("", "v0.0.2", f"{PINNED_TAG}-2-g", f"{PINNED_TAG}-2-g{newer[:3]}", f"anything-g{newer[:7]}",
                     f"{PINNED_TAG}-2-G{newer[:7]}", f"{PINNED_TAG}-2-g{self.product.tagged[:7]}",
                     f"{newer[:7]}-dirty"):
            with self.subTest(line=line):
                self.assertFalse(named(line, newer))

    def test_apply_asks_once_by_the_clock_with_nobody_to_prompt_and_the_next_run_asks_nothing(self) -> None:
        """The question and the tag it brings back are the two calls that
        carry the bound, and a checkout that holds the tag is read where it is."""
        self.pin(PINNED_TAG, self.product.tagged)
        self.said("--apply")
        self.release("v0.0.2", self.product.pinned)
        self.pin("v0.0.2", self.product.pinned)
        said, reaching = self.recorded("--apply")
        self.assertEqual(said, ("refresh", [], []))
        question = ["git", "ls-remote", "--tags", "origin"]
        bringing = ["git", "fetch", "--quiet", "--no-tags", "origin", "refs/tags/v0.0.2:refs/tags/v0.0.2"]
        self.assertEqual(reaching, [["git", "fetch", "--quiet", "origin", self.product.pinned], question, bringing])
        bounded = [(call["command"], call["added"], call["timeout"]) for call in self.host.fed if call["timeout"]]
        unattended = {"GIT_TERMINAL_PROMPT": "0"}
        self.assertEqual(bounded, [(question, unattended, 10), (bringing, unattended, 10)])
        # The repository is gone, and nobody notices: nothing is asked of it.
        self.remote.rename(self.remote.with_suffix(".gone"))
        for arguments in ((), ("--apply",)):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.recorded(*arguments), (("same", [], []), []))

    def test_a_clone_of_this_run_is_the_repository_s_answer_and_is_not_asked_again(self) -> None:
        self.pin("v0.0.2", self.product.pinned)
        (action, refused, notes), reaching = self.recorded("--apply")
        self.assertEqual((action, refused, len(notes)), ("clone", [], 1))
        self.assertIn(f"maelys-system: {self.product.pinned[:7]} {self.none}", notes[0])
        self.assertEqual([command[1] for command in reaching], ["clone"], reaching)

    def test_a_repository_that_does_not_answer_is_said_and_the_run_succeeds(self) -> None:
        """Offline nothing is known of the commit, and nothing is claimed of it."""
        self.said("--apply")
        self.release("v0.0.2", self.product.pinned)
        self.pin("v0.0.2", self.product.pinned)
        self.remote.rename(self.remote.with_suffix(".gone"))
        self.assertEqual(self.said(), ("same", [], [self.unasked(self.product.pinned)]))
        self.assertEqual(self.said("--apply"), ("same", [], [self.unanswered(self.product.pinned)]))
        text = self.product.run("dependencies", self.dir, "--apply").stdout
        self.assertIn(f"note     {self.unanswered(self.product.pinned)}\n", text)
        self.assertNotIn("carries no tag", text)

    def test_a_line_1_the_repository_does_not_carry_on_that_commit_is_wrong_and_said_so(self) -> None:
        self.said("--apply")
        self.release("v0.0.2", self.product.pinned)
        self.pin("v0.0.9", self.product.pinned)
        self.assertEqual(self.said(), ("same", [], [self.unasked(self.product.pinned)]))
        asked = self.wrong("v0.0.9", self.product.pinned, "v0.0.2")
        # Asked again at each --apply, and answered the same; a plan reads
        # the tag that was brought, in the words it had.
        for _ in range(2):
            (action, refused, notes), reaching = self.recorded("--apply")
            self.assertEqual((action, refused, notes), ("same", [], [asked]))
            self.assertIn(["git", "ls-remote", "--tags", "origin"], reaching)
        self.assertEqual(self.recorded(), (("same", [], [
            self.wrong("v0.0.9", self.product.pinned, "v0.0.2", "it")
            + ", or names a tag made since this checkout last fetched its tags"]), []))

    def test_a_tag_added_to_a_commit_the_checkout_holds_another_tag_on_is_asked_for(self) -> None:
        """The same defect one shape over: the checkout holds the release
        candidate's tag on the commit, the release was cut on it since, and
        a pin that is right was told at every run that line 1 was wrong."""
        self.release("v0.0.2-rc1", self.product.pinned)
        self.pin("v0.0.2-rc1", self.product.pinned)
        self.assertEqual(self.said("--apply"), ("clone", [], []))
        self.pin("v0.0.2", self.product.pinned)
        hedged = (self.wrong("v0.0.2", self.product.pinned, "v0.0.2-rc1", "it")
                  + ", or names a tag made since this checkout last fetched its tags")
        # The other end first: the repository does not carry it, and says so.
        self.assertEqual(self.recorded(), (("same", [], [hedged]), []))
        (action, refused, notes), reaching = self.recorded("--apply")
        self.assertEqual((action, refused, notes), ("same", [], [self.wrong("v0.0.2", self.product.pinned,
                                                                              "v0.0.2-rc1")]))
        self.assertEqual(reaching, [["git", "ls-remote", "--tags", "origin"]], "asked, and nothing to bring")
        # It does: a plan still reads the checkout, and one --apply settles it.
        self.release("v0.0.2", self.product.pinned, annotated=True)
        self.assertEqual(self.recorded(), (("same", [], [hedged]), []))
        self.assertEqual(self.said("--apply"), ("same", [], []))
        self.assertEqual(self.here(self.product.pinned), "v0.0.2 v0.0.2-rc1")
        for arguments in ((), ("--apply",)):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.recorded(*arguments), (("same", [], []), []))

    def test_a_tag_only_the_checkout_holds_on_the_commit_is_said_to_be_the_checkout_s(self) -> None:
        """Asked, the repository carries none on the commit: line 1 is wrong,
        with no "or" left, and the tag named is the one held here."""
        self.said("--apply")
        self.product.git(self.checkout, "tag", "kept-here", self.product.pinned)
        self.pin("v0.0.2", self.product.pinned)
        (action, refused, notes), reaching = self.recorded("--apply")
        self.assertEqual((action, refused, notes), ("same", [], [self.wrong("v0.0.2", self.product.pinned,
                                                                              "kept-here", "it")]))
        self.assertEqual(reaching, [["git", "ls-remote", "--tags", "origin"]])

    def test_every_tag_the_repository_carries_on_the_commit_is_brought(self) -> None:
        """Two tags made on one commit since the clone, and line 1 names one."""
        self.said("--apply")
        self.release("v0.0.2", self.product.pinned)
        self.release("v0.0.2-alias", self.product.pinned, annotated=True)
        self.release("v0.0.3", self.commit("three"))
        self.pin("v0.0.2-alias", self.product.pinned)
        self.assertEqual(self.said("--apply"), ("same", [], []))
        self.assertEqual(self.here(), f"{PINNED_TAG} v0.0.2 v0.0.2-alias", "those of that commit, and no other")
        self.assertEqual(self.recorded(), (("same", [], []), []))

    def test_a_tag_the_repository_moved_is_not_moved_here(self) -> None:
        """The checkout holds a tag on another commit and the repository has
        since moved it onto the pinned one. A published tag never moves:
        git declines it, the checkout keeps what it had, and what the
        checkout holds is still what refuses a line 1 that names it."""
        self.release("v0.0.2", self.product.tagged)
        self.said("--apply")
        self.release("v0.0.2", self.product.pinned, moved=True)
        self.release("v0.0.3", self.product.pinned)
        there = self.product.git(self.checkout, "rev-parse", "v0.0.2")
        # Line 1 names the other tag of that commit: right, and brought alone.
        self.pin("v0.0.3", self.product.pinned)
        self.assertEqual(self.said("--apply"), ("same", [], []))
        self.assertEqual(self.here(self.product.pinned), "v0.0.3")
        self.assertEqual(self.product.git(self.checkout, "rev-parse", "v0.0.2"), there)
        # Line 1 names the moved one: refused on what the checkout holds, and nothing is asked.
        self.pin("v0.0.2", self.product.pinned)
        (action, refused, notes), reaching = self.recorded("--apply", expect=2)
        self.assertEqual((action, notes, reaching), ("same", [], []))
        self.assertEqual(len(refused), 1, refused)
        self.assertIn(f"line 1 names v0.0.2, which is {self.product.tagged[:7]}, and line 2 is"
                      f" {self.product.pinned[:7]}", refused[0])
        self.assertEqual(self.product.git(self.checkout, "rev-parse", "v0.0.2"), there)

    def test_a_tag_whose_name_is_not_utf_8_ends_no_run(self) -> None:
        """A repository holds a tag named in Latin-1 on some old commit, and
        the listing of its tags was read as text: a traceback at every
        --apply, for a pin that is right, until the checkout was deleted."""
        def latin(commit: str) -> None:
            # Written where git keeps its refs packed, sorted: no file of
            # this machine could carry the name.
            self.product.git(self.remote, "pack-refs", "--all")
            packed = self.remote / "packed-refs"
            lines = packed.read_bytes().split(b"\n")
            lines = [line for line in lines if not line.endswith(b" refs/tags/caf\xe9")]
            lines.insert(next(index for index, line in enumerate(lines) if b" refs/tags/" in line),
                         commit.encode() + b" refs/tags/caf\xe9")
            packed.write_bytes(b"\n".join(lines))
        self.said("--apply")
        self.release("v0.0.2", self.product.pinned)
        latin(self.product.tagged)
        self.pin("v0.0.2", self.product.pinned)
        self.assertEqual(self.said(), ("same", [], [self.unasked(self.product.pinned)]))
        self.assertEqual(self.said("--apply"), ("same", [], []))
        self.assertEqual(self.here(), f"{PINNED_TAG} v0.0.2")
        # On the pinned commit itself it is a tag that commit carries, which
        # line 1 cannot name and no refspec can bring: said, and left there.
        self.product.git(self.remote, "tag", "-d", "v0.0.2")
        self.product.git(self.checkout, "tag", "-d", "v0.0.2")
        latin(self.product.pinned)
        for _ in range(2):
            self.assertEqual(self.said("--apply"), ("same", [], [self.wrong("v0.0.2", self.product.pinned,
                                                                              "caf\\xe9")]))
        self.assertEqual(self.here(), PINNED_TAG)
        # And held here from the day of the clone, it is read as it is listed.
        shutil.rmtree(self.checkout)
        self.assertEqual(self.said("--apply"), ("clone", [], [
            self.wrong("v0.0.2", self.product.pinned, "caf\\xe9", "it")
            + ", or names a tag made since this checkout last fetched its tags"]))
        self.assertEqual(self.said()[0], "same")

    def test_an_empty_listing_is_an_answer_only_from_a_repository_the_checkout_holds_no_tag_of(self) -> None:
        """A portal or a proxy answers 200 and nothing, git reads a
        repository with no tag at all, and "carries no tag" was said on an
        answer that was not the repository's."""
        class Nothing(http.server.BaseHTTPRequestHandler):
            def log_message(self, *arguments) -> None:
                pass

            def do_GET(self) -> None:
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()
        self.said("--apply")
        self.assertEqual(self.here(), PINNED_TAG)
        self.pin("v0.0.2", self.product.pinned)
        self.serve(Nothing)
        (action, refused, notes), reaching = self.recorded("--apply")
        self.assertEqual((action, refused, notes), ("same", [], [self.unanswered(self.product.pinned)]))
        self.assertEqual(reaching, [["git", "ls-remote", "--tags", "origin"]])
        self.assertEqual(self.host.fed[-1]["said"], b"", "git took it for an answer, and said nothing against it")

    def test_a_repository_with_no_tag_at_all_still_answers_that_the_commit_carries_none(self) -> None:
        """The other end: an empty listing that is the repository's own."""
        self.product.git(self.remote, "tag", "-d", PINNED_TAG)
        self.pin("v0.0.2", self.product.pinned)
        self.said("--apply")
        self.assertEqual(self.here(), "")
        (action, refused, notes), reaching = self.recorded("--apply")
        self.assertEqual((action, refused, len(notes)), ("same", [], 1), notes)
        self.assertIn(f"maelys-system: {self.product.pinned[:7]} {self.none}", notes[0])
        self.assertEqual(reaching, [["git", "ls-remote", "--tags", "origin"]], "asked, and answered")

    def test_a_repository_that_asks_for_a_name_is_not_answered_by_anybody(self) -> None:
        """401: git would ask for a name on the terminal of whoever runs
        this, and wait for it. It is told not to, and says that it was."""
        class Guarded(http.server.BaseHTTPRequestHandler):
            def log_message(self, *arguments) -> None:
                pass

            def do_GET(self) -> None:
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="fixture"')
                self.send_header("Content-Length", "0")
                self.end_headers()
        self.said("--apply")
        self.pin("v0.0.2", self.product.pinned)
        self.serve(Guarded)
        (action, refused, notes), _ = self.recorded("--apply")
        self.assertEqual((action, refused, notes), ("same", [], [self.unanswered(self.product.pinned)]))
        self.assertIn(b"terminal prompts disabled", self.host.fed[-1]["said"])

    def test_the_refusal_is_the_checkout_s_own_and_asks_nothing(self) -> None:
        """A line 1 that names another commit here is refused as it was."""
        self.said("--apply")
        self.pin(PINNED_TAG, self.product.pinned)
        refusal = (f"maelys-system: line 1 names {PINNED_TAG}, which is {self.product.tagged[:7]}, and line 2 is"
                   f" {self.product.pinned[:7]}. A published tag never moves, so one of the two is wrong; re-pin on"
                   " the tag's own commit")
        for arguments in ((), ("--apply",)):
            with self.subTest(arguments=arguments):
                self.assertEqual(self.recorded(*arguments, expect=2), (("same", [refusal], []), []))

    def test_a_repository_that_accepts_and_says_nothing_is_given_up_on_by_the_clock(self) -> None:
        """Over git://, which git itself never gives up on: the question is
        cut after the ten seconds the conventions state, whatever it is
        waiting for, the note says the repository could not be asked, and
        the run succeeds all the same. A run that is not cut is stopped
        here, and fails."""
        self.said("--apply")
        self.pin("v0.0.2", self.product.pinned)
        listener = socket.socket()
        self.addCleanup(listener.close)
        listener.bind(("127.0.0.1", 0))
        listener.listen(8)
        held: list[socket.socket] = []
        self.addCleanup(lambda: [connection.close() for connection in held])

        def accept() -> None:
            while True:
                try:
                    held.append(listener.accept()[0])
                except OSError:
                    return
        threading.Thread(target=accept, daemon=True).start()
        self.moved_to(f"git://127.0.0.1:{listener.getsockname()[1]}")
        started = time.monotonic()
        child = subprocess.Popen([str(CLI), "dependencies", self.dir, "--apply", "--format", "json"],
                                 cwd=self.product.work, env=self.product.env, text=True, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, start_new_session=True)
        try:
            out, _ = child.communicate(timeout=40)
        except subprocess.TimeoutExpired:
            # The session this test started, by its PID: the run and the git it is waiting on.
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate()
            self.fail("--apply was still waiting on a repository that says nothing after 40 seconds")
        elapsed = time.monotonic() - started
        data = json.loads(out)["data"]
        self.assertEqual((child.returncode, data["refused"], data["notes"]),
                         (0, [], [self.unanswered(self.product.pinned)]))
        self.assertTrue(held, "the note was said of a repository nothing reached")
        self.assertGreaterEqual(elapsed, 10, "cut by the clock, and not by a refusal that came at once")
        # And nothing is left waiting behind the run: the other end reads
        # what git asked and then the end of the connection, or this raises.
        held[0].settimeout(5)
        while held[0].recv(4096):
            pass


class ProtectByRulesetTest(unittest.TestCase):
    """`protect` reads both mechanisms, and refuses to superimpose a second.

    A branch is protected by the classic protection, by a ruleset, or by
    both, and GitHub applies them in union. This socle has had to learn that
    three times: `preflight` in 0.46.x, after calling seventeen repositories
    open; the adoption guard in 0.51.1; and here, in the command whose whole
    subject is what a branch requires -- which told a ruleset-protected
    repository it was not protected while proposing to add three contexts
    its ruleset already required.
    """

    RULESET = [{"type": "deletion"},
               {"type": "required_status_checks",
                "parameters": {"required_status_checks": [{"context": "check / check (macos)"}]}}]

    def run_protect(self, classic, ruleset, apply: bool = False):
        ruleset = json.loads(json.dumps(ruleset))
        for rule in ruleset[1] or []:
            rule["ruleset_id"] = 7
        stored = {"name": "main", "target": "branch", "enforcement": "active", "rules": ruleset[1]}
        sent = []
        def write(method, endpoint, body):
            self.assertEqual((method, endpoint), ("PUT", "repos/o/r/rulesets/7"))
            sent.append(body)
            stored.update(body)
            return subprocess.CompletedProcess([], 0, "", "")
        host = protection_host(classic, rules=ruleset, write=write if apply else None)
        original_read = host.reader
        def read(path):
            if path == "repos/o/r/rulesets/7":
                return "ok", json.loads(json.dumps(stored))
            if path == "repos/o/r/rules/branches/main" and sent:
                return "ok", stored["rules"]
            return original_read(path)
        host.reader = read
        with workflow_project() as project, using_host(host):
            invocation = type("I", (), {"operands": [str(project)],
                "flag": lambda self, name: apply and name == "--apply",
                "option": lambda self, name, default="": default, "format": "json"})()
            report = PACKAGE.protect.handle_protect(invocation, MODULE.CONTEXT)[0]
        if apply:
            self.assertEqual(len(sent), 1)
        return report

    def test_a_ruleset_is_a_protection(self) -> None:
        report = self.run_protect(UNPROTECTED, ("ok", self.RULESET))
        self.assertTrue(report["protected"])
        self.assertEqual(report["protectedBy"], ["a ruleset"])
        self.assertEqual(report["ruleset"], ["check / check (macos)"])
        # And what it already requires is not proposed as something to add.
        self.assertIn("check / check (macos)", report["required"])

    def test_apply_writes_the_ruleset_and_never_a_second_mechanism(self) -> None:
        """The fake API applies the ruleset and serves the verification read."""
        report = self.run_protect(UNPROTECTED, ("ok", self.RULESET), apply=True)
        self.assertTrue(report["applied"])

    def test_a_ruleset_that_requires_nothing_of_ours_does_not_refuse(self) -> None:
        """One repository's ruleset requires a context of its own and
        nothing the socle produces: the rename cannot reach it."""
        theirs = [{"type": "required_status_checks",
                   "parameters": {"required_status_checks": [{"context": "ci"}]}}]
        report = self.run_protect(UNPROTECTED, ("ok", theirs), apply=False)
        self.assertEqual(report["ruleset"], ["ci"])
        self.assertTrue(report["protected"])

    def test_both_mechanisms_are_named_when_both_are_there(self) -> None:
        classic = ("ok", {"required_status_checks": {"contexts": ["check / fuzz"]}})
        report = self.run_protect(classic, ("ok", self.RULESET))
        self.assertEqual(report["protectedBy"], ["branch protection", "a ruleset"])
        self.assertEqual(sorted(report["required"]), ["check / check (macos)", "check / fuzz"])


class PackageTargetsTest(unittest.TestCase):
    """Verify on every target, package on the ones that say so.

    A source archive is the same tree everywhere and not the same gzip bytes
    everywhere, so a product publishing one could not verify on three
    targets without three archives clashing at assembly — which the socle
    rightly refuses. maelys-http went down to one target and lost the replay
    of its tests at the tag on arm64 and macOS.
    """

    RELEASE = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")

    def test_the_section_names_targets_of_this_release(self) -> None:
        declared = "[targets]\nlinux-x86_64\nlinux-arm64\nmacos-arm64\n\n[package]\nlinux-x86_64\n"
        self.assertEqual(PACKAGE.declarations.parse_release(declared)[-2], ["linux-x86_64"])
        # Without [targets], the socle's three targets are the release's.
        self.assertEqual(PACKAGE.declarations.parse_release("[package]\nmacos-arm64\n")[-2], ["macos-arm64"])
        for text, expected in (("[package]\nwasm32\n", "not a target of this release"),
                               ("[package]\nlinux-x86_64 linux-x86_64\n", "twice")):
            with self.assertRaises(ValueError) as refusal:
                PACKAGE.declarations.parse_release(text)
            self.assertIn(expected, str(refusal.exception))

    def test_adopt_marks_the_targets_that_only_verify(self) -> None:
        declaration = PACKAGE.declarations.Declarations(pathlib.Path("."), "p")
        declaration.package = ["linux-x86_64"]
        written = PACKAGE.workflows.release_workflow(declaration, "0" * 40, "v9.9.9", "9.9.9")
        line = [row for row in written.splitlines() if "targets:" in row][0]
        entries = json.loads(line.split("targets: ", 1)[1].strip("'"))
        self.assertEqual([entry.get("package", True) for entry in entries], [True, False, False])
        # Saying nothing renders nothing: every target packages, as before.
        self.assertNotIn("targets:", PACKAGE.workflows.release_workflow(PACKAGE.declarations.Declarations(pathlib.Path("."), "p"),
                                                             "0" * 40, "v9.9.9", "9.9.9"))

    def test_the_workflow_verifies_everywhere_and_packages_where_declared(self) -> None:
        build = self.RELEASE.split("  build:", 1)[1].split("\n  publish:", 1)[0]
        verify = build.split("- name: Verify before packaging", 1)[1].split("- name: Package", 1)[0]
        self.assertNotIn("matrix.package", verify)
        for step in ("- name: Package", "- name: Read the subject the SBOM names", "- name: Provenance attestation",
                     "- name: SBOM attestation", "- name: Keep both attestation bundles with the artifacts",
                     "- name: No provenance attestation", "- name: Hand the artifacts to publish"):
            condition = build.split(step, 1)[1].split("\n      - name:", 1)[0]
            self.assertIn("matrix.package", condition, step)

    @unittest.skipUnless(shutil.which("jq"), "jq is not installed")
    def test_a_release_that_packages_nowhere_is_refused(self) -> None:
        guard = "[.include[] | select(.package)] | length > 0"
        self.assertIn(guard, self.RELEASE)
        nothing = subprocess.run(["jq", "-e", guard], input='{"include":[{"target":"x","package":false}]}',
                                 capture_output=True, text=True)
        self.assertNotEqual(nothing.returncode, 0)


class NoEvidenceTest(unittest.TestCase):
    """With no merged pull request to read, nothing of the product is observed.

    A product read a plan proposing `build (…)` and `publish` -- the jobs of
    its release, seen on the tip of its default branch because the tag
    pointed at that commit. Applied, it would have blocked every pull
    request, since those jobs never run on one; the operator wrote the
    protection by hand instead, against the convention this command exists
    to hold ("derived, never typed").
    """

    def report(self, pulls, seen=()):
        host = protection_host(("ok", {"required_status_checks": {"contexts": []}}), seen=seen)
        original = host.reader

        def read(path):
            if path == "repos/o/r/pulls?state=closed&per_page=30":
                return "ok", pulls
            if path == "repos/o/r/commits/main/check-runs?per_page=100":
                raise AssertionError("the tip of the default branch is not evidence")
            if path == "repos/o/r/commits/main":
                raise AssertionError("the tip of the default branch is not read")
            return original(path)

        host.reader = read
        with workflow_project() as project, using_host(host):
            invocation = type("I", (), {"operands": [str(project)],
                                        "flag": lambda self, name: False,
                                        "option": lambda self, name, default="": default,
                                        "format": "json"})()
            return PACKAGE.protect.handle_protect(invocation, MODULE.CONTEXT)[0]

    def test_the_tip_of_the_default_branch_is_never_the_evidence(self) -> None:
        data = self.report([{"merged_at": None, "head": {"sha": "open"}}])
        self.assertEqual(data["observed"], [])
        self.assertEqual(data["pullRequests"], 0)
        self.assertIn("no merged pull request", data["note"])
        # What it proposes is what the socle itself produces, and nothing
        # a release ran: every proposed name is one this socle derives.
        self.assertEqual(data["proposed"], data["socleContexts"])
        self.assertTrue(data["socleContexts"])

    def test_a_merged_pull_request_is_read_as_before(self) -> None:
        data = self.report([{"merged_at": "x", "head": {"sha": "abc"}}], seen=("their own job",))
        self.assertEqual(data["pullRequests"], 1)
        self.assertIn("their own job", data["proposed"])
        self.assertNotIn("no merged pull request", data.get("note", ""))


class FakeProtection:
    """A classic branch protection that the fake `gh api` writes actually change.

    protect re-reads what it wrote since 0.58.0; a fake that answered the
    same body before and after a write would call every correct write a
    defect. `drift` sets settings the next write disturbs, to prove that
    the re-read catches a write that moves more than the checks.
    """

    def __init__(self, contexts, strict=False, drift=None):
        self.body = {"required_status_checks": {"strict": strict, "contexts": list(contexts)},
                     "required_linear_history": {"enabled": True}, "enforce_admins": {"enabled": True}}
        self.drift = drift or {}
        self.sent = []

    def read(self, path):
        return "ok", json.loads(json.dumps(self.body))

    def write(self, method, endpoint, body):
        self.sent.append(((method, endpoint), body))
        if method == "PATCH":
            self.body["required_status_checks"] = {"strict": body["strict"], "contexts": body["contexts"]}
        else:
            self.body = {key: ({"enabled": value} if isinstance(value, bool) else value)
                         for key, value in body.items()}
        self.body.update(self.drift)
        return subprocess.CompletedProcess([], 0, "", "")


class WidenAfterTheMergeTest(unittest.TestCase):
    """Three findings of maelys-json, after adopting 0.54.0 as written.

    The order said narrow, adopt, widen, and not "merged": widening before
    the adoption's pull request merges requires names only that pull request
    produces, and every other open pull request waits forever.
    """

    def protect(self, absent: list, apply: bool = True, allow: bool = False, open_pulls=(), fake_writes=False):
        fake = FakeProtection([])
        seen = ["check / check (ubuntu-26.04)"] if absent else ALL_LEGS
        host = protection_host(fake.read(""), seen=seen, open_pulls=open_pulls,
                               write=fake.write if fake_writes else None)
        original_read = host.reader
        host.reader = lambda path: fake.read(path) if path.endswith("/protection") else original_read(path)
        flags = {"--apply": apply, "--allow-lock": allow}
        with workflow_project() as project, using_host(host):
            invocation = type("I", (), {"operands": [str(project)], "flag": lambda self, name: flags.get(name, False),
                                        "option": lambda self, name, default="": default, "format": "json"})()
            return PACKAGE.protect.handle_protect(invocation, MODULE.CONTEXT)[0]

    def test_widening_before_the_merge_is_refused_and_names_the_open_pulls(self) -> None:
        # A refusal is a line of the result since the two halves of protect
        # stopped waiting for each other: REFUSED, nothing written, exit 2.
        refusal = self.protect(absent=True, open_pulls=(12, 15))["refused"]
        self.assertIn("no merged pull request", refusal["message"])
        self.assertIn("Merge the adoption first", refusal["hint"])
        self.assertIn("#12, #15", refusal["hint"])

    def test_once_merged_it_widens(self) -> None:
        report = self.protect(absent=False, fake_writes=True)
        self.assertTrue(report["applied"])

    def test_a_job_gone_from_the_workflows_is_not_called_intermittent(self) -> None:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-gone."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text("jobs:\n  mbedtls:\n    runs-on: x\n")
        text = PACKAGE.protect.text_protect({"branch": "main", "repository": "o/r", "protected": True, "caller": "check",
                                    "socleContexts": [], "proposed": [], "required": [], "requiredButNeverRun": [],
                                    "missingFromRuns": [], "fromTag": [], "applied": False, "pullRequests": 3,
                                    "seenOnSome": {"fuzz": 1, "mbedtls (macos-15)": 2}, "gone": ["fuzz"]})
        self.assertIn("fuzz is left out: no workflow of this repository defines it any more", text)
        self.assertIn("mbedtls (macos-15) is left out: 2 of 3", text)

    def test_preflight_between_two_releases_notes_the_release_instead_of_failing(self) -> None:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-between."))
        self.addCleanup(shutil.rmtree, work, True)
        def git(*arguments):
            subprocess.run(["git", "-C", str(work.resolve()), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                            "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *arguments],
                           cwd=work, check=True, capture_output=True)
        git("init", "-q"); (work / "VERSION").write_text("0.2.0\n")
        git("add", "-A"); git("commit", "-q", "-m", "0.2.0"); git("tag", "-a", "-m", "0.2.0", "v0.2.0")
        between = [found for found in PACKAGE.release_checks.tag_checks(work, "0.2.0", PACKAGE.identity.allowed_signers(MODULE.socle_root()),
                                                 between_releases=True)
                   if "v0.2.0" in found[1] and "annotated" not in found[1] and "signed" not in found[1]]
        self.assertEqual([status for status, _ in between], ["note"])
        # cut keeps the failure: there, an existing tag is a collision.
        collision = [found for found in PACKAGE.release_checks.tag_checks(work, "0.2.0", PACKAGE.identity.allowed_signers(MODULE.socle_root()))
                     if "already exists" in found[1]]
        self.assertEqual([status for status, _ in collision], ["fail"])


class ProductLegsTest(unittest.TestCase):
    """A leg of the product's own, run by a workflow of the socle.

    maelys-git-core tests with and without an agent enabled, on two
    systems, and the shared matrix had no way to say so -- so it kept a CI of
    its own. A [check] leg is a name, a platform and a command, and runs as
    `legs / NAME` from a job adopt writes into ci.yml. Not a job of
    check-product.yml: the 0.55.0 candidate was, and a skipped matrix job
    reported `check / check (${{ matrix.name }})` on every pull request of
    every product that declared nothing.
    """

    WORKFLOW = (ROOT / ".github" / "workflows" / "check-legs.yml").read_text(encoding="utf-8")
    CALL = ("name: ci\n\njobs:\n  check:\n    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@"
            + "a" * 40 + " # v9.9.9\n    with:\n      product: p\n\n  # the other compiler\n  clang:\n"
            "    runs-on: ubuntu-26.04\n")

    def declarations(self, legs, runners=None):
        decl = PACKAGE.declarations.Declarations(pathlib.Path("/nonexistent"), "p")
        decl.legs = legs
        decl.runners = runners or {}
        return decl

    def test_names_are_one_each_on_a_known_platform(self) -> None:
        self.assertEqual(PACKAGE.declarations.parse_release("[check]\nagent-off linux make check AGENT=off\n")[-1],
                         [("agent-off", "linux", "make check AGENT=off")])
        for text in ("[check]\nAgent linux true\n", "[check]\nx windows true\n", "[check]\nx linux\n",
                     "[check]\nx linux true\nx macos true\n"):
            with self.assertRaises(ValueError):
                PACKAGE.declarations.parse_release(text)

    def test_the_job_is_written_replaced_and_taken_away(self) -> None:
        legs = [("agent-off", "linux", "make check AGENT='off'")]
        written = PACKAGE.workflows.ci_legs(self.CALL, self.declarations(legs), "b" * 40, "v1.0.0")
        self.assertTrue(written.startswith(self.CALL), "the product's jobs are left byte for byte")
        self.assertIn("  legs:\n", written)
        self.assertIn("check-legs.yml@" + "b" * 40 + " # v1.0.0", written)
        self.assertIn("AGENT=''off''", written, "a quote is written twice in single-quoted YAML")
        self.assertEqual(PACKAGE.workflows.ci_legs(written, self.declarations(legs), "b" * 40, "v1.0.0"), written)
        moved = PACKAGE.workflows.ci_legs(written, self.declarations(legs), "c" * 40, "v2.0.0")
        self.assertNotIn("b" * 40, moved)
        self.assertEqual(PACKAGE.workflows.ci_legs(written, self.declarations([]), "b" * 40, "v1.0.0"), self.CALL)

    def test_a_job_of_the_products_own_named_legs_is_left_alone(self) -> None:
        own = self.CALL + "\n  legs:\n    runs-on: ubuntu-26.04\n"
        self.assertEqual(PACKAGE.workflows.ci_legs(own, self.declarations([("x", "linux", "true")]), "b" * 40, "v1"), own)

    def test_runners_follow_the_declaration(self) -> None:
        written = PACKAGE.workflows.ci_legs(self.CALL, self.declarations([("x", "macos", "true")],
                                                              {"macos": ["self-hosted", "macOS"]}), "b" * 40, "v1")
        self.assertIn("      macos_runner: '[\"self-hosted\", \"macOS\"]'", written.split("  legs:", 1)[1])

    def test_protect_and_the_adoption_guard_read_them_from_the_declaration(self) -> None:
        """A leg removed from [check] is still in ci.yml when adopt asks what
        the adoption will stop producing; the declaration already says."""
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-legs."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text(self.CALL)
        (work / "maelys-release.conf").write_text("[check]\nagent-off linux make check AGENT=off\n")
        caller, contexts = PACKAGE.protect.socle_check_contexts(work, MODULE.CONTEXT)
        self.assertEqual(caller, "check")
        self.assertIn("legs / agent-off", contexts)
        self.assertIn("check / check (linux)", contexts)
        self.assertTrue(PACKAGE.protect.socle_owned("legs / agent-on", caller))
        self.assertFalse(PACKAGE.protect.socle_owned("clang (ubuntu-26.04)", caller))

    def test_the_workflow_runs_them_with_the_same_setup_and_the_same_runner_rule(self) -> None:
        self.assertIn("name: ${{ matrix.name }}", self.WORKFLOW)
        self.assertIn("include: ${{ fromJSON(inputs.legs) }}", self.WORKFLOW)
        # Nothing gates the job: a skipped matrix job is what reported an
        # unevaluated name, and a product that declares nothing never calls.
        self.assertNotIn("\n    if:", self.WORKFLOW)
        # A pull request reaches this workflow, so a public repository keeps
        # the hosted runner whatever it declares.
        self.assertEqual(self.WORKFLOW.count("github.event.repository.private &&"), 3)
        self.assertIn('LEG_COMMAND: ${{ matrix.command }}', self.WORKFLOW)
        # BSD sed on a macos leg knows no \| in a basic expression.
        self.assertNotIn("\\|", self.WORKFLOW)
        check_product = (ROOT / ".github" / "workflows" / "check-product.yml").read_text(encoding="utf-8")
        self.assertNotIn("inputs.legs", check_product)


class TouchesTest(unittest.TestCase):
    """Whether a managed file's change is its mechanism, its pin or its prose.

    maelys-oci: check named the file that moved and not whether the
    difference touched the mechanism or the prose, and an editorial pass on
    a managed block read like a fix to the release.
    """

    WORKFLOW = ("name: release\n# Managed by maelys-release v1.0.0 (1.0.0).\njobs:\n  release:\n"
                "    uses: maelys-dev/maelys-release/.github/workflows/release.yml@" + "a" * 40 + " # v1.0.0\n"
                "    # Why the job is here.\n    with:\n      product: p\n")

    def test_text_is_prose(self) -> None:
        self.assertEqual(PACKAGE.texts.touches("AGENTS.md", "a\n", "b\n"), "prose")

    def test_a_comment_is_prose(self) -> None:
        self.assertEqual(PACKAGE.texts.touches("x.yml", self.WORKFLOW,
                                        self.WORKFLOW.replace("Why the job is here.", "Why it is.")), "prose")

    def test_the_commit_a_workflow_names_is_a_pin(self) -> None:
        moved = self.WORKFLOW.replace("a" * 40 + " # v1.0.0", "b" * 40 + " # v1.1.0") \
            .replace("v1.0.0 (1.0.0)", "v1.1.0 (1.1.0)").replace("Why the job is here.", "Why it is.")
        self.assertEqual(PACKAGE.texts.touches("x.yml", self.WORKFLOW, moved), "pin")

    def test_anything_that_runs_is_mechanism(self) -> None:
        self.assertEqual(PACKAGE.texts.touches("x.yml", self.WORKFLOW, self.WORKFLOW + "      sbom: true\n"), "mechanism")
        self.assertEqual(PACKAGE.texts.touches("scripts/checkout-dependency.sh", "set -eu\n# a\n", "set -euo\n# a\n"),
                         "mechanism")


class MovedPinNamedTest(unittest.TestCase):
    """A release that moves a pin names the dependency it re-pins.

    A patch of maelys-cli moved maelys-json across an ABI and a consumer
    found out by linking. The socle does not judge the version number; it
    makes the move impossible to miss, in the entry and in the tag it becomes.
    """

    def repository(self) -> pathlib.Path:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-moved."))
        self.addCleanup(shutil.rmtree, work, True)
        def git(*arguments):
            subprocess.run(["git", "-C", str(work.resolve()), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                            "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *arguments],
                           cwd=work, check=True, capture_output=True)
        git("init", "-q")
        (work / "dependencies").mkdir()
        (work / "dependencies" / "maelys-json.pin").write_text("v0.1.3\n" + "a" * 40 + "\n")
        git("add", "-A"); git("commit", "-q", "-m", "one"); git("tag", "v1.0.0")
        (work / "dependencies" / "maelys-json.pin").write_text("v0.2.0\n" + "b" * 40 + "\n")
        git("add", "-A"); git("commit", "-q", "-m", "re-pin")
        return work

    def test_an_entry_that_does_not_name_it_is_refused(self) -> None:
        found = PACKAGE.cut.moved_pins_named(self.repository(), "- Something else changed.")
        self.assertEqual([status for status, _ in found], ["fail"])
        self.assertIn("does not name maelys-json", found[0][1])

    def test_naming_it_is_enough(self) -> None:
        found = PACKAGE.cut.moved_pins_named(self.repository(), "- Re-pins maelys-json on v0.2.0.")
        self.assertEqual([status for status, _ in found], ["ok"])

    def test_a_longer_name_is_not_the_dependency(self) -> None:
        """maelys-json-schema is not maelys-json."""
        found = PACKAGE.cut.moved_pins_named(self.repository(), "- Adds maelys-json-schema.")
        self.assertEqual([status for status, _ in found], ["fail"])


class ManagedTextsSayTheTruthTest(unittest.TestCase):
    """What an agent reads in a product, held to what the socle does.

    The conventions were corrected in 0.53.0 and the managed block was not:
    it still said public repositories use hosted runners only, and the skill
    said `cut` runs as the pinned socle — which is what made one product
    conclude a fix to `cut` could reach it only through an adoption.
    """

    BLOCK = (ROOT / "share" / "agents" / "instructions-block.md").read_text(encoding="utf-8")
    SKILL = (ROOT / "share" / "agents" / "claude-skill.md").read_text(encoding="utf-8")

    def test_no_managed_text_carries_the_rule_that_was_false(self) -> None:
        for name, text in (("block", self.BLOCK), ("skill", self.SKILL)):
            self.assertNotIn("hosted runners only", text, name)
            self.assertNotIn("it runs as the pinned one", text, name)

    def test_the_block_says_the_order_a_rename_takes(self) -> None:
        # Since 0.57.0: no narrowing, the old names are aliases.
        self.assertIn("**adopt, merge, then", self.BLOCK)
        self.assertIn("Never narrow a protection", self.BLOCK)
        self.assertNotIn("narrow, adopt, widen", self.BLOCK)

    def test_the_universal_rules_come_before_the_conditional_ones(self) -> None:
        """An agent in a repository with no pin and no formula can stop at
        the first 'If this repository'."""
        first = self.BLOCK.index("- If this repository")
        for universal in ("A release is a signed, annotated tag", "adopt, merge, then", "Never commit a secret"):
            self.assertLess(self.BLOCK.index(universal), first, universal)


class LegRenameTest(unittest.TestCase):
    """The rename, and the two capabilities that make it survivable.

    A required context that nothing produces blocks every merge, so a
    rename can only narrow the protection ahead of the adoption and widen it
    after. `--without-legs` is the narrowing; `write_ruleset` is what lets a
    repository protected by a ruleset alone take part at all.
    """

    RULESET = {"id": 7, "name": "main requires green check", "target": "branch", "enforcement": "active",
               "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
               "bypass_actors": [], "source_type": "Repository",
               "rules": [{"type": "deletion", "parameters": None},
                         {"type": "required_status_checks",
                          "parameters": {"strict_required_status_checks_policy": False,
                                         "do_not_enforce_on_create": False,
                                         "required_status_checks": [
                                             {"context": "check / check (linux)", "integration_id": 15368},
                                             {"context": "check / sanitizers", "integration_id": 15368}]}}]}
    # As rules/branches answers them: each rule with its parameters.
    APPLIED = [{"type": "deletion", "ruleset_id": 7, "ruleset_source_type": "Repository", "parameters": None},
               {"type": "required_status_checks", "ruleset_id": 7, "ruleset_source_type": "Repository",
                "parameters": {"strict_required_status_checks_policy": False, "do_not_enforce_on_create": False,
                               "required_status_checks": [{"context": "check / check (linux)"},
                                                          {"context": "check / sanitizers"}]}}]

    def write(self, contexts, applied=None, ruleset=None):
        sent = {}
        applied = applied or self.APPLIED
        def read(path):
            if "/rules/branches/" in path:
                if "body" not in sent:
                    return "ok", json.loads(json.dumps(applied))
                return "ok", [{"type": rule["type"], "ruleset_id": 7, "ruleset_source_type": "Repository",
                               "parameters": rule.get("parameters")} for rule in sent["body"]["rules"]]
            return "ok", json.loads(json.dumps(ruleset or self.RULESET))
        def write(method, endpoint, body):
            sent["request"] = (method, endpoint)
            sent["body"] = body
            return subprocess.CompletedProcess([], 0, "", "")
        with using_host(FakeHost(read=read, write=write)):
            return PACKAGE.protect.write_ruleset("o/r", "main", applied, PACKAGE.protect.carrying_rules(applied), contexts), sent

    def test_the_ruleset_is_written_whole_with_only_its_checks_changed(self) -> None:
        # One context more than it holds: a ruleset that lists them all
        # already is not written again, and this used to send that write.
        wanted = ["check / check (linux)", "check / check (macos)", "check / sanitizers"]
        ok, sent = self.write(wanted)
        self.assertTrue(ok)
        self.assertEqual(sent["request"], ("PUT", "repos/o/r/rulesets/7"))
        body = sent["body"]
        self.assertEqual(body["name"], "main requires green check")
        self.assertEqual(body["conditions"], self.RULESET["conditions"])
        self.assertEqual([rule["type"] for rule in body["rules"]], ["deletion", "required_status_checks"])
        checks = body["rules"][1]["parameters"]["required_status_checks"]
        self.assertEqual([check["context"] for check in checks], wanted)
        # And asked for what it holds, it sends nothing and says so.
        ok, sent = self.write(["check / sanitizers", "check / check (linux)"])
        self.assertEqual((ok, sent), (False, {}))
        # The integration that was allowed to report stays the one allowed:
        # a new context takes it from its neighbours, not from nowhere.
        self.assertTrue(all(check["integration_id"] == 15368 for check in checks))
        self.assertNotIn("id", body)

    def test_a_ruleset_of_the_organisation_is_refused_before_anything_is_sent(self) -> None:
        organisation = [dict(rule, ruleset_source_type="Organization") for rule in self.APPLIED]
        with self.assertRaises(maelys_cli.Failure) as refusal:
            self.write(["check / check (linux)"], applied=organisation)
        self.assertIn("ruleset of the organisation", refusal.exception.message)

    def test_the_adoption_guard_names_the_order(self) -> None:
        source = (ROOT / "bin" / "maelys_socle" / "adoption.py").read_text(encoding="utf-8")
        body = source.split("vanishing = vanishing_contexts(project, context)", 1)[1].split("files = context.plan(", 1)[0]
        self.assertIn("--without-legs --apply", body)
        self.assertIn("then", body)

    def test_nothing_is_announced_once_the_rename_ships(self) -> None:
        """The announcement is honoured, so it leaves: an entry left standing
        would be a note about a change every adopter already has."""
        here = PACKAGE.declarations.version_tuple((ROOT / "VERSION").read_text(encoding="utf-8").strip())
        self.assertFalse([entry for entry in PACKAGE.reading.COMING if "renamed" in entry[2]
                          and PACKAGE.declarations.version_tuple(entry[0]) <= here])


class OwnCiTest(unittest.TestCase):
    """[ci] own, and the socle held to its own conventions.

    check had never run on the repository that writes the rules: its managed
    blocks dated from 0.16.0, it read its pins next door, and it had no ci.yml
    because its CI is its own -- which nothing could declare.
    """

    def work(self) -> pathlib.Path:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-own-ci."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        return work

    def test_own_ci_writes_no_ci_yml_and_warns_of_none(self) -> None:
        work = self.work()
        (work / "maelys-release.conf").write_text("[ci]\nown\n")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, work, "p", "custom")
        self.assertTrue(decl.own_ci)
        self.assertNotIn(".github/workflows/ci.yml", PACKAGE.staging.stage(MODULE.CONTEXT, decl, "a" * 40, "v9.9.9"))
        self.assertFalse([c for c in decl.checks if "does not call the socle's check-product.yml" in c["message"]])

    def test_own_ci_and_a_call_to_the_shared_ci_contradict(self) -> None:
        work = self.work()
        (work / "maelys-release.conf").write_text("[ci]\nown\n")
        (work / ".github" / "workflows" / "ci.yml").write_text(
            "jobs:\n  check:\n    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@"
            + "a" * 40 + " # v1\n")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, work, "p", "custom")
        self.assertTrue([c for c in decl.checks if c["status"] == "missing" and "[ci] own" in c["message"]])

    def test_the_section_holds_one_word_and_excludes_legs(self) -> None:
        with self.assertRaises(ValueError):
            PACKAGE.declarations.parse_release("[ci]\nshared\n")
        with self.assertRaises(ValueError):
            PACKAGE.declarations.parse_release("[ci]\nown\n\n[check]\nx linux true\n")

    def test_a_reusable_workflow_describes_its_callers_not_its_repository(self) -> None:
        work = self.work()
        subprocess.run(["git", "-C", str(work.resolve()), "init", "-q"], cwd=work, check=True)
        (work / ".github" / "workflows" / "shared.yml").write_text(
            "on:\n  workflow_call:\njobs:\n  a:\n    steps:\n      - run: sh scripts/checkout-dependency.sh \"$name\"\n")
        (work / ".github" / "workflows" / "ci.yml").write_text(
            "on: [push]\njobs:\n  a:\n    steps:\n      - run: sh scripts/checkout-dependency.sh \"$name\"\n")
        subprocess.run(["git", "-C", str(work.resolve()), "add", "-A"], cwd=work, check=True)
        found = [path for path, *_ in PACKAGE.dependencies.sibling_readers(work, ["x"])]
        self.assertEqual(found, [".github/workflows/ci.yml"])

    def test_the_socle_checks_itself_in_its_ci(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "check.yml").read_text(encoding="utf-8")
        self.assertIn("bin/maelys-release check . --product maelys-release", workflow)
        self.assertIn("[ci]", (ROOT / "maelys-release.conf").read_text(encoding="utf-8"))


class WardenAdoptionTest(unittest.TestCase):
    """maelys-warden, custom, private, pins apart, bound to be public; and
    agent-cli-spec's adoption of 0.57.1 refused over a job that reports."""

    def product(self, conf: str, mechanism: str = "custom") -> PACKAGE.declarations.Declarations:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-warden."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / "dependencies").mkdir()
        (work / "dependencies" / "maelys-cli.pin").write_text("v0.5.23\n" + "a" * 40 + "\n")
        (work / "VERSION").write_text("1.0.0\n")
        (work / "maelys-release.conf").write_text(conf)
        return PACKAGE.reading.read_declarations(MODULE.CONTEXT, work, "maelys-warden", mechanism)

    def test_a_custom_product_that_pins_receives_the_checkout_scripts_in_its_conventions(self) -> None:
        decl = self.product("[dependencies]\napart\n")
        staged = PACKAGE.staging.stage(MODULE.CONTEXT, decl, "a" * 40, "v9.9.9")
        for script in PACKAGE.dependencies.CHECKOUT_SCRIPTS:
            self.assertIn(script, staged)
            self.assertTrue(staged[script][1], "executable")
        scopes = {entry["path"]: entry["scope"] for entry in PACKAGE.staging.plan(decl, staged, apply=False)}
        self.assertEqual(scopes["scripts/checkout-dependencies.sh"], "conventions",
                         "a release-scope drift on a custom product raises instead of reporting")
        self.assertNotIn("scripts/checkout-dependency.sh", PACKAGE.staging.stage(MODULE.CONTEXT, 
            self.product("[dependencies]\napart\n", mechanism="none"), "a" * 40, "v9.9.9"))
        self.assertNotIn("scripts/checkout-dependency.sh", PACKAGE.staging.stage(MODULE.CONTEXT, 
            self.product("[dependencies]\napart\n\n[ci]\nown\n"), "a" * 40, "v9.9.9"),
            "a repository whose CI calls no shared CI has nothing that runs them")

    def test_the_block_names_no_documentation_repository_unless_declared(self) -> None:
        for mechanism in ("custom", "maelys-release"):
            default = PACKAGE.staging.stage(MODULE.CONTEXT, self.product("[dependencies]\napart\n", mechanism), "a" * 40, "v9.9.9")["AGENTS.md"][0]
            named = PACKAGE.staging.stage(MODULE.CONTEXT, self.product("[dependencies]\napart\n\n[docs]\nnamed example/docs-fixture\n", mechanism),
                                 "a" * 40, "v9.9.9")["AGENTS.md"][0]
            self.assertNotIn("maelys-docs", default, mechanism)
            self.assertIn("declares `[docs] named`", default, mechanism)
            self.assertIn("`example/docs-fixture`", named, mechanism)
        # unnamed, the 0.57.2 spelling, still reads and says the line can go.
        decl = self.product("[dependencies]\napart\n\n[docs]\nunnamed\n")
        self.assertTrue([c for c in decl.checks if "is the default since 0.58.0" in c["message"]])
        for text in ("[docs]\npublic\n", "[docs]\nnamed example/docs-fixture\nunnamed\n"):
            with self.assertRaises(ValueError):
                PACKAGE.declarations.parse_release(text)

    def test_the_adoption_guard_counts_a_turned_off_job_as_reporting(self) -> None:
        required = ["check / check (linux)", "check / sanitizers", "check / gone"]
        with workflow_project() as project, using_host(protection_host(
                ("ok", {"required_status_checks": {"contexts": required}}))):
            self.assertEqual(PACKAGE.protect.vanishing_contexts(project, MODULE.CONTEXT), ["check / gone"])


class WithdrawnVersionTest(unittest.TestCase):
    """protect --apply refuses from a socle version withdrawn for it (maelys-cli)."""

    def read_with(self, text: str | None):
        # The fixture lists the version actually executing, not a replaced
        # socle_version function. Historical contents are checked separately.
        if text is not None:
            text = text.replace("0.57.0", MODULE.socle_version())
        answer = ("unreadable", None) if text is None else (
            "ok", {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()})
        with using_host(FakeHost({f"repos/{PACKAGE.constants.SOCLE_REPOSITORY}/contents/WITHDRAWN": answer})):
            return PACKAGE.github.withdrawn_for("protect", MODULE.CONTEXT)

    def test_a_listed_version_is_withdrawn_for_its_command_alone(self) -> None:
        listed = "# comment\n0.57.0 protect writes the whole protection\n0.57.1 tap something\n"
        self.assertEqual(self.read_with(listed), ("withdrawn", "writes the whole protection"))
        self.assertIsNone(self.read_with("0.57.0 tap other\n0.56.0 protect x\n"))

    def test_an_unreadable_list_is_not_a_permission(self) -> None:
        self.assertEqual(self.read_with(None)[0], "unread")

    def test_the_list_on_main_withdraws_every_version_that_put_the_whole_protection(self) -> None:
        text = (ROOT / "WITHDRAWN").read_text(encoding="utf-8")
        listed = {line.split()[0] for line in text.splitlines() if line and not line.startswith("#")}
        self.assertIn("0.43.0", listed)
        self.assertIn("0.57.0", listed)
        self.assertNotIn("0.57.1", listed)
        self.assertEqual(self.read_with(text)[0], "withdrawn")


class LegAliasTest(unittest.TestCase):
    """The old names were aliases from 0.57.0 to 0.59.2, and left in 0.60.0.

    maelys-egress: narrow, adopt, merge, widen leaves main requiring less for
    a whole pull request, and begins with the gesture an agent's guard
    refuses. With the old names still reported, the adoption lost nothing
    and one write moved the protection from each alias to its leg. Once no
    branch of the fleet required an old name -- measured on 2026-09-16 and
    again the day of the cut -- they left, announced a version early; the
    reader of `# alias:` lines stays, and finds none.
    """

    WORKFLOW = (ROOT / ".github" / "workflows" / "check-product.yml").read_text(encoding="utf-8")

    def test_no_alias_remains_and_the_reader_finds_none(self) -> None:
        self.assertEqual(PACKAGE.protect.check_product_aliases(MODULE.CONTEXT), [])
        self.assertNotIn("alias", self.WORKFLOW)
        self.assertEqual(PACKAGE.protect.check_product_legs(MODULE.CONTEXT), ["linux", "linux-arm64", "macos"])
        # The announcement did not outlive the version that honoured it.
        self.assertFalse([entry for entry in PACKAGE.reading.COMING if entry[0] == "0.60.0"])

    def protect(self, required, seen, apply=False):
        fake = FakeProtection(required)
        # The real workflow declares all three current legs. The old harness
        # replaced that reader with a two-leg list.
        seen = [*seen, "check / check (linux-arm64)"]
        host = protection_host(fake.read(""), seen=seen, write=fake.write if apply else None)
        original_read = host.reader
        host.reader = lambda path: fake.read(path) if path.endswith("/protection") else original_read(path)
        with workflow_project() as project, using_host(host):
            invocation = type("I", (), {"operands": [str(project)],
                "flag": lambda self, name: apply and name == "--apply",
                "option": lambda self, name, default="": default, "format": "json"})()
            return PACKAGE.protect.handle_protect(invocation, MODULE.CONTEXT), [body for _, _, body in host.writes]

    def test_an_old_name_still_required_is_stale_and_never_dropped_silently(self) -> None:
        # What the 0.60.0 Impact line says: a branch that still requires an
        # old name blocks every pull request, protect names it, and --apply
        # does not narrow by itself.
        old = ["check / check (ubuntu-26.04)", "check / check (macos-15)", "mine"]
        seen = ["check / check (linux)", "check / check (macos)", "mine"]
        (report, code), written = self.protect(old, seen)
        self.assertEqual(report["replaced"], [])
        self.assertEqual(sorted(report["requiredButNeverRun"]), ["check / check (macos-15)", "check / check (ubuntu-26.04)"])
        self.assertEqual(sorted(report["dropping"]), ["check / check (macos-15)", "check / check (ubuntu-26.04)"])
        self.assertEqual(written, [])
        text = PACKAGE.protect.text_protect(report)
        self.assertIn("STALE    check / check (ubuntu-26.04) is required and no run", text)
        self.assertIn("DROP     check / check (macos-15) is required and this plan leaves it out", text)
        # And the whole way through, not the flag alone: a product renaming
        # a check of its own is stuck twice, since the new name is proposed
        # only once a merged pull request has produced it.
        self.assertIn("path     a required check nothing produces blocks every merge", text)
        self.assertIn("--allow-narrow' drops those, then merge a pull request", text)
        (refused, code), written = self.protect(old, seen, apply=True)
        self.assertIn("--allow-narrow", refused["refused"]["hint"])
        self.assertEqual((code, written, refused["applied"]), (maelys_cli.EXIT_VIOLATIONS, [], False))
        self.assertIn("REFUSED  this write would stop requiring", PACKAGE.protect.text_protect(refused))
        self.assertIn("protect: refused; the protection is not written", PACKAGE.protect.text_protect(refused))

    def test_the_output_keeps_what_the_branch_required_before(self) -> None:
        old = ["check / check (linux)", "mine"]
        seen = ["check / check (linux)", "check / check (macos)", "mine"]
        (report, _), _ = self.protect(old, seen)
        self.assertEqual(report["before"]["required"], ["check / check (linux)", "mine"])
        self.assertEqual(report["before"]["rulesets"], [])
        self.assertIsInstance(report["before"]["classic"], dict)
        self.assertIn("enforce_admins", report["before"]["classic"])
        self.assertNotIn("before   ", PACKAGE.protect.text_protect(report))
        report["applied"] = True
        self.assertIn('before   {"classic": {', PACKAGE.protect.text_protect(report))

    def test_a_write_that_moves_any_other_setting_fails_loudly(self) -> None:
        """The property maelys-oci asked for: after --apply, no setting but the
        checks differs from before. A GitHub that turned linear history off
        during the write is caught by the re-read, whatever the write was."""
        required = ["check / check (linux)", "check / check (macos)"]
        seen = ["check / check (linux)", "check / check (macos)"]
        for moved in ({"required_linear_history": {"enabled": False}},
                      {"required_status_checks": {"strict": False, "contexts": []}},
                      {"required_pull_request_reviews": {"required_approving_review_count": 0}}):
            fake = FakeProtection(required, strict=True, drift=moved)
            with self.assertRaises(maelys_cli.Failure) as refusal:
                self.protect_with_fake(fake, seen)
            self.assertIn("changed beyond what the plan said", refusal.exception.message, moved)

    def test_the_plan_names_every_setting_it_keeps_and_every_one_it_creates(self) -> None:
        """maelys-datalog: a new protection received linear history off with
        no line saying so."""
        fake = FakeProtection(["check / check (ubuntu-26.04)"], strict=True)
        report = self.protect_with_fake(fake, ["check / check (linux)"], apply=False)
        self.assertEqual(report["keeps"]["strict"], True)
        self.assertEqual(report["keeps"]["required_linear_history"], True)
        self.assertIn("keeps    every other setting as it is: strict=true", PACKAGE.protect.text_protect(report))
        absent = self.protect_with_fake(None, ["check / check (linux)"], apply=False)
        self.assertEqual(absent["creates"]["required_linear_history"], False)
        self.assertIn("create   required_linear_history=false", PACKAGE.protect.text_protect(absent))

    def protect_with_fake(self, fake, seen, apply=True):
        host = protection_host(fake.read("") if fake else UNPROTECTED,
                               seen=[*seen, *ALL_LEGS], write=fake.write if fake and apply else None)
        original_read = host.reader
        host.reader = lambda path: fake.read(path) if fake and path.endswith("/protection") else original_read(path)
        with workflow_project() as project, using_host(host):
            invocation = type("I", (), {"operands": [str(project)],
                "flag": lambda self, name: apply and name == "--apply",
                "option": lambda self, name, default="": default, "format": "json"})()
            return PACKAGE.protect.handle_protect(invocation, MODULE.CONTEXT)[0]

    def test_a_yaml_comment_is_not_a_command(self) -> None:
        """agent-cli-spec: `sanitizer_command: ''   # no compiled code here`."""
        for raw, value in (("''   # no compiled code here", "''"), ('""', '""'), ("make asan  # both", "make asan"),
                           ("'a # b'", "'a # b'"), ("'it''s # x'  # c", "'it''s # x'"), ("|", "|"),
                           ("make a#b", "make a#b")):
            self.assertEqual(PACKAGE.workflows.yaml_scalar(raw), value, raw)

    def test_a_turned_off_job_already_required_is_kept_and_blocks_no_swap(self) -> None:
        """The refusal agent-cli-spec met after merging its adoption: sanitizers
        never runs there, its ruleset requires it, and protect --apply said no
        merged pull request had run it."""
        old = ["check / check (linux)", "check / check (macos)", "check / sanitizers"]
        seen = ["check / check (linux)", "check / check (macos)"]
        (report, code), written = self.protect(old, seen, apply=True)
        self.assertEqual(report["kept"], ["check / sanitizers"])
        self.assertEqual(report["requiredButNeverRun"], [])
        self.assertEqual(sorted(written[0]["contexts"]),
                         ["check / check (linux)", "check / check (linux-arm64)", "check / check (macos)", "check / sanitizers"])

    def protect_with(self, reads, required, seen, flags=()):
        """protect --apply with each GitHub read answered by the same host."""
        commands = []
        def write(method, endpoint, body):
            commands.append(((method, endpoint), body))
            if hasattr(reads, "written"):
                reads.written(body)
            return subprocess.CompletedProcess([], 0, "", "")
        host = protection_host(("absent", None), read=reads, write=write)
        on = {"--apply", *flags}
        with workflow_project() as project, using_host(host):
            invocation = type("I", (), {"operands": [str(project)], "flag": lambda self, name: name in on,
                                        "option": lambda self, name, default="": default, "format": "json"})()
            return PACKAGE.protect.handle_protect(invocation, MODULE.CONTEXT)[0], commands

    @staticmethod
    def answers(required, seen, strict=True, timeout=()):
        held = {"required_status_checks": {"strict": strict, "contexts": list(required)}}

        def read(path):
            if any(part in path for part in timeout):
                return "unreadable", None
            if path.endswith("/protection"):
                return "ok", json.loads(json.dumps(held))
            if "/rules/branches/" in path:
                return "ok", []
            if "pulls?" in path:
                return "ok", [{"merged_at": "x", "head": {"sha": "abc"}}]
            if "/check-runs" in path:
                return "ok", {"check_runs": [{"name": name, "conclusion": "success"} for name in [*seen, "check / check (linux-arm64)", "check / check (macos)"]]}
            return "ok", {}
        read.written = lambda body: held["required_status_checks"].update(body)
        return read

    def test_nothing_is_written_on_a_protection_github_did_not_answer_for(self) -> None:
        """maelys-system: a timeout made a protected main look open, and the plan
        proposed four contexts of seventeen."""
        required = ["check / check (ubuntu-26.04)", "mutation", "macos-gates"]
        seen = ["check / check (linux)", "check / check (ubuntu-26.04)", "mutation", "macos-gates"]
        for timeout in (("/protection",), ("/check-runs",), ("pulls?",)):
            report, commands = self.protect_with(self.answers(required, seen, timeout=timeout), required, seen)
            self.assertIn("did not answer", report["refused"]["message"], timeout)
            self.assertEqual((commands, report["applied"]), ([], False), timeout)

    def test_apply_does_not_narrow_by_itself(self) -> None:
        required = ["check / check (ubuntu-26.04)", "mutation", "macos-gates"]
        seen = ["check / check (linux)", "check / check (ubuntu-26.04)", "mutation"]
        report, commands = self.protect_with(self.answers(required, seen), required, seen)
        self.assertIn("macos-gates", report["refused"]["message"])
        self.assertEqual((commands, report["applied"]), ([], False))
        report, commands = self.protect_with(self.answers(required, seen), required, seen, flags=("--allow-narrow",))
        self.assertTrue(report["applied"])
        self.assertNotIn("refused", report)

    def test_an_existing_protection_changes_in_its_checks_alone(self) -> None:
        """maelys-oci: "require branches to be up to date" went from true to
        false under a plan that named three replacements."""
        required = ["check / check (linux)", "mutation"]
        seen = ["check / check (linux)", "mutation"]
        report, commands = self.protect_with(self.answers(required, seen, strict=True), required, seen)
        command, body = commands[0]
        self.assertEqual(command, ("PATCH", "repos/o/r/branches/main/protection/required_status_checks"))
        self.assertEqual(body, {"strict": True, "contexts": [*ALL_LEGS, "mutation"]})

    def test_before_the_adoption_merges_the_swap_is_still_refused(self) -> None:
        (report, code), written = self.protect(["check / check (ubuntu-26.04)"], ["check / check (ubuntu-26.04)"],
                                               apply=True)
        self.assertTrue(report["refused"]["message"])
        self.assertEqual((code, written), (maelys_cli.EXIT_VIOLATIONS, []))

    def test_an_adoption_refuses_a_branch_requiring_an_old_name(self) -> None:
        # Until 0.59.2 the aliases were produced and the guard let them be;
        # since 0.60.0 nothing produces them, and the guard names each.
        required = ["check / check (ubuntu-26.04)", "check / check (ubuntu-26.04-arm)",
                    "check / check (macos-15)", "check / check (gone)"]
        with workflow_project() as project, using_host(protection_host(
                ("ok", {"required_status_checks": {"contexts": required}}))):
            self.assertEqual(PACKAGE.protect.vanishing_contexts(project, MODULE.CONTEXT),
                             ["check / check (gone)", "check / check (macos-15)", "check / check (ubuntu-26.04)",
                              "check / check (ubuntu-26.04-arm)"])


class ProtectionContextsTest(unittest.TestCase):
    """The names a branch protection should require, derived and not typed.

    A protection requires a check by its name, and those names are the
    socle's jobs prefixed by the job that calls them. Typed by hand they are
    a copy of what some pin produced on the day somebody looked; the socle
    can compute them, and must, because it is the socle that renames them.
    """

    CALL = """name: ci

jobs:
  %s:
    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@%s # v9.9.9
    with:
      product: maelys-fixture
%s
  mine:
    runs-on: ubuntu-26.04
"""

    def product(self, caller: str = "check", inputs: str = "") -> pathlib.Path:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-protect-test."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text(
            self.CALL % (caller, "0" * 40, inputs), encoding="utf-8")
        return work

    def test_the_legs_come_from_the_workflow_not_from_a_list(self) -> None:
        legs = PACKAGE.protect.check_product_legs(MODULE.CONTEXT)
        self.assertTrue(legs, "check-product.yml must name its legs")
        self.assertIn("macos", legs)

    def test_the_calling_job_prefixes_every_name(self) -> None:
        """Some products call it check; maelys-egress calls it socle."""
        caller, contexts = PACKAGE.protect.socle_check_contexts(self.product("socle"), MODULE.CONTEXT)
        self.assertEqual(caller, "socle")
        for name in contexts:
            self.assertTrue(name.startswith("socle / "), name)

    def test_sanitizers_is_opt_out_and_fuzz_is_opt_in(self) -> None:
        """Their inputs have opposite defaults, and both decide a job."""
        _, plain = PACKAGE.protect.socle_check_contexts(self.product(), MODULE.CONTEXT)
        self.assertIn("check / sanitizers", plain)
        self.assertNotIn("check / fuzz", plain)
        _, fuzzing = PACKAGE.protect.socle_check_contexts(self.product(inputs="      fuzz_command: make fuzz-smoke\n"), MODULE.CONTEXT)
        self.assertIn("check / fuzz", fuzzing)
        _, quiet = PACKAGE.protect.socle_check_contexts(self.product(inputs="      sanitizer_command: ''\n"), MODULE.CONTEXT)
        self.assertNotIn("check / sanitizers", quiet)

    def test_a_block_scalar_is_a_value_and_not_an_absence(self) -> None:
        """`sanitizer_command: |` says the value is below, not that there is none.

        Reading it as empty made the socle announce that two protected
        repositories required a job that never runs, when it runs and passes
        on every pull request they have.
        """
        _, contexts = PACKAGE.protect.socle_check_contexts(
            self.product(inputs="      sanitizer_command: |\n        make asan\n"), MODULE.CONTEXT)
        self.assertIn("check / sanitizers", contexts)

    def test_a_product_that_does_not_call_the_socle_has_no_socle_contexts(self) -> None:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-protect-test."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / ".github" / "workflows" / "ci.yml").write_text("name: ci\njobs:\n  mine:\n    runs-on: x\n",
                                                               encoding="utf-8")
        self.assertEqual(PACKAGE.protect.socle_check_contexts(work, MODULE.CONTEXT), ("", []))


class RepositoryChecksTest(unittest.TestCase):
    """One reader of the repository, and no way for a caller to pass half of it."""

    def test_it_takes_the_declaration_and_not_a_handful_of_fields(self) -> None:
        """cut passed two of four, so every product with a formula in the tap
        was told under `cut` that nothing declared it, remedy inverted, at the
        moment of cutting a release. An optional parameter is a way to lose
        something quietly."""
        source = "\n".join(path.read_text(encoding="utf-8") for path in
                           [CLI, *sorted((ROOT / "bin" / "maelys_socle").rglob("*.py"))])
        self.assertIn("def repository_checks(decl: Declarations)", source)
        callers = [line.strip() for line in source.splitlines() if "repository_checks(" in line
                   and not line.strip().startswith("def ")]
        self.assertEqual(len(callers), 2)
        for caller in callers:
            self.assertIn("repository_checks(decl)", caller, caller)


class TapSecretsTest(unittest.TestCase):
    """Whether the tap jobs will hold their credentials, before the tag.

    The tap pushes only when tap_token reaches the job, and the socle has
    always said so. What it did not say was beforehand: a product read two
    green publish jobs of its own release, pushed nothing, and paid a full
    replay on four macOS runners. The organisation secret was limited to
    selected repositories, and the list still named the archived repository
    it had been renamed from.
    """

    def secrets(self, own: list, org: list, state: str = "ok") -> dict:
        return {"repos/maelys-dev/p/actions/secrets": (state, {"secrets": [{"name": n} for n in own]}),
                "repos/maelys-dev/p/actions/organization-secrets":
                    (state, {"secrets": [{"name": n} for n in org]})}

    def read(self, contents: dict, formulas=("libmaelys-p",)):
        with using_host(FakeHost(read=lambda path: contents.get(path, ("absent", None)))):
            return PACKAGE.github.tap_secrets("maelys-dev/p", list(formulas))

    def test_a_repository_that_sees_both_is_told_it_will_push(self) -> None:
        found = self.read(self.secrets([], ["HOMEBREW_TAP_TOKEN", "HOMEBREW_TAP_SIGNING_KEY"]))
        self.assertEqual([status for status, _ in found], ["ok"])
        self.assertIn("will push", found[0][1])

    def test_a_missing_token_is_a_violation_and_says_what_to_do(self) -> None:
        """The incident, seen from the end the job will be standing at."""
        found = self.read(self.secrets([], ["HOMEBREW_TAP_SIGNING_KEY"]))
        self.assertEqual(found[0][0], "fail")
        self.assertIn("push nothing", found[0][1])
        self.assertIn("limited to selected repositories has to name this one", found[0][1])

    def test_a_missing_signing_key_is_a_note_and_not_a_violation(self) -> None:
        """Without it the tap still publishes; the commit is unsigned."""
        found = self.read(self.secrets([], ["HOMEBREW_TAP_TOKEN"]))
        self.assertEqual([status for status, _ in found], ["ok", "note"])
        self.assertIn("unsigned", found[1][1])

    def test_a_secret_of_the_repository_counts_as_much(self) -> None:
        """A product may hold its own rather than share the organisation's."""
        found = self.read(self.secrets(["HOMEBREW_TAP_TOKEN", "HOMEBREW_TAP_SIGNING_KEY"], []))
        self.assertEqual([status for status, _ in found], ["ok"])

    def test_a_product_with_no_formula_is_not_asked(self) -> None:
        self.assertEqual(self.read(self.secrets([], []), formulas=()), [])

    def test_a_refusal_to_answer_is_not_an_absence(self) -> None:
        """403 and 404 are different facts, here as everywhere else."""
        found = self.read({})
        self.assertEqual([status for status, _ in found], ["note"])
        self.assertIn("could not be read", found[0][1])


class ChannelVisibilityTest(unittest.TestCase):
    """Which package a declared channel publishes into, and who can install it.

    A package's visibility is its own and does not follow the repository's:
    it starts private and stays private when the repository goes public. A
    product published eleven versions into one nobody outside the
    organisation could install, with every job green -- the release says
    published, the registry holds it, and `npm install` from outside answers
    404. There is no red anywhere in that story.
    """

    PATH = "orgs/maelys-dev/packages?package_type=npm&per_page=100"

    def read(self, answer, channels=(("npm", "github-packages"),)):
        with using_host(FakeHost({self.PATH: answer})):
            return PACKAGE.github.channel_visibility("maelys-dev/p", list(channels))

    def package(self, visibility: str, repository: str = "maelys-dev/p") -> dict:
        return {"name": "@maelys/p", "visibility": visibility,
                "repository": {"full_name": repository}}

    def test_a_private_package_is_named_and_is_not_a_violation(self) -> None:
        """A private package is a legitimate choice. What was missing is that
        nobody was told which one they had."""
        found = self.read(("ok", [self.package("private")]))
        self.assertEqual([status for status, _ in found], ["note"])
        self.assertIn("@maelys/p, which is private", found[0][1])
        self.assertIn("cannot install it", found[0][1])

    def test_a_public_package_is_said_so(self) -> None:
        found = self.read(("ok", [self.package("public")]))
        self.assertEqual([status for status, _ in found], ["ok"])
        self.assertIn("which is public", found[0][1])

    def test_a_package_of_another_repository_is_not_this_one(self) -> None:
        """The organisation's packages of a type are listed together, and
        every product of the fleet publishes npm."""
        found = self.read(("ok", [self.package("public", "maelys-dev/other")]))
        self.assertEqual([status for status, _ in found], ["note"])
        self.assertIn("holds no npm package", found[0][1])

    def test_a_refusal_to_answer_is_not_an_absence(self) -> None:
        found = self.read(("unreadable", None))
        self.assertEqual([status for status, _ in found], ["note"])
        self.assertIn("could not be read", found[0][1])

    def test_a_product_with_no_channel_is_not_asked(self) -> None:
        self.assertEqual(self.read(("ok", []), channels=()), [])


class TapDriftTest(unittest.TestCase):
    """What the tap serves for a repository, against what it declares.

    The tap is one repository for every product, so no product can see this
    from its own packaging; the socle pushes to it and reads the
    declaration, and is the only place the two sit together.
    """

    def formulas(self, *entries: tuple) -> dict:
        listing = [{"name": f"{name}.rb", "type": "file"} for name, _, _ in entries]
        contents = {f"repos/maelys-dev/homebrew-tap/contents/Formula": ("ok", listing)}
        for name, repository, version in entries:
            body = FORMULA % (repository, repository, version, "0" * 64)
            contents[f"repos/maelys-dev/homebrew-tap/contents/Formula/{name}.rb"] = (
                "ok", {"encoding": "base64", "content": base64.b64encode(body.encode()).decode()})
        return contents

    def drift(self, contents: dict, repository: str, declared: list):
        with using_host(FakeHost(read=lambda path: contents.get(path, ("absent", None)))):
            return PACKAGE.github.tap_drift(repository, declared)

    def test_a_formula_nobody_declares_is_named_with_what_it_serves(self) -> None:
        contents = self.formulas(("maelys-datalog", "maelys-datalog", "v0.1.0-alpha.3"))
        found = self.drift(contents, "maelys-dev/maelys-datalog", [])
        self.assertEqual(len(found), 1)
        status, message = found[0]
        self.assertEqual(status, "note")
        self.assertIn("Formula/maelys-datalog.rb at v0.1.0-alpha.3", message)
        # What a person would type to get the stale thing.
        self.assertIn("brew install maelys-dev/tap/maelys-datalog", message)

    def test_a_declared_formula_is_not_drift(self) -> None:
        contents = self.formulas(("libmaelys-json", "maelys-json", "v0.2.0"))
        self.assertEqual(self.drift(contents, "maelys-dev/maelys-json", ["libmaelys-json"]), [])

    def test_a_formula_of_another_repository_is_not_this_product_s(self) -> None:
        """The tie is the repository the url names, never the formula's name."""
        contents = self.formulas(("libmaelys-json", "maelys-json", "v0.2.0"))
        self.assertEqual(self.drift(contents, "maelys-dev/maelys-datalog", []), [])

    def test_a_renamed_formula_leaves_the_old_one_behind(self) -> None:
        contents = self.formulas(("maelys-json", "maelys-json", "v0.1.0"),
                                 ("libmaelys-json", "maelys-json", "v0.2.0"))
        found = self.drift(contents, "maelys-dev/maelys-json", ["libmaelys-json"])
        self.assertEqual(len(found), 1)
        self.assertIn("Formula/maelys-json.rb at v0.1.0", found[0][1])
        self.assertIn("declares libmaelys-json instead", found[0][1])

    def test_a_tap_that_cannot_be_read_says_so_rather_than_passing(self) -> None:
        found = self.drift({}, "maelys-dev/maelys-json", [])
        self.assertEqual(len(found), 1)
        self.assertIn("could not be read", found[0][1])


class RunnerDeclarationTest(unittest.TestCase):
    """[runners], and the one line adopt keeps in a ci.yml it does not own."""

    def parse(self, text: str):
        return PACKAGE.declarations.parse_release(textwrap.dedent(text))

    def test_labels_are_read(self) -> None:
        *_, runner, runners, _, _, _, _, unknown, _, _ = self.parse("[runners]\nmacos self-hosted macOS ARM64\n")
        self.assertEqual(runner, ["self-hosted", "macOS", "ARM64"])
        self.assertEqual(runners, {"macos": ["self-hosted", "macOS", "ARM64"]})
        self.assertEqual(unknown, [])

    def test_the_two_linux_legs_are_declarable_too(self) -> None:
        """A private repository that forbids hosted runners could point the
        macOS leg elsewhere and not the two Linux ones, which are half its
        matrix and all of its fuzz and sanitizers jobs."""
        *_, runners, _, _, _, _, unknown, _, _ = self.parse(
            "[runners]\nlinux-x86_64 self-hosted Linux X64\nlinux-arm64 lima-arm64\n")
        self.assertEqual(runners, {"linux-x86_64": ["self-hosted", "Linux", "X64"],
                                   "linux-arm64": ["lima-arm64"]})
        self.assertEqual(unknown, [])
        # macos keeps its bare word: ten repositories already declare it, and
        # renaming a key of a file the socle reads refuses them all at once.
        self.assertEqual(PACKAGE.constants.SOCLE_RUNNER_KEYS, ("macos", "linux-x86_64", "linux-arm64"))

    def test_one_label_is_a_string_and_several_are_an_array(self) -> None:
        """runs-on takes either, and the difference is not cosmetic."""
        self.assertEqual(PACKAGE.workflows.runner_json(["macos-15"]), '"macos-15"')
        self.assertEqual(PACKAGE.workflows.runner_json(["self-hosted", "macOS"]), '["self-hosted", "macOS"]')

    def test_the_section_is_refused_when_it_makes_no_sense(self) -> None:
        for text, expected in (("[runners]\nbsd ubuntu-26.04\n", "knows macos, linux-x86_64, linux-arm64"),
                               ("[runners]\nmacos\n", "names no label"),
                               ("[runners]\nmacos a\nmacos b\n", "holds one macos line"),
                               ("[runners]\nmacos self hosted!\n", "runner label is")):
            with self.assertRaises(ValueError) as refusal:
                self.parse(text)
            self.assertIn(expected, str(refusal.exception))

    def test_it_reaches_the_tap_job_of_release_yml(self) -> None:
        declaration = PACKAGE.declarations.Declarations(pathlib.Path("."), "maelys-fixture")
        declaration.formulas = ["maelys-fixture"]
        declaration.runners = {"macos": ["self-hosted", "macOS", "ARM64"],
                               "linux-x86_64": ["self-hosted", "Linux"]}
        workflow = PACKAGE.workflows.release_workflow(declaration, "0" * 40, "v9.9.9", "9.9.9")
        self.assertIn("""      macos_runner: '["self-hosted", "macOS", "ARM64"]'""", workflow)
        # And not the Linux one in the tap's own call: tap.yml renders a
        # formula on macOS and declares no other input, so a line it does not
        # know fails the run at startup, before a single job. The release
        # job above it takes all three.
        tap = workflow.split("  tap-maelys-fixture:", 1)[1]
        self.assertNotIn("linux_x86_64_runner", tap)
        release = workflow.split("  release:", 1)[1].split("\n\n  ", 1)[0]
        self.assertIn("linux_x86_64_runner", release)

    def test_adopt_writes_the_line_under_the_socle_call(self) -> None:
        written = PACKAGE.workflows.ci_macos_runner(CI_CALL, {"macos": ["self-hosted", "macOS", "ARM64"]})
        # First line of the with: block, so the placement is the same
        # whatever inputs the product has added below it.
        self.assertIn("""    with:
      macos_runner: '["self-hosted", "macOS", "ARM64"]'
      product: maelys-fixture""", written)
        # The product's own job is not the socle's business.
        self.assertIn("  mine:\n    runs-on: ubuntu-26.04\n", written)

    def test_an_empty_declaration_takes_the_line_away(self) -> None:
        """The declaration decides in both directions, or it decides nothing."""
        written = PACKAGE.workflows.ci_macos_runner(CI_CALL, ["macos-15"])
        self.assertEqual(PACKAGE.workflows.ci_macos_runner(written, []), CI_CALL)

    def test_a_declared_runner_replaces_the_one_already_there(self) -> None:
        first = PACKAGE.workflows.ci_macos_runner(CI_CALL, ["macos-15"])
        second = PACKAGE.workflows.ci_macos_runner(first, ["self-hosted", "macOS"])
        self.assertNotIn("macos-15", second)
        self.assertEqual(second.count("macos_runner:"), 1)

    def test_a_ci_that_does_not_call_the_socle_is_left_alone(self) -> None:
        foreign = "name: ci\n\njobs:\n  mine:\n    runs-on: ubuntu-26.04\n"
        self.assertEqual(PACKAGE.workflows.ci_macos_runner(foreign, ["self-hosted"]), foreign)


class SbomDeclarationTest(unittest.TestCase):
    """The [sbom] section of the declaration file."""

    def parse(self, text: str):
        return PACKAGE.declarations.parse_release(textwrap.dedent(text))

    def test_one_glob_is_read(self) -> None:
        _, _, _, _, sbom, _, _, _, _, _, _, unknown, _, _ = self.parse("""\
            [sbom]
            *.spdx.json
            """)
        self.assertEqual(sbom, "*.spdx.json")
        self.assertEqual(unknown, [])

    def test_a_second_glob_is_refused(self) -> None:
        """An attestation carries one predicate, so the entry names one document."""
        with self.assertRaises(ValueError) as refusal:
            self.parse("[sbom]\n*.spdx.json\n*.cdx.json\n")
        self.assertIn("holds one glob", str(refusal.exception))

    def test_the_section_is_optional(self) -> None:
        _, _, _, _, sbom, _, _, _, _, _, _, _, _, _ = self.parse("[manifest]\n*.wasm\n")
        self.assertEqual(sbom, "")

    def test_it_renders_into_the_workflow(self) -> None:
        declaration = PACKAGE.declarations.Declarations(pathlib.Path("."), "maelys-fixture")
        declaration.sbom_pattern = "*.spdx.json"
        workflow = PACKAGE.workflows.release_workflow(declaration, "0" * 40, "v9.9.9", "9.9.9")
        self.assertIn("      sbom_pattern: '*.spdx.json'", workflow)

    def test_nothing_is_rendered_without_it(self) -> None:
        declaration = PACKAGE.declarations.Declarations(pathlib.Path("."), "maelys-fixture")
        self.assertNotIn("sbom_pattern", PACKAGE.workflows.release_workflow(declaration, "0" * 40, "v9.9.9", "9.9.9"))


class ChannelMarkerTest(unittest.TestCase):
    """The marker the rehearsal composes is the one channel.yml attaches.

    `channel.yml` only ever runs on a signed tag, so its jq expression had
    never been compared with anything. The rehearsal composes the same object
    in Python, and these fix the two shapes to each other.
    """

    def test_the_record_says_these_four_things_about_a_registry(self) -> None:
        """A fixed list, or the comparison proves nothing common.

        Without one, `rehearse --channel` compares what the script chose to
        write with what the release carries — a product compared with
        itself. One product removed a field of its own to make its rehearsal
        agree, which is the shape of the problem.
        """
        marker = PACKAGE.rehearse.channel_marker("maelys-datalog", "v0.2.0", "npm",
                                       {"registry": "npm.pkg.github.com", "package": "@maelys/datalog"},
                                       "(rehearsal)")
        self.assertEqual(marker["product"], "maelys-datalog")
        self.assertEqual(marker["registry"], "npm.pkg.github.com")
        self.assertEqual(marker["run"], "(rehearsal)")
        self.assertRegex(marker["published"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_a_record_cannot_overwrite_what_the_release_says(self) -> None:
        """The former expression put the record last, so a record naming
        `tag` rewrote the tag of the release it was attached to."""
        marker = PACKAGE.rehearse.channel_marker("p", "v1.0.0", "npm",
                                       {"channel": "npm-next", "tag": "v9.9.9", "registry": "r"}, "run")
        self.assertEqual(marker["channel"], "npm")
        self.assertEqual(marker["tag"], "v1.0.0")
        self.assertEqual(marker["registry"], "r")

    def test_what_a_marker_drops_is_named_and_not_refused(self) -> None:
        """Dropped, because the publication has already happened when this is
        read: a refusal here leaves a registry holding a version and a
        release saying nothing about it."""
        kept, dropped = PACKAGE.rehearse.kept_record({"registry": "r", "already_published": True,
                                            "version": "1.0.0", "count": 3})
        self.assertEqual(kept, {"registry": "r", "version": "1.0.0"})
        self.assertEqual(dropped, ["already_published", "count"])
        # A known field of the wrong type is not a marker field either: a
        # marker is read by eye as often as by jq.
        self.assertEqual(PACKAGE.rehearse.kept_record({"version": 1.0}), ({}, ["version"]))
        self.assertEqual(PACKAGE.rehearse.kept_record([1, 2]), ({}, []))

    def test_the_workflow_keeps_the_same_four_fields(self) -> None:
        """The parity that matters: the rehearsal composes in Python and the
        release composes in jq, and a list kept in two places drifts."""
        channel = (ROOT / ".github" / "workflows" / "channel.yml").read_text(encoding="utf-8")
        listed = re.findall(r'IN\(([^)]*)\)', channel)
        self.assertTrue(listed, channel)
        for names in listed:
            self.assertEqual([name.strip('"') for name in names.split(",")],
                             list(PACKAGE.rehearse.CHANNEL_RECORD_FIELDS))

    def test_what_counts_as_a_disagreement_with_the_attached_marker(self) -> None:
        """published and run differ by construction; anything else means the
        script records something the release does not carry."""
        attached = {"product": "p", "tag": "v1.0.0", "channel": "npm", "published": "2026-09-01T00:00:00Z",
                    "run": "https://example.invalid/1", "registry": "npm.pkg.github.com"}
        same = dict(attached, published="2026-09-11T12:00:00Z", run="(rehearsal)")
        self.assertEqual(PACKAGE.rehearse.marker_differences(same, attached), [])
        self.assertEqual(PACKAGE.rehearse.marker_differences(dict(same, registry="registry.npmjs.org"), attached),
                         ["registry"])
        # A field the script stopped recording is a disagreement too.
        missing = {key: value for key, value in same.items() if key != "registry"}
        self.assertEqual(PACKAGE.rehearse.marker_differences(missing, attached), ["registry"])

    def test_the_socle_records_the_fact_without_a_record_file(self) -> None:
        """The file is optional: the marker exists because the channel published."""
        marker = PACKAGE.rehearse.channel_marker("p", "v1.0.0", "npm", {}, "r")
        self.assertEqual(sorted(marker), ["channel", "product", "published", "run", "tag"])
        self.assertEqual(PACKAGE.rehearse.kept_record({}), ({}, []))


class RehearseChannelRefusalTest(unittest.TestCase):
    """What the channel rehearsal refuses before it touches a registry."""

    def setUp(self) -> None:
        self.product = Product()
        self.dir = str(self.product.dir)
        self.product.write("scripts/publish-channel.sh", "#!/bin/sh\nexit 0\n", executable=True)
        self.product.write("maelys-release.conf", "[channels]\nnpm github-packages\n" + APART)
        self.product.run("adopt", self.dir, "--apply")
        # A GitHub origin, so the refusals under test are reached; nothing
        # here touches the network.
        self.product.git(self.product.dir, "init", "-q")
        self.product.git(self.product.dir, "remote", "add", "origin",
                         "https://github.com/maelys-dev/maelys-fixture.git")
        self.saved = os.environ.get("NODE_AUTH_TOKEN"), os.environ.get("GH_TOKEN")
        for name in ("NODE_AUTH_TOKEN", "GH_TOKEN"):
            os.environ.pop(name, None)

    def tearDown(self) -> None:
        for name, value in zip(("NODE_AUTH_TOKEN", "GH_TOKEN"), self.saved):
            if value is not None:
                os.environ[name] = value
        self.product.close()

    def test_a_channel_the_product_does_not_declare(self) -> None:
        error = self.product.json("rehearse", self.dir, "--channel", "pypi", "--tag", "v1.2.3",
                                  expect=1)["error"]
        self.assertEqual(error["code"], "PRECONDITION_FAILED")
        self.assertIn("declares no pypi channel", error["message"])
        self.assertIn("it declares npm", error["message"])

    def test_a_tag_that_is_not_one(self) -> None:
        error = self.product.json("rehearse", self.dir, "--channel", "npm", "--tag", "0.2.0",
                                  expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")

    def test_the_token_is_the_operator_s_and_never_the_socle_s(self) -> None:
        """The socle never reads a token from a file and never supplies one."""
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.product.dir, "maelys-fixture", "maelys-release")
        invocation = CutTest.Stub(**{"--channel": "npm", "--tag": "v1.2.3"})
        with using_host(FakeHost()), self.assertRaises(maelys_cli.Failure) as refusal:
            PACKAGE.rehearse.rehearse_channel(invocation, self.product.dir, "maelys-fixture", decl, io.StringIO())
        self.assertEqual(refusal.exception.code, "PRECONDITION_FAILED")
        self.assertIn("never supplies it", refusal.exception.message)

    def test_channel_and_tag_need_each_other(self) -> None:
        error = self.product.json("rehearse", self.dir, "--channel", "npm", expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("--tag", error["message"])

    def test_a_rehearse_with_neither_a_target_nor_a_channel(self) -> None:
        error = self.product.json("rehearse", self.dir, expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("--channel", error["message"])


class RenderAndTapTest(unittest.TestCase):
    def setUp(self) -> None:
        self.product = Product()

    def tearDown(self) -> None:
        self.product.close()

    def test_render(self) -> None:
        template = self.product.work / "formula.rb.in"
        template.write_text('url "@URL@"\nsha256 "@SHA256@"\n')
        output = self.product.work / "out" / "formula.rb"
        data = self.product.json("render", str(template), str(output), "URL=https://x", "SHA256=abc")["data"]
        self.assertEqual(data["placeholders"], ["SHA256", "URL"])
        self.assertEqual(output.read_text(), 'url "https://x"\nsha256 "abc"\n')
        error = self.product.json("render", str(template), str(output), "URL=https://x", expect=1)["error"]
        self.assertIn("@SHA256@", error["message"])
        error = self.product.json("render", str(template), str(output), "bad", expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")

    def test_tap_plan_and_apply(self) -> None:
        product = self.product
        source = product.work / "tap-src"
        source.mkdir()
        product.git(source, "init", "-q", "-b", "main")
        (source / "README.md").write_text("tap\n")
        product.git(source, "add", "README.md")
        product.git(source, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init")
        bare = product.work / "remotes" / "homebrew-tap.git"
        product.git(product.work, "clone", "-q", "--bare", str(source), str(bare))
        formula = product.work / "maelys-fixture.rb"
        formula.write_text("class MaelysFixture < Formula\nend\n")
        env = {**product.env, "TAP_URL": f"file://{bare}", "TAP_REPOSITORY": "maelys-dev/homebrew-tap"}

        def tap(*arguments: str, expect: int = 0) -> dict:
            completed = subprocess.run([str(CLI), "tap", "maelys-fixture", "v1.2.3", str(formula), "--skip-style",
                                        *arguments, "--format", "json", "--compact"], env=env, check=False,
                                       text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(completed.returncode, expect, completed.stderr)
            return json.loads(completed.stdout if expect != 1 else completed.stderr)

        planned = tap()["data"]
        self.assertEqual(planned["mode"], "plan")
        self.assertTrue(planned["changed"])
        self.assertIn("+class MaelysFixture", planned["diff"])
        self.assertEqual(product.git(bare, "rev-list", "--count", "main"), "1")
        applied = tap("--apply")["data"]
        self.assertEqual(applied["mode"], "apply")
        self.assertEqual(applied["install"], "brew install maelys-dev/tap/maelys-fixture")
        self.assertEqual(product.git(bare, "rev-list", "--count", "main"), "2")
        self.assertIn("Update maelys-fixture to 1.2.3", product.git(bare, "log", "-1", "--format=%s", "main"))
        self.assertFalse(tap()["data"]["changed"])
        self.assertIn("plans by default", tap("--dry-run", expect=1)["error"]["message"])
        bad_tag = subprocess.run([str(CLI), "tap", "x", "1.2.3", str(formula), "--format", "json"], env=env,
                                 check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(bad_tag.returncode, 1)
        self.assertIn("TAG is", json.loads(bad_tag.stderr)["error"]["message"])


class UnitTest(unittest.TestCase):
    def test_parse_packages(self) -> None:
        self.assertEqual(PACKAGE.declarations.parse_packages("[linux]\na\nb\n[macos]\nc\n"), ("a b", "c"))
        self.assertEqual(PACKAGE.declarations.parse_packages("# only comments\n"), ("", ""))
        for text in ("a\n", "[bsd]\na\n", "[linux]\na b\n", "[linux]\n-a\n"):
            with self.assertRaises(ValueError):
                PACKAGE.declarations.parse_packages(text)

    def test_matrix_values(self) -> None:
        block = "    strategy:\n      matrix:\n        os:\n          - ubuntu-24.04\n          - self-hosted\n"
        self.assertEqual(PACKAGE.workflows.matrix_values(block, "os"), ["self-hosted", "ubuntu-24.04"])
        # The include form names the key on each entry; it is what
        # maelys-datalog writes, and reading only the list form reported it
        # unresolved.
        include = "      matrix:\n        include:\n          - os: ubuntu-24.04\n            target: linux-x86_64\n"
        self.assertEqual(PACKAGE.workflows.matrix_values(include, "os"), ["ubuntu-24.04"])
        self.assertEqual(PACKAGE.workflows.matrix_values("        os: [a, \"b\"]\n", "os"), ["a", "b"])
        # An expression is not a literal and is never guessed at.
        self.assertEqual(PACKAGE.workflows.matrix_values("        os: [${{ inputs.x }}]\n", "os"), [])
        self.assertEqual(PACKAGE.workflows.matrix_values("        other: [a]\n", "os"), [])

    def test_a_label_the_socle_cannot_vouch_for_is_unresolved(self) -> None:
        """A label of the wrong shape is not a label. Accepting one let a jq
        line of the socle's own release.yml pass as a runner, and worse: it
        made `found` non-empty, so a runs-on nobody could read counted as
        resolved and the hole it should have shown disappeared."""
        self.assertEqual(PACKAGE.workflows.matrix_values('        os: [ubuntu-24.04]\n', "os"), ["ubuntu-24.04"])
        jq = '          runner: (if has("runner") then (.runner | tojson) else x end)}]}\n'
        self.assertEqual(PACKAGE.workflows.matrix_values(jq, "runner"), [])

    def test_version_pattern_matches_a_version_and_not_a_longer_one(self) -> None:
        inside = PACKAGE.cut.version_pattern("0.1.1")
        self.assertTrue(inside.search("v0.1.1"))
        self.assertTrue(inside.search("#define VERSION \"0.1.1\""))
        # The reason the pattern exists at all: a dot that continues the
        # version, and a digit on either side.
        self.assertFalse(inside.search("0.1.10"))
        self.assertFalse(inside.search("10.1.1"))
        self.assertFalse(inside.search("0.1.1.2"))
        # And the reason it stops there. A dash before a version is how a
        # tarball is named and a dot after it is an extension; refusing
        # either lost real carriers of maelys-egress, whose README installs
        # the archive by name.
        self.assertTrue(inside.search("maelys-egress-node-sdk-0.1.1.tar.gz"))
        self.assertTrue(inside.search("pip install maelys-egress==0.1.1"))

    def test_parse_release(self) -> None:
        self.assertEqual(PACKAGE.declarations.parse_release("[targets]\nlinux-arm64\nwasm32 ubuntu-26.04\n"),
                         ([("linux-arm64", ""), ("wasm32", "ubuntu-26.04")], [], [], {}, "", [], {}, False, "", "", "", [], [], []))
        self.assertEqual(PACKAGE.declarations.parse_release("[targets]\nmacos-arm64 self-hosted ARM64\n"),
                         ([("macos-arm64", ["self-hosted", "ARM64"])], [], [], {}, "", [], {}, False, "", "", "", [], [], []))
        self.assertEqual(PACKAGE.declarations.parse_release("[manifest]\n*.wasm\n"), ([], ["*.wasm"], [], {}, "", [], {}, False, "", "", "", [], [], []))
        self.assertEqual(PACKAGE.declarations.parse_release("[channels]\nnpm github-packages\n"),
                         ([], [], [("npm", "github-packages")], {}, "", [], {}, False, "", "", "", [], [], []))
        self.assertEqual(PACKAGE.declarations.parse_release("[gate]\nnone\n"), ([], [], [], {}, "", [], {}, False, "", "none", "", [], [], []))
        self.assertEqual(PACKAGE.declarations.parse_release("[gate]\nreviewer\n"), ([], [], [], {}, "", [], {}, False, "", "reviewer", "", [], [], []))
        self.assertEqual(PACKAGE.declarations.parse_release("# nothing declared\n"), ([], [], [], {}, "", [], {}, False, "", "", "", [], [], []))
        # A section this socle does not know is named and skipped, never fatal:
        # a product pins the socle by commit, and losing its targets in
        # silence on an older socle is worse than an unapplied section.
        self.assertEqual(PACKAGE.declarations.parse_release("[targets]\nlinux-arm64\n[bsd]\nx\n"),
                         ([("linux-arm64", "")], [], [], {}, "", [], {}, False, "", "", "", ["[bsd] at line 3"], [], []))
        # A version materialised twice: the command that regenerates the second.
        self.assertEqual(PACKAGE.declarations.parse_release("[cut]\nafter-version bash scripts/header.sh\n"),
                         ([], [], [], {}, "", [], {}, False, "", "", "bash scripts/header.sh", [], [], []))
        for text in ("linux-arm64\n",                      # outside a section
                     "[targets]\nwasm32\n",                # no runner and no default
                     "[targets]\nWASM\n",                  # not a target name
                     "[targets]\nlinux-arm64\nlinux-arm64\n",   # twice
                     "[targets]\nwasm32 'quoted'\n",       # not a runner label
                     "[manifest]\n*.tar.gz\n",             # already covered
                     "[manifest]\n*.a *.b\n",              # one glob per line
                     "[channels]\nnpm pypi\n",             # a registry the socle cannot reach
                     "[channels]\nnpm\n",                  # names no registry
                     "[channels]\nNPM github-packages\n",  # not a channel name
                     "[channels]\nnpm github-packages\nnpm github-packages\n",  # twice
                     "[gate]\nmaybe\n",                    # not a gate the socle knows
                     "[gate]\nreviewer\nnone\n",           # one line, not two
                     "[cut]\nbefore-version make\n",       # a key [cut] does not know
                     "[cut]\nafter-version\n",             # names no command
                     "[cut]\nafter-version a\nafter-version b\n"):  # one command, not two
            with self.assertRaises(ValueError, msg=text):
                PACKAGE.declarations.parse_release(text)

    def test_the_readme_pointer_never_names_a_destination_a_reader_cannot_open(self) -> None:
        """maelys-docs is private; a public README naming it sends the reader
        to a 404 and plants the private reference the fleet audit blocks on."""
        import tempfile
        data = {"repository": "maelys-dev/maelys-docs",
                "moving": [{"path": "docs/architecture.md"}]}
        for public, expected in ((True, True), (False, False), (None, False)):
            answer = ("unreadable", None) if public is None else ("ok", {"visibility": "public" if public else "private"})
            with using_host(FakeHost({"repos/maelys-dev/maelys-docs": answer})), tempfile.TemporaryDirectory() as clone:
                readme = pathlib.Path(clone) / "README.md"
                readme.write_text("# P\n\nSee [architecture](docs/architecture.md).\n")
                report = PACKAGE.migration.rewrite_readme(pathlib.Path(clone), "maelys-egress", data)
                written = readme.read_text()
                self.assertEqual("maelys-dev/maelys-docs" in written, expected, written)
                self.assertNotIn("docs/architecture.md", written)
                self.assertIn("Documentation", written)
                if not expected:
                    # An unreachable destination is assumed private, and
                    # the report says what a human must still do.
                    self.assertIn("naming no repository", report)
                    self.assertIn("site", report)

    def test_the_readme_loses_a_link_in_a_sentence_and_keeps_the_sentence(self) -> None:
        """0.64.7 dropped every line that named a moved document, and the
        README of datalog lost the middle of six sentences. A line that was
        a link -- an item or a row led by one, a reference definition -- is
        what the pointer replaces; a link in prose keeps its text."""
        import tempfile
        data = {"repository": "maelys-dev/maelys-docs",
                "moving": [{"path": "docs/architecture.md"}, {"path": "docs/guide.md"}]}
        readme_text = ("# P\n\nThe format is described in [the guide](docs/guide.md), which a\n"
                       "reader follows before [the layers](./docs/architecture.md#layers) and\n"
                       "the [schema](docs/schema.json), which stays.\n\n"
                       "- [guide](docs/guide.md): usage.\n"
                       "| [architecture](docs/architecture.md) | how |\n"
                       "- Read it with [the map][arch] first.\n\n"
                       "[arch]: docs/architecture.md \"Architecture\"\n\n## Licence\n\nMPL-2.0.\n")
        answer = ("ok", {"visibility": "private"})
        with using_host(FakeHost({"repos/maelys-dev/maelys-docs": answer})), tempfile.TemporaryDirectory() as clone:
            readme = pathlib.Path(clone) / "README.md"
            readme.write_text(readme_text)
            report = PACKAGE.migration.rewrite_readme(pathlib.Path(clone), "maelys-egress", data)
            written = readme.read_text()
        self.assertIn("The format is described in the guide, which a\n"
                      "reader follows before the layers and\n"
                      "the [schema](docs/schema.json), which stays.\n", written)
        self.assertIn("- Read it with the map first.\n", written)
        for gone in ("docs/guide.md", "docs/architecture.md", "[arch]", "| how |", ": usage."):
            self.assertNotIn(gone, written)
        self.assertIn("## Licence\n\nMPL-2.0.\n", written)
        self.assertIn("no longer kept in this repository", written)
        self.assertTrue(report.startswith("3 link lines replaced by one pointer,"
                                          " 3 links in prose unlinked, their text kept,"
                                          " the pointer naming no repository"), report)

    def test_a_link_to_a_moved_document_is_found_from_where_it_is_written(self) -> None:
        """0.64.7 compared a target with `docs/x.md` as written: the documents
        that stayed under docs/ kept their relative links to the ones that
        left, and a CHANGELOG link with an anchor escaped too (datalog)."""
        import tempfile
        data = {"repository": "maelys-dev/maelys-docs", "moving": [{"path": "docs/guide.md"},
                                                                    {"path": "docs/architecture/window.md"}]}
        with tempfile.TemporaryDirectory() as directory:
            clone = pathlib.Path(directory)
            (clone / "docs" / "architecture").mkdir(parents=True)
            (clone / "docs" / "compatibility.md").write_text(
                "Read [the guide](guide.md), [its usage](../docs/guide.md#usage) and\n"
                "[the window](architecture/window.md), beside [the schema](schema.json).\n")
            (clone / "docs" / "architecture" / "other.md").write_text("See [it](window.md) and [up](../guide.md).\n")
            (clone / "CHANGELOG.md").write_text("- Moved: [the guide](docs/guide.md#section), [web](https://x.org/docs/guide.md).\n")
            rewritten = PACKAGE.migration.rewrite_markdown(clone, "p", data, False)
            self.assertEqual(rewritten, ["CHANGELOG.md", "docs/architecture/other.md", "docs/compatibility.md"])
            self.assertEqual((clone / "docs" / "compatibility.md").read_text(),
                             "Read the guide, its usage and\nthe window, beside [the schema](schema.json).\n")
            self.assertEqual((clone / "docs" / "architecture" / "other.md").read_text(), "See it and up.\n")
            self.assertEqual((clone / "CHANGELOG.md").read_text(),
                             "- Moved: the guide, [web](https://x.org/docs/guide.md).\n")

    def test_a_moved_document_links_what_stays_in_the_product_at_its_tag(self) -> None:
        """A moved document's relative link to a file that stays names
        nothing where it lands: datalog carried 18 into maelys-docs."""
        import tempfile
        moved = {"docs/guide.md", "docs/architecture/window.md"}
        text = ("[the source](../src/window.c) and [the window](architecture/window.md#keys),\n"
                "[compatibility](compatibility.md#abi), [web](https://x.org), [top](#top),\n"
                "![diagram](<../images/a b.png> \"A\")\n\n[header]: ../include/window.h \"Header\"\n")
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / "p" / "architecture").mkdir(parents=True)
            (root / "p" / "guide.md").write_text(text)
            (root / "p" / "architecture" / "window.md").write_text("Back to [the guide](../guide.md).\n")
            count, left = PACKAGE.migration.point_outward(root, "p", moved, "maelys-dev/p", "v1.2.3")
            self.assertEqual((count, left), (4, []))
            base = "https://github.com/maelys-dev/p/blob/v1.2.3/"
            self.assertEqual((root / "p" / "guide.md").read_text(),
                             f"[the source]({base}src/window.c) and [the window](architecture/window.md#keys),\n"
                             f"[compatibility]({base}docs/compatibility.md#abi), [web](https://x.org), [top](#top),\n"
                             f"![diagram]({base.replace('/blob/', '/raw/')}images/a%20b.png \"A\")\n\n[header]: {base}include/window.h \"Header\"\n")
            self.assertEqual((root / "p" / "architecture" / "window.md").read_text(), "Back to [the guide](../guide.md).\n")
            # Without a repository on the forge, nothing is invented: the
            # links stay and each is reported.
            (root / "p" / "guide.md").write_text(text)
            count, left = PACKAGE.migration.point_outward(root, "p", moved, "", "v1.2.3")
            self.assertEqual(count, 0)
            self.assertEqual([entry["names"] for entry in left],
                             ["../src/window.c", "compatibility.md#abi", "<../images/a b.png>", "../include/window.h"])
            self.assertEqual((root / "p" / "guide.md").read_text(), text)

    def test_the_link_rewrites_leave_code_footnotes_and_other_labels_alone(self) -> None:
        """What a review of the first shape found: a footnote read as a
        definition, an index in C losing its brackets, a link in a shell
        block rewritten, a root-relative link missed."""
        unlink = PACKAGE.migration.unlink_moved
        moved = {"docs/design.md"}
        # A footnote is prose, never a definition: it stays, and its marker too.
        text = "Footnote[^1].\n\n[^1]: docs/design.md explains why the parser is slow.\n"
        self.assertEqual(unlink(text, "README.md", moved), (text, 0, 0))
        # Code is code: a fenced block and a code span keep every bracket.
        text = ("[1]: docs/design.md\n\nSee [the design][1] or [1].\n\n"
                "```c\nint x = a[1]; /* [Design](docs/design.md) */\n```\n\nAnd `b[1]`, [x] stays.\n")
        self.assertEqual(unlink(text, "README.md", moved),
                         ("\nSee the design or 1.\n\n```c\nint x = a[1]; /* [Design](docs/design.md) */\n```\n\n"
                          "And `b[1]`, [x] stays.\n", 2, 1))
        # The first definition of a label is the one Markdown reads.
        text = "[d]: other.md\n[d]: docs/design.md\n\nSee [d].\n"
        self.assertEqual(unlink(text, "README.md", moved), ("[d]: other.md\n\nSee [d].\n", 0, 1))
        # A path from the root is a path of the repository.
        self.assertEqual(unlink("[Design](/docs/design.md).\n", "docs/other.md", moved), ("Design.\n", 1, 0))
        self.assertIsNone(PACKAGE.migration.link_path("README.md", "//cdn.example/x.md"))

    def test_the_readme_drops_a_line_only_when_a_link_leads_it(self) -> None:
        import tempfile
        data = {"repository": "maelys-dev/maelys-docs", "moving": [{"path": "docs/design.md"}]}
        text = ("# P\n\n*[Design](docs/design.md)* is where the parser is explained, read it first.\n\n"
                "- [Design][1]\n- [Other](docs/other.md)\n\n| Doc | What |\n|---|---|\n"
                "| [Design](docs/design.md) | how |\n\n```md\n- [Design](docs/design.md)\n```\n\n[1]: docs/design.md\n")
        with using_host(FakeHost({"repos/maelys-dev/maelys-docs": ("ok", {"visibility": "private"})})), \
                tempfile.TemporaryDirectory() as clone:
            readme = pathlib.Path(clone) / "README.md"
            readme.write_text(text)
            PACKAGE.migration.rewrite_readme(pathlib.Path(clone), "p", data)
            written = readme.read_text()
        # Emphasis is not a bullet: the sentence stays, without its link.
        self.assertIn("*Design* is where the parser is explained, read it first.\n", written)
        # A reference leads an item as a link does; the item goes.
        self.assertNotIn("- Design", written.split("```")[0])
        self.assertIn("- [Other](docs/other.md)\n", written)
        # A table whose rows all went keeps no orphan header.
        self.assertNotIn("| Doc | What |", written)
        # The fenced example stays as written.
        self.assertIn("```md\n- [Design](docs/design.md)\n```", written)

    def test_an_image_of_a_moved_document_names_the_file_not_its_page(self) -> None:
        self.assertEqual(PACKAGE.forge.forge().file_url("o/p", "v1.0.0", "docs/img/flow.png", raw=True),
                         "https://github.com/o/p/raw/v1.0.0/docs/img/flow.png")
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / "p").mkdir()
            (root / "p" / "a.md").write_text("[^1]: See the paper by Knuth.\n\n```sh\ncat [file](../Makefile)\n```\n"
                                             "![flow](img/flow.png) and [the root](/src/x.c).\n")
            count, left = PACKAGE.migration.point_outward(root, "p", {"docs/a.md"}, "o/p", "v1.0.0")
            self.assertEqual((count, left), (2, []))
            self.assertEqual((root / "p" / "a.md").read_text(),
                             "[^1]: See the paper by Knuth.\n\n```sh\ncat [file](../Makefile)\n```\n"
                             "![flow](https://github.com/o/p/raw/v1.0.0/docs/img/flow.png) and"
                             " [the root](https://github.com/o/p/blob/v1.0.0/src/x.c).\n")

    def test_the_readme_pointer_names_the_site_it_is_given(self) -> None:
        """Without a site the pointer can only say the prose left, and the
        report asks a hand to name the site; given one, the README names it,
        and the destination is not even asked about."""
        import tempfile
        data = {"repository": "maelys-dev/maelys-docs", "moving": [{"path": "docs/architecture.md"}],
                "site": "https://datalog.maelys.dev"}
        with using_host(FakeHost({})) as fake, tempfile.TemporaryDirectory() as clone:
            readme = pathlib.Path(clone) / "README.md"
            readme.write_text("# P\n\n## Documentation\n\n- [architecture](docs/architecture.md): how.\n")
            report = PACKAGE.migration.rewrite_readme(pathlib.Path(clone), "maelys-datalog", data)
            written = readme.read_text()
        self.assertEqual(written, "# P\n\n## Documentation\n\n"
                                  "The documentation of maelys-datalog is at <https://datalog.maelys.dev>.\n")
        self.assertEqual(report, "1 link lines replaced by one pointer, the pointer naming the site"
                                 " https://datalog.maelys.dev")
        self.assertNotIn("by hand", report)

    def test_environment_gate_verifies_the_answer_a_repository_gave(self) -> None:
        """The socle checks the gate a repository asked for; it does not
        choose one in its place. Only a promise unkept is a failure."""
        def reviewers(prevent_self_review=True, login="someone"):
            return {"type": "required_reviewers", "prevent_self_review": prevent_self_review,
                    "reviewers": [{"reviewer": {"login": login}}]}

        bare = {"protection_rules": [], "can_admins_bypass": True}
        armed = {"protection_rules": [reviewers()], "can_admins_bypass": False}
        # A repository that has not chosen is told, never refused.
        self.assertEqual([s for s, _ in PACKAGE.github.environment_gate("o/r", bare)], ["note"])
        # One that asked for a reviewer and has none broke its own promise.
        self.assertEqual([s for s, _ in PACKAGE.github.environment_gate("o/r", bare, "reviewer")], ["fail"])
        # One that declared it wants none is right, and stays green.
        declared_none = PACKAGE.github.environment_gate("o/r", bare, "none")
        self.assertEqual([s for s, _ in declared_none], ["ok"])
        self.assertIn("[gate] none declares", declared_none[0][1])
        self.assertEqual([s for s, _ in PACKAGE.github.environment_gate("o/r", armed, "reviewer")], ["ok"])
        # Stricter than declared is not a failure, but it is worth saying.
        self.assertEqual([s for s, _ in PACKAGE.github.environment_gate("o/r", armed, "none")], ["ok", "note"])

    def test_environment_gate(self) -> None:
        """The conventions call the release environment the human gate. The
        socle described a gate it never saw closed: measured on the fleet,
        one repository of twelve required a reviewer, and there the reviewer
        may approve their own deployment."""
        def reviewers(prevent_self_review, login="someone"):
            return {"type": "required_reviewers", "prevent_self_review": prevent_self_review,
                    "reviewers": [{"reviewer": {"login": login}}]}

        self.assertEqual(PACKAGE.github.environment_gate("o/r", None), [])
        empty = PACKAGE.github.environment_gate("o/r", {"protection_rules": [], "can_admins_bypass": True}, "reviewer")
        self.assertEqual([status for status, _ in empty], ["fail"])
        self.assertIn("runs unattended", empty[0][1])
        self.assertIn("gh api -X PUT repos/o/r/environments/release", empty[0][1])

        pause = PACKAGE.github.environment_gate("o/r", {"protection_rules": [reviewers(False)],
                                                "can_admins_bypass": True})
        self.assertEqual([status for status, _ in pause], ["ok", "note", "note"])
        self.assertTrue(all("a pause, not a control" in message for _, message in pause[1:]), pause)

        control = PACKAGE.github.environment_gate("o/r", {"protection_rules": [reviewers(True, "another")],
                                                  "can_admins_bypass": False})
        self.assertEqual(control, [("ok", "environment release of o/r requires a reviewer: another")])

    def test_deployment_policies_read_the_whole_set(self) -> None:
        """The policies of an environment are alternatives: what admits is
        their union. The socle looked for the tag rule with `any` and said
        "limits deployments to tags v*" while a branch policy sat beside it
        -- maelys-datalog measured the two answering the same on a fixture,
        and `branch *` answered that way too."""
        endpoint = "repos/o/r/environments/release/deployment-branch-policies"
        custom = {"deployment_branch_policy": {"custom_branch_policies": True}}
        tag_rule = {"type": "tag", "name": "v*", "id": 1}

        def verdicts(*policies):
            host = FakeHost({endpoint + "?per_page=100&page=1":
                             ("ok", {"total_count": len(policies), "branch_policies": list(policies)})})
            with using_host(host):
                return PACKAGE.github.deployment_policies("o/r", custom)

        limited = verdicts(tag_rule)
        self.assertEqual(limited, [("ok", "environment release of o/r limits deployments to tags v*")])
        for widening in ({"type": "branch", "name": "main", "id": 2},
                         {"type": "branch", "name": "*", "id": 3},
                         {"type": "tag", "name": "nightly-*", "id": 4}):
            found = verdicts(tag_rule, widening)
            self.assertEqual([status for status, _ in found], ["fail"], widening)
            # Named with what removes it: the socle writes no policy here.
            self.assertIn(f"also admits the {widening['type']} {widening['name']}", found[0][1])
            self.assertIn(f"-X DELETE {endpoint}/{widening['id']}", found[0][1])
        # A missing tag rule and a widening one are two distinct facts.
        self.assertEqual([status for status, _ in verdicts({"type": "branch", "name": "main", "id": 2})],
                         ["fail", "fail"])
        self.assertEqual([status for status, _ in verdicts()], ["fail"])

    def test_deployment_policies_before_the_list(self) -> None:
        """An absent environment and one without custom policies are refused
        without reading the list: GitHub creates a missing environment on
        first use, without rules, so presence proves nothing."""
        with using_host(FakeHost({})) as host:
            missing = PACKAGE.github.deployment_policies("o/r", None)
            unlimited = PACKAGE.github.deployment_policies("o/r", {"deployment_branch_policy": None})
            protected = PACKAGE.github.deployment_policies(
                "o/r", {"deployment_branch_policy": {"protected_branches": True,
                                                     "custom_branch_policies": False}})
            self.assertEqual(host.reads, [])
        self.assertEqual([status for status, _ in missing + unlimited + protected], ["fail"] * 3)
        self.assertIn("environment release is missing in o/r", missing[0][1])
        self.assertIn("no deployment policy", unlimited[0][1])
        # A limit to protected branches is a limit: it used to be reported as
        # "no deployment policy: any branch can publish", which is false of
        # it. What is wrong with it is said -- no tag can deploy.
        self.assertNotIn("no deployment policy", protected[0][1])
        self.assertNotIn("any branch", protected[0][1])
        self.assertIn("limits deployments to protected branches, not to tags v*", protected[0][1])
        self.assertIn("a tag cannot", protected[0][1])

    def test_a_reading_that_failed_is_never_an_answer(self) -> None:
        """Three states told apart where two were reported: an environment
        GitHub refused to describe is not one that does not exist, a listing
        it refused is not an empty listing, and a release history it refused
        is not a repository that never published. The socle learned this on
        seventeen branches reported unprotected while GitHub was refusing to
        answer; the review of the first version of these readers found the
        same collapse three times here."""
        with using_host(FakeHost({})):
            missing = PACKAGE.github.deployment_policies("o/r", None, "absent")
            unreadable = PACKAGE.github.deployment_policies("o/r", None, "unreadable")
        self.assertEqual([status for status, _ in missing], ["fail"])
        self.assertIn("is missing in o/r", missing[0][1])
        self.assertEqual([status for status, _ in unreadable], ["note"])
        self.assertIn("could not be read (unreadable)", unreadable[0][1])

        custom = {"deployment_branch_policy": {"custom_branch_policies": True}}
        listing = "repos/o/r/environments/release/deployment-branch-policies?per_page=100&page=1"
        with using_host(FakeHost({listing: ("unreadable", None)})):
            refused = PACKAGE.github.deployment_policies("o/r", custom)
        self.assertEqual([status for status, _ in refused], ["note"])
        self.assertIn("deployment policies of o/r could not be read", refused[0][1])
        self.assertIn("page 1 could not be read (unreadable)", refused[0][1])

        with using_host(FakeHost({"repos/o/r/releases?per_page=100&page=1": ("unreadable", None)})):
            history = PACKAGE.github.publication_record("o/r")
        self.assertEqual([status for status, _ in history], ["note"])
        self.assertNotIn("has published yet", history[0][1])
        self.assertIn("could not be read (unreadable)", history[0][1])

    def test_a_page_is_not_the_whole_answer(self) -> None:
        """GitHub answers 30 policies by default and a page of releases at a
        time. The first version of both readers took one page for the whole
        answer: with 31 policies it named 29 of the 30 to remove -- red, and
        an incomplete remedy -- and a handful of open drafts made it say that
        nothing had ever published. Both branches come from the review."""
        listing = "repos/o/r/environments/release/deployment-branch-policies"
        policies = ([{"id": 1, "name": "v*", "type": "tag"}]
                    + [{"id": n, "name": f"branch-{n}", "type": "branch"} for n in range(2, 32)])

        def pages(path):
            if path.startswith(listing):
                page = 2 if "page=2" in path else 1
                return "ok", {"total_count": 31, "branch_policies": policies[30:] if page == 2 else policies[:30]}
            return "ok", ([] if "page=2" in path else [{"tag_name": "v9.0.0", "draft": True, "assets": []}])

        with using_host(FakeHost(read=pages)) as host:
            found = PACKAGE.github.deployment_policies("o/r", {"deployment_branch_policy": {"custom_branch_policies": True}})
            record = PACKAGE.github.publication_record("o/r")
        self.assertEqual(len([status for status, _ in found if status == "fail"]), 30)
        self.assertTrue(any(f"{listing}/31" in message for _, message in found), found[-1])
        self.assertEqual(sum("page=2" in path for path in host.reads), 2)  # both readers asked for it
        # Drafts fill the first page; the reader asks the next one rather
        # than concluding from what the drafts hid.
        self.assertEqual([status for status, _ in record], ["note"])
        self.assertIn("no release of o/r has published yet", record[0][1])

    def test_a_partial_reading_keeps_what_it_read_and_concludes_nothing(self) -> None:
        """Two halves of one rule, both from the second review of this code.

        A policy that was read is a fact whatever came after it: a refusal on
        page 2 used to drop the violations of page 1 and hand back a green
        preflight with a branch policy in hand. And an absence is a statement
        about what was not seen, so it needs the whole list: five pages of
        branch policies with the tag rule on the sixth answered "without the
        tag rule v*", which the reader had no way to know.
        """
        listing = "repos/o/r/environments/release/deployment-branch-policies"
        custom = {"deployment_branch_policy": {"custom_branch_policies": True}}

        def page_of(path):
            return int(path.rsplit("page=", 1)[1])

        widening = [{"id": n, "type": "branch", "name": f"branch-{n}"} for n in range(1, 101)]
        with using_host(FakeHost(read=lambda path: ("ok", {"total_count": 101, "branch_policies":
                                                           [{"id": 0, "type": "tag", "name": "v*"}] + widening[:99]})
                                 if page_of(path) == 1 else ("unreadable", None))):
            refused = PACKAGE.github.deployment_policies("o/r", custom)
        self.assertEqual(sum(status == "fail" for status, _ in refused), 99)
        self.assertEqual(refused[-1][0], "note")
        self.assertIn("page 2 could not be read (unreadable)", refused[-1][1])
        # The tag rule was seen, so that question is answered and not raised.
        self.assertNotIn("is there at all is unanswered", refused[-1][1])

        beyond = ([{"id": n, "type": "branch", "name": f"branch-{n}"} for n in range(1, 501)]
                  + [{"id": 501, "type": "tag", "name": "v*"}])
        with using_host(FakeHost(read=lambda path: ("ok", {"total_count": 501, "branch_policies":
                                                           beyond[(page_of(path) - 1) * 100:page_of(path) * 100]}))):
            truncated = PACKAGE.github.deployment_policies("o/r", custom)
        self.assertEqual(sum(status == "fail" for status, _ in truncated), 500)
        self.assertFalse(any("without the tag rule" in message for _, message in truncated))
        self.assertIn("whether the tag rule v* is there at all is unanswered", truncated[-1][1])
        self.assertIn(f"{listing}/500", truncated[-2][1])

    def test_what_was_read_is_not_implied_to_be_everything(self) -> None:
        """A repository with more policies than the reader walks: the lines
        say what was read, and say that they are not necessarily all."""
        listing = "repos/o/r/environments/release/deployment-branch-policies"
        batch = [{"id": n, "name": f"branch-{n}", "type": "branch"} for n in range(1, 101)]
        with using_host(FakeHost(read=lambda path: ("ok", {"total_count": 900, "branch_policies": batch}))):
            found = PACKAGE.github.deployment_policies("o/r", {"deployment_branch_policy": {"custom_branch_policies": True}})
        self.assertEqual(found[-1][0], "note")
        self.assertIn("500 of the 900 deployment policies of o/r were read", found[-1][1])
        self.assertTrue(all(status == "fail" for status, _ in found[:-1]))

    def test_publication_record_tells_configuration_from_publication(self) -> None:
        """`ready` says the next tag would not be refused, not that a package
        comes out of it: maelys-datalog measured a green preflight on a
        bootstrap whose packaging refuses by design. What tells the two apart
        is the record, so preflight reports it -- always a note."""
        def record(*releases):
            host = FakeHost({"repos/o/r/releases?per_page=100&page=1": ("ok", list(releases)),
                             # A page holding only drafts is not an answer: the
                             # reader asks the next one, which ends the history.
                             "repos/o/r/releases?per_page=100&page=2": ("ok", [])})
            with using_host(host):
                found = PACKAGE.github.publication_record("o/r")
            self.assertEqual([status for status, _ in found], ["note"], releases)
            return found[0][1]

        never = record()
        self.assertIn("no release of o/r has published yet", never)
        self.assertIn("rehearse is what builds", never)
        # A draft is not a publication.
        self.assertEqual(record({"tag_name": "v0.2.0", "draft": True, "assets": [{}]}), never)
        empty = record({"tag_name": "v0.1.0", "assets": []})
        self.assertIn("v0.1.0, carries no artifact", empty)
        self.assertIn("rehearse is what builds", empty)
        published = record({"tag_name": "v0.7.1", "assets": [{}] * 20},
                           {"tag_name": "v0.7.0", "assets": [{}] * 20})
        self.assertIn("the last publication of o/r is v0.7.1, with 20 artifacts", published)
        self.assertIn("builds nothing itself", published)

    def test_managed_block(self) -> None:
        block = "new\n"
        self.assertEqual(PACKAGE.texts.managed_block(None, block), f"{PACKAGE.constants.BEGIN}\nnew\n{PACKAGE.constants.END}\n")
        self.assertEqual(PACKAGE.texts.managed_block("head\n", block), f"head\n\n{PACKAGE.constants.BEGIN}\nnew\n{PACKAGE.constants.END}\n")
        existing = f"head\n{PACKAGE.constants.BEGIN}\nold\n{PACKAGE.constants.END}\ntail\n"
        self.assertEqual(PACKAGE.texts.managed_block(existing, block), f"head\n{PACKAGE.constants.BEGIN}\nnew\n{PACKAGE.constants.END}\ntail\n")

    def test_catalog_consistency(self) -> None:
        built_in = {"help", "version", "describe", "completion", "complete.candidates"}
        identifiers = [command["id"] for command in MODULE.APP.catalog]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        for command in MODULE.APP.catalog:
            if command["id"] not in built_in:
                self.assertIn(command["id"], PACKAGE.cli.texts.TEXT)          # every socle command renders text
            self.assertTrue(command["usage"].startswith(" ".join(command["pattern"])))
            if isinstance(command["effect"], dict):
                self.assertTrue(any(item["long"] == "--apply" for item in command["options"]))
            self.assertIn("outputSchema", command)
        self.assertEqual(maelys_cli.FRAMEWORK.split()[0], "maelys_cli")

    def test_socle_version_is_a_bare_version(self) -> None:
        raw = (ROOT / "VERSION").read_bytes()
        self.assertRegex(raw.decode(), r"^[0-9]+\.[0-9]+\.[0-9]+\n$")            # one line, a real newline
        self.assertNotIn(b"\\", raw)                                                # not a literal backslash-n

    def test_socle_changelog_has_the_dated_entry(self) -> None:
        """The socle holds itself to the product rule it enforces.

        The newest entry may be one ahead of VERSION: `cut` reads the entry
        of the version being released before it writes VERSION, so between
        the two the changelog leads by exactly one release. It never lags,
        and it never repeats a version.
        """
        version = (ROOT / "VERSION").read_text().strip()
        changelog = (ROOT / "CHANGELOG.md").read_text()
        self.assertRegex(changelog, rf"(?m)^## {re.escape(version)} — [0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$")
        entries = re.findall(r"^## ([0-9]+\.[0-9]+\.[0-9]+) ", changelog, re.MULTILINE)
        self.assertIn(entries.index(version), (0, 1), f"{version} is not the newest entry nor the one after it")
        self.assertEqual(len(entries), len(set(entries)), "duplicate entries")
        self.assertEqual(entries, sorted(entries, key=PACKAGE.declarations.version_tuple, reverse=True), "entries out of order")

    def test_every_changelog_entry_says_its_impact_on_a_product(self) -> None:
        """One line that answers "must we open a pull request?" in ten seconds.

        Twenty-four versions in three days, and one product opened seven
        adoption pull requests -- each a CI run and a merge -- for a
        mechanism it had used twice, because nothing said which ones reached
        it. Half of them rewrote prose and nothing else. Held from 0.49.0
        on: the entries before it were written without the rule.
        """
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        entries = re.findall(r"^## ([0-9]+\.[0-9]+\.[0-9]+) [^\n]*\n(.*?)(?=^## |\Z)",
                             changelog, re.MULTILINE | re.DOTALL)
        held = [(version, body) for version, body in entries
                if PACKAGE.declarations.version_tuple(version) >= (0, 49, 0)]
        self.assertTrue(held, "no entry is under the rule yet")
        for version, body in held:
            self.assertIn("- **Impact.**", body, f"{version} does not say its impact on a product")

    def test_an_announcement_does_not_outlive_the_version_that_honours_it(self) -> None:
        """The half of "announce a contract change early" that a test can hold.

        A rule that turns into a violation without notice is the cadence
        complaint at its sharpest: a product adopts on Tuesday, conformant,
        and is in violation on Wednesday for something nobody told it was
        coming. `COMING` says it a version early -- and this refuses to let
        the announcement outlive the version that was supposed to honour it,
        so an entry still here when that version ships fails the suite until
        the rule is written or the date is moved, in the open.
        """
        here = PACKAGE.declarations.version_tuple((ROOT / "VERSION").read_text(encoding="utf-8").strip())
        for version, reaches, says in PACKAGE.reading.COMING:
            self.assertRegex(version, r"^[0-9]+\.[0-9]+\.[0-9]+$")
            self.assertGreater(PACKAGE.declarations.version_tuple(version), here,
                               f"{version} is announced and has shipped: write the rule or move the date")
            self.assertIn(reaches, ("socle", "channels", "all"))
            self.assertTrue(says.strip(), version)
            # It says what the product must do, not what the socle will feel
            # like doing: the line is read by someone deciding whether to act.
            self.assertGreater(len(says), 80, version)

    def test_linux_baseline_is_ubuntu_26(self) -> None:
        self.assertEqual(PACKAGE.constants.DEFAULT_IMAGE, "ubuntu:26.04")
        for relative in (".github/workflows/check.yml", ".github/workflows/check-product.yml",
                         ".github/workflows/release.yml"):
            workflow = (ROOT / relative).read_text()
            self.assertIn("ubuntu-26.04", workflow)
            self.assertNotIn("ubuntu-24.04", workflow)
        actionlint = (ROOT / ".github" / "actionlint.yaml").read_text()
        self.assertIn("ubuntu-26.04-arm", actionlint)

    def test_release_workflow_text(self) -> None:
        decl = PACKAGE.declarations.Declarations(pathlib.Path("/p"), "maelys-x")
        decl.dependencies = ["maelys-json"]
        decl.formulas = ["maelys-x"]
        decl.render_command = "sh scripts/render-homebrew-formula.sh TAG OUTPUT"
        text = PACKAGE.workflows.release_workflow(decl, "a" * 40, "v9.9.9", "9.9.9")
        self.assertIn("render_command: sh scripts/render-homebrew-formula.sh TAG OUTPUT maelys-x", text)
        self.assertIn(textwrap.dedent("""\
            dependency_checkout: |
                    sh scripts/checkout-dependency.sh maelys-json
            """).strip(), text)
        self.assertIn("tag: ${{ inputs.tag || github.ref_name }}", text)
        self.assertNotIn("if: github.event_name == 'push'", text)
        self.assertIn("if: needs.release.result == 'success'", text)

    def test_the_bytes_cross_the_run_without_a_writing_job(self) -> None:
        """This reverses 0.15.1, which moved the transport onto a draft
        release to stop depending on the Actions artifact quota. That trade
        bought storage with a token: the job running the product's own
        package_command needed contents: write, which is repository-wide.
        The artifacts are back, kept one day."""
        text = (ROOT / ".github" / "workflows" / "release.yml").read_text()
        self.assertIn("ref: ${{ inputs.tag || github.ref }}", text)
        self.assertIn("actions/upload-artifact@", text)
        self.assertIn("actions/download-artifact@", text)
        self.assertIn("retention-days: 1", text)
        # the draft still exists, but only inside the one job that may write
        self.assertNotIn("Prepare draft GitHub release", text)
        self.assertIn('gh release edit "$TAG" --repo "${GITHUB_REPOSITORY}" --draft', text)
        self.assertIn("releases/assets/$asset_id", text)
        self.assertIn('--draft=false', text)
        self.assertNotIn('gh release download "$TAG"', text)


if __name__ == "__main__":
    unittest.main()


class OnePullTest(unittest.TestCase):
    """The pull request of a release branch, with the closed ones set aside.

    0.59.0: the first release pull request was closed after its checks
    refused, the branch deleted and cut again; `cut --tag` then counted the
    closed one beside the merged one and refused to sign, with a hint asking
    to close what was already closed.
    """

    def listing(self, pulls):
        def runner(command, cwd=None, env=None):
            self.assertEqual(command[:3], ["gh", "pr", "list"])
            return subprocess.CompletedProcess(command, 0, json.dumps(pulls), "")
        return FakeHost(run=runner)

    def test_a_closed_unmerged_pull_request_is_not_this_release(self) -> None:
        closed = {"number": 124, "url": "u/124", "state": "CLOSED", "mergeCommit": None, "headRefOid": "a" * 40}
        merged = {"number": 126, "url": "u/126", "state": "MERGED", "mergeCommit": {"oid": "b" * 40},
                  "headRefOid": "c" * 40}
        with using_host(self.listing([merged, closed])):
            self.assertEqual(PACKAGE.cut.one_pull(pathlib.Path("."), "o/r", "release/v0.59.0")["number"], 126)
        with using_host(self.listing([closed])):
            self.assertIsNone(PACKAGE.cut.one_pull(pathlib.Path("."), "o/r", "release/v0.59.0"))

    def test_two_live_pull_requests_are_still_refused(self) -> None:
        live = [{"number": n, "url": f"u/{n}", "state": "OPEN", "mergeCommit": None, "headRefOid": "a" * 40}
                for n in (1, 2)]
        with using_host(self.listing(live)), self.assertRaises(maelys_cli.Failure) as refusal:
            PACKAGE.cut.one_pull(pathlib.Path("."), "o/r", "release/v0.59.0")
        self.assertIn("2 pull requests", refusal.exception.message)


class RepositoryReaderTest(unittest.TestCase):
    """One reader of `repos/{repository}`, and the three ways it did not answer.

    Seven sites read the endpoint and parsed it each for itself; the reader
    keeps what each of them did -- a refusal is not a public repository, an
    absent default branch is `main` -- and does it once.
    """

    def test_an_answer_carries_its_facts(self) -> None:
        # No origin/HEAD at the checkout: cut's reader falls back to GitHub.
        no_head = lambda command, cwd=None, env=None: subprocess.CompletedProcess(command, 1, "", "")
        answered = FakeHost({"repos/o/r": ("ok", {"visibility": "public", "private": False,
                                                    "default_branch": "trunk"})}, run=no_head)
        with using_host(answered):
            found = PACKAGE.github.read_repository("o/r")
            self.assertTrue(found.read)
            self.assertEqual((found.visibility, found.private, found.default_branch), ("public", False, "trunk"))
            self.assertTrue(PACKAGE.github.destination_is_public("o/r"))
            self.assertEqual(PACKAGE.github.default_branch(pathlib.Path("."), "o/r"), "trunk")
        # Three readers, three GETs: each site still reads once, where it did.
        self.assertEqual(answered.reads, ["repos/o/r"] * 3)

    def test_what_github_did_not_say_is_not_an_answer(self) -> None:
        for state in ("absent", "unreadable", "no-gh"):
            with using_host(FakeHost({"repos/o/r": (state, None)})):
                found = PACKAGE.github.read_repository("o/r")
                self.assertFalse(found.read, state)
                self.assertEqual((found.visibility, found.private, found.default_branch), ("", False, "main"))
                # The migration asks whether a stranger can read the prose's
                # destination; a refusal is neither yes nor no.
                self.assertIsNone(PACKAGE.github.destination_is_public("o/r"))

    def test_a_repository_that_names_no_visibility_answers_nobody(self) -> None:
        # The `public` selector says nothing rather than something on an
        # answer without the field; the migration's reader says False, as
        # both always did.
        with using_host(FakeHost({"repos/o/r": ("ok", {"default_branch": "main"})})):
            self.assertFalse(PACKAGE.github.destination_is_public("o/r"))
            self.assertEqual(PACKAGE.github.read_repository("o/r").visibility, "")


class DeclaredWordsTest(unittest.TestCase):
    """[ci] own and [docs] named are read once, by the one tolerant scan.

    Three parsers of maelys-release.conf read the two words: parse_release,
    which validates them; own_ci, a copy of the scan for one word; and
    declared_word, the same scan for any. The entry point kept the copy and
    re-read the file for [docs] named at every render and every preflight.
    """

    def work(self, text: str) -> pathlib.Path:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-words."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / ".github" / "workflows").mkdir(parents=True)
        (work / "maelys-release.conf").write_text(text)
        return work

    def test_the_declaration_carries_both_words(self) -> None:
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.work("[ci]\nown\n[docs]\nnamed example/docs-fixture\n"), "p", "custom")
        self.assertTrue(decl.own_ci)
        self.assertTrue(decl.docs_named)
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.work("[docs]\nunnamed\n"), "p", "custom")
        self.assertFalse(decl.own_ci)
        self.assertFalse(decl.docs_named)

    def test_the_words_hold_when_a_later_section_is_refused(self) -> None:
        # What the scan is for: the ci.yml rule and the managed block need
        # the words even when parse_release refuses the rest of the file.
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, self.work("[ci]\nown\n[docs]\nnamed example/docs-fixture\n[cut]\nnonsense\n"), "p", "custom")
        self.assertTrue(decl.own_ci)
        self.assertTrue(decl.docs_named)
        self.assertTrue([c for c in decl.checks if c["status"] == "missing" and "[cut]" in c["message"]])

    def test_the_copy_of_the_scan_is_gone(self) -> None:
        self.assertFalse(hasattr(MODULE, "own_ci"))


class NamingNoPrivateRepositoryTest(unittest.TestCase):
    """The rule of 0.58.0 held for the managed blocks and leaked twice beside them.

    The seeded LICENSING.md named the documentation repository in every new
    product, public or not (maelys-json found it adopting); and `migrate`
    rewrote every path it moved into `maelys-docs/<product>/...` in every
    Markdown file, the AGENTS.md of public maelys-cli included, beside the
    managed block that had just stopped naming it.
    """

    def test_the_seeded_texts_name_no_documentation_repository(self) -> None:
        for path in sorted((PACKAGE.socle_origin.share_dir(MODULE.CONTEXT) / "templates").glob("*.md")):
            self.assertNotIn("maelys-docs", path.read_text(encoding="utf-8"), path.name)

    def clone(self) -> pathlib.Path:
        clone = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-naming."))
        self.addCleanup(shutil.rmtree, clone, True)
        (clone / "docs").mkdir()
        (clone / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
        (clone / "AGENTS.md").write_text("Read [the guide](docs/guide.md); it is docs/guide.md.\n", encoding="utf-8")
        (clone / "README.md").write_text("See docs/guide.md.\n", encoding="utf-8")
        return clone

    DATA = {"repository": "maelys-dev/maelys-docs", "moving": [{"path": "docs/guide.md"}]}

    def test_a_named_destination_is_written_as_before(self) -> None:
        clone = self.clone()
        self.assertEqual(PACKAGE.migration.rewrite_markdown(clone, "p", self.DATA, True), ["AGENTS.md"])
        self.assertEqual((clone / "AGENTS.md").read_text(encoding="utf-8"),
                         "Read the guide; it is maelys-docs/p/guide.md.\n")
        # Markdown is what the socle rewrites: named, none of it is reported
        # -- but the README, which never names the destination, keeps the
        # path its prose names and reports it.
        remaining, _ = PACKAGE.migration.surviving_references(clone, self.DATA, True)
        self.assertEqual(remaining, [{"path": "README.md", "line": 1, "names": "docs/guide.md"}])

    def test_an_unnamed_destination_keeps_the_path_and_reports_it(self) -> None:
        clone = self.clone()
        self.assertEqual(PACKAGE.migration.rewrite_markdown(clone, "p", self.DATA, False), ["AGENTS.md"])
        text = (clone / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(text, "Read the guide; it is docs/guide.md.\n")
        self.assertNotIn("maelys-docs", text)
        remaining, _ = PACKAGE.migration.surviving_references(clone, self.DATA, False)
        self.assertEqual([(entry["path"], entry["line"]) for entry in remaining],
                         [("AGENTS.md", 1), ("README.md", 1)])



class ImpactWritesTest(unittest.TestCase):
    """`[writes: …]` after the selectors: what a version changes in the commands that write."""

    def test_the_marker_is_read_and_nothing_means_an_empty_list(self) -> None:
        line = "[asks: nothing] [writes: protect, tap] The plan says more."
        marker = PACKAGE.impacts.IMPACT_ASKS.match(line)
        self.assertEqual(marker.group(3), "protect, tap")
        self.assertEqual(line[marker.end():], "The plan says more.")
        self.assertEqual(PACKAGE.impacts.IMPACT_ASKS.match("[asks: old-legs] [writes: nothing] Text.").group(3), "nothing")
        # Superseded-by keeps its place, before writes.
        both = PACKAGE.impacts.IMPACT_ASKS.match("[asks: channels] [superseded-by: 0.57.0] [writes: tap] Text.")
        self.assertEqual((both.group(2), both.group(3)), ("0.57.0", "tap"))
        self.assertIsNone(PACKAGE.impacts.IMPACT_ASKS.match("[asks: nothing] Text.").group(3))

    def test_adopt_prints_the_marker_beside_the_line(self) -> None:
        data = {"mode": "plan", "files": [], "impactFrom": "v0.59.2", "checks": [], "changed": False,
                "socle": {"tag": "v0.60.0"}, "mechanism": "custom", "project": "/p",
                "impact": [{"version": "0.60.0", "says": "Text.", "asks": ["old-legs"], "asksThis": False,
                            "supersededBy": None, "writes": ["protect"]},
                           {"version": "0.60.1", "says": "More.", "asks": ["nothing"], "asksThis": False,
                            "supersededBy": None, "writes": []}]}
        text = PACKAGE.adoption.text_adopt(data)
        self.assertIn("0.60.0   -    Text. [writes: protect]", text)
        self.assertIn("0.60.1   -    More.\n", text)


class SeededNamingRuleTest(unittest.TestCase):
    """A seeded text naming the documentation repository is refused unless [docs] named.

    The seed of 0.59.2 named it for every product, and the file is written
    once: maelys-json found the line adopting. A written rule holds only
    when a machine verifies it (maelys-system).
    """

    def named(self, decl) -> list:
        return [c["message"] for c in decl.checks if "names the documentation repository" in c["message"]]

    def test_the_name_in_a_seeded_text_is_a_violation_without_the_word(self) -> None:
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        product.write("LICENSING.md", product.read("LICENSING.md") + "\nProse moves to `maelys-docs/p/`.\n")
        # The reading end searches the tracked files: a repository, not a directory.
        product.git(product.dir, "init", "-q")
        product.git(product.dir, "add", "-A")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        found = self.named(decl)
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith("LICENSING.md names"))
        # A note in 0.60.0, a refusal from 0.61.0 -- announced, so that the
        # line the socle itself wrote does not turn a CI red the day the
        # rule arrives.
        # A note in 0.60.0, a refusal since 0.61.0, as announced.
        self.assertEqual([c["status"] for c in decl.checks if c["message"] == found[0]], ["missing"])
        self.assertFalse([entry for entry in PACKAGE.reading.COMING if entry[0] == "0.61.0"])
        product.write("maelys-release.conf", product.read("maelys-release.conf") + "\n[docs]\nnamed example/docs-fixture\n")
        self.assertEqual(self.named(PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")), [])

    def test_a_seeded_text_naming_nothing_passes(self) -> None:
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        for name in ("RELEASING.md", "LICENSING.md", "SECURITY.md"):
            self.assertNotIn("maelys-docs", product.read(name), name)
        self.assertEqual(self.named(PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")), [])


class FuzzNoteTest(unittest.TestCase):
    """What the conventions can see of fuzzing, at four ends, and never a false verdict.

    maelys-cli named the blind spot: a product with no harness and no
    command was told nothing. The reader looks at tests/fuzz/ and fuzz/,
    and at ci.yml; it says "detected by the conventions", because a
    harness elsewhere or a fuzzer run outside ci.yml is invisible to it --
    and it reads the value of fuzz_command, not its presence.
    """

    def product(self, ci: str, harness: bool = True) -> "Product":
        product = Product()
        self.addCleanup(product.close)
        if harness:
            product.write("tests/fuzz/harness.c", "int main(void) { return 0; }\n")
        product.write(".github/workflows/ci.yml", ci)
        return product

    def fuzz(self, product) -> tuple[str, list[str]]:
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        return decl.fuzz_runs, [c["status"] + ": " + c["message"] for c in decl.checks
                                if "fuzz" in c["message"].lower()]

    SOCLE = "jobs:\n  check:\n    uses: maelys-dev/maelys-release/.github/workflows/check-product.yml@" + "a" * 40 \
            + " # v1\n    with:\n      product: p\n      fuzz_command: make fuzz-smoke\n"
    OWN = "jobs:\n  fuzz:\n    runs-on: ubuntu-26.04\n    steps:\n      - run: make fuzz-smoke\n"
    EMPTY = SOCLE.replace("fuzz_command: make fuzz-smoke", "fuzz_command: ''   # no harness worth running")
    NONE = "jobs:\n  build:\n    runs-on: ubuntu-26.04\n    steps:\n      - run: make check\n"

    def test_the_socle_runs_it(self) -> None:
        runs, said = self.fuzz(self.product(self.SOCLE))
        self.assertEqual(runs, "socle")
        self.assertEqual(said, ["ok: tests/fuzz/: the socle's fuzz job runs it"])

    def test_a_job_of_the_repository_runs_it(self) -> None:
        runs, said = self.fuzz(self.product(self.OWN))
        self.assertEqual(runs, "own")
        self.assertEqual(said, ["ok: tests/fuzz/: a job of this repository runs it"])

    def test_an_empty_or_commented_command_runs_nothing(self) -> None:
        runs, said = self.fuzz(self.product(self.EMPTY))
        self.assertEqual(runs, "none")
        self.assertEqual(len(said), 1)
        self.assertTrue(said[0].startswith("note: tests/fuzz/: no job of .github/workflows/ci.yml runs it (fuzz_command is empty)"))

    def test_no_harness_and_no_job_is_said_as_not_detected(self) -> None:
        runs, said = self.fuzz(self.product(self.NONE, harness=False))
        self.assertEqual(runs, "none")
        self.assertEqual(said, ["note: no fuzzing detected by the conventions: neither tests/fuzz/ nor fuzz/ exists,"
                                " and no job of .github/workflows/ci.yml runs a fuzz target"])

    def test_a_command_without_a_known_harness_is_said_too(self) -> None:
        runs, said = self.fuzz(self.product(self.SOCLE, harness=False))
        self.assertEqual(runs, "none")
        self.assertEqual(said, ["note: no fuzzing detected by the conventions: neither tests/fuzz/ nor fuzz/ exists,"
                                " though ci.yml runs make fuzz-smoke; the harnesses the conventions know live there"])


class DocumentationNameRuleTest(unittest.TestCase):
    """One predicate for one rule, read at both ends: what is on disk, what the socle writes.

    The rule was applied site by site over three versions, each after a
    product found the next site; one search over every tracked file, done
    once, found two more (maelys-egress, maelys-cli). Now `check` does that
    search, and `plan` and `migrate` refuse to write what it would find.
    """

    def repository(self) -> "Product":
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        product.git(product.dir, "init", "-q")
        product.git(product.dir, "add", "-A")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        return product

    def notes(self, product) -> list[str]:
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        return [c["status"] + ": " + c["message"] for c in decl.checks if "names the documentation repository" in c["message"]]

    def test_the_predicate_reads_lines_outside_the_managed_block(self) -> None:
        text = "a\n" + PACKAGE.constants.BEGIN + "\nlives in maelys-dev/maelys-docs\n" + PACKAGE.constants.END + "\nsee maelys-docs/p/x.md\nplain\n"
        self.assertEqual(PACKAGE.texts.documentation_name_lines(text), [5])
        self.assertTrue(PACKAGE.texts.names_documentation("x maelys-docs y"))
        self.assertFalse(PACKAGE.texts.names_documentation(PACKAGE.constants.BEGIN + "\nmaelys-docs\n" + PACKAGE.constants.END + "\n"))

    def test_check_searches_every_tracked_file_and_names_the_lines(self) -> None:
        product = self.repository()
        self.assertEqual(self.notes(product), [])
        product.write("examples/README.md", "# Examples\n\nSee `maelys-docs/maelys-fixture/guide.md`.\n\nAnd maelys-docs again.\n")
        product.write("CHANGELOG.md", product.read("CHANGELOG.md") + "\n- moved to maelys-docs (history)\n")
        product.write("notes.txt", "untracked, and naming maelys-docs\n")
        product.git(product.dir, "add", "examples/README.md", "CHANGELOG.md")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "more")
        said = self.notes(product)
        self.assertEqual(len(said), 1, said)
        self.assertTrue(said[0].startswith("missing: examples/README.md names the documentation repository at lines 3, 5,"), said[0])
        product.write("maelys-release.conf", product.read("maelys-release.conf") + "\n[docs]\nnamed example/docs-fixture\n")
        self.assertEqual(self.notes(product), [])

    def test_the_name_in_a_prose_that_is_not_utf_8_is_noted_and_refuses_nothing(self) -> None:
        """The rule says it searched every tracked file, and skipped this one without a word.

        It is read with what does not decode replaced, and the name found
        there is a note: the file was never refused, and stays so.
        """
        product = self.repository()
        (product.dir / "NOTES.txt").write_bytes(b"D\xe9plac\xe9.\nVoir maelys-docs.\n")
        product.write("PLAIN.txt", "Déplacé.\nNothing named.\n")
        product.git(product.dir, "add", "NOTES.txt", "PLAIN.txt")
        data = product.json("check", str(product.dir))["data"]
        self.assertTrue(data["valid"], data["violations"])
        said = [check["status"] + ": " + check["message"] for check in data["checks"]
                if "names the documentation repository" in check["message"]]
        self.assertEqual([line.split(",")[0] for line in said],
                         ["note: NOTES.txt is not UTF-8 and was read with what does not decode replaced: it names the"
                          " documentation repository at line 2"])
        # The same line in a file that is UTF-8 is the refusal it was.
        product.write("PLAIN.txt", "Déplacé.\nVoir maelys-docs.\n")
        refused = product.json("check", str(product.dir), expect=2)["data"]["conventions"]["violations"]
        self.assertEqual([line.split(",")[0] for line in refused],
                         ["PLAIN.txt names the documentation repository at line 2"])

    def test_plan_refuses_to_write_the_name_into_an_undeclared_repository(self) -> None:
        product = self.repository()
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        with self.assertRaises(maelys_cli.Failure) as refusal:
            PACKAGE.staging.plan(decl, {"SECURITY.md": ("Report to maelys-docs/maelys-fixture/.\n", False)}, apply=False)
        self.assertIn("would write the name of the documentation repository into SECURITY.md", refusal.exception.message)
        self.assertIn("defect of the socle", refusal.exception.hint)
        self.assertFalse((product.dir / "SECURITY.md").read_text().startswith("Report to maelys-docs"))
        decl.docs_named = True
        PACKAGE.staging.plan(decl, {"SECURITY.md": ("Report to maelys-docs/maelys-fixture/.\n", False)}, apply=False)

    def test_nothing_the_socle_writes_today_trips_the_guard(self) -> None:
        # Measured on what adopt stages for an undeclared product: the
        # templates of this version carry no name.
        product = self.repository()
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        staged = PACKAGE.staging.stage(MODULE.CONTEXT, decl, "a" * 40, "v9.9.9")
        for relative, (content, _) in staged.items():
            self.assertFalse(PACKAGE.texts.names_documentation(content), relative)


class TrackedNameNotUtf8Test(unittest.TestCase):
    """A tracked name that is not UTF-8 ends `check` in words, and `adopt` writes nothing it cannot finish.

    `check` ended on a decoding error where the tracked files are listed
    for the name of the documentation repository. Reading through it is
    not a patch: the readers of a tracked name open the file by it and
    write it back, and a name that does not encode emptied the workflow
    `adopt` was rewriting. One refusal at that listing, in the bytes of
    the name spelled out; where `[docs] named` is declared the listing is
    not made, and `check` answers as it did.
    """

    NAME = b"packaging/homebrew/caf\xe9.rb.in"
    MESSAGE = ("This repository tracks a file whose name is not UTF-8: packaging/homebrew/caf\\xe9.rb.in. The socle"
               " reads tracked names as UTF-8, and says nothing of a repository until every name it tracks is one.")
    HINT = "Renaming it is this repository's own to do: rename, commit, and run the command again."

    def repository(self, conf: str = "") -> "Product":
        product = Product()
        self.addCleanup(product.close)
        if conf:
            product.write("maelys-release.conf", product.read("maelys-release.conf") + conf)
        product.run("adopt", str(product.dir), "--apply")
        product.git(product.dir, "init", "-q")
        product.git(product.dir, "add", "-A")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        return product

    def name(self, product, content: bytes = b"class Caf < Formula\nend\n", name: bytes = NAME) -> bool:
        held = track_raw_name(product.dir, name, content)
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "a name from another age")
        return held

    def state(self, product) -> dict:
        """Every file of the working tree by its bytes, and what git says changed."""
        held = {}
        for directory, _, names in os.walk(os.fsencode(product.dir)):
            if b"/.git" not in directory:
                for name in names:
                    with open(os.path.join(directory, name), "rb") as file:
                        held[os.path.join(directory, name)] = file.read()
        held[b"status"] = subprocess.run(["git", "-C", str(product.dir), "status", "--porcelain"], check=True,
                                         capture_output=True).stdout
        return held

    def test_several_names_are_counted_and_the_first_five_named(self) -> None:
        refusal = PACKAGE.project.unread_names([b"notes/caf\xe9.txt", *(b"notes/\xff%d.txt" % number for number in range(6))])
        self.assertIn("tracks 7 files whose name is not UTF-8: notes/caf\\xe9.txt, notes/\\xff0.txt, notes/\\xff1.txt,"
                      " notes/\\xff2.txt, notes/\\xff3.txt, and 2 more. The socle", refusal.message)
        self.assertTrue(refusal.hint.startswith("Renaming them is"))
        # Nothing of it is a lone surrogate: the envelope that carries it can be written again.
        json.dumps([refusal.message, refusal.hint], ensure_ascii=False).encode("utf-8")

    def test_the_commands_that_ended_on_the_listing_refuse_in_text_and_in_json(self) -> None:
        product = self.repository()
        self.name(product)
        # To an output that refuses what it cannot encode, as a terminal does.
        product.env["PYTHONIOENCODING"] = "utf-8:strict"
        for command in ("check", "declarations", "preflight", "adopt", "dependencies"):
            with self.subTest(command=command):
                body = product.json(command, str(product.dir), expect=1)
                self.assertEqual(body["error"], {"code": "PRECONDITION_FAILED", "message": self.MESSAGE,
                                                 "hint": self.HINT})
                # What a reader of the envelope holds can be written again.
                json.dumps(body, ensure_ascii=False).encode("utf-8")
                said = product.run(command, str(product.dir), expect=1)
                self.assertEqual((said.stdout, said.stderr),
                                 ("", f"maelys-release: [PRECONDITION_FAILED] {self.MESSAGE}\nHint: {self.HINT}\n"))

    def test_adopt_apply_writes_nothing(self) -> None:
        product = self.repository()
        workflow = product.dir / ".github" / "workflows" / "release.yml"
        workflow.write_text(workflow.read_text(encoding="utf-8") + "# drifted\n", encoding="utf-8")
        # There is something to write: the plan says so while every name is UTF-8.
        planned = {entry["path"]: entry["action"] for entry in product.json("adopt", str(product.dir))["data"]["files"]}
        self.assertEqual(planned[".github/workflows/release.yml"], "update")
        self.name(product)
        before = self.state(product)
        for output in ("text", "json"):
            refused = product.run("adopt", str(product.dir), "--apply", "--format", output, expect=1)
            self.assertNotIn("Traceback", refused.stderr)
            self.assertIn("packaging/homebrew/caf\\xe9.rb.in", refused.stderr.replace("\\\\", "\\"))
            self.assertEqual(self.state(product), before)
        self.assertTrue(workflow.read_bytes().endswith(b"# drifted\n"))

    def test_where_the_documentation_repository_is_named_check_answers_as_it_did(self) -> None:
        """With `[docs] named` the rule that lists the files is not applied, and nothing ends there.

        The guard is then the one reader of the list, and it has its own
        answer: the file is counted as left unread, and `check` is green.
        Held here so that it stays: a refusal placed where every answer of
        git is read turned this green product red.
        """
        product = self.repository("\n[docs]\nnamed example/docs-fixture\n")
        self.name(product, b"plain words\n", name=b"notes/caf\xe9.txt")
        counted = "(not read, and nothing is said of them: 1 under a name that is not UTF-8)"
        self.assertIn(counted, product.run("check", str(product.dir)).stdout)
        data = product.json("check", str(product.dir))["data"]
        self.assertTrue(data["valid"], data["violations"])
        self.assertEqual(data["privacy"]["files"]["unread"], [{"path": "(1 tracked name(s))", "reason": "undecodable"}])
        self.assertIn(counted, product.run("check", str(product.dir), "--history").stdout)

    def test_migrate_and_cut_end_on_the_refusal_where_git_writes_the_name_as_it_is(self) -> None:
        """Where core.quotePath is off, every answer that lists a file carries the name's own bytes.

        `migrate` and `cut` read such answers apart from the listing `check`
        makes, and ended on a decoding error there. Each ends on the refusal
        of the tracked names, read from the answer git already gave.
        """
        product = self.repository()
        product.write("docs/x.md", "# X\n")
        product.git(product.dir, "add", "docs/x.md")
        product.git(product.dir, "config", "core.quotePath", "false")
        held = track_raw_name(product.dir, b"docs/caf\xe9.md", b"see docs/x.md\n")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "a name from another age")
        said = ("This repository tracks a file whose name is not UTF-8: docs/caf\\xe9.md. The socle reads tracked"
                " names as UTF-8, and says nothing of a repository until every name it tracks is one.")

        def refused(call) -> None:
            with self.assertRaises(maelys_cli.Failure) as failure:
                call()
            self.assertEqual((failure.exception.code, failure.exception.message, failure.exception.hint),
                             ("PRECONDITION_FAILED", said, self.HINT))

        moving = {"moving": [{"path": "docs/x.md"}]}
        if held:
            # The tree is clean: migrate reads what HEAD holds, and who names the document.
            refused(lambda: PACKAGE.migration.describe_the_clone(product.dir, "maelys-fixture", moving))
            refused(lambda: PACKAGE.migration.referencing_files(product.dir, "docs/x.md"))
            with open(os.fsencode(product.dir) + b"/docs/caf\xe9.md", "ab") as file:
                file.write(b"more\n")
        # The file is changed, or absent where the file system holds no such name.
        refused(lambda: PACKAGE.migration.describe_the_clone(product.dir, "maelys-fixture", moving))
        refused(lambda: PACKAGE.cut.worktree_paths(product.dir))
        # And an answer in which every name decodes is the answer it was:
        # the name leaves the index, and the working tree where it holds it,
        # since a file nothing tracks is listed there too.
        product.git(product.dir, "rm", "-q", "--cached", "--", os.fsdecode(b"docs/caf\xe9.md"))
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "renamed away")
        if held:
            os.remove(os.fsencode(product.dir) + b"/docs/caf\xe9.md")
        product.write("docs/y.md", "# Y\n")
        self.assertEqual(PACKAGE.cut.worktree_paths(product.dir).get("docs/y.md"), "??")

    def test_a_name_in_the_working_tree_alone_is_not_said_to_be_tracked(self) -> None:
        """A file nothing tracks, under such a name, is the working tree's: the refusal says so.

        `git status` lists it with `??`; the refusal said the repository
        tracked it, and whoever read it looked in the history for a file
        that was never there. Where the file system refuses such a name the
        state cannot be made, and the test says so.
        """
        product = self.repository()
        product.git(product.dir, "config", "core.quotePath", "false")
        try:
            with open(os.fsencode(product.dir) + b"/notes-caf\xe9.txt", "wb") as file:
                file.write(b"x\n")
        except OSError:
            self.skipTest("this file system holds no name that is not UTF-8")
        with self.assertRaises(maelys_cli.Failure) as failure:
            PACKAGE.cut.worktree_paths(product.dir)
        self.assertEqual(failure.exception.message,
                         "This working tree holds a file that nothing tracks and whose name is not UTF-8:"
                         " notes-caf\\xe9.txt. The socle reads the names of a working tree as UTF-8, and says"
                         " nothing of it until every one is.")
        self.assertNotIn("tracks a file", failure.exception.message)

    def test_render_writes_nothing_of_a_value_that_is_not_utf_8(self) -> None:
        """A value given as such bytes emptied the output and then failed to encode.

        The text was written into a file already opened. It is encoded
        first: the output keeps what it held, and the command says which
        placeholder carries the value.
        """
        with tempfile.TemporaryDirectory() as directory:
            template, output = pathlib.Path(directory, "t.in"), pathlib.Path(directory, "out.txt")
            template.write_text("name @NAME@ of @KIND@\n", encoding="utf-8")
            output.write_text("what it held\n", encoding="utf-8")
            command = [sys.executable, str(ROOT / "bin" / "maelys-release"), "render", str(template), str(output)]
            failed = subprocess.run([*command, b"NAME=caf\xe9", "KIND=x", "--format", "json"], capture_output=True)
            self.assertEqual(failed.returncode, 1, failed.stderr)
            self.assertNotIn(b"Traceback", failed.stderr)
            error = json.loads(failed.stderr.decode("utf-8"))["error"]
            self.assertEqual(error["code"], "VALIDATION_FAILED")
            self.assertIn("The value given for NAME is not UTF-8", error["message"])
            self.assertIn("nothing was written", error["message"])
            self.assertEqual(output.read_text(encoding="utf-8"), "what it held\n")
            # A value that is UTF-8 is written as it was, byte for byte.
            done = subprocess.run([*command, "NAME=café", "KIND=x"], capture_output=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(output.read_bytes(), "name café of x\n".encode("utf-8"))

    def test_no_managed_file_is_opened_before_every_one_of_them_encodes(self) -> None:
        """Where no rule lists the tracked files, the name reaches what `adopt` writes.

        With `[docs] named` nothing but the guard reads the list, and
        `adopt` does not run the guard. A formula template is named in
        release.yml: writing it opened the file, which empties it, and then
        failed to encode. The seam is the list of the templates, which a
        directory gives with one lone surrogate a byte where the file
        system holds such a name; here it is given so wherever it is run.
        """
        product = self.repository("\n[docs]\nnamed example/docs-fixture\n")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "maelys-release")
        decl.formulas = sorted([*decl.formulas, b"caf\xe9".decode("utf-8", "surrogateescape")])
        staged = PACKAGE.staging.stage(MODULE.CONTEXT, decl, "f" * 40, "v9.9.9")
        before = self.state(product)
        for apply in (True, False):
            with self.assertRaises(maelys_cli.Failure) as refused:
                PACKAGE.staging.plan(decl, staged, apply=apply)
            self.assertEqual(
                (refused.exception.code, refused.exception.message, refused.exception.hint),
                ("PRECONDITION_FAILED",
                 "The socle would write a name that is not UTF-8 into .github/workflows/release.yml, where it reads"
                 " tap-caf\\xe9: -- it writes UTF-8, and encodes every file before it opens the first: nothing was"
                 " written.",
                 "A file of this repository carries that name, and the managed files are written from it. Renaming"
                 " it is this repository's own to do: rename, commit, and run the command again."))
            json.dumps([refused.exception.message, refused.exception.hint], ensure_ascii=False).encode("utf-8")
            self.assertEqual(self.state(product), before)
        # And what encodes is written as it was: the bytes of the text.
        del staged[".github/workflows/release.yml"], staged["AGENTS.md"], staged["CLAUDE.md"]
        del staged[".claude/skills/maelys-release/SKILL.md"]
        staged["scripts/checkout-dependency.sh"] = ("#!/bin/sh\n# café\n", True)
        PACKAGE.staging.plan(decl, staged, apply=True)
        self.assertEqual((product.dir / "scripts" / "checkout-dependency.sh").read_bytes(), "#!/bin/sh\n# café\n".encode())
        # Through the executable, where the file system holds the name.
        if not self.name(product):
            return
        before = self.state(product)
        for output in ("text", "json", "text"):
            refused = product.run("adopt", str(product.dir), "--apply", "--format", output, expect=1)
            self.assertEqual(refused.stdout, "")
            self.assertNotIn("Traceback", refused.stderr)
            self.assertIn("would write a name that is not UTF-8 into .github/workflows/release.yml", refused.stderr)
            self.assertEqual(self.state(product), before)


class DocumentationNameGrammarTest(unittest.TestCase):
    """`[docs] named OWNER/NAME`, the option that lost its default, and what the reading end skips.

    A public socle that spelled a private repository's name in its own
    texts was the leak its rule forbids. The name stays in one place, a
    constant in code -- the checker's knowledge -- and nowhere in prose.
    """

    def test_named_carries_the_repository_and_the_bare_word_is_refused(self) -> None:
        PACKAGE.declarations.parse_release("[docs]\nnamed example/docs-fixture\n")
        with self.assertRaises(ValueError) as bare:
            PACKAGE.declarations.parse_release("[docs]\nnamed\n")
        self.assertIn("takes the repository it names", str(bare.exception))
        self.assertIn("bare word spelled the socle's default until 0.60.0", str(bare.exception))
        with self.assertRaises(ValueError) as wrong:
            PACKAGE.declarations.parse_release("[docs]\nnamed not-a-repository\n")
        self.assertIn("not 'not-a-repository'", str(wrong.exception))

    def test_the_tolerant_scan_reads_the_value(self) -> None:
        work = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-value."))
        self.addCleanup(shutil.rmtree, work, True)
        (work / "maelys-release.conf").write_text("[gate]\nnone\n\n[docs]\nnamed example/docs-fixture   \n")
        self.assertEqual(PACKAGE.project.declared_value(work, "docs", "named"), "example/docs-fixture")
        self.assertIsNone(PACKAGE.project.declared_value(work, "docs", "unnamed"))
        (work / "maelys-release.conf").write_text("[docs]\nnamed\n")
        self.assertEqual(PACKAGE.project.declared_value(work, "docs", "named"), "")

    def test_the_block_renders_the_declared_repository_and_no_other(self) -> None:
        product = Product()
        self.addCleanup(product.close)
        product.write("maelys-release.conf", "[dependencies]\napart\n\n[docs]\nnamed example/docs-fixture\n")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        self.assertEqual((decl.docs_named, decl.documents), (True, "example/docs-fixture"))
        agents = PACKAGE.staging.stage(MODULE.CONTEXT, decl, "a" * 40, "v9.9.9")["AGENTS.md"][0]
        self.assertIn("lives in `example/docs-fixture`, directory", agents)
        self.assertIn("../docs-fixture", agents)
        self.assertNotIn("maelys-docs", agents)
        # And the socle's own texts spell no name: every template and block
        # text, and the conventions.
        for path in sorted((PACKAGE.socle_origin.share_dir(MODULE.CONTEXT) / "agents").glob("*.md")) + sorted((PACKAGE.socle_origin.share_dir(MODULE.CONTEXT) / "templates").glob("*.md")):
            self.assertNotIn("maelys-docs", path.read_text(encoding="utf-8"), path.name)
        self.assertNotIn("maelys-docs", (ROOT / "docs" / "conventions.md").read_text(encoding="utf-8"))

    def test_migrate_requires_the_destination(self) -> None:
        product = Product()
        self.addCleanup(product.close)
        product.write("docs/guide.md", "# Guide\n")
        records = product.work / "documents.jsonl"
        records.write_text(json.dumps({"repository": "maelys-fixture", "path": "docs/guide.md",
                                       "destination": "docs-fixture/maelys-fixture/guide.md"}) + "\n")
        error = product.json("migrate", str(product.dir), "--product", "maelys-fixture", "--documents", str(records),
                             expect=1)["error"]
        self.assertEqual(error["code"], "VALIDATION_FAILED")
        self.assertIn("--documents-repository", error["message"])
        self.assertIn("maelys-platform", error["hint"])

    def test_the_reading_end_reads_prose_and_not_code_or_data(self) -> None:
        product = Product()
        self.addCleanup(product.close)
        product.run("adopt", str(product.dir), "--apply")
        product.write("tools/sync.py", "REPOSITORY = 'maelys-dev/maelys-docs'\n")
        product.write("data/sites.json", '{"docs": "maelys-docs"}\n')
        product.write("NOTES.txt", "moved to maelys-docs\n")
        product.git(product.dir, "init", "-q")
        product.git(product.dir, "add", "-A")
        product.git(product.dir, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
        decl = PACKAGE.reading.read_declarations(MODULE.CONTEXT, product.dir, "maelys-fixture", "custom")
        said = [c["message"].split(" ")[0] for c in decl.checks if "names the documentation repository" in c["message"]]
        self.assertEqual(said, ["NOTES.txt"])


class EmptyCheckoutTest(unittest.TestCase):
    """A fetch that never landed leaves nothing in the cache.

    `git init` makes the directory before the fetch can fail. A machine
    that had run the socle for a month held fifty-two checkouts, four of
    them repositories with no commit in them -- and one of those four named
    a commit GitHub no longer serves, so no later call could ever fill it.
    """

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = pathlib.Path(self.temp.name) / "cache"
        self.root = self.cache / "maelys-release"
        self.environment = {"XDG_CACHE_HOME": str(self.cache), "MAELYS_GIT_BASE": "file:///nulle-part"}

    def fetch(self, sha: str) -> pathlib.Path | None:
        saved = dict(os.environ)
        os.environ.update(self.environment)
        try:
            return PACKAGE.socle_origin.pinned_checkout("maelys-release", sha, "bin/maelys-release")
        finally:
            os.environ.clear()
            os.environ.update(saved)

    def commit(self, path: pathlib.Path, *arguments: str) -> None:
        subprocess.run(["git", "init", "-q", str(path)], check=True)
        subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture", *arguments],
                       cwd=path, check=True)

    def test_a_failed_fetch_leaves_no_checkout(self) -> None:
        self.assertIsNone(self.fetch("f" * 40))
        self.assertTrue(self.root.is_dir())               # the cache itself stays
        self.assertEqual(sorted(entry.name for entry in self.root.iterdir()), [])

    def test_a_checkout_that_carries_a_commit_is_kept(self) -> None:
        """The removal is not "the fetch failed" but "there is nothing to
        lose": a repository whose working tree is empty still has its
        history, and an interrupted fetch must not cost it."""
        path = self.root / ("a" * 40)
        path.mkdir(parents=True)
        self.commit(path, "--allow-empty")
        self.assertEqual(sorted(entry.name for entry in path.iterdir()), [".git"])
        self.assertIsNone(self.fetch("a" * 40))
        self.assertTrue((path / ".git").is_dir())

    def test_a_checkout_that_carries_a_file_is_kept(self) -> None:
        path = self.root / ("b" * 40)
        path.mkdir(parents=True)
        (path / "half-written.txt").write_text("left by hand\n", encoding="utf-8")
        self.assertIsNone(self.fetch("b" * 40))
        self.assertEqual((path / "half-written.txt").read_text(encoding="utf-8"), "left by hand\n")
