# SPDX-License-Identifier: MPL-2.0
"""What a product's workflow files say: the socle they pin, the runners they ask for, their jobs and
their events, and the dependencies they carry.

Read from the files alone, offline, line by line: the socle carries no YAML parser, and the shared CI
asks these questions on a runner with no access to the API. Every command reads a product through
these, so they sit below the commands that report on it.
"""
from __future__ import annotations

import json
import pathlib
import re

from .constants import SOCLE_REPOSITORY
from .workflows import (
    block_list, direct_keys, file_runners, job_names, job_needs, names_alone, sub_block, top_block, unquoted,
    workflow_events, workflow_jobs, yaml_scalar,
)


def pinned_socle(project: pathlib.Path) -> dict | None:
    """The socle sha and tag the product pins, from release.yml or from ci.yml.

    A product the socle releases names it in release.yml. A product that
    keeps its own release names it in the ci.yml line that calls
    check-product.yml, and nowhere else: reading release.yml alone left that
    product with no pin at all, so the tag of a socle fetched by commit
    stayed "untagged" and the regenerated ci.yml drifted against its own
    committed line.
    """
    workflows = project / ".github" / "workflows"
    for name, workflow in (("release.yml", "release"), ("ci.yml", "check-product")):
        path = workflows / name
        if not path.is_file():
            continue
        match = re.search(rf"{re.escape(SOCLE_REPOSITORY)}/\.github/workflows/{workflow}\.yml@([0-9a-f]{{40}}) # (\S+)",
                          path.read_text(encoding="utf-8"))
        if match:
            # The file is part of the answer: a fleet observer comparing pins
            # needs to know which of the two a product names it in, and
            # reading that back out of the repository is the regular
            # expression this field exists to retire.
            return {"sha": match.group(1), "tag": match.group(2),
                    "file": f".github/workflows/{name}"}
    return None


def read_runners(project: pathlib.Path) -> dict:
    """Which runners this repository's workflows select, and what could not be read.

    A public repository may only use runners GitHub hosts, and the fleet
    checks that before opening one. Searching the text of `runs-on` for a
    label misses every workflow that selects through a matrix, and reads a
    repository it could not decide about as clean. So the socle resolves a
    matrix reference within the same file, and everything it still cannot
    name goes to `unresolved`: an observer blocks on that rather than
    passing.
    """
    labels: set[str] = set()
    unresolved: list[str] = []
    delegated = False
    workflows = project / ".github" / "workflows"
    for path in sorted(workflows.glob("*.y*ml")) if workflows.is_dir() else []:
        text = path.read_text(encoding="utf-8")
        found, could_not = file_runners(path.name, text)
        labels.update(found)
        unresolved.extend(could_not)
        if re.search(rf"^\s*uses:\s*{re.escape(SOCLE_REPOSITORY)}/", text, re.M):
            delegated = True
    # maelys-oci names no runner at all: every job of its tree calls a
    # reusable workflow. An empty label list therefore means "this repository
    # chooses none", not "this repository is safe": the runners it uses are
    # those of the socle it pins.
    return {"labels": sorted(labels), "unresolved": unresolved, "delegated": delegated}


# ---- what runs, and when ------------------------------------------------------
#
# A repository's strategy is spread over its workflow files: what runs on a
# pull request, what runs on a push, what a signed tag releases, what only a
# hand starts. Reading it meant opening every file of every repository, and
# the fleet had no way to ask. These readers answer the question from the
# files alone, offline, because the shared CI calls `declarations` on a
# runner with no access to the API.
#
# Line-based, like the runner reader above: the socle carries no YAML parser
# and vendors none. What it cannot read it leaves out rather than guessing.

# The events the socle names; anything else a workflow declares is reported
# verbatim, because an event nobody named must not read as absence.


CARRY_CALL = re.compile(
    rf"^\s*uses:\s*{re.escape(SOCLE_REPOSITORY)}/\.github/workflows/carry-dependencies\.yml@", re.M)
PIN_NAME = re.compile(r"[a-z0-9-]+")


