# SPDX-License-Identifier: MPL-2.0
"""The plan of `cut` says whether a workflow starts on the commits it waits on.

A product whose CI ran by hand learned it from `cut --apply`: the release's
pull request opened, thirty minutes of "no check registered yet" followed,
then a refusal, with the pull request left open. `cut --tag` would have done
the same on the merge commit. Both facts were in .github/workflows before
anything was written.

Measured at both ends, as every rule that can refuse a release: each refusal
below sits beside the same workflow one filter away, where the commit is
started on. Read on the fleet, it refused the products whose CI runs only by
hand, on a label, or behind a paths filter that VERSION never crosses, and
nothing else. A workflow it cannot follow, or a merge queue, is a note: a
refusal needs every workflow read.
"""
from __future__ import annotations

import pathlib
import shutil
import tempfile
import types
import unittest

from test_maelys_release import PACKAGE

CI = "name: ci\non:\n{on}\njobs:\n  check:\n    runs-on: ubuntu-26.04\n    steps:\n      - run: make check\n"


class TriggersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix="maelys-release-triggers."))
        self.addCleanup(shutil.rmtree, self.dir, True)
        (self.dir / ".github" / "workflows").mkdir(parents=True)

    def workflow(self, on: str, name: str = "ci.yml") -> None:
        (self.dir / ".github" / "workflows" / name).write_text(CI.format(on=on), encoding="utf-8")

    def write(self, text: str, name: str = "ci.yml") -> None:
        (self.dir / ".github" / "workflows" / name).write_text(text, encoding="utf-8")

    def verdicts(self, after_version: str = "", changed: tuple = ("VERSION",)) -> list:
        decl = types.SimpleNamespace(project=self.dir, after_version=after_version)
        return PACKAGE.cut.release_triggers(decl, "main", "release/v1.3.0", list(changed))

    def statuses(self, after_version: str = "", changed: tuple = ("VERSION",)) -> list:
        return [status for status, _ in self.verdicts(after_version, changed)]

    def test_a_workflow_run_by_hand_refuses_both_commits(self) -> None:
        self.workflow("  workflow_dispatch:\n")
        verdicts = self.verdicts()
        self.assertEqual([status for status, _ in verdicts], ["fail", "fail"])
        self.assertIn("starts on the release commit: none runs on a pull request into main or a push of"
                      " release/v1.3.0 that carries VERSION, so --apply would wait --timeout", verdicts[0][1])
        self.assertIn("add pull_request with 'branches: [main]'", verdicts[0][1])
        self.assertIn("none runs on a push to main that carries VERSION, so cut --tag would wait --timeout",
                      verdicts[1][1])

    def test_no_workflow_at_all_refuses_too(self) -> None:
        shutil.rmtree(self.dir / ".github")
        self.assertEqual(self.statuses(), ["fail", "fail"])

    def test_pull_request_and_push_to_main_start_both(self) -> None:
        self.workflow("  pull_request:\n  push:\n    branches: [main]\n")
        self.assertEqual(self.verdicts(), [
            ("ok", "ci.yml starts on the release commit (a pull request into main or a push of release/v1.3.0)"),
            ("ok", "ci.yml starts on the merge commit (a push to main)")])

    def test_the_inline_list_of_events_is_read(self) -> None:
        self.write(CI.replace("on:\n{on}\n", "on: [push, pull_request]\n"))
        self.assertEqual(self.statuses(), ["ok", "ok"])

    def test_a_push_of_every_branch_starts_the_release_commit_without_a_pull_request(self) -> None:
        self.workflow("  push:\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])

    def test_a_push_to_main_alone_leaves_the_release_commit_unchecked(self) -> None:
        self.workflow("  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])

    def test_a_pull_request_alone_leaves_the_merge_commit_unchecked(self) -> None:
        self.workflow("  pull_request:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["ok", "fail"])

    def test_a_pull_request_into_another_base_does_not_count(self) -> None:
        self.workflow("  pull_request:\n    branches:\n      - develop\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])
        self.workflow("  pull_request:\n    branches-ignore: [main]\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])

    def test_branch_patterns_and_their_negation(self) -> None:
        self.workflow("  push:\n    branches: ['release/**', main]\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])
        self.workflow("  push:\n    branches: ['release/*', '!release/v1.3.0', main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])

    def test_a_push_filtered_on_tags_alone_starts_no_branch(self) -> None:
        self.workflow("  push:\n    tags: ['v*']\n")
        self.assertEqual(self.statuses(), ["fail", "fail"])

    def test_a_label_does_not_open_a_pull_request(self) -> None:
        self.workflow("  pull_request:\n    types: [labeled]\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])
        self.workflow("  pull_request:\n    types: [opened, labeled]\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])

    def test_pull_request_target_runs_on_the_base_and_is_not_counted(self) -> None:
        self.workflow("  pull_request_target:\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])

    def test_a_paths_filter_that_the_bump_never_crosses(self) -> None:
        self.workflow("  pull_request:\n    paths: ['src/**']\n  push:\n    branches: [main]\n"
                      "    paths:\n      - 'src/**'\n")
        self.assertEqual(self.statuses(), ["fail", "fail"])
        self.workflow("  pull_request:\n    paths: ['src/**', VERSION]\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])

    def test_the_changelog_counts_only_when_the_release_commit_carries_it(self) -> None:
        # cut commits CHANGELOG.md only when the entry is still uncommitted:
        # the releases of this repository carried VERSION alone.
        self.workflow("  pull_request:\n    paths: ['**.md']\n  push:\n    branches: [main]\n"
                      "    paths: ['**.md']\n")
        self.assertEqual(self.statuses(), ["fail", "fail"])
        self.assertEqual(self.statuses(changed=("VERSION", "CHANGELOG.md")), ["ok", "ok"])

    def test_paths_ignore_starts_unless_every_file_is_ignored(self) -> None:
        self.workflow("  pull_request:\n    paths-ignore: ['*.md']\n  push:\n    branches: [main]\n"
                      "    paths-ignore: ['*.md', VERSION]\n")
        self.assertEqual(self.statuses(), ["ok", "fail"])

    def test_a_double_star_and_slash_also_matches_no_directory(self) -> None:
        self.workflow("  pull_request:\n    paths: ['**/VERSION']\n  push:\n    branches: [main]\n"
                      "    paths: ['docs/**/VERSION']\n")
        self.assertEqual(self.statuses(), ["ok", "fail"])

    def test_question_mark_and_plus_repeat_the_character_before(self) -> None:
        self.workflow("  push:\n    branches: [main, 'release/v[0-9]+.[0-9]+.[0-9]+']\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])
        self.workflow("  push:\n    branches: [main, 'releases?/**']\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])
        self.workflow("  push:\n    branches: [main, 'release/v[0-9]']\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])

    def test_comments_after_a_filter_and_inside_a_list(self) -> None:
        self.workflow("  pull_request:  # pull requests\n    branches: [main]  # only main\n  push:\n"
                      "    branches:\n      # the default branch\n      - main # default\n")
        self.assertEqual(self.statuses(), ["ok", "ok"])

    def test_a_list_at_its_key_indentation(self) -> None:
        self.workflow("  push:\n    tags:\n    - 'v*'\n")
        self.assertEqual(self.statuses(), ["fail", "fail"])
        self.workflow("  pull_request:\n    branches:\n    - develop\n  push:\n    branches: [main]\n")
        self.assertEqual(self.statuses(), ["fail", "ok"])

    def test_the_key_on_quoted_or_commented_and_events_as_a_block_list(self) -> None:
        for on in ("on:  # yamllint disable-line rule:truthy\n  pull_request:\n  push:\n    branches: [main]\n",
                   '"on":\n  pull_request:\n  push:\n    branches: [main]\n',
                   "on:\n  - push\n  - pull_request\n",
                   "on: pull_request # pull requests\n"):
            self.write(CI.replace("on:\n{on}\n", on))
            self.assertEqual(self.statuses()[0], "ok", on)

    def test_an_input_named_push_is_not_the_push_event(self) -> None:
        self.workflow("  workflow_dispatch:\n    inputs:\n      push:\n        type: boolean\n")
        self.assertEqual(self.statuses(), ["fail", "fail"])

    def test_a_workflow_this_reader_cannot_follow_is_a_note_and_never_a_refusal(self) -> None:
        self.write(CI.replace("on:\n{on}\n", "on: {pull_request: {}, push: {branches: [main]}}\n"))
        verdicts = self.verdicts()
        self.assertEqual([status for status, _ in verdicts], ["note", "note"])
        self.assertIn("ci.yml, because its `on` is written in a form this reader does not follow", verdicts[0][1])
        self.workflow("  pull_request:\n  push: {branches: [main]}\n")
        self.assertEqual(self.statuses(), ["ok", "note"])

    def test_a_merge_queue_is_a_note_for_the_merge_commit(self) -> None:
        self.workflow("  pull_request:\n  merge_group:\n")
        verdicts = self.verdicts()
        self.assertEqual([status for status, _ in verdicts], ["ok", "note"])
        self.assertIn("merge_group", verdicts[1][1])

    def test_after_version_may_cross_the_filter(self) -> None:
        self.workflow("  pull_request:\n    paths: ['include/**']\n  push:\n    branches: [main]\n"
                      "    paths: ['include/**']\n")
        verdicts = self.verdicts(after_version="make version-header")
        self.assertEqual([status for status, _ in verdicts], ["note", "note"])
        self.assertIn("no workflow surely starts on the release commit (a pull request into main or a push of"
                      " release/v1.3.0), and some may: ci.yml, because [cut] after-version may rewrite a file its"
                      " paths filter takes, and VERSION alone crosses none", verdicts[0][1])

    def test_several_workflows_are_named_once(self) -> None:
        self.workflow("  pull_request:\n  push:\n    branches: [main]\n", "ci.yml")
        self.workflow("  push:\n", "lint.yml")
        self.assertEqual(self.verdicts()[0],
                         ("ok", "ci.yml, lint.yml start on the release commit (a pull request into main or a push"
                                " of release/v1.3.0)"))


if __name__ == "__main__":
    unittest.main()