def with_value(job: str, key: str) -> "str | None":
    """One `key:` of a job's `with:`, unquoted; None when it is not one line the socle reads."""
    match = re.search(rf"^\s*{re.escape(key)}:(.*)$", sub_block(job, "with"), re.M)
    if not match:
        return None
    value = yaml_scalar(match.group(1))
    if value in ("", "|", ">", "|-", ">-"):
        return None
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def read_carried(project: pathlib.Path) -> dict:
    """The pins a product carries to runners that may not read them, and where they are read.

    carry-dependencies.yml is called by hand: what travels is the product's
    decision. The fleet asks this, rather than running a regular expression of
    its own over the product's workflows, to know which runner must read a
    private pin directly -- the carry's -- and which receives it instead: a
    runner that holds no credential for a carried pin is configured as
    intended, not drifting. What the socle cannot read goes to `unresolved`,
    and an observer concludes nothing from it.
    """
    calls: list = []
    unresolved: list = []
    workflows = project / ".github" / "workflows"
    for path in sorted(workflows.glob("*.y*ml")) if workflows.is_dir() else []:
        jobs = top_block(path.read_text(encoding="utf-8"), "jobs")
        # sub_block finds a job by its name alone on a line.
        lines = names_alone(jobs.split("\n"), True)
        jobs = "\n".join(lines)
        for job in filter(None, job_names(lines, True)):
            block = sub_block(jobs, job)
            if not CARRY_CALL.search(block):
                continue
            names = (with_value(block, "dependencies") or "").split()
            try:
                runner = json.loads(with_value(block, "runner") or "")
            except ValueError:
                runner = None
            if isinstance(runner, str):
                runner = [runner]
            if (not names or not all(PIN_NAME.fullmatch(name) for name in names)
                    or not isinstance(runner, list) or not runner
                    or not all(isinstance(label, str) and label for label in runner)):
                unresolved.append(f"{path.name}: job {job}")
                continue
            calls.append({"file": path.name, "job": job, "dependencies": names, "runner": runner})
    return {"dependencies": sorted({name for call in calls for name in call["dependencies"]}),
            "calls": calls, "unresolved": unresolved}


# ---- how the jobs of a workflow follow one another -----------------------------
#
# A fleet observer draws each workflow's jobs and what each waits on, and
# never reads a release-mechanism file itself: it asks `declarations`. So
# the graph is read here, from a job's own keys only, and every value the
# socle cannot read as a job of the same file goes to `graphUnresolved`
# instead of to `needs`. An unread `needs` drawn as none is a job shown
# starting first that in fact waits.

LOCAL_CALL = re.compile(r"\./\.github/workflows/([A-Za-z0-9._-]+\.ya?ml)")
SOCLE_CALL = re.compile(rf"{re.escape(SOCLE_REPOSITORY)}/\.github/workflows/([A-Za-z0-9._-]+\.ya?ml)@(\S+)")
# `socle` below is (root of the running socle, its commit or None when nobody
# can say). The commit may be given as a function of no argument, asked once
# and only when a call names the socle: declarations of a product that calls
# no socle have no reason to ask git anything.


def graph_nodes(text: str, prefix: str, follow) -> tuple[list, list]:
    """(one node per job in file order, what could not be read, in the same order).

    `prefix` starts every unresolved entry, so that one inside a called
    workflow says which call it was read through. `follow(node)` resolves
    the call of a node that has one, and returns what it could not read.
    """
    jobs = workflow_jobs(text)
    nodes: list = []
    unresolved: list = []
    for job, body in jobs.items():
        keys = direct_keys(body)
        # A name holding an expression is GitHub's to evaluate: none is
        # guessed, and a reader falls back on the id as GitHub itself does
        # for a job with no name.
        name = unquoted(keys["name"][1]) if "name" in keys else None
        if name is not None and "${{" in name:
            name = None
        needs: list = []
        for value, named in job_needs(body) or []:
            if named is None:
                what = "an expression GitHub evaluates" if "${{" in value else "a value the socle does not read"
                unresolved.append(f"{prefix}job {job}: {what} in needs: {value}")
            elif named in jobs:
                needs.append(named)
            else:
                unresolved.append(f"{prefix}job {job}: needs {named}, which is not a job of this file")
        uses = unquoted(keys["uses"][1]) if "uses" in keys else None
        if "uses" in keys and uses is None:
            unresolved.append(f"{prefix}job {job}: uses {keys['uses'][1] or 'a block'}, which the socle does not read")
        node = {"job": job, "name": name, "needs": needs, "conditional": "if" in keys, "uses": uses, "called": None}
        if uses is not None:
            unresolved.extend(follow(node))
        nodes.append(node)
    return nodes, unresolved


def called_file(uses: str, project: pathlib.Path, socle: "tuple[pathlib.Path, object] | None",
                commit: list) -> "tuple[str, pathlib.Path] | str":
    """(from, path) of the workflow a job calls, or why it is not read.

    A call of the product's own tree is read from it. A call of the socle is
    read from the running socle's tree only when the commit it names is the
    running socle's: any other commit may hold another file, and drawing it
    would draw this socle's jobs under another's name. `commit` caches the
    running socle's commit once asked.
    """
    local = LOCAL_CALL.fullmatch(uses)
    if local:
        path = project / ".github" / "workflows" / local.group(1)
        return ("project", path) if path.is_file() else f"calls {uses}, which is not in this tree"
    called = SOCLE_CALL.fullmatch(uses)
    if called:
        ref = called.group(2)
        if socle is not None and not commit:
            commit.append(socle[1]() if callable(socle[1]) else socle[1])
        if socle is None or commit[0] is None:
            return f"calls the socle at {ref[:12]}, and is read here by a socle whose commit is unknown"
        if ref != commit[0]:
            return f"calls the socle at {ref[:12]}, and is read here by another socle"
        path = socle[0] / ".github" / "workflows" / called.group(1)
        if not path.is_file():
            return f"calls {called.group(1)}, which the socle at {ref[:12]} does not hold"
        return "socle", path
    if "@" in uses:
        return f"calls {uses}, a workflow of another repository, not read here"
    return f"uses {uses}, which the socle does not read"


def workflow_graph(name: str, text: str, project: pathlib.Path, socle: "tuple[pathlib.Path, object] | None",
                   commit: list) -> tuple[list, list]:
    """(graph, graphUnresolved) of one workflow file, its calls followed one level."""

    def follow(node: dict) -> list:
        prefix = f"{name}: job {node['job']}: "
        found = called_file(node["uses"], project, socle, commit)
        if isinstance(found, str):
            return [prefix + found]
        origin, path = found

        # One level: a call inside the called workflow keeps its `uses`, and
        # says it was not followed rather than reading as a job that runs
        # nothing.
        def unfollowed(inner: dict) -> list:
            return [f"{prefix}in {origin} {path.name}, job {inner['job']}: calls {inner['uses']},"
                    " not followed: a call is read one level deep"]

        inner, unresolved = graph_nodes(path.read_text(encoding="utf-8"), f"{prefix}in {origin} {path.name}, ",
                                        unfollowed)
        node["called"] = {"file": path.name, "from": origin, "graph": inner}
        return unresolved

    return graph_nodes(text, f"{name}: ", follow)


def read_workflows(project: pathlib.Path, socle: "tuple[pathlib.Path, object] | None" = None) -> list:
    """Every workflow of the repository: what starts it, and what it runs.

    `socle` is the running socle, which a call naming its commit is read
    from; without it, every call of the socle is unresolved.
    """
    workflows = project / ".github" / "workflows"
    observed = []
    commit: list = []
    for path in sorted(workflows.glob("*.y*ml")) if workflows.is_dir() else []:
        text = path.read_text(encoding="utf-8")
        on = top_block(text, "on")
        push = sub_block(on, "push")
        labels, unresolved = file_runners(path.name, text)
        graph, graph_unresolved = workflow_graph(path.name, text, project, socle, commit)
        observed.append({
            "file": path.name,
            "events": workflow_events(text),
            # Empty branches with a push event means every branch, which is
            # not the same fact as no push at all: the renderer says which.
            "branches": block_list(push, "branches"),
            "tags": block_list(push, "tags"),
            "jobs": [job for job in job_names(top_block(text, "jobs").split("\n"), True) if job],
            "runners": labels,
            "unresolved": unresolved,
            "delegates": bool(re.search(rf"^\s*uses:\s*{re.escape(SOCLE_REPOSITORY)}/", text, re.M)),
            "graph": graph,
            "graphUnresolved": graph_unresolved,
        })
    return observed


# ---- which workflows start on one push or pull request -----------------------
#
# `cut` waits for checks on two commits it makes: the release commit, which a
# pull request into the base branch or the push of its branch starts a
# workflow on, and the merge commit, which only a push to the base branch
# does. A repository whose CI runs by hand gets no check on either, and cut
# found out by waiting its whole timeout for a check that could not come.

# What a pull request event is by default, and what opening the release's
# pull request sends: a `types:` that names none of them never starts.
PULL_REQUEST_OPENING = ("opened", "synchronize", "reopened")
# Why a workflow may start and cannot be counted as starting.
MAY_PATHS, MAY_UNREAD = "paths", "unread"
EMPTY = ("", "{}", "~", "null")


def filter_pattern(pattern: str) -> "re.Pattern[str]":
    """GitHub's filter glob, as its cheat sheet states it.

    * stops at /, ** does not, and **/ also matches no directory at all;
    ? and + repeat the character before them, zero or one time and one or
    more; [...] is a class, read as written.
    """
    expression = ""
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            expression += "(?:.*/)?"
            index += 3
        elif pattern.startswith("**", index):
            expression += ".*"
            index += 2
        elif pattern[index] == "*":
            expression += "[^/]*"
            index += 1
        elif pattern[index] in "?+" and expression:
            expression += pattern[index]
            index += 1
        elif pattern[index] == "[" and pattern.find("]", index + 1) != -1:
            closing = pattern.find("]", index + 1)
            expression += pattern[index:closing + 1]
            index = closing + 1
        else:
            expression += re.escape(pattern[index])
            index += 1
    try:
        return re.compile(expression)
    except re.error:
        return re.compile(re.escape(pattern))


def filter_matches(value: str, patterns: list) -> bool:
    """Whether a filter list takes `value`: the last pattern that matches decides, ! takes back."""
    taken = False
    for pattern in patterns:
        negated = pattern.startswith("!")
        if filter_pattern(pattern[1:] if negated else pattern).fullmatch(value):
            taken = not negated
    return taken


def value_of(raw: str) -> str:
    """The value after a key's colon: yaml_scalar, and nothing when only a comment follows."""
    value = yaml_scalar(raw)
    return "" if value.startswith("#") else value


def unquoted_word(value: str) -> str:
    return value.strip().strip("\"'")


def flow_items(value: str) -> list:
    """The items of a flow list `[a, b]`, a list written on one line or several."""
    inner = value.strip()
    inner = inner[1:inner.rindex("]")] if "]" in inner else inner[1:]
    return [unquoted_word(item) for item in inner.replace("\n", " ").split(",") if item.strip()]


def mapping(lines: list) -> "tuple[dict, list, bool]":
    """({key: (inline value, lines below)}, items of a sequence, whether every line was read).

    One level of a block, by indentation. Comments are dropped, and a `- item`
    written at its key's own indentation belongs to that key, as YAML reads it.
    """
    content = [line for line in lines if line.strip() and not line.lstrip().startswith("#")]
    keys: dict = {}
    items: list = []
    read = True
    if not content:
        return keys, items, read
    indent = len(content[0]) - len(content[0].lstrip())
    current = ""
    for line in content:
        depth = len(line) - len(line.lstrip())
        stripped = line.strip()
        if depth < indent:
            read = False
            break
        if depth > indent:
            if current:
                keys[current][1].append(line)
            continue
        if stripped.startswith("-"):
            if current and keys[current][0] in ("",):
                keys[current][1].append(line)
            else:
                items.append(value_of(stripped[1:]))
                current = ""
            continue
        found = re.match(r"""^(["']?)([^"':]+)\1\s*:(.*)$""", stripped)
        if not found:
            read = False
            current = ""
            continue
        current = found.group(2).strip()
        keys[current] = (value_of(found.group(3)), [])
    return keys, items, read


def listed(value: str, below: list) -> list:
    """The values of a filter key: a flow list, a scalar, or `- item` lines below it."""
    if value.startswith("["):
        return flow_items(" ".join([value] + [line.strip() for line in below]))
    if value not in EMPTY:
        return [unquoted_word(value)]
    return [unquoted_word(value_of(line.strip()[1:])) for line in below
            if line.strip().startswith("-")]


def triggers(text: str) -> "dict | None":
    """{event: (inline value, lines below)} of a workflow's `on`, None when it cannot be read.

    Read in every shape GitHub accepts that a line reader can follow: a
    scalar, a flow list, a block of keys or of `- event` items, the key
    quoted or followed by a comment. A flow mapping, or a line this cannot
    place, is None: a workflow that is not read is not counted as starting
    nothing.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    for index, line in enumerate(lines):
        found = re.match(r"""^(?:on|"on"|'on'|true)\s*:(.*)$""", line)
        if not found:
            continue
        inline = value_of(found.group(1))
        if inline.startswith("{"):
            return None
        if inline.startswith("["):
            return {event: ("", []) for event in flow_items(inline)}
        if inline:
            return {unquoted_word(inline): ("", [])}
        body = []
        for following in lines[index + 1:]:
            if following.strip() and not following[:1].isspace() and not following.startswith("#"):
                break
            body.append(following)
        keys, items, read = mapping(body)
        if not read:
            return None
        return {**{unquoted_word(item): ("", []) for item in items}, **keys}
    return {}


def starts_on(project: pathlib.Path, event: str, ref: str, changed: list, more: bool) -> tuple[list, list]:
    """(workflows that start, [(workflow, why)] that may) on one event of `ref`.

    `ref` is the pushed branch for `push` and the base branch for
    `pull_request` and `merge_group`. `changed` is what the commit changes at
    least, and `more` says it may change other files the reader cannot know:
    a paths filter that refuses `changed` may then still start. A workflow
    whose `on` this reader cannot follow may start too, and is never counted
    as starting nothing. `pull_request_target` is not read: it runs on the
    base branch's commit, never on the commit the pull request carries.
    """
    workflows = project / ".github" / "workflows"
    starting, maybe = [], []
    for path in sorted(workflows.glob("*.y*ml")) if workflows.is_dir() else []:
        events = triggers(path.read_text(encoding="utf-8", errors="replace"))
        if events is None:
            maybe.append((path.name, MAY_UNREAD))
            continue
        if event not in events:
            continue
        value, below = events[event]
        if value not in EMPTY:
            maybe.append((path.name, MAY_UNREAD))
            continue
        filters, _, read = mapping(below)
        if not read:
            maybe.append((path.name, MAY_UNREAD))
            continue

        def values(key: str) -> list:
            return listed(*filters[key]) if key in filters else []

        if event == "pull_request":
            types = values("types")
            if types and not set(types) & set(PULL_REQUEST_OPENING):
                continue
        branches, ignored = values("branches"), values("branches-ignore")
        if event == "push" and not branches and not ignored and (values("tags") or values("tags-ignore")):
            # Tags alone: a branch push starts nothing.
            continue
        if branches and not filter_matches(ref, branches):
            continue
        if ignored and filter_matches(ref, ignored):
            continue
        paths, paths_ignored = values("paths"), values("paths-ignore")
        if paths:
            taken = any(filter_matches(name, paths) for name in changed)
        elif paths_ignored:
            taken = any(not filter_matches(name, paths_ignored) for name in changed)
        else:
            taken = True
        if taken:
            starting.append(path.name)
        elif more:
            maybe.append((path.name, MAY_PATHS))
    return starting, maybe


# What `check` and `cut` both say of a [cut] by-hand that `dispatched` names on neither side.
NOT_BY_HAND = ("which is not a workflow a hand can start on a branch: .github/workflows holds no such file, or it"
               " has no workflow_dispatch, or it asks for an input with no default")


def dispatched(project: pathlib.Path) -> tuple[list, list]:
    """(workflows that a hand can start with nothing but a branch, those that may be).

    A run started by hand registers its checks on the head of the branch it
    was given, so `cut` can wait on them. One that asks for an input it has
    no default for is left out: it replays a tag or takes a parameter, and
    is not the one that checks a commit. Inputs written as a flow mapping
    are not followed: such a workflow may be one, and is said to be unread.
    """
    workflows = project / ".github" / "workflows"
    found, unread = [], []
    for path in sorted(workflows.glob("*.y*ml")) if workflows.is_dir() else []:
        events = triggers(path.read_text(encoding="utf-8", errors="replace"))
        if events is None:
            unread.append(path.name)
            continue
        if "workflow_dispatch" not in events:
            continue
        value, below = events["workflow_dispatch"]
        options, _, read = mapping(below)
        given, listed_below = options.get("inputs", ("", []))
        inputs, _, inputs_read = mapping(listed_below)
        asked = [mapping(lines) for _, lines in inputs.values()]
        if any(unquoted_word(keys.get("required", ("", []))[0]).lower() == "true" and "default" not in keys
               for keys, _, _ in asked):
            continue
        followed = (read and inputs_read and all(keys_read for _, _, keys_read in asked)
                    and all(inline in EMPTY for inline in [value, given] + [inline for inline, _ in inputs.values()]))
        (found if followed else unread).append(path.name)
    return found, unread
